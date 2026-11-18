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


def fold_margins(spec: dict) -> dict[str, dict]:
    """the fold test of `geom.invariants.fold_report`, kept per loft: for the air passage and for the outer shell the smallest advance of an outline vertex along the flow between two stations (below 0: that strip is turned inside out), with where it is:
    {loft: {"margin", "t0", "t1", "vertex", "vertices"}}. The air loft depends on the layers up to the passage only; the outer loft also on the walls"""
    import base_v2_cq as builder

    outer_stations, air_stations = builder.station_specs(spec)
    result = {}
    for name, stations in (("air", air_stations), ("outer", outer_stations)):
        outlines = [np.array(builder.section_pts(spec, t, **kwargs)) for t, kwargs in stations]
        normals = [builder.frame_at(spec, t)[1] for t, _ in stations]
        worst = {"margin": 1e9, "t0": None, "t1": None, "vertex": None, "vertices": len(outlines[0])}
        for k in range(len(stations) - 1):
            mean_normal = normals[k] + normals[k + 1]
            mean_normal = mean_normal / np.linalg.norm(mean_normal)
            advance = (outlines[k + 1] - outlines[k]) @ mean_normal
            if float(advance.min()) < worst["margin"]:
                worst.update(
                    margin=float(advance.min()), t0=stations[k][0], t1=stations[k + 1][0], vertex=int(advance.argmin())
                )
        result[name] = worst
    return result


def fold_rate(spec: dict, stations: int = 240) -> dict[str, float]:
    """the fold test without the station spacing in it: for the air passage and for the outer shell, the smallest advance of an outline vertex along the flow per mm of path between
    two stations, over `stations` stations (the end extensions and the exit lip's flare included: a station's place along the flow is its centre plus its extension along the normal). 1 means the vertex keeps up with the centre line, 0 it stands still, below 0
    the loft folds back. `fold_margins` measures the advance itself in mm, which shrinks with the spacing (a design that passes at 12 stations can fail at 60: the verdict is the sign at the
    finest spacing; this rate is that sign with a size that does not depend on the spacing)."""
    import base_v2_cq as builder

    dense = {**spec, "n_stations": stations}
    outer_stations, air_stations = builder.station_specs(dense)
    result = {}
    for name, loft in (("air", air_stations), ("outer", outer_stations)):
        outlines = [np.array(builder.section_pts(dense, t, **kwargs)) for t, kwargs in loft]
        frames = [builder.frame_at(dense, t) for t, _ in loft]
        places = [frame[0] + frame[1] * kwargs.get("ext", 0.0) for frame, (_, kwargs) in zip(frames, loft, strict=True)]
        worst = 1e9
        for k in range(len(loft) - 1):
            mean_normal = frames[k][1] + frames[k + 1][1]
            mean_normal = mean_normal / np.linalg.norm(mean_normal)
            run = float(np.linalg.norm(places[k + 1] - places[k]))
            if run < 1e-6:
                continue  # two stations in one place (the loft's repeated first station)
            worst = min(worst, float(((outlines[k + 1] - outlines[k]) @ mean_normal).min() / max(run, 1e-9)))
        result[name] = worst
    return result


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
            margins = fold_margins(spec)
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
                "air": margins["air"],
                "outer": margins["outer"],
                "curve": curve_points(controls).round(3).tolist(),
            }
        )
        if len(rows) % 200 == 0:
            print(f"{len(rows)} designs, {time.time() - started:.0f} s", flush=True)
    out.write_text(json.dumps(rows))
    print(f"wrote {len(rows)} designs ({sum(not r['folds'] for r in rows)} fold-free) to {out}")


AROUND_NOZZLE = {  # where the exit may roam in the study of the whole half circle around the nozzle (the basis of the split duct)
    "angle_deg": (
        -90.0,
        90.0,
    ),  # 0 = straight behind the nozzle on the fan side (+y, where the single duct has its mouth), +-90 = the two sides
    "radius_mm": (6.0, 16.0),  # distance from the nozzle axis in the horizontal plane
    "z_mm": (2.0, 9.0),
    "aim_off_deg": (-25.0, 25.0),  # how far the aim may deviate from pointing at the nozzle
    "aim_elev_deg": (0.0, 35.0),
    "lead_in": (10.0, 16.0),
    "lead_out": (5.0, 9.0),
}


def around_nozzle_spec(sample: dict[str, float]) -> dict:
    """the reference design (its entry, exit size, walls and section) with its exit moved to a point of the half circle around the nozzle and its aim set; only the path layer changes"""
    import copy

    spec = copy.deepcopy(json.loads((ROOT / "duct" / "params" / "v2_fs_t35_fl05.json").read_text()))
    angle = np.radians(sample["angle_deg"])
    spec["exit"].update(
        x_center=float(sample["radius_mm"] * np.sin(angle)),
        y=float(sample["radius_mm"] * np.cos(angle)),
        z_center=float(sample["z_mm"]),
    )
    # aim azimuth is measured from -y toward +x: pointing at the nozzle from angle theta is az = -theta
    spec["path"]["aim"] = {
        "elev": float(sample["aim_elev_deg"]),
        "az": float(-sample["angle_deg"] + sample["aim_off_deg"]),
    }
    spec["path"]["lead_in"], spec["path"]["lead_out"] = float(sample["lead_in"]), float(sample["lead_out"])
    return spec


def around_census(first_seed: int, count: int, out: Path) -> None:
    """draw exits from the half circle around the nozzle (AROUND_NOZZLE), keep the path and the fold margins of the passage (air) and of the outer shell of each"""
    import random

    rows = []
    started = time.time()
    for seed in range(first_seed, first_seed + count):
        rnd = random.Random(seed)  # noqa: S311 - reproducible sampling
        sample = {key: rnd.uniform(*bounds) for key, bounds in AROUND_NOZZLE.items()}
        spec = around_nozzle_spec(sample)
        row = {"seed": seed, "sample": sample, "path": path_values(spec) | {"aim_az": spec["path"]["aim"]["az"]}}
        try:
            row["curve"] = curve_points(control_points(spec)).round(3).tolist()
            margins = fold_margins(spec)
            row["air"], row["outer"] = margins["air"], margins["outer"]
        except ValueError as error:  # the level-floor frame is undefined (the path runs steeply up or down) or similar
            row["error"] = str(error)[:80]
        rows.append(row)
        if len(rows) % 500 == 0:
            print(f"{len(rows)} exits, {time.time() - started:.0f} s", flush=True)
    out.write_text(json.dumps(rows))
    valid = [r for r in rows if "error" not in r]
    print(
        f"wrote {len(rows)} exits: {len(rows) - len(valid)} without a frame, {sum(r['air']['margin'] >= 0 for r in valid)} passages fold-free, {sum(r['outer']['margin'] >= 0 for r in valid)} outer shells fold-free"
    )


if __name__ == "__main__":
    if sys.argv[1] == "census":
        census(int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]))
    elif sys.argv[1] == "around":
        around_census(int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4]))
