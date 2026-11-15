"""Base v2 single duct for the Hybrid fan (assembly frame, z up). Successor of duct/pro_like_cq.py: same fan-outlet-to-low-exit duct, new parameters.
New in v2 (designs/split_duct_v0/DESIGN.md R5):
  * section = hexagon (floor, two walls, truncated roof) with filleted corners. Roof style toggle  section.roof.style:
        "flat"      rectangle, reproduces pro_like designs (d0 etc.)
        "gable"     pointed roof with straight slopes (peaked house); small shoulder radius
        "teardrop"  pointed roof with round shoulders (tangent arcs into the walls)
    The roof rise is computed per station from the PRINT frame: print-up is projected into the section plane, and the roof facets get the tilt gamma
    that makes their slope from horizontal >= min_slope_deg + margin_deg (so they need no support). Sections whose axis is already steep in the print frame stay flat.
  * path.mode "legacy" (pro_like: Bezier in the y-z plane, x blended smoothly) or "bezier3d" (3D cubic, optional waypoint, exit aim, parallel-transport frames, roll)
  * wall thickness entry / mid / exit, floor lip at the exit, exit lip fillet (flare of the air passage), contraction exponent, corner radii, optional smooth (non-ruled) loft
STATUS (2026-11-06): groundwork for the split duct. "legacy" mode with the flat roof reproduces d0 exactly (duct/check_v2.py v2_d0_flat --ref d0). The gable/teardrop roofs are EXPERIMENTAL and off by default:
they do not yet reduce passage overhang (d0: 345 mm2 at 45 deg flat, 365 gable, 369 teardrop) because the entry roof and the contracting walls dominate, and they enlarge the air volume/exit area. "bezier3d" is a different sweep
(sections perpendicular to the true tangent, level floor), air volume +18 % vs d0, so it does not reproduce d0; it is the mode the split arms will use. Also: superellipse sections (section.n), smoothed flange blend, exit lip, wall profile, contraction exponent, waypoint, aim, roll (all pass duct/check_v2.py --variants; none simulated). Parameter reference: designs/split_duct_v0/BASE_V2_PARAMS.md.
Params JSON: see duct/params/v2_*.json. Coordinates: nozzle frame = assembly minus NOZ. Roof side is -u (checked at build time; print-up must lie in the section's u axis within roll).
usage: python -I duct/base_v2_cq.py duct/params/<name>.json -> duct/out/<name>_parts/{outer,air,fins}.stl (assembly frame) + marker 'assembly_frame' (same layout as pro_like_cq.py, so build_stock_like.py / quick_stock.sh work unchanged)"""

import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass
from typing import Any, NamedTuple

import numpy as np

try:
    import cadquery as cq  # optional: only the CadQuery solids / STEP export need it; the direct mesher (duct/geom/mesher.py) and all checks run without it
except ImportError:
    cq = None
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pro_like_cq import NOZ, RF, bez, dbez, loft, smooth
from pro_like_cq import fan_pose as _fan_pose

_FP = []


def fan_pose():
    if not _FP:
        _FP.append(_fan_pose())
    return _FP[0]


UP = -RF[:, 2] / np.linalg.norm(
    RF[:, 2]
)  # print-up ("- ear axis": ring plate flat), assembly frame; same as orca/slice.py and duct/overhang_check.py


# ---------------------------------------------------------------- parameters with defaults
def prm(P):
    S = P.get("section", {})
    R = S.get("roof", {})
    pa = P["path"]
    return dict(
        mode=pa.get("mode", "legacy"),
        shrink_exp=pa.get("shrink_exp", 1.0),
        roll=math.radians(S.get("roll_deg", 0.0)),
        style=R.get("style", "flat"),
        min_slope=R.get("min_slope_deg", 45.0),
        margin=R.get("margin_deg", 2.0),
        flat_top=max(1.0, R.get("flat_top", 1.0)),
        ramp=R.get("ramp", [0.18, 0.40]),
        max_rise=R.get("max_rise", 12.0),
        shoulder=R.get("shoulder_r", 5.0),
        apex_r=R.get("apex_r", 0.0),
        fixed_rise=R.get("rise"),
        r_floor=S.get("r_floor", 0.0),
        nf=S.get("nf", 4),
        lip=P.get("exit", {}).get("lip_r", 0.0),
        smooth=P.get("smooth_loft", False),
    )


# ---------------------------------------------------------------- walls and sizes
def walls_at(P, t):
    """(+u side, -u side, sides). +u is the floor side at the exit. wall_profile = [entry, mid, exit] overrides 'wall' (quadratic through the three values)."""
    tw = P["wall"]
    f = P["exit"].get("floor_wall", None)
    wp = P.get("wall_profile")
    if wp:
        e, m, x = wp
        tw = (
            e * 2 * (t - 0.5) * (t - 1) - m * 4 * t * (t - 1) + x * 2 * t * (t - 0.5)
        )  # Lagrange through (0,e) (.5,m) (1,x)
    if f is None:
        return tw, tw, tw
    return tw + (f - tw) * smooth(t), tw, tw


def size_raw(P, t, w0, h0):
    ex = P["exit"]
    s = (
        smooth(min(1, max(0, (t - P["path"]["shrink_start"]) / (1 - P["path"]["shrink_start"]))))
        ** prm(P)["shrink_exp"]
    )
    return w0 + (ex["w"] - w0) * s, h0 + (ex["h"] - h0) * s


def size_at(P, t, w0, h0):
    """(width, height) of the air passage at t. With path.floor_blend the height is reduced by cut_at(P, t): the floor is raised, the roof stays where it was (frame_at moves the centre by half of it)."""
    w, h = size_raw(P, t, w0, h0)
    return w, h - cut_at(P, t)


def cut_at(P, t):
    """path.floor_blend (bezier3d): how far (mm, along u) the passage floor is raised above the floor the centre-line sweep gives, so that the floor follows a straight line from the first to the last floor point instead of bowing down while the section is still tall.
    0 = unchanged (d0 and every earlier design); the roof is never touched. The cut is smoothed and zero at both ends."""
    if P["path"].get("mode", "legacy") != "bezier3d" or not (
        P["path"].get("floor_blend") or P["path"].get("lift") == "floor_cut"
    ):
        return 0.0
    ts_, H, Nf, Sd, Us = _frames3d(P)
    return float(np.interp(t, ts_, _cache[_key(P, "cut")]))


def _floor_cut(P, Hl, Us, sz, ts):
    fb = P["path"].get("floor_blend", 0.0)
    if not fb:
        return np.zeros(len(Hl))
    from scipy.ndimage import gaussian_filter1d

    hh = np.array([q[1] for q in sz])
    Fb = Hl + Us * hh[:, None] / 2
    ds = np.linalg.norm(np.diff(Hl, axis=0), axis=1)
    i0 = 0  # u points down: the passage floor is centre + u h/2
    sg = np.zeros(len(Hl))
    sg[i0:] = np.r_[0.0, np.cumsum(ds[i0:])]
    sg = sg / sg[-1]
    L = (
        Fb[i0] + (Fb[-1] - Fb[i0]) * sg[:, None]
    )  # the straight floor runs from the first floor point (the flange's lower edge) to the mouth
    rise = np.einsum("ij,ij->i", Fb - L, Us)
    rise[:i0] = 0.0  # > 0: the old floor lies below the straight line
    cut = np.minimum(fb * np.maximum(rise, 0.0), 0.6 * hh)
    cut = gaussian_filter1d(cut, 3.0 / ds.mean(), mode="nearest")
    e = np.clip(np.minimum(ts, 1 - ts) / 0.1, 0, 1)
    e = e * e * (3 - 2 * e)
    return np.minimum(cut, 0.6 * hh) * e  # zero at both ends: the mouth and the flange section are exactly as specified


