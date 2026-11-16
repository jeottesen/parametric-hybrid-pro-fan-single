"""Stage-boundary invariants for the duct pipeline (DESIGN_REVIEW_opus.md, C2 and items 1, 2). Each check returns a list of Violation(code, message) and never silently repairs; callers raise or mark the design INVALID.
Codes: BELOW_PLATE (a duct vertex lower than the base plate in the print frame), FOLD (loft stations fold back on themselves), OCC_VS_SIGNED (self-intersecting / inverted mesh), VOLUME_BALANCE (boolean result does not add up), BOND (duct not attached to the base), SLIVER (a dropped fragment was not negligible), COMPONENTS (more than one real body),
       DUCT_NOT_IN_GRID (the duct, or a slice of it, is not in the solid the CFD sees), SIM_NO_FAN (no usable fan flow / pressure), MASS_BALANCE (the duct does not carry the fan's flow, or not the same flow along its length), SIM_UNLOADED (fan ran unloaded: the geometry has a leak or a missing duct).
Thresholds are module constants so one place changes them."""

import math
import os
from collections import namedtuple

import numpy as np

Violation = namedtuple("Violation", "code message")
FOLD_MIN_ADVANCE = 0.0  # mm: every outline vertex must advance (> 0) along the mean flow direction between consecutive stations; a negative advance is a fold
SPACING_WARN = 0.05  # mm: positive but smaller advances are near-duplicate stations (warning only: the legacy d0 has two stations 0.02 mm apart)
OCC_TOL = 0.02  # (occupied - signed) / signed; a clean mesh shows +0.8 % raster bias at dx 0.4 (d0), a folded loft +6 % (c20x)
BALANCE_TOL = 0.005  # duct = outer - air
FUSE_TOL = 0.002  # print = base + duct - overlap
MIN_BOND_MM3 = float(os.environ.get("MIN_BOND_MM3", 5.0))  # volume shared by the duct and the base (the bond)
SLIVER_MAX_MM3 = 0.1
MIN_DUCT_SHARE, MAX_FLOW_SPREAD = (
    {1: 0.50, 2: 0.55},
    0.05,
)  # duct flow over fan-slab flow by fan model (sim/designs.py), and (max - min) / median of the duct flow between measuring stations. Fan model 1, stored runs: share 0.58 to 0.67 (a third of the slab flow recirculates inside the blower model), spread under 0.01. Fan model 2 (fl05, 0.036 s, 2026-11-10): share 0.70, spread 0.010. The share is NOT near 1 although the whole spout section is driven and no air is lost: the solver's slab figure (mean speed over the 1 mm force slab) reads about 45 % above the flow every section carries, see the old handoff (`git show d1da8a3:designs/HANDOFF.md`) section 1d
Q_MAX_VALID, DP_MIN_VALID = (
    1.3,
    30.0,
)  # unloaded-fan signature of a duct that is missing or leaking: Q about 1.4 L/s at about 21 Pa (a closed duct of this family runs at 0.8 to 1.0 L/s at 50 to 60 Pa)


