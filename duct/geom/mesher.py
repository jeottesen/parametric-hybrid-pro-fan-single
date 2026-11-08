"""Direct ruled-loft mesher (DESIGN_REVIEW_opus.md, C2 option 1): the outer and air shells as numpy triangle meshes with EXACT topology, built from the same stations the CadQuery loft uses. No OpenCascade, no tessellation tolerance, no STL, no repair.
A ruled loft through outlines with identical vertex counts is a set of quad strips between consecutive outlines plus two caps; each quad (non-planar: a bilinear patch) is split into two triangles along its shorter diagonal. Caps are triangulated by ear clipping that keeps EVERY outline
vertex (collinear vertices become degenerate ears), so strips and caps share all vertices and the mesh is closed and consistent by construction (no T-junctions). The result is oriented outward (flipped if the signed volume is negative) and verified.
ruled_loft(outlines) -> (V, F); shells(P) -> {"outer": (V, F), "air": (V, F)[, "fins": (V, F)]} in the assembly frame (nozzle frame + NOZ), like the CadQuery builder. Not supported: smooth (B-spline) lofts, use CadQuery for those."""
import numpy as np
def _tri_area2(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
def _in_tri(p, a, b, c, eps=1e-12):
    d1, d2, d3 = _tri_area2(p, a, b), _tri_area2(p, b, c), _tri_area2(p, c, a); neg = (d1 < -eps) or (d2 < -eps) or (d3 < -eps); pos = (d1 > eps) or (d2 > eps) or (d3 > eps); return not (neg and pos)
def triangulate_cap(P2):
    """ear clipping of a simple planar polygon given as (N, 2) points in order; returns (N-2) index triples that use every vertex. Degenerate (zero-area) ears are used last, to keep collinear vertices."""
    n = len(P2); idx = list(range(n)); area = 0.5 * sum(P2[i][0] * P2[(i + 1) % n][1] - P2[(i + 1) % n][0] * P2[i][1] for i in range(n)); sgn = 1.0 if area > 0 else -1.0; tris = []; eps = 1e-10
    while len(idx) > 3:
        m = len(idx); best = None
        for k in range(m):
            i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]; a, b, c = P2[i0], P2[i1], P2[i2]; cr = sgn * _tri_area2(a, b, c)
            if cr <= eps: continue                                                          # reflex or collinear: not a proper ear
            if any(_in_tri(P2[j], a, b, c) and j not in (i0, i1, i2) and sgn * _tri_area2(a, b, P2[j]) > -1e-12 and sgn * _tri_area2(b, c, P2[j]) > -1e-12 and sgn * _tri_area2(c, a, P2[j]) > -1e-12 for j in idx): continue
            best = (k, i0, i1, i2); break
        if best is None:                                                                    # only degenerate / reflex-looking candidates left: clip the flattest vertex (a zero-area triangle keeps the vertex in the mesh)
            k = min(range(m), key=lambda k: abs(_tri_area2(P2[idx[k - 1]], P2[idx[k]], P2[idx[(k + 1) % m]]))); best = (k, idx[k - 1], idx[k], idx[(k + 1) % m])
        k, i0, i1, i2 = best; tris.append((i0, i1, i2)); idx.pop(k)
    tris.append(tuple(idx)); return tris
def _plane_basis(pts):
    c = pts.mean(0); u, s, vt = np.linalg.svd(pts - c, full_matrices=False); return c, vt[0], vt[1], vt[2]
def signed_volume(V, F):
    V = np.asarray(V, float); return float(np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0)
def ruled_loft(outlines, sub=4):
    """closed outward-oriented triangle mesh of the ruled loft through `outlines` (list of (N, 3) arrays with the same N). Each strip is subdivided `sub` times along the loft (linear interpolation of the outlines) so the bilinear patches of twisted strips
    are followed closely (the two-triangle split alone is up to 0.7 % off in volume against the OpenCascade surface); the caps use only the real end outlines."""
    O0 = [np.asarray(o, float) for o in outlines]; n = len(O0[0])
    if any(len(o) != n for o in O0): raise ValueError("ruled loft needs the same vertex count at every station (got %s)" % sorted(set(len(o) for o in O0)))
    O = []
    for s_ in range(len(O0) - 1): O += [O0[s_] + (O0[s_ + 1] - O0[s_]) * (j / sub) for j in range(sub)]
    O.append(O0[-1]); k = len(O)
    V = np.concatenate(O); F = []; at = lambda s, i: s * n + (i % n)
    for s in range(k - 1):
        for i in range(n):                                                                   # quad (i, i+1) between stations s and s+1, split along the shorter diagonal
            a, b, c, d = at(s, i), at(s, i + 1), at(s + 1, i + 1), at(s + 1, i)
            if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]): F += [(a, b, c), (a, c, d)]
            else: F += [(a, b, d), (b, c, d)]
    for s, flip in ((0, True), (k - 1, False)):                                              # caps
        c0, e1, e2, nn = _plane_basis(O[s]); P2 = np.stack([(O[s] - c0) @ e1, (O[s] - c0) @ e2], 1)
        for t in triangulate_cap(P2): F.append(tuple(at(s, j) for j in (t[::-1] if flip else t)))
    F = np.array(F, np.int64)
    if signed_volume(V, F) < 0: F = F[:, ::-1]
    # consistency: every directed edge appears at most once and its reverse exactly once
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); key = e[:, 0].astype(np.int64) * len(V) + e[:, 1]; rev = e[:, 1].astype(np.int64) * len(V) + e[:, 0]
    if len(np.unique(key)) != len(key) or not np.isin(rev, key).all(): raise ValueError("ruled loft mesh is not a consistent closed surface (cap triangulation or strip orientation)")
    return V, F
def shells(P):
    """outer / air (/ fins) shells of a base_v2 design as numpy meshes in the assembly frame"""
    import base_v2_cq as b
    so, sa = b.station_specs(P); NOZ = b.NOZ; out = {}
    out["outer"] = ruled_loft([np.array(b.section_pts(P, t, **kw)) + NOZ for t, kw in so]); out["air"] = ruled_loft([np.array(b.section_pts(P, t, **kw)) + NOZ for t, kw in sa])
    S = P.get("splitter")
    if S and S.get("count", 0) >= 1:
        outs = []
        for t in np.linspace(S["t_start"], S["t_end"], 8):
            c, nn, side, u, (w0, h0) = b.frame_at(P, t); w, h = b.size_at(P, t, w0, h0); th = S["thickness"]
            outs.append(np.array([c + side * a + u * bb for a, bb in ((-th / 2, -h / 2 - 0.5), (-th / 2, h / 2 + 0.5), (th / 2, h / 2 + 0.5), (th / 2, -h / 2 - 0.5))]) + NOZ)
        out["fins"] = ruled_loft(outs)
    return out