# ---------------------------------------------------------------- path
class Entry(NamedTuple):
    """The rectangle where the passage starts, in the nozzle frame: its centre, the flow direction through it, and its width (fan x) and height (fan z)"""

    centre: Any
    flow: Any
    width: float
    height: float


def _entry(P):
    """the spec's `entry` rectangle (fan frame) posed with the fan: an Entry in the nozzle frame; the flow leaves the blower toward fan -y"""
    rotation, translation = fan_pose()
    e = P["entry"]
    centre_fan = np.array([sum(e["x"]) / 2, e["y"], sum(e["z"]) / 2])
    return Entry(
        centre=rotation @ centre_fan + translation - NOZ,
        flow=rotation @ np.array([0, -1.0, 0]),
        width=e["x"][1] - e["x"][0],
        height=e["z"][1] - e["z"][0],
    )


def _exit_dir(P):
    a = P["path"].get("aim")
    if not a:
        return np.array([0, -1.0, 0])
    el, az = math.radians(a.get("elev", 0.0)), math.radians(a.get("az", 0.0))
    return np.array([math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), -math.sin(el)])


_cache = {}


def _key(P, *extra):
    return (
        hashlib.md5(json.dumps(P, sort_keys=True, default=str).encode(), usedforsecurity=False).hexdigest(),
    ) + extra  # content hash: a new dict with the same content hits, a changed one misses (no id() reuse)


def _curve(P):
    """analytic path: pos_tan(t) -> (centre, unit tangent) in the nozzle frame. Cubic Bezier from the entry to the exit; with a waypoint, two cubics joined at the waypoint (C1, tangent along entry->exit)."""
    c0, n0, w0, h0 = _entry(P)
    ex = P["exit"]
    c3 = np.array([ex["x_center"], ex["y"], ex["z_center"]])
    n3 = _exit_dir(P)
    a, b = P["path"]["lead_in"], P["path"]["lead_out"]
    W = P["path"].get("waypoint")
    if W and W.get("on", False):
        wp = np.array(W["pos"], float)
        d = c3 - c0
        tg = d / np.linalg.norm(d)
        k1 = W.get("tangent", 8.0)
        A = (c0, c0 + n0 * a, wp - tg * k1, wp)
        B = (wp, wp + tg * k1, c3 - n3 * b, c3)

        def f(t):
            seg, q = (A, t / 0.5) if t < 0.5 else (B, (t - 0.5) / 0.5)
            q = min(1.0, max(0.0, q))
            dd = dbez(*seg, q)
            return bez(*seg, q), dd / np.linalg.norm(dd)
    else:

        def f(t):
            dd = dbez(c0, c0 + n0 * a, c3 - n3 * b, c3, t)
            return bez(c0, c0 + n0 * a, c3 - n3 * b, c3, t), dd / np.linalg.norm(dd)

    return f, n0


def _half_width(P, t, w0):
    """half width of the widest outline at t: the flange rectangle near the entry, blending to the passage plus walls (same blend as section_pts)"""
    Fl = P.get("flange")
    w, h = size_raw(P, t, w0, 0.0)
    tp, tm, ts = walls_at(P, t)
    tight = w / 2 + ts
    if not Fl:
        return tight
    u_ = 1.0 if t >= Fl["end"] else (0.0 if t <= Fl["hold"] else (t - Fl["hold"]) / (Fl["end"] - Fl["hold"]))
    return (1 - u_) * max(abs(Fl["side_lo"]), abs(Fl["side_hi"])) + u_ * tight


def _frames_from(T, ds, wh, kappa):
    """level-floor frames for tangents T (N x 3) with the section's yaw rate limited: |d yaw| <= kappa * ds / half-width, so the far edge of a wide outline can never move backwards between stations (the fold the review found).
    yaw = azimuth of the horizontal part of the tangent from -Y (positive toward +X); the plane normal keeps the true pitch. Returns (normals, sides, ups)."""
    hmag = np.hypot(T[:, 0], T[:, 1])
    psi = np.arctan2(T[:, 0], -T[:, 1])
    lim = np.empty_like(psi)
    lim[0] = psi[0]
    for i in range(1, len(psi)):
        d = kappa * ds[i - 1] / max(wh[i], 1.0)
        lim[i] = lim[i - 1] + np.clip(psi[i] - lim[i - 1], -d, d)
    Nf = np.stack([np.sin(lim) * hmag, -np.cos(lim) * hmag, T[:, 2]], 1)
    Nf /= np.linalg.norm(Nf, axis=1)[:, None]
    dn = np.array([0.0, 0.0, -1.0])
    U = dn - Nf * (Nf @ dn)[:, None]
    ln = np.linalg.norm(U, axis=1)
    if ln.min() < 0.3:
        raise ValueError(
            "path runs within %.0f deg of vertical: the level-floor frame is ill-defined (min |proj| %.2f)"
            % (math.degrees(math.asin(ln.min())), ln.min())
        )
    U /= ln[:, None]
    return Nf, np.cross(U, Nf), U


LIFT_ENTRY_MM, LIFT_TOL = (
    3.0,
    0.02,
)  # path.lift floor_cut: the cut rises from zero over the first 3 mm of the path; a section may end up to 0.02 mm under z_min_above_tip


@dataclass(frozen=True)
class _Stations:
    """The path sampled at stations: parameters ts, centres H, the section size and wall thicknesses at each, the half width of the widest outline, and the yaw-rate limit of the frames"""

    ts: Any
    H: Any
    sizes: list[tuple[float, float]]
    walls: list[tuple[float, float, float]]
    half_widths: Any
    kappa: float


def _lowest_corner(g, Hl, Us, Sd, cut):
    """lowest corner of every outer section (z above the tip), for centres Hl, up vectors Us, sides Sd and floor cut per station"""
    out = np.empty(len(g.ts))
    for i in range(len(g.ts)):
        w, h = g.sizes[i]
        tp, tm, tsd = g.walls[i]
        a = w / 2 + tsd
        bb = (h / 2 + tp - cut[i], h / 2 + tm)
        out[i] = min((Hl[i] + Sd[i] * sa + Us[i] * ub)[2] for sa in (-a, a) for ub in (-bb[1], bb[0]))
    return out


def _required_z(P, H):
    """height above the tip every section must reach, per station (z_min_above_tip, rising upstream of the exit with floor_ramp); None without z_min_above_tip"""
    zmin = P.get("z_min_above_tip")
    if zmin is None:
        return None
    fr = P.get("floor_ramp")
    ye = P["exit"]["y"]
    rise = (
        math.tan(math.radians(fr.get("deg", 0.0))) * np.maximum(0.0, H[:, 1] - ye - fr.get("hold", 0.0)) if fr else 0.0
    )
    return zmin + rise