# ---------------------------------------------------------------- 1. before the loft
def fold_report(P):
    """station-advance test on the stations build() will loft: for each consecutive pair and each outline vertex, (p[k+1] - p[k]) . mean_normal.
    Returns (violations, warnings, worst) with worst = (min advance, which loft, station index, t pair). Negative advance = the loft folds back on itself (violation); 0..SPACING_WARN = near-duplicate stations (warning)."""
    import base_v2_cq as b

    so, sa = b.station_specs(P)
    out = []
    warn = []
    worst = (1e9, None, None, None)
    for name, specs in (("outer", so), ("air", sa)):
        pts = []
        nn = []
        for t, kw in specs:
            pts.append(np.array(b.section_pts(P, t, **kw)))
            nn.append(b.frame_at(P, t)[1])
        for k in range(len(specs) - 1):
            if len(pts[k]) != len(pts[k + 1]):
                out.append(
                    Violation(
                        "FOLD",
                        "%s stations %d/%d have different outline vertex counts (%d vs %d)"
                        % (name, k, k + 1, len(pts[k]), len(pts[k + 1])),
                    )
                )
                continue
            nbar = nn[k] + nn[k + 1]
            nbar = nbar / np.linalg.norm(nbar)
            adv = (pts[k + 1] - pts[k]) @ nbar
            m = float(adv.min())
            if m < worst[0]:
                worst = (m, name, k, (specs[k][0], specs[k + 1][0]))
            msg = (
                "%s loft between stations %d and %d (t %.3f -> %.3f): worst vertex advances %.2f mm along the flow"
                % (name, k, k + 1, specs[k][0], specs[k + 1][0], m)
            )
            if m < FOLD_MIN_ADVANCE:
                out.append(Violation("FOLD", msg + ": the loft folds back on itself"))
            elif m < SPACING_WARN:
                warn.append(Violation("STATION_SPACING", msg + " (near-duplicate stations)"))
    return out, warn, worst


# ---------------------------------------------------------------- 2. after meshing: occupied vs signed volume
def signed_volume(V, F):
    V = np.asarray(V, float)
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def raster_occupied(V, F, dx=0.4, origin=None, shape=None):
    """even-odd occupancy of a triangle mesh on a grid with z-parallel rays (vectorised per triangle batch). Returns (mask or None, occupied volume, columns with an odd crossing count).
    With origin/shape given the mask is on that grid (cell centres origin + (i + .5) dx); otherwise on the mesh bounding box."""
    V = np.asarray(V, float)
    F = np.asarray(F)
    if origin is None:
        lo = V.min(0) - 2 * dx
        hi = V.max(0) + 2 * dx
        origin = lo
        shape = tuple(np.ceil((hi - lo) / dx).astype(int))
    nx, ny, nz = shape
    origin = np.asarray(origin, float)
    jit = np.array([0.000731, 0.000419])  # off-grid jitter so rays do not hit vertices and edges exactly
    xs = origin[0] + (np.arange(nx) + 0.5) * dx + jit[0]
    ys = origin[1] + (np.arange(ny) + 0.5) * dx + jit[1]
    cols = {}  # (i, j) -> list of z
    A = V[F[:, 0]]
    B = V[F[:, 1]]
    C = V[F[:, 2]]
    for k in range(len(F)):
        a, b, c = A[k], B[k], C[k]
        x0, x1 = min(a[0], b[0], c[0]), max(a[0], b[0], c[0])
        y0, y1 = min(a[1], b[1], c[1]), max(a[1], b[1], c[1])
        i0 = max(0, int(math.ceil((x0 - xs[0]) / dx)))
        i1 = min(nx - 1, int(math.floor((x1 - xs[0]) / dx)))
        j0 = max(0, int(math.ceil((y0 - ys[0]) / dx)))
        j1 = min(ny - 1, int(math.floor((y1 - ys[0]) / dx)))
        if i1 < i0 or j1 < j0:
            continue
        det = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(det) < 1e-12:
            continue  # vertical triangle: no crossings of z rays
        gx, gy = np.meshgrid(xs[i0 : i1 + 1], ys[j0 : j1 + 1], indexing="ij")
        l1 = ((b[1] - c[1]) * (gx - c[0]) + (c[0] - b[0]) * (gy - c[1])) / det
        l2 = ((c[1] - a[1]) * (gx - c[0]) + (a[0] - c[0]) * (gy - c[1])) / det
        l3 = 1 - l1 - l2
        inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not inside.any():
            continue
        z = l1 * a[2] + l2 * b[2] + l3 * c[2]
        for ii, jj in zip(*np.nonzero(inside)):
            cols.setdefault((i0 + ii, j0 + jj), []).append(z[ii, jj])
    mask = np.zeros(shape, bool)
    odd = 0
    zc = origin[2] + (np.arange(nz) + 0.5) * dx
    for (i, j), zl in cols.items():
        zl = np.sort(zl)
        if len(zl) % 2:
            odd += 1
            zl = zl[:-1]
        for z0, z1 in zip(zl[0::2], zl[1::2]):
            mask[i, j, (zc >= z0) & (zc < z1)] = True
    return mask, float(mask.sum() * dx**3), odd


