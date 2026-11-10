"""Flow through the duct passage, measured from the stored velocity field (external review 2026-11-10: the only flow figure was the fan slab's, and a third of it never enters the duct).
passage_flow(...) sums the velocity component along a section normal over the fluid cells of the passage inside a thin slab around the section plane, weighted by a smooth window across the slab: Q = sum(w u . n) dx^3 / integral(w). A windowed slab instead of a
plane of cells makes the measure independent of how the section is tilted against the grid. The passage is the air shell of the design (parts/air_mesh.npz) rasterised on the solver grid.
duct_flow(...) does that at several stations along the path (frames from the builder) and returns their median, the per-station values and the spread: by mass conservation the stations must agree, so a
spread means a leak or a missing piece between them; the median over the fan flow is the delivered share."""
import numpy as np
SPEED = 75.0                                   # m/s per lattice unit (the project's scale, as sim/post_v2.py)
STATIONS = (0.2, 0.35, 0.5, 0.65)              # path parameter t of the measuring sections. Calibration 2026-11-10 (five designs, 18 stored runs, 0.5 to 0.25 mm cells): these four agree within 1 %; nearer the mouth the reading rises (+1.5 % at 0.8, +4 % at 0.9: the narrowing passage against the slab)
def passage_flow(ux, uy, uz, fluid, origin, dx, centre, normal, half_mm=1.5, radius_mm=25.0):
    """L/s through the section (centre, unit normal) of the cells where `fluid` is True (passage and not solid); arrays on the grid with cell centres origin + (i + .5) dx"""
    n = np.asarray(normal, float); n = n / np.linalg.norm(n); c = np.asarray(centre, float); lo = np.maximum(0, np.floor((c - radius_mm - origin) / dx).astype(int)); hi = np.minimum(fluid.shape, np.ceil((c + radius_mm - origin) / dx).astype(int) + 1)
    if (hi <= lo).any(): return float("nan"), 0
    sl = tuple(slice(a, b) for a, b in zip(lo, hi)); ax = [origin[k] + (np.arange(lo[k], hi[k]) + .5) * dx - c[k] for k in range(3)]; X, Y, Z = np.meshgrid(*ax, indexing="ij")
    s = X * n[0] + Y * n[1] + Z * n[2]; sel = fluid[sl] & (np.abs(s) < half_mm) & (X * X + Y * Y + Z * Z <= radius_mm ** 2); m = int(sel.sum())
    if m == 0: return float("nan"), 0
    w = np.cos(0.5 * np.pi * s[sel] / half_mm) ** 2                                          # Hann window across the slab (integral = half_mm): a hard-edged slab counts whole lattice planes and reads up to 12 % low or high when the normal is diagonal to the grid
    un = ((ux[sl][sel] * n[0] + uy[sl][sel] * n[1] + uz[sl][sel] * n[2]) * w).sum() * SPEED
    return float(un * dx ** 3 / half_mm * 1e-3), m                                           # mm2 x m/s x 1e-3 = L/s
def duct_flow(ux, uy, uz, solid, origin, dx, air_mask, frames, half_mm=1.5):
    """frames: [(t, centre, normal)] in the grid's frame. Returns {"Q_L_s": median, "stations": [{t, Q_L_s, cells}], "spread": (max - min) / median}; stations outside the grid (a cropped run) are left out"""
    fluid = air_mask & ~solid; st = []
    for t, c, n in frames:
        q, m = passage_flow(ux, uy, uz, fluid, origin, dx, c, n, half_mm)
        if m: st.append({"t": float(t), "Q_L_s": q, "cells": m})
    if not st: return {"Q_L_s": float("nan"), "stations": [], "spread": float("nan")}
    qs = np.array([s["Q_L_s"] for s in st]); med = float(np.median(qs))
    return {"Q_L_s": med, "stations": st, "spread": float((qs.max() - qs.min()) / abs(med)) if med else float("inf")}