def _lift_filter(H):
    """(sigma, mean station spacing, window) of the smooth upper envelope used for the lift and the floor cut: the window is at least 3 sigma, which keeps the envelope above the need"""
    sig = 3.0
    ds0 = np.linalg.norm(np.diff(H, axis=0), axis=1).mean()
    return sig, ds0, int(3 * sig / ds0) | 1


def _envelope(need, filt):
    """smooth upper envelope of `need`"""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d

    sig, ds0, win = filt
    return gaussian_filter1d(maximum_filter1d(need, win), sig / ds0, mode="nearest")


def _lifted(H, lift):
    """the path raised by `lift` (mm per station) and its unit tangents"""
    Hl = H + np.array([0.0, 0.0, 1.0]) * lift[:, None]
    Tl = np.gradient(Hl, axis=0)
    Tl /= np.linalg.norm(Tl, axis=1)[:, None]
    return Hl, Tl


def _whole_path_lift(P, g, zreq):
    """FROZEN whole-path lift (designs built before 2026-11-10 keep their shape and id): each of five passes filters the previous pass's SMOOTHED lift again, so the raised stretch widens by about 4.5 mm per pass and after five
    passes covers the whole path: the entry and the mouth move up with it, by up to 1.5 mm (external review 2026-11-10). Returns the lift per station."""
    filt = _lift_filter(g.H)
    lift = np.zeros(len(g.ts))
    for _it in range(5):
        Hl, Tl = _lifted(g.H, lift)
        Nf, Sd, Us = _frames_from(Tl, np.linalg.norm(np.diff(Hl, axis=0), axis=1), g.half_widths, g.kappa)
        minz = _lowest_corner(g, Hl, Us, Sd, _floor_cut(P, Hl, Us, g.sizes, g.ts))
        lift = _envelope(lift + np.maximum(0.0, zreq - minz), filt)
    return lift


def _floor_cut_raise(g, frames, cut, zreq):
    """path.lift "floor_cut": the path is NOT moved. Where a section would come under z_min_above_tip its floor is raised by the shortfall (the roof stays, as path.floor_blend does), so the entry stays on the blower and the path
    keeps its tangents (a local lift of the path folds the flange stations). `frames` = (centres, sides, ups) of the path. Returns the extra floor cut per station."""
    Hl, Sd, Us = frames
    filt = _lift_filter(g.H)
    hh = np.array([q[1] for q in g.sizes])
    uh = np.maximum(-Us[:, 2], 0.3)
    arc = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(g.H, axis=0), axis=1))])
    x_ = np.clip(arc / LIFT_ENTRY_MM, 0.0, 1.0)
    ramp = x_ * x_ * (3 - 2 * x_)
    ccut = np.zeros(len(g.ts))
    for _it in range(3):
        short = np.maximum(0.0, zreq - _lowest_corner(g, Hl, Us, Sd, cut + ccut))
        if short.max() <= LIFT_TOL / 2:
            break
        ccut = np.minimum(_envelope(ccut + 1.02 * short / uh, filt) * ramp, 0.6 * hh - cut)
    short = float(np.max(np.maximum(0.0, zreq - _lowest_corner(g, Hl, Us, Sd, cut + ccut))))
    if short > LIFT_TOL:
        raise ValueError(
            "LIFT: a section stays %.2f mm under z_min_above_tip after the floor cut (the shortfall lies within %.0f mm of the entry, where the cut is held at zero, or needs more than 60 %% of the passage height)"
            % (short, LIFT_ENTRY_MM)
        )
    return ccut


def _frames3d(P, N=800):
    """bezier3d path layer: analytic curve, tip-clearance lift applied to the CURVE as a smooth envelope (iterated so the frames are those of the lifted curve; no per-station shifts, no kinks), frames from _frames_from.
    Returns (ts, centres, normals, sides, ups)."""
    k = _key(P, "frames")
    if k in _cache:
        return _cache[k]
    f, _ = _curve(P)
    ts = np.linspace(0, 1, N)
    H = np.array([f(t)[0] for t in ts])
    _, _, w0, h0 = _entry(P)
    g = _Stations(
        ts=ts,
        H=H,
        sizes=[size_raw(P, t, w0, h0) for t in ts],
        walls=[walls_at(P, t) for t in ts],
        half_widths=np.array([_half_width(P, t, w0) for t in ts]),
        kappa=P["path"].get("yaw_rate_k", 0.08),
    )
    zreq = _required_z(P, H)
    cut_mode = P["path"].get("lift") == "floor_cut"
    lift = _whole_path_lift(P, g, zreq) if zreq is not None and not cut_mode else np.zeros(N)
    Hl, Tl = _lifted(H, lift)
    Nf, Sd, Us = _frames_from(Tl, np.linalg.norm(np.diff(Hl, axis=0), axis=1), g.half_widths, g.kappa)
    cut = _floor_cut(P, Hl, Us, g.sizes, ts)
    ccut = _floor_cut_raise(g, (Hl, Sd, Us), cut, zreq) if zreq is not None and cut_mode else np.zeros(N)
    _cache[_key(P, "cut")] = cut + ccut
    _cache[_key(P, "lift")] = lift
    _cache[_key(P, "ccut")] = ccut
    _cache[k] = (ts, Hl, Nf, Sd, Us)
    return _cache[k]


def lift_report(P):
    """what the tip clearance did to the build (bezier3d): {"entry_mm", "mouth_mm", "max_mm": lift of the path, "entry_offset_mm": distance of the built entry section's centre from the spec's entry, "cut_max_mm", "cut_mouth_mm": floor raised by path.lift floor_cut}.
    With path.lift "floor_cut" the path is not lifted (all lift values zero) and the mouth floor is raised only by its own shortfall; the frozen whole-path lift raised both ends by up to 1.5 mm, which pushed the duct into the blower's spout and made exit.z_center not the real mouth height."""
    if prm(P)["mode"] == "legacy":
        return {
            "entry_mm": 0.0,
            "mouth_mm": 0.0,
            "max_mm": 0.0,
            "entry_offset_mm": 0.0,
            "cut_max_mm": 0.0,
            "cut_mouth_mm": 0.0,
        }
    _frames3d(P)
    l = _cache[_key(P, "lift")]
    c = _cache[_key(P, "ccut")]
    return {
        "entry_mm": float(l[0]),
        "mouth_mm": float(l[-1]),
        "max_mm": float(l.max()),
        "entry_offset_mm": float(np.linalg.norm(frame_at(P, 0.0)[0] - _entry(P)[0])),
        "cut_max_mm": float(c.max()),
        "cut_mouth_mm": float(c[-1]),
    }


