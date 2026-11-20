"""Crop window of the fluid simulation (nozzle frame, mm): only the part of the domain that the metrics need is simulated, the blower is replaced by an inlet carrying the velocity profile of a full-domain run.
window(): grid index ranges of a window; OpenLB nodes sit at origin + i dx. The window spec is 'x0,x1,y0,y1,z0,z1' in mm, x and y from the nozzle axis, z above the nozzle tip (assembly = nozzle frame + NOZ)."""

import numpy as np

NOZ = np.array([325.88, -258.65, 458.45])


def parse(spec):
    v = [float(x) for x in spec.split(",")]
    if len(v) != 6 or not (v[0] < v[1] and v[2] < v[3] and v[4] < v[5]):
        raise ValueError("crop spec must be 'x0,x1,y0,y1,z0,z1' with lo < hi, got %r" % spec)
    return v


def window(org, shape, dx, spec):
    """(i0, i1): lower index (inclusive) and upper index (exclusive) per axis of the nodes inside the window, clipped to the grid"""
    v = parse(spec)
    lo = np.array([v[0], v[2], v[4]]) + NOZ
    hi = np.array([v[1], v[3], v[5]]) + NOZ
    org = np.asarray(org, float)
    shape = np.asarray(shape, int)
    i0 = np.maximum(0, np.ceil((lo - org) / dx - 1e-9)).astype(int)
    i1 = np.minimum(shape, np.floor((hi - org) / dx + 1e-9).astype(int) + 1)
    if (i1 <= i0).any():
        raise ValueError("crop window %s is outside the grid" % spec)
    return i0, i1