def occupied_vs_signed(V, F, name="mesh", dx=0.4):
    """a self-intersecting or inverted mesh has an even-odd occupied volume larger than its signed volume by twice the inverted volume (the signed volume hides it)"""
    vs = signed_volume(V, F)
    mask, vo, odd = raster_occupied(V, F, dx)
    out = []
    if vs <= 0:
        out.append(Violation("OCC_VS_SIGNED", "%s has non-positive signed volume %.0f mm3" % (name, vs)))
    elif (vo - vs) / vs > OCC_TOL:
        out.append(
            Violation(
                "OCC_VS_SIGNED",
                "%s: even-odd occupied volume %.0f mm3 vs signed volume %.0f mm3 (+%.1f %%): self-intersecting or inverted region of about %.0f mm3"
                % (name, vo, vs, 100 * (vo - vs) / vs, (vo - vs) / 2),
            )
        )
    return out, vs, vo


# ---------------------------------------------------------------- 3. booleans
def balance(v_outer, v_air_in_outer, v_duct, v_base, v_overlap, v_print):
    out = []
    if abs(v_duct - (v_outer - v_air_in_outer)) > BALANCE_TOL * max(v_outer, 1):
        out.append(
            Violation(
                "VOLUME_BALANCE",
                "duct %.0f != outer %.0f - air-inside-outer %.0f mm3" % (v_duct, v_outer, v_air_in_outer),
            )
        )
    if abs(v_print - (v_base + v_duct - v_overlap)) > FUSE_TOL * v_print + 1.0:
        out.append(
            Violation(
                "VOLUME_BALANCE",
                "print %.0f != base %.0f + duct %.0f - overlap %.1f mm3" % (v_print, v_base, v_duct, v_overlap),
            )
        )
    if v_overlap < MIN_BOND_MM3:
        out.append(
            Violation(
                "BOND",
                "duct and base share only %.1f mm3 (needs >= %.1f): not attached, or the loft is folded at the flange"
                % (v_overlap, MIN_BOND_MM3),
            )
        )
    return out


def dropped_component(signed_volume_mm3, label):
    return (
        []
        if abs(signed_volume_mm3) < SLIVER_MAX_MM3
        else [
            Violation(
                "SLIVER",
                "dropped component %s has signed volume %.2f mm3 (> %.1f): a real body (possibly inverted) was about to be discarded"
                % (label, signed_volume_mm3, SLIVER_MAX_MM3),
            )
        ]
    )


def one_body(n_components, label):
    """the duct, and the duct fused with the base, are ONE solid each (slivers are removed before this is counted): a second body is a detached piece, for a split duct an arm that lost its trunk"""
    return (
        []
        if n_components == 1
        else [
            Violation(
                "COMPONENTS", "%s has %d separate bodies (needs exactly 1): a piece is detached" % (label, n_components)
            )
        ]
    )


# ---------------------------------------------------------------- 4. the geometry the CFD sees
MIN_GRID_FRACTION, MIN_SLICE_FRACTION, SLICE_MM, SLICE_MIN_MM3 = (
    0.78,
    0.60,
    5.0,
    25.0,
)  # calibration 2026-11-10, DUCT-ONLY mesh, five designs, 23 stored runs: whole duct 0.837 to 0.859 at 0.5 mm cells (0.91 to 0.94 at 0.3 and 0.25), weakest 5 mm slice 0.72 to 0.81 (0.85 to 0.92)