def frame_at(P, t):
    """centre (nozzle frame), flow n, side, u at t (lifted so every section stays z_min_above_tip above the tip), (w0, h0)"""
    pr = prm(P)
    if pr["mode"] == "legacy":
        c0, n0, w0, h0 = _entry(P)
        ex = P["exit"]
        c3 = np.array([ex["x_center"], ex["y"], ex["z_center"]])
        n3 = np.array([0, -1.0, 0])
        a, b = P["path"]["lead_in"], P["path"]["lead_out"]
        p0, p3 = c0[1:], c3[1:]
        c1 = p0 + n0[1:] * a
        c2 = p3 - n3[1:] * b
        yz = bez(p0, c1, c2, p3, t)
        d = dbez(p0, c1, c2, p3, t)
        d = d / np.linalg.norm(d)
        x = c0[0] + (c3[0] - c0[0]) * smooth(t)
        n = np.array([0.0, d[0], d[1]])
        u = np.array([0.0, -n[2], n[1]])
        side = np.cross(u, n)
        c = np.array([x, yz[0], yz[1]])
    else:
        _, _, w0, h0 = _entry(P)
        ts_, H, Nf, Sd, Us = _frames3d(P)
        itp = lambda A: np.array([np.interp(t, ts_, A[:, j]) for j in range(3)])
        c = itp(H)
        n = itp(Nf)
        n /= np.linalg.norm(n)
        u = itp(Us)
        u = u - n * (u @ n)
        u /= np.linalg.norm(u)
        side = np.cross(u, n)
    if pr["roll"]:
        r = pr["roll"]
        side, u = side * math.cos(r) + u * math.sin(r), u * math.cos(r) - side * math.sin(r)
    if pr["mode"] != "legacy":
        c = (
            c - u * cut_at(P, t) / 2
        )  # path.floor_blend: the floor rises by the cut, the roof stays (size_at gives the smaller height)
    zmin = P.get("z_min_above_tip") if pr["mode"] == "legacy" else None
    fr = P.get(
        "floor_ramp"
    )  # bezier3d: the lift lives inside the curve (_frames3d); legacy keeps its per-station lift (frozen, reproduces d0)
    if (
        zmin is not None and fr
    ):  # floor ramp: the minimum height rises with the distance (in y) upstream of the exit, tan(deg) per mm, so the underside tapers away from the bed and the path can slope down into the mouth instead of running flat on the tip-clearance limit
        ye = P["exit"]["y"]
        zmin = zmin + math.tan(math.radians(fr.get("deg", 0.0))) * max(0.0, c[1] - ye - fr.get("hold", 0.0))
    if zmin is not None:
        w, h_ = size_at(P, t, w0, h0)
        tp, tm, ts = walls_at(P, t)
        cor = [c + side * a + u * b for a in (-w / 2 - ts, w / 2 + ts) for b in (-h_ / 2 - tm, h_ / 2 + tp)]
        deficit = zmin - min(q[2] for q in cor)
        if deficit > 0:
            c = c + np.array([0.0, 0.0, deficit])
    return c, n, side, u, (w0, h0)


# ---------------------------------------------------------------- roof
def up_in_plane(side, u):
    return np.array([UP @ side, UP @ u])


def roof_gamma(P, t, side, u):
    """roof facet tilt gamma (rad, from the section 'horizontal') that makes the roof slope >= min_slope+margin in the print frame; 0 if the section is already steep enough"""
    pr = prm(P)
    m = np.linalg.norm(up_in_plane(side, u))
    lim = math.cos(math.radians(pr["min_slope"] + pr["margin"]))
    return math.acos(min(1.0, lim / m)) if m > lim else 0.0


def ramp(P, t):
    a, b = prm(P)["ramp"]
    return smooth(min(1, max(0, (t - a) / (b - a)))) if b > a else 1.0


def rise_profile(P, N=240):
    """Roof rise (mm) at N stations: the in-plane requirement (roof_gamma, times the entry ramp), but never falling faster than roof.taper mm per mm of path (default 0.35 = about 19 deg).
    Reason: in the print frame the late channel runs nearly vertical, so a roof peak that tapers off quickly is itself a downward-facing flank (found on d0: the end of the peak was the largest remaining overhang)."""
    k = _key(P, "rise")
    if k in _cache:
        return _cache[k]
    pr = prm(P)
    ts = np.linspace(0, 1, N)
    ft = pr["flat_top"]
    rises = np.zeros(N)
    if pr["style"] == "flat":
        _cache[k] = (ts, rises)
        return _cache[k]
    taper = P.get("section", {}).get("roof", {}).get("taper", 0.35)
    prev_c = None
    for i, t in enumerate(ts):
        c, n, side, u, (w0, h0) = frame_at(P, t)
        w, h = size_at(P, t, w0, h0)
        a = w / 2
        g = roof_gamma(P, t, side, u)
        cand = min(pr["max_rise"], (a - min(ft, 2 * a) / 2) * math.tan(g)) * ramp(P, t) if g > 0 else 0.0
        rises[i] = max(cand, rises[i - 1] - taper * np.linalg.norm(c - prev_c)) if i else cand
        prev_c = c
    _cache[k] = (ts, rises)
    return _cache[k]


def rise_at(P, t):
    pr = prm(P)
    if pr["style"] == "flat":
        return 0.0
    if pr["fixed_rise"] is not None:
        return float(pr["fixed_rise"]) * ramp(P, t)
    ts, rs = rise_profile(P)
    return float(np.interp(t, ts, rs))


# ---------------------------------------------------------------- 2D section
def hexagon(a_lo, a_hi, u_lo, u_hi, rise, ft, ctr=0.0):
    """closed outline (side, u), vertex order WL, FL, FR, WR (+ TR, TL for a roof) with the winding pro_like uses. The roof is on the -u side."""
    v = [(a_lo, u_lo), (a_lo, u_hi), (a_hi, u_hi), (a_hi, u_lo)]
    if rise is not None:
        v += [(ctr + ft / 2, u_lo - rise), (ctr - ft / 2, u_lo - rise)]
    return np.array(v, float)


def offset_poly(V, d):
    """polygon offset: edge i (V[i] -> V[i+1]) moves outward by d[i] (d: per-edge array); vertices re-intersected. outward = away from the centroid side."""
    n = len(V)
    out = []
    cen = V.mean(0)
    E = []
    for i in range(n):
        e = V[(i + 1) % n] - V[i]
        nm = np.array([e[1], -e[0]]) / np.linalg.norm(e)
        if nm @ (V[i] + V[(i + 1) % n] - 2 * cen) < 0:
            nm = -nm
        E.append(nm)
    for i in range(n):
        n1, n2 = E[i - 1], E[i]
        d1, d2 = d[i - 1], d[i]
        A = np.array([n1, n2])
        det = np.linalg.det(A)
        if abs(det) < 1e-6:
            out.append(V[i] + n1 * d1)
        else:
            out.append(np.linalg.solve(A, np.array([n1 @ V[i] + d1, n2 @ V[i] + d2])))
    return np.array(out)


def _fillet_corner(before, corner, after, radius, nf, dmin):
    """points of the conic arc that rounds `corner` between its neighbours `before` and `after`: tangent length d = radius / tan(interior / 2), at least dmin, at most 45 % of the shorter edge; nf segments"""
    to_before, to_after = before - corner, after - corner
    len_before, len_after = np.linalg.norm(to_before), np.linalg.norm(to_after)
    to_before, to_after = to_before / len_before, to_after / len_after
    interior = math.acos(np.clip(to_before @ to_after, -1, 1))
    straight = interior >= math.pi - 1e-3  # a corner that is no corner
    d = dmin if straight else radius / math.tan(interior / 2)
    d = min(max(d, dmin), 0.45 * min(len_before, len_after))
    start, end = corner + to_before * d, corner + to_after * d
    weight = (
        1.0 if straight else math.sin(interior / 2)
    )  # conic weight of a circular arc: cos(half the central angle) = sin(interior / 2)
    arc = []
    for k in range(nf + 1):
        s = k / nf
        denominator = (1 - s) ** 2 + 2 * weight * s * (1 - s) + s**2
        arc.append(((1 - s) ** 2 * start + 2 * weight * s * (1 - s) * corner + s**2 * end) / denominator)
    return arc


