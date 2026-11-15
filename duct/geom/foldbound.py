"""How tight a path may bend before the loft around it folds (issue #5, fold census of 2026-11-16).

The exact test is `geom.invariants.fold_report` (station by station, about 0.2 s). This module is the cheap, path-only part: the smallest radius of curvature of the centre line over the first half of the path. In a census of 200 designs drawn from the
search space with the layered builder, the 4 fold-free designs all had a radius of at least 9.4 mm and the folded ones ranged from 6.2 mm up (correlation of the radius with the fold margin +0.81); a bound of 9.0 mm keeps every fold-free design and
rejects about 60 % of the folded ones in milliseconds. It is a necessary-looking condition, not a sufficient one: the exact test still decides. The physical reading: the outline of the duct reaches about 9 to 10 mm from its centre line on the
inside of the bend, and a bend tighter than that turns the shell back on itself.

The function takes any curve `f(t) -> (point, unit tangent)`, so it serves one path today and each arm of a split duct tomorrow."""

from collections.abc import Callable

import numpy as np

BEND_RADIUS_MIN_MM = (
    9.0  # empirical, see above; recalibrate with duct/fold_census.py when the outline of the duct changes
)
FIRST_PART = 0.5  # the part of the path (in t) the bend is judged on: the sharp bend is always in the first half


def min_bend_radius(
    curve: Callable[[float], tuple[np.ndarray, np.ndarray]], t_max: float = FIRST_PART, n: int = 400
) -> float:
    """smallest radius of curvature (mm) of `curve` for t in [0, t_max]; inf for a straight path"""
    ts = np.linspace(0.0, t_max, n)
    points = np.array([curve(t)[0] for t in ts])
    steps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    arc = np.concatenate([[0.0], np.cumsum(steps)])
    tangents = np.array([curve(t)[1] for t in ts])
    turning = np.linalg.norm(np.gradient(tangents, arc, axis=0), axis=1)  # curvature = |d tangent / d arc length|
    return float(1.0 / turning.max()) if turning.max() > 1e-9 else float("inf")


def spec_bend_radius(spec: dict) -> float:
    """min_bend_radius of the centre line of a bezier3d spec (it needs exit.y: the exit distance is a parameter of the design)"""
    import base_v2_cq

    curve, _ = base_v2_cq._curve(spec)
    return min_bend_radius(curve)


def bends_too_tightly(spec: dict) -> bool:
    """True when the path of `spec` is tighter than BEND_RADIUS_MIN_MM over its first half, so the loft is almost certain to fold"""
    return spec_bend_radius(spec) < BEND_RADIUS_MIN_MM