def duct_cells_in_grid(
    V, F, solid, origin, dx, min_fraction=MIN_GRID_FRACTION, min_slice=MIN_SLICE_FRACTION, slice_mm=SLICE_MM
):
    """rasterise the DUCT-ONLY mesh on the CFD grid and require its cells to be solid in the grid the solver used (V in the same frame/units as origin/dx): over the whole duct (min_fraction) and in every slice of slice_mm along each grid axis (min_slice),
    so a duct that is partly missing is caught as well as one that is wholly missing. Pass the duct alone, not the fused print: the base is always in the grid and props the fraction up (with the fused mesh and the old limit of 0.60 the lowest 8 mm of
    a duct, its whole mouth end, could be missing: external review 2026-11-10). Cells at the wall surface differ because of the curved-wall boundary treatment, so a good run reads below 1. Slices holding under SLICE_MIN_MM3 of duct are not judged.
    Returns (violations, fraction, cells, weakest slice fraction)."""
    sub_lo = np.maximum(0, np.floor((np.asarray(V).min(0) - origin) / dx).astype(int) - 1)
    sub_hi = np.minimum(solid.shape, np.ceil((np.asarray(V).max(0) - origin) / dx).astype(int) + 2)
    org = origin + sub_lo * dx
    shape = tuple(sub_hi - sub_lo)
    mask, vo, odd = raster_occupied(V, F, dx, org, shape)
    sol = solid[sub_lo[0] : sub_hi[0], sub_lo[1] : sub_hi[1], sub_lo[2] : sub_hi[2]]
    n = int(mask.sum())
    frac = float((mask & sol).sum() / max(n, 1))
    out = (
        []
        if frac >= min_fraction
        else [
            Violation(
                "DUCT_NOT_IN_GRID",
                "only %.0f %% of the duct's %d cells are solid in the CFD grid (needs >= %.0f %%)"
                % (100 * frac, n, 100 * min_fraction),
            )
        ]
    )
    step = max(1, int(round(slice_mm / dx)))
    worst = (1.0, None, None)
    for ax in range(3):
        oth = tuple(k for k in range(3) if k != ax)
        nm = mask.sum(oth)
        ns = (mask & sol).sum(oth)
        for i in range(0, len(nm), step):
            c = int(nm[i : i + step].sum())
            if c * dx**3 < SLICE_MIN_MM3:
                continue
            f = float(ns[i : i + step].sum() / c)
            if f < worst[0]:
                worst = (f, ax, float(org[ax] + i * dx))
    if worst[0] < min_slice:
        out.append(
            Violation(
                "DUCT_NOT_IN_GRID",
                "a %g mm slice of the duct (%s from %.1f mm) has only %.0f %% of its cells solid in the CFD grid (needs >= %.0f %%): part of the duct is missing"
                % (slice_mm, "xyz"[worst[1]], worst[2], 100 * worst[0], 100 * min_slice),
            )
        )
    return out, frac, n, worst[0]


def sim_valid(Q, dP):
    out = []
    if not (isinstance(Q, (int, float)) and isinstance(dP, (int, float)) and math.isfinite(Q) and math.isfinite(dP)):
        return [
            Violation(
                "SIM_NO_FAN",
                "fan flow / pressure are missing or not numbers (Q %r, dP %r): the solver did not write a usable fan_state.txt"
                % (Q, dP),
            )
        ]
    if Q > Q_MAX_VALID or dP < DP_MIN_VALID:
        out.append(
            Violation(
                "SIM_UNLOADED",
                "fan ran unloaded (Q %.2f L/s, dP %.0f Pa): the duct is missing or leaking, the result is invalid"
                % (Q, dP),
            )
        )
    return out