def round_poly(V, radii, nf, dmin=0.3):
    """fillet each vertex with a conic arc of radius radii[i] (<0.05 -> sharp). Tangent length d = radius / tan(interior/2), at least dmin, at most 45 % of the shorter edge. nf segments per arc."""
    n = len(V)
    pts = []
    for i in range(n):
        if radii[i] < 0.05:
            pts.append(V[i])
        else:
            pts.extend(_fillet_corner(V[i - 1], V[i], V[(i + 1) % n], radii[i], nf, dmin))
    return np.array(pts)


def superellipse(s_lo, s_hi, u_lo, u_hi, n, M=48):
    """closed outline (side, u): |x|^n + |y|^n = 1 scaled into the box, M points, same winding as hexagon() (starts at the (-side, -u) corner and runs towards (-side, +u)). n=2 ellipse, n large -> rectangle."""
    cs, cu, a, b = (s_lo + s_hi) / 2, (u_lo + u_hi) / 2, (s_hi - s_lo) / 2, (u_hi - u_lo) / 2
    th = np.radians(225.0) - np.linspace(0, 2 * math.pi, M, endpoint=False)
    f = lambda x: np.sign(x) * np.abs(x) ** (2.0 / n)
    return np.stack([cs + a * f(np.cos(th)), cu + b * f(np.sin(th))], 1)


def radii_for(P, with_roof):
    pr = prm(P)
    sh = pr["shoulder"] if pr["style"] == "teardrop" else (0.8 if pr["style"] == "gable" else 0.0)
    rf = pr["r_floor"]
    r = [sh, rf, rf, sh]  # WL, FL, FR, WR
    if with_roof:
        r += [pr["apex_r"], pr["apex_r"]]  # TR, TL
    return r


def _bed_s():
    """lowest print coordinate (v . UP) of the fixed base: the plane the ring plate rests on in the print frame (assembly frame, mm)"""
    if "bed_s" not in _cache:
        import trimesh

        m = trimesh.load(os.path.join(ROOT, "data/alt/split/base_stock.stl"))
        _cache["bed_s"] = float((np.asarray(m.vertices) @ UP).min())
    return _cache["bed_s"]


