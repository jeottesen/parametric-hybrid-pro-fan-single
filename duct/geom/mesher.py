"""Direct ruled-loft mesher (DESIGN_REVIEW_opus.md, C2 option 1): the outer and air shells as numpy triangle meshes with EXACT topology, built from the same stations the CadQuery loft uses. No OpenCascade, no tessellation tolerance, no STL, no repair.
A ruled loft through outlines with identical vertex counts is a set of quad strips between consecutive outlines plus two caps; each quad (non-planar: a bilinear patch) is split into two triangles along its shorter diagonal. Caps are triangulated with the `triangle` library (constrained Delaunay, no vertex added or dropped: strips and caps share all vertices, collinear ones included), so the mesh is closed and consistent by construction (no T-junctions) and
the check below verifies it. The result is oriented outward (flipped if the signed volume is negative) and verified.
ruled_loft(outlines) -> (V, F); shells(P) -> {"outer": (V, F), "air": (V, F)[, "fins": (V, F)]} in the assembly frame (nozzle frame + NOZ), like the CadQuery builder. Not supported: smooth (B-spline) lofts, use CadQuery for those."""

import numpy as np


def triangulate_cap(P2):
    """triangulation of a simple planar polygon given as (N, 2) points in order, with the `triangle` library (Shewchuk's constrained Delaunay): the outline edges are constraints and NO vertex is added or dropped, so the cap shares every vertex
    with the strips (collinear vertices included). Triangles follow the orientation of the polygon. Raises if the library adds points (it must not with the 'p' switch) or cannot triangulate (duplicate points, self-intersecting outline)."""
    import triangle

    P2 = np.asarray(P2, float)
    n = len(P2)
    seg = np.stack([np.arange(n), (np.arange(n) + 1) % n], 1)
    try:
        r = triangle.triangulate({"vertices": P2, "segments": seg}, "p")
    except Exception as e:
        raise ValueError("cap triangulation failed (duplicate points or a self-intersecting outline?): %s" % e) from e
    if len(r["vertices"]) != n:
        raise ValueError(
            "cap triangulation added %d points: the cap would not match the strips" % (len(r["vertices"]) - n)
        )
    T = np.asarray(r["triangles"], np.int64)
    if len(set(T.ravel().tolist())) != n:
        raise ValueError(
            "cap triangulation left %d of %d outline vertices unused (duplicate or coincident points): the cap would not match the strips"
            % (n - len(set(T.ravel().tolist())), n)
        )
    area = 0.5 * (np.dot(P2[:, 0], np.roll(P2[:, 1], -1)) - np.dot(P2[:, 1], np.roll(P2[:, 0], -1)))
    if area < 0:
        T = T[:, ::-1]  # the library returns counter-clockwise triangles; follow the polygon's own orientation
    return [tuple(int(i) for i in t) for t in T]


def _plane_basis(pts):
    c = pts.mean(0)
    u, s, vt = np.linalg.svd(pts - c, full_matrices=False)
    return c, vt[0], vt[1], vt[2]


def signed_volume(V, F):
    V = np.asarray(V, float)
    return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)


def ruled_loft(outlines, sub=4):
    """closed outward-oriented triangle mesh of the ruled loft through `outlines` (list of (N, 3) arrays with the same N). Each strip is subdivided `sub` times along the loft (linear interpolation of the outlines) so the bilinear patches of twisted strips
    are followed closely (the two-triangle split alone is up to 0.7 % off in volume against the OpenCascade surface); the caps use only the real end outlines."""
    O0 = [np.asarray(o, float) for o in outlines]
    n = len(O0[0])
    if any(len(o) != n for o in O0):
        raise ValueError(
            "ruled loft needs the same vertex count at every station (got %s)" % sorted({len(o) for o in O0})
        )
    O = []
    for s_ in range(len(O0) - 1):
        O += [O0[s_] + (O0[s_ + 1] - O0[s_]) * (j / sub) for j in range(sub)]
    O.append(O0[-1])
    k = len(O)
    V = np.concatenate(O)
    F = []
    at = lambda s, i: s * n + (i % n)
    for s in range(k - 1):
        for i in range(n):  # quad (i, i+1) between stations s and s+1, split along the shorter diagonal
            a, b, c, d = at(s, i), at(s, i + 1), at(s + 1, i + 1), at(s + 1, i)
            if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]):
                F += [(a, b, c), (a, c, d)]
            else:
                F += [(a, b, d), (b, c, d)]
    for s, flip in ((0, True), (k - 1, False)):  # caps
        c0, e1, e2, nn = _plane_basis(O[s])
        P2 = np.stack([(O[s] - c0) @ e1, (O[s] - c0) @ e2], 1)
        for t in triangulate_cap(P2):
            F.append(tuple(at(s, j) for j in (t[::-1] if flip else t)))
    F = np.array(F, np.int64)
    if signed_volume(V, F) < 0:
        F = F[:, ::-1]
    # consistency: every directed edge appears at most once and its reverse exactly once
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]
    rev = e[:, 1].astype(np.int64) * len(V) + e[:, 0]
    if len(np.unique(key)) != len(key) or not np.isin(rev, key).all():
        raise ValueError("ruled loft mesh is not a consistent closed surface (cap triangulation or strip orientation)")
    return V, F


def shells(P):
    """outer / air (/ fins) shells of a base_v2 design as numpy meshes in the assembly frame"""
    import base_v2_cq as b

    so, sa = b.station_specs(P)
    NOZ = b.NOZ
    out = {}
    out["outer"] = ruled_loft([np.array(b.section_pts(P, t, **kw)) + NOZ for t, kw in so])
    out["air"] = ruled_loft([np.array(b.section_pts(P, t, **kw)) + NOZ for t, kw in sa])
    S = P.get("splitter")
    if S and S.get("count", 0) >= 1:
        outs = []
        for t in np.linspace(S["t_start"], S["t_end"], 8):
            c, nn, side, u, (w0, h0) = b.frame_at(P, t)
            w, h = b.size_at(P, t, w0, h0)
            th = S["thickness"]
            outs.append(
                np.array(
                    [
                        c + side * a + u * bb
                        for a, bb in (
                            (-th / 2, -h / 2 - 0.5),
                            (-th / 2, h / 2 + 0.5),
                            (th / 2, h / 2 + 0.5),
                            (th / 2, -h / 2 - 0.5),
                        )
                    ]
                )
                + NOZ
            )
        out["fins"] = ruled_loft(outs)
    return out