def mass_balance(q_duct, q_fan, spread, min_share=MIN_DUCT_SHARE[1]):
    """the duct must carry a fixed share of what the fan moves, and the same flow at every station: a missing piece, a leak or a detached arm shows up in one of the two (sim/duct_flow.py)"""
    if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in (q_duct, q_fan, spread)):
        return [
            Violation(
                "MASS_BALANCE",
                "duct flow could not be measured (duct %r, fan %r L/s, spread %r)" % (q_duct, q_fan, spread),
            )
        ]
    out = []
    if q_duct < min_share * q_fan:
        out.append(
            Violation(
                "MASS_BALANCE",
                "the duct carries %.3f L/s, %.0f %% of the fan's %.3f (needs >= %.0f %%): air is lost before the measuring stations"
                % (q_duct, 100 * q_duct / q_fan if q_fan else 0.0, q_fan, 100 * min_share),
            )
        )
    if spread > MAX_FLOW_SPREAD:
        out.append(
            Violation(
                "MASS_BALANCE",
                "duct flow differs by %.0f %% between the measuring stations (limit %.0f %%): a leak or a missing piece of duct between them"
                % (100 * spread, 100 * MAX_FLOW_SPREAD),
            )
        )
    return out


# ---------------------------------------------------------------- 5. material audit (dead plastic)
def thick_material(Vp, Fp, Vb, Fb, r=1.5, dx=0.4):
    """duct-only volume in regions at least 2r thick (opening of the one-piece print by a ball of radius r, restricted to voxels that are not base). A nominal 2 mm wall with mitred corners stays below r = 1.5; blocks of plastic do not.
    Returns dict(duct_mm3, thick_mm3, far3_mm3 not computed). Baselines (r 1.5, dx 0.4): see designs/split_duct_v0/reports/FLANGE_AUDIT.md. Same grid for print and base; the opening can reach about r mm into duct material next to thick base regions."""
    from scipy import ndimage

    Vp = np.asarray(Vp, float)
    lo = Vp.min(0) - 3 * dx
    hi = Vp.max(0) + 3 * dx
    shape = tuple(np.ceil((hi - lo) / dx).astype(int))
    mp, vp, _ = raster_occupied(Vp, np.asarray(Fp), dx, lo, shape)
    mb, vb, _ = raster_occupied(np.asarray(Vb, float), np.asarray(Fb), dx, lo, shape)
    duct = mp & ~mb
    ero = ndimage.distance_transform_edt(mp) >= r / dx * 1.0  # voxels whose ball of radius r fits inside the print
    opened = (
        ndimage.distance_transform_edt(~ero) < r / dx * 1.0 + 0.5 if ero.any() else np.zeros_like(mp)
    )  # dilate the eroded set back by r
    thick = opened & mp & duct
    return {"duct_mm3": float(duct.sum() * dx**3), "thick_mm3": float(thick.sum() * dx**3)}


# ---------------------------------------------------------------- 6. print frame
PLATE_TOL = 0.06  # mm: duct/overhang_check.py treats faces within 0.05 mm of the lowest vertex as resting on the bed, and the first layer is 0.25 mm thick, so a protrusion up to 0.05 mm is harmless (the legacy d0 slab has 0.050); 0.087 (ears + gusset) already floods the overhang count


def below_plate(Vd, Vb, up, tol=PLATE_TOL):
    """no duct vertex may be lower than the lowest base vertex in the print frame (v . up): the plate the part rests on is the base's bottom, and a duct vertex under it would lift the whole plate bottom off the bed (hundreds of mm2 of false overhang, a real print problem)"""
    up = np.asarray(up, float)
    up = up / np.linalg.norm(up)
    zd = float((np.asarray(Vd, float) @ up).min())
    zb = float((np.asarray(Vb, float) @ up).min())
    return (
        []
        if zd >= zb - tol
        else [
            Violation(
                "BELOW_PLATE",
                "the duct reaches %.3f mm below the base plate in the print frame (limit %.2f): the plate bottom would no longer rest on the bed"
                % (zb - zd, tol),
            )
        ]
    )
