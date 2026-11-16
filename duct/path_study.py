"""Study of the centre-line path of the duct and of which paths fold (issue #5): the definition of the path, every path the search space can draw, and how the ones whose loft folds differ from the ones that do not.

    python3 -I duct/path_study.py census <first seed> <count> <out.json>   draw designs (no repair), keep path parameters, curve points, bend radius and the exact fold verdict
    mise run render-paths <census.json> [--docs]                            the pictures

The path of a design is one cubic Bezier curve from the entry (a constant: the blower opening) to the exit, with four control points
    P0 = entry centre,  P1 = P0 + flow_in * lead_in,  P2 = P3 - aim * lead_out,  P3 = exit centre
where flow_in is the direction the blower blows (a constant), aim the direction the air leaves (elevation below horizontal, `path.aim`) and the exit centre comes from exit.x_center, exit.y, exit.z_center. Six numbers
(exit x, y, z, aim elevation, lead_in, lead_out) therefore define the path; the search space draws them as exit_x_center, exit_y, exit_z_bottom + exit_h / 2, aim_elev, lead_in, lead_out."""

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "duct"))
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT))

CURVE_POINTS = 60  # points stored per curve for the pictures
PATH_KEYS = ("exit_x_center", "exit_y", "exit_z_center", "aim_elev", "lead_in", "lead_out")


def control_points(spec: dict) -> np.ndarray:
    """the four Bezier control points of a bezier3d spec, in the nozzle frame (mm)"""
    import base_v2_cq as builder

    entry = builder._entry(spec)
    exit_ = spec["exit"]
    end = np.array([exit_["x_center"], exit_["y"], exit_["z_center"]])
    aim = builder._exit_dir(spec)
    lead_in, lead_out = spec["path"]["lead_in"], spec["path"]["lead_out"]
    return np.array([entry.centre, entry.centre + entry.flow * lead_in, end - aim * lead_out, end])


def curve_points(controls: np.ndarray, count: int = CURVE_POINTS) -> np.ndarray:
    """points of the cubic Bezier through `controls` at `count` evenly spaced parameters"""
    t = np.linspace(0.0, 1.0, count)[:, None]
    p0, p1, p2, p3 = controls
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1 + 3 * (1 - t) * t**2 * p2 + t**3 * p3


def path_values(spec: dict) -> dict[str, float]:
    """the six numbers that define the path of a spec"""
    exit_ = spec["exit"]
    return {
        "exit_x_center": exit_["x_center"],
        "exit_y": exit_["y"],
        "exit_z_center": exit_["z_center"],
        "aim_elev": spec["path"]["aim"]["elev"],
        "lead_in": spec["path"]["lead_in"],
        "lead_out": spec["path"]["lead_out"],
    }


def census(first_seed: int, count: int, out: Path) -> None:
    """draw `count` designs from the search space exactly as drawn (RandomSampler, no repair), and record path, bend radius and the exact fold verdict of each"""
    import search_space as space
    from geom import foldbound, invariants

    rows = []
    started = time.time()
    for seed in range(first_seed, first_seed + count):
        values, choices = space.suggest(space.RandomSampler(seed))
        spec = space.build_spec("census", values, choices)
        try:
            violations, _, worst = invariants.fold_report(spec)
        except Exception:  # noqa: S112 - a draw the builder cannot evaluate is not a data point
            continue
        controls = control_points(spec)
        rows.append(
            {
                "seed": seed,
                "values": {k: float(v) for k, v in values.items()},
                "path": path_values(spec),
                "bend_radius": foldbound.spec_bend_radius(spec),
                "worst_advance": float(worst[0]),
                "folds": bool(violations),
                "curve": curve_points(controls).round(3).tolist(),
            }
        )
        if len(rows) % 200 == 0:
            print(f"{len(rows)} designs, {time.time() - started:.0f} s", flush=True)
    out.write_text(json.dumps(rows))
    print(f"wrote {len(rows)} designs ({sum(not r['folds'] for r in rows)} fold-free) to {out}")


if __name__ == "__main__":
    if sys.argv[1] == "census":
        census(int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]))