def gusset_profile(P, N=300):
    """flange.gusset = {slope_deg}: the underside of the bend gets a support-free ramp in the print frame. Side view in the print frame: the floor underside z(x) leaves the plate and curves up; where its slope is under the gusset slope it would hang unsupported.
    The gusset fills under it with the SHORTEST ramp: a line at the gusset slope that is tangent to the floor where the floor itself reaches that slope (x_T), hitting the plate at x_a = x_T - z_T / tan(slope); under x < x_a the floor is filled down to the plate
    (it hovers only a little there). Beyond x_T the floor is steep enough. Returns (ts, low, uh): the TARGET print height of the underside at each station (0 = the plate) and the height change per mm of +u offset; section_pts levels every floor vertex to that
    height individually (the section's side axis is tilted about 1 degree in the print frame, so one offset for the whole floor edge would leave a tilted, floating bottom). x = distance along the entry flow direction (print-horizontal at the entry)."""
    k = _key(P, "gusset")
    if k in _cache:
        return _cache[k]
    G = P.get("flange", {}).get("gusset")
    ts = np.linspace(0, 1, N)
    if not G:
        _cache[k] = (ts, np.full(N, 1e9), np.ones(N))
        return _cache[k]
    th = math.radians(G.get("slope_deg", 50.0))
    x = np.zeros(N)
    z = np.zeros(N)
    uh = np.zeros(N)
    c0, n0, w0, h0 = _entry(P)
    f0 = frame_at(P, 0.0)
    q0 = f0[0] + f0[3] * (size_at(P, 0.0, w0, h0)[1] / 2 + walls_at(P, 0.0)[0])
    for i, t in enumerate(ts):
        c, n, side, u, _ = frame_at(P, t)
        w, h = size_at(P, t, w0, h0)
        tp, tm, tsd = walls_at(P, t)
        a = w / 2 + tsd
        qc = c + u * (h / 2 + tp)
        x[i] = (qc - q0) @ n0
        z[i] = min(((qc + side * sg * a) + NOZ) @ UP for sg in (-1, 1)) - _bed_s()
        uh[i] = max(-(UP @ u), 0.3)  # the LOWEST floor corner defines the floor height
    dz = np.gradient(z, x + 1e-9 * np.arange(N))
    T = next((i for i in range(N // 2) if dz[i] >= math.tan(th) and z[i] > 0.3), None)
    low = np.full(N, 1e9)
    if T is not None:
        xT, zT = x[T], z[T]
        xa = xT - zT / math.tan(th)
        lowline = np.where(x <= xa, 0.0, math.tan(th) * (x - xa))
        low = np.where(np.arange(N) <= T, np.minimum(lowline, z), 1e9)
    _cache[k] = (ts, low, uh)
    return _cache[k]


def gusset_at(P, t):
    ts, low, uh = gusset_profile(P)
    return float(np.interp(t, ts, np.minimum(low, 1e6))) if np.interp(t, ts, low) < 1e8 else None, float(
        np.interp(t, ts, uh)
    )


def _level_floor(P, t, O, c, side, u, idx=(1, 2)):
    """lower the floor vertices (outline vertices 1 and 2: FL, FR) of the outer outline O (side, u) to the gusset's target print height (in place); no-op outside the gusset zone. The displacement is capped so that no point goes below the tip clearance
    height in the WORLD frame (z >= tip + z_min_above_tip): the print plate plane and the world horizontal differ by 25 degrees, and nothing may hang below the nozzle tip."""
    low, uh = gusset_at(P, t)
    if low is None:
        return O
    zlim = NOZ[2] + P.get("z_min_above_tip", 0.6)  # world z floor for any duct point
    for i in idx:
        pv = c + side * O[i][0] + u * O[i][1]
        zv = (pv + NOZ) @ UP - _bed_s()
        want = max(0.0, zv - low) / uh
        down = max(-u[2], 1e-6)
        cap = (
            max(0.0, (pv[2] + NOZ[2] - zlim) / down) if u[2] < 0 else want
        )  # +u moves the vertex down in the world when u[2] < 0
        O[i][1] += min(want, cap)
    return O


def _plate_min():
    """lowest print-frame coordinate of the fixed base (the plate the part rests on): the same number as _bed_s"""
    return _bed_s()


def _plate_clip(P, pts):
    """flange.plate_clip: a section whose outline would reach below the base plate in the print frame is moved up along print-up by the overrun, as a whole (rigid: the section and the flange face stay planar). The flange edge of trial 35 overruns the plate by 0.13 mm; its whole-path
    tip-clearance lift (1.5 mm) used to hide that. Off by default (earlier designs keep their geometry)."""
    if not (P.get("flange") or {}).get("plate_clip"):
        return pts
    Q = np.asarray(pts, float)
    d = max(0.0, _plate_min() - float(((Q + NOZ) @ UP).min()))
    return pts if d <= 0 else [q + UP * d for q in Q]


@dataclass(frozen=True)
class _Section:
    """What the outline of one section is made from: its frame (c, side, u), half sizes, wall thicknesses (floor, roof, side), the flange (None without one) with its blend factor, and the roof."""

    P: dict[str, Any]
    t: float
    c: Any
    side: Any
    u: Any
    a: float
    b: float
    walls: tuple[float, float, float]
    flange: dict[str, Any] | None
    use_flange: bool
    blend: float
    with_roof: bool
    flat_top: float


def section_pts(P, t, grow=False, ext=0.0, air_grow=0.0, flange=True):
    """closed outline of the section at t as 3D points (nozzle frame + NOZ applied by the caller)"""
    pr = prm(P)
    c, n, side, u, (w0, h0) = frame_at(P, t)
    w, h = size_at(P, t, w0, h0)
    fl = P.get("flange")
    s = _Section(
        P=P,
        t=t,
        c=c + n * ext,
        side=side,
        u=u,
        a=w / 2,
        b=h / 2,
        walls=walls_at(P, t),
        flange=fl,
        use_flange=flange,
        blend=_flange_blend_factor(grow, fl, flange, t),
        with_roof=pr["style"] != "flat",
        flat_top=min(pr["flat_top"], w),
    )
    nse = P.get("section", {}).get("n")
    if nse and fl and fl.get("ears"):
        raise ValueError("flange.ears cannot be combined with section.n (superellipse)")
    if nse:  # superellipse section (exponent n: 2 round ... 8+ squareish); flat roof only
        if s.with_roof:
            raise ValueError("section.n (superellipse) cannot be combined with a roof style; use style 'flat'")
        O = _superellipse_outline(s, nse, grow, air_grow)
    else:
        O = _hexagon_outline(s, grow, air_grow, pr["nf"])
    return _plate_clip(P, [s.c + s.side * p[0] + s.u * p[1] for p in O])


def _hexagon_outline(s, grow, air_grow, nf):
    """the air outline (grow=False) or the wall outline (grow=True) of a hexagon section, corners rounded with nf points"""
    rise = rise_at(s.P, s.t) if s.with_roof else None
    V = hexagon(-s.a, s.a, -s.b, s.b, rise, s.flat_top)  # air outline
    if air_grow:
        V = offset_poly(V, [air_grow] * len(V))
    R = radii_for(s.P, s.with_roof)
    if grow:
        O, Rr = _wall_outline(s, V, R)
    else:
        O, Rr = V, [r + air_grow if r >= 0.05 else 0.0 for r in R]
    return round_poly(O, Rr, nf) if any(r >= 0.05 for r in Rr) else O


def _wall_outline(s, V, R):
    """the air outline V grown by the walls, blended into the base flange where the duct leaves it; returns the outline and its corner radii"""
    tp, tm, ts = s.walls
    fl = s.flange
    # edges: WL->FL (left wall, ts), FL->FR (floor, tp), FR->WR (right wall, ts), WR->TR / TR->TL / TL->WL (roof, tm)
    d = [ts, tp, ts] + ([tm, tm, tm] if s.with_roof else [tm])
    O = offset_poly(V, d)
    gusset = bool(fl and fl.get("gusset"))
    if gusset:
        O = _level_floor(
            s.P, s.t, O, s.c, s.side, s.u
        )  # print-frame ramp under the bend (flange.gusset): floor vertices levelled to the target height
    Rr = [r + tm if r >= 0.05 else 0.0 for r in R]
    if fl and s.use_flange and fl.get("ears"):
        # footprint flange: only two ears on the floor side (the plate end of the print), where the base actually has material at the interface; no slab around the passage
        O, F, Rr = _ears(O, Rr, fl["ears"], s.with_roof)
        if gusset:
            O = _level_floor(s.P, s.t, O, s.c, s.side, s.u, idx=(3, 4))
            F = _level_floor(
                s.P, s.t, F, s.c, s.side, s.u, idx=(3, 4)
            )  # the ear bottoms sit further out sideways: level them too (the section is tilted about 1 degree in the print frame)
        O = _blend(O, F, s.blend)
    elif fl and s.use_flange:
        F = hexagon(
            fl["side_lo"],
            fl["side_hi"],
            fl["u_lo"],
            fl["u_hi"],
            0.0 if s.with_roof else None,
            s.flat_top,
            (fl["side_lo"] + fl["side_hi"]) / 2,
        )
        if len(F) == len(O):
            O = _blend(
                O, F, s.blend
            )  # the flange rectangle blends into the tight outline; corner order matches, flat-top vertices sit on the flange's roof line
    return O, Rr


def _superellipse_outline(s, nse, grow, air_grow):
    """superellipse section outline: the air (grow=False) or the walls (grow=True, blended into the flange outline)"""
    tp, tm, ts = s.walls
    if grow:
        O = superellipse(-s.a - ts, s.a + ts, -s.b - tm, s.b + tp, nse)
        fl = s.flange
        if s.blend < 1.0:
            O = _blend(O, superellipse(fl["side_lo"], fl["side_hi"], fl["u_lo"], fl["u_hi"], 40), s.blend)
        return O
    return superellipse(-s.a - air_grow, s.a + air_grow, -s.b - air_grow, s.b + air_grow, nse)


def _flange_blend_factor(grow, Fl, flange, t):
    if grow and Fl and flange:
        u_ = 1.0 if t >= Fl["end"] else (0.0 if t <= Fl["hold"] else (t - Fl["hold"]) / (Fl["end"] - Fl["hold"]))
        if Fl.get("smooth", False):
            u_ = smooth(u_)  # smoothstep blend = rounded transition where the duct leaves the base flange
    else:
        u_ = 1.0
    return u_


def _blend(O, F, u_):
    return F + (O - F) * u_


def _ears(O0, Rr, E, with_roof, stub=0.05):
    """Ear topology from the tight outline O0 (WL, FL, FR, WR [, TR, TL]): the floor-side corners grow an ear each, E1..E6 between WL and WR:
    WL, (sL, uF-h), (sL_out, uF-h), (sL_out, uF), (sR_out, uF), (sR_out, uF-h), (sR, uF-h), WR [, TR, TL]. In the tight outline the ears are stubs of `stub` mm (so both outlines have the same vertex list for the blend);
    in the flange outline they reach side_lo / side_hi (section coordinates) and are E['height'] tall, measured up from the floor."""
    sL, uR = O0[0]
    uFL = O0[1][1]
    uFR = O0[2][1]
    sR = O0[3][0]
    hgt = E["height"]
    ueL = uFL - hgt
    ueR = (
        uFR - hgt
    )  # floor height per side (the floor can be tilted a little in the section after the gusset levelling)

    def poly(oL, oR):
        return np.array(
            [(sL, uR), (sL, ueL), (oL, ueL), (oL, uFL), (oR, uFR), (oR, ueR), (sR, ueR), (sR, uR)]
            + [tuple(p) for p in O0[4:]],
            float,
        )

    O = poly(sL - stub, sR + stub)
    F = poly(min(E["side_lo"], sL - stub), max(E["side_hi"], sR + stub))
    R2 = [Rr[0], 0.0, 0.0, Rr[1], Rr[2], 0.0, 0.0, Rr[3]] + list(Rr[4:])
    return O, F, R2


def wire(pts):
    return cq.Wire.makePolygon([cq.Vector(*(p + NOZ)) for p in pts], close=True)


def station_ts(P):
    """loft stations along the path. legacy: uniform in t plus the flange stations (frozen: reproduces d0). bezier3d: uniform in ARC LENGTH (n_stations of them, so a tight bend is not under-sampled where the path is slow in t),
    plus the flange stations, with any arc station closer than MIN_GAP mm of path to a flange station (or to t=0 / t=1) dropped, so there are no near-duplicate stations."""
    pr = prm(P)
    n = P["n_stations"]
    Fl = P.get("flange")
    fl = sorted(set(np.linspace(Fl["hold"], Fl["end"], 2 + Fl.get("stations", 0)).tolist())) if Fl else []
    if pr["mode"] == "legacy":
        return sorted(set(np.linspace(0, 1, n).tolist()) | set(fl))
    ts_, H, Nf, Sd, Us = _frames3d(P)
    L = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(H, axis=0), axis=1))])
    at = lambda t: float(np.interp(t, ts_, L))
    MIN_GAP = 0.6
    must = sorted(set([0.0, 1.0] + fl))
    arc = np.interp(np.linspace(0, L[-1], n), L, ts_).tolist()
    return sorted(set(must + [t for t in arc if all(abs(at(t) - at(m)) >= MIN_GAP for m in must)]))


def station_specs(P):
    """The stations of the two lofts, in loft order, as (t, section_pts kwargs): (outer, air). build() lofts exactly these; duct/geom/invariants.py checks exactly these (fold predictor)."""
    pr = prm(P)
    to = station_ts(P)
    ts = np.linspace(0, 1, P["n_stations"]).tolist() if pr["mode"] == "legacy" else to
    ov = P.get("overlap", 0.0)  # legacy: the air loft keeps its plain uniform stations (frozen, reproduces d0 exactly)
    outer = ([(0.0, dict(grow=True, ext=-ov))] if ov else []) + [(t, dict(grow=True)) for t in to]
    lip = pr["lip"]
    has_lip = (
        lip > 0.05
    )  # air: starts behind the entry plane; exit lip = quarter-circle flare of radius lip_r (stations back from the exit face), then an extension past the exit
    air = (
        [(0.0, dict(ext=-(ov + 0.6)))]
        + ([(0.0, dict(ext=-ov))] if ov else [])
        + [(t, {}) for t in (ts[:-1] if has_lip else ts)]
    )
    if has_lip:
        for dback in np.linspace(lip, 0.0, 6):
            air.append(
                (1.0, dict(ext=-dback, air_grow=lip - math.sqrt(max(0.0, lip * lip - (lip - dback) ** 2))))
            )  # offset o(d) = r - sqrt(r^2 - (r-d)^2): 0 at d = r, r at the face
    air.append((1.0, dict(ext=1.0, air_grow=lip if has_lip else 0.0)))
    return outer, air


def build(P):
    pr = prm(P)
    sm = pr["smooth"]
    ld = lambda ws: cq.Workplane("XY").add(cq.Solid.makeLoft(ws, not sm))
    so, sa = station_specs(P)
    outer = ld([wire(section_pts(P, t, **kw)) for t, kw in so])
    air = ld([wire(section_pts(P, t, **kw)) for t, kw in sa])
    parts = {"outer": outer, "air": air}
    S = P.get("splitter")
    if S and S.get("count", 0) >= 1:
        sts = np.linspace(S["t_start"], S["t_end"], 8)
        wires = []
        for t in sts:
            c, nn, side, u, (w0, h0) = frame_at(P, t)
            w, h = size_at(P, t, w0, h0)
            th = S["thickness"]
            pts = [
                c + side * a + u * b
                for a, b in (
                    (-th / 2, -h / 2 - 0.5),
                    (-th / 2, h / 2 + 0.5),
                    (th / 2, h / 2 + 0.5),
                    (th / 2, -h / 2 - 0.5),
                )
            ]
            wires.append(wire(pts))
        parts["fins"] = loft(wires)
    return parts


def _edge_points(outline, spacing):
    """points along every edge of a closed outline, at most `spacing` mm apart"""
    following = np.roll(outline, -1, axis=0)
    points = []
    for a, b in zip(outline, following, strict=True):
        k = max(1, int(np.ceil(np.linalg.norm(b - a) / spacing)))
        points.append(a + (b - a) * (np.arange(k) / k)[:, None])
    return np.concatenate(points)


def _outer_surface_points(P, ninterp):
    """points on the outer ruled surface: every strip between consecutive outer stations, densified along the edges"""
    outer_specs, _ = station_specs(P)
    outlines = [np.array(section_pts(P, t, **kw)) for t, kw in outer_specs]
    points = []
    for k in range(len(outlines) - 1):
        if len(outlines[k]) != len(outlines[k + 1]):
            raise ValueError(
                "WALL_STATIONS: stations %d and %d have different outline vertex counts (%d, %d): the wall between them cannot be measured"
                % (k, k + 1, len(outlines[k]), len(outlines[k + 1]))
            )
        for fraction in np.linspace(0, 1, ninterp):
            points.append(_edge_points(outlines[k] + (outlines[k + 1] - outlines[k]) * fraction, 0.4))
    return np.concatenate(points)


def wall_report(P, nt=90, ninterp=14, t_lo=0.03, t_hi=0.97):
    """True 3D wall thickness: distance from points on the passage surface to the nearest point on the OUTER ruled surface (strips between consecutive outer stations, densified along each outline edge). The 2D section check measures
    in the section plane and misses thinning from shear (legacy sweeps, up to 58 deg) and tilt (aimed bezier3d). Passage points are taken at t in [t_lo, t_hi] (the open ends are excluded). Returns dict(min, p1, p05, share_below_1mm, n)."""
    from scipy.spatial import cKDTree

    tree = cKDTree(_outer_surface_points(P, ninterp))
    passage = np.concatenate([_edge_points(np.array(section_pts(P, t)), 1.0) for t in np.linspace(t_lo, t_hi, nt)])
    d = tree.query(passage)[0]
    return {
        "min": float(d.min()),
        "p05": float(np.percentile(d, 0.5)),
        "p1": float(np.percentile(d, 1)),
        "share_below_1mm": float((d < 1.0).mean()),
        "n": int(len(d)),
    }


def _block_points():
    """surface samples of the heater block (V6 part 1) in the nozzle frame, cached on disk (the block is part of the fixed assembly)"""
    from geom import paths as _PA

    f = os.path.join(_PA.OUT, "_heater_block_points.npy")
    os.makedirs(_PA.OUT, exist_ok=True)
    if os.path.exists(f):
        return np.load(f)
    sys.path.insert(0, os.path.join(ROOT, "sim"))
    import trimesh

    from designs import DESIGNS, load_parts

    parts = load_parts(dict(DESIGNS["stock_owner7_s0"]))["v6"]
    hb = [m for m in parts if 3000 < abs(m.volume) < 3300][0]
    pts = trimesh.sample.sample_surface(hb, 60000, seed=0)[0] - NOZ
    os.makedirs(os.path.dirname(f), exist_ok=True)
    np.save(f, pts)
    return pts


def clearance_to_block(P, ninterp=8):
    """smallest distance (mm) from the OUTER surface of the duct (stations, densified along edges and between stations) to the heater block surface: the builder-side estimate of what duct/check_duct.py measures on the mesh (limit 3.0 mm)"""
    from scipy.spatial import cKDTree

    so, sa = station_specs(P)
    O = [np.array(section_pts(P, t, **kw)) for t, kw in so]
    pts = []
    for k in range(len(O) - 1):
        if len(O[k]) != len(O[k + 1]):
            raise ValueError(
                "CLEARANCE_STATIONS: stations %d and %d have different outline vertex counts (%d, %d): the clearance between them cannot be measured"
                % (k, k + 1, len(O[k]), len(O[k + 1]))
            )
        for a in np.linspace(0, 1, ninterp, endpoint=False):
            A = O[k] + (O[k + 1] - O[k]) * a
            B = np.roll(A, -1, axis=0)
            pts.append(np.concatenate([A + (B - A) * f for f in (0.0, 0.5)]))

    def dens(A, h=0.4):
        B = np.roll(A, -1, axis=0)
        return np.concatenate(
            [
                a
                + (b - a)
                * (
                    np.arange(max(1, int(np.ceil(np.linalg.norm(b - a) / h))))
                    / max(1, int(np.ceil(np.linalg.norm(b - a) / h)))
                )[:, None]
                for a, b in zip(A, B)
            ]
        )

    for t in (
        1.0,
        0.0,
    ):  # the end faces (rings between the outer and the passage outline): the mesh minimum is found there, at the mouth, not on the strips
        Oo = dens(np.array(section_pts(P, t, True)))
        Ai = dens(np.array(section_pts(P, t)))
        j = cKDTree(Ai).query(Oo)[1]
        for f in (0.0, 0.25, 0.5, 0.75, 1.0):
            pts.append(Oo + (Ai[j] - Oo) * f)
    return float(cKDTree(_block_points()).query(np.concatenate(pts))[0].min())


def _placement_file(P):
    """(design directory, placement.json inside it) of a design"""
    from geom import paths as PA

    D = PA.design_dir(P["name"], P=P)
    return D, os.path.join(D, "placement.json")


def _with_exit_y(P, y):
    """a copy of P with the exit distance y filled in"""
    import copy

    Q = copy.deepcopy(P)
    Q["exit"]["y"] = float(y)
    return Q


def _solve_exit_y(P, target, lo, hi):
    """the smallest exit y in [lo, hi] whose clearance to the heater block reaches `target`: a scan upward over nine points, then eight bisections of the last interval. Raises PLACE_INFEASIBLE when even `hi` falls short."""

    def clr(y):
        try:
            return clearance_to_block(_with_exit_y(P, y))
        except ValueError:
            return -1e9  # an unbuildable path at this y (too close to vertical: the frame code raises ValueError) counts as no clearance; any other exception is a bug and propagates

    ys = np.linspace(lo, hi, 9)
    cs = [clr(y) for y in ys]
    k = next((i for i, c in enumerate(cs) if c >= target), None)
    if k is None:
        raise ValueError(
            "PLACE_INFEASIBLE: no exit distance in [%.1f, %.1f] mm reaches a clearance of %.2f mm (best %.2f)"
            % (lo, hi, target, max(cs))
        )
    if k == 0:
        return ys[0], clr(ys[0])
    a, bq = ys[k - 1], ys[k]
    for _ in range(8):
        m = 0.5 * (a + bq)
        if clr(m) >= target:
            bq = m
        else:
            a = m
    return bq, clr(bq)


def resolve_placement(P, cache=True):
    """exit.place = {clearance_mm, y_lo, y_hi}: the exit distance from the nozzle axis is not a parameter but SOLVED: the smallest y in [y_lo, y_hi] whose duct-to-heater-block clearance (clearance_to_block, matches the mesh measurement to 0.01 mm) reaches the target.
    Scan upward, then bisect the last interval; the answer is cached in the design directory (placement.json) so later stages do not solve again. Returns a copy of P with exit.y filled in (place kept); P unchanged when there is no `place`.
    Raises ValueError('PLACE_INFEASIBLE: ...') when even y_hi does not reach the target."""
    pl = P.get("exit", {}).get("place")
    if not pl:
        return P
    D, cf = _placement_file(P) if cache else (None, None)
    if cache and os.path.exists(cf):
        with open(cf) as f:
            c = json.load(f)
        if c.get("design_id") == os.path.basename(D):
            return _with_exit_y(P, c["exit_y"])
    target = pl["clearance_mm"]
    y, c = _solve_exit_y(P, target, pl.get("y_lo", 10.0), pl.get("y_hi", 22.0))
    if cache:
        with open(cf, "w") as f:
            json.dump(
                {"design_id": os.path.basename(D), "exit_y": float(y), "clearance_mm": c, "target_mm": target},
                f,
                indent=1,
            )
    return _with_exit_y(P, y)


def load_resolved(path):
    """validated spec with the exit placement solved (what every stage that builds geometry should load)"""
    from geom import spec as SP

    return resolve_placement(SP.load_spec(path))


def report(P):
    """cheap numbers per station: roof rise, roof tilt, in-plane print-up, and whether the roof is on the -u side"""
    rows = []
    for t in np.linspace(0, 1, 11):
        c, n, side, u, (w0, h0) = frame_at(P, t)
        w, h = size_at(P, t, w0, h0)
        up = up_in_plane(side, u)
        rows.append((t, np.linalg.norm(up), math.degrees(roof_gamma(P, t, side, u)), rise_at(P, t), UP @ u, UP @ side))
    return rows


if __name__ == "__main__":
    from geom import spec as SPEC

    P0 = SPEC.load_spec(sys.argv[1])
    P = resolve_placement(
        P0
    )  # validated: unknown keys, name != file name, invalid mode combinations stop here with a code; the exit placement is solved if the spec asks for it
    from geom import paths as PA

    out = os.path.join(PA.design_dir(P["name"], P=P0), "parts")
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, "assembly_frame"), "w").write(
        "1"
    )  # CadQuery path: STL parts in the design directory (the exact-mesh path is duct/mesh_build.py)
    for f in ("outer_mesh.npz", "air_mesh.npz", "fins_mesh.npz"):
        if os.path.exists(os.path.join(out, f)):
            os.remove(os.path.join(out, f))  # no stale direct meshes next to fresh STLs
    bad = [
        r
        for r in report(P)
        if P.get("section", {}).get("roof", {}).get("style", "flat") != "flat"
        and (r[4] > 0.05 or abs(r[5]) > 0.3)
        and r[3] > 0
    ]
    if bad:
        print(
            "WARNING: print-up is not along -u (+u or sideways component) at t =",
            [round(r[0], 2) for r in bad],
            "- roof direction would be wrong; set section.roll_deg",
        )
    if "-v" in sys.argv:
        print("t  |up_plane|  gamma_deg  rise_mm  up.u  up.side")
        [print("%.1f %.2f %5.1f %5.2f %5.2f %5.2f" % r) for r in report(P)]
    for k, v in build(P).items():
        cq.exporters.export(v, os.path.join(out, k + ".stl"), tolerance=0.02, angularTolerance=0.1)
        print(k, "valid", v.val().isValid(), "volume %.0f mm3" % v.val().Volume())
