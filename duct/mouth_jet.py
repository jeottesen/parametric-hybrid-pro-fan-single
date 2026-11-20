"""Does the jet leave the mouth where the duct points? The Coanda effect in the simulations (issue #21).

    scripts/py -I duct/mouth_jet.py <out folder> <design name>[=<sim folder>] [...]     (no folder: the design's cone12_f2_gpu_t060 run)

A jet that leaves a curved wall can cling to it and bend toward it (the Coanda effect), so the air does not go where the duct is aimed. For every design: planes perpendicular to the aim of the mouth (the flow direction of the last section) at
PLANE_DISTANCES_MM downstream of the mouth centre are cut through the simulated velocity field. On each plane the jet is its cells faster than JET_SHARE of the plane's peak speed. Reported per plane: where the jet's flux-weighted
centre lies relative to the aim line (toward the roof -u or the floor +u of the mouth, and sideways), and the elevation of the jet's mean direction against the elevation of the aim. The speed profile across the mouth just outside the exit
plane (EXIT_PLANE_MM) shows whether the flow already leans to one wall when it leaves. Speeds in m/s with the project's 75 m/s per lattice unit scale. Nozzle frame mouth from the spec, field in the assembly frame."""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

import base_v2_cq as builder
import exit_region
import mouth_contact as contact

from designs import DESIGNS, load_parts

PLANE_DISTANCES_MM = (0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 12.0)
PLANE_HALF_WIDTH_MM = 14.0
PLANE_STEP_MM = 0.5
JET_SHARE = 0.5  # cells faster than this share of the plane's peak speed belong to the jet
EXIT_PLANE_MM = 0.5


def _hot_end_cut(axis: int, value: float) -> list[np.ndarray]:
    """the outlines of the hot end (nozzle, heater block, heat break, heatsink) cut by the plane `axis` = `value`, in the two other coordinates"""
    keep = [k for k in range(3) if k != axis]
    normal = np.zeros(3)
    normal[axis] = 1.0
    origin = np.zeros(3)
    origin[axis] = value
    outlines = []
    for mesh in load_parts(dict(DESIGNS[exit_region.STOCK_DESIGN]))["v6"]:
        section = exit_region._to_nozzle_frame(mesh).section(plane_origin=origin, plane_normal=normal)
        if section is not None:
            outlines += [np.asarray(line)[:, keep] for line in section.discrete]
    return outlines


def plane_grid(frame: dict, distance: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(points on the plane `distance` downstream of the mouth centre, side offsets, floor offsets), the plane perpendicular to the aim"""
    steps = np.arange(-PLANE_HALF_WIDTH_MM, PLANE_HALF_WIDTH_MM + 1e-9, PLANE_STEP_MM)
    side, floor = np.meshgrid(steps, steps, indexing="ij")
    centre = frame["centre"] + frame["flow"] * distance
    points = centre + side[..., None] * frame["side"] + floor[..., None] * frame["u"]
    return points.reshape(-1, 3), side.ravel(), floor.ravel()


def elevation_degrees(direction: np.ndarray) -> float:
    """angle of a direction below horizontal (the aim of the duct points down): positive = downward"""
    return float(np.degrees(np.arcsin(np.clip(-direction[2] / np.linalg.norm(direction), -1.0, 1.0))))


def jet_on_plane(at, frame: dict, distance: float) -> dict | None:
    """the jet's flux-weighted centre and mean direction on one plane, or None when the air there is too slow to call a jet"""
    points, side, floor = plane_grid(frame, distance)
    velocity = at(points)
    speed = np.linalg.norm(velocity, axis=1)
    forward = velocity @ frame["flow"]
    if speed.max() < 0.5:
        return None
    jet = (speed > JET_SHARE * speed.max()) & (forward > 0)
    weight = forward[jet]
    mean = (velocity[jet] * weight[:, None]).sum(axis=0) / weight.sum()
    return {
        "distance_mm": distance,
        "peak_ms": float(speed.max()),
        "side_mm": float((side[jet] * weight).sum() / weight.sum()),
        "floor_mm": float((floor[jet] * weight).sum() / weight.sum()),
        "elevation_deg": elevation_degrees(mean),
        "flow_ms_m2": float(forward[jet].sum() * PLANE_STEP_MM**2),
    }


def exit_profile(at, frame: dict) -> dict:
    """the forward speed across the mouth just outside the exit plane: its flux-weighted centre as a share of the half height (negative = toward the roof, positive = toward the floor) and of the half width"""
    steps_s = np.linspace(-frame["a"], frame["a"], 33)
    steps_u = np.linspace(-frame["b"], frame["b"], 13)
    side, floor = np.meshgrid(steps_s, steps_u, indexing="ij")
    points = (
        frame["centre"]
        + frame["flow"] * EXIT_PLANE_MM
        + side[..., None] * frame["side"]
        + floor[..., None] * frame["u"]
    ).reshape(-1, 3)
    forward = np.maximum(at(points) @ frame["flow"], 0.0)
    weight = forward / forward.sum()
    return {
        "floor_share": float((weight * floor.ravel()).sum() / frame["b"]),
        "side_share": float((weight * side.ravel()).sum() / frame["a"]),
        "mean_forward_ms": float(forward.mean()),
        "peak_forward_ms": float(forward.max()),
    }


def analyse(name: str, sim: Path) -> dict:
    spec, _ = contact.load_design(name)
    frame = contact.mouth_frame(spec)
    at = contact.speed_field(sim)
    planes = [p for d in PLANE_DISTANCES_MM if (p := jet_on_plane(at, frame, d))]
    return {
        "name": name,
        "aim_elevation_deg": elevation_degrees(frame["flow"]),
        "exit": exit_profile(at, frame),
        "planes": planes,
    }


def render(results: list[dict], out: Path) -> Path:
    fig = Figure(figsize=(16, 5.5))
    FigureCanvasAgg(fig)
    ax_angle, ax_floor, ax_side = fig.subplots(1, 3)
    for result in results:
        distance = [p["distance_mm"] for p in result["planes"]]
        ax_angle.plot(
            distance,
            [p["elevation_deg"] - result["aim_elevation_deg"] for p in result["planes"]],
            "-o",
            label=result["name"],
        )
        ax_floor.plot(distance, [p["floor_mm"] for p in result["planes"]], "-o", label=result["name"])
        ax_side.plot(distance, [p["side_mm"] for p in result["planes"]], "-o", label=result["name"])
    ax_angle.set_ylabel("jet direction minus aim, below horizontal (degrees); negative = bent upward")
    ax_floor.set_ylabel("jet centre toward the floor (+) or the roof (-) of the mouth (mm)")
    ax_side.set_ylabel("jet centre sideways (mm)")
    for ax in (ax_angle, ax_floor, ax_side):
        ax.axhline(0.0, color="black", linewidth=0.6)
        ax.set_xlabel("distance downstream of the mouth centre (mm)")
        ax.grid(color="#eeeeee")
    ax_angle.legend(fontsize=7)
    fig.suptitle("Where the jet goes against where the duct points", fontsize=11)
    path = out / "jet.png"
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


SLICE_Y_MM, SLICE_Z_MM = (-12.0, 26.0), (-4.0, 14.0)
SLICE_STEP_MM = 0.2
SLICE_SPEED_MAX_MS = 12.0


def render_slices(designs: list[tuple[str, Path]], out: Path) -> Path:
    """the speed in the plane through the mouth centre (x = the mouth's x, y to the right, z up) for each design, with the hot end cut by the same plane: where the jet goes after the mouth, and whether it climbs the nozzle"""
    fig = Figure(figsize=(7.2 * len(designs), 4.6))
    FigureCanvasAgg(fig)
    axes = np.atleast_1d(fig.subplots(1, len(designs), sharey=True))
    ys = np.arange(SLICE_Y_MM[0], SLICE_Y_MM[1], SLICE_STEP_MM)
    zs = np.arange(SLICE_Z_MM[0], SLICE_Z_MM[1], SLICE_STEP_MM)
    grid_y, grid_z = np.meshgrid(ys, zs, indexing="ij")
    for ax, (name, sim) in zip(axes, designs, strict=True):
        spec, _ = contact.load_design(name)
        x_plane = spec["exit"]["x_center"]
        points = np.stack([np.full(grid_y.size, x_plane), grid_y.ravel(), grid_z.ravel()], axis=1) + builder.NOZ
        speed = np.linalg.norm(contact.speed_field(sim)(points), axis=1).reshape(grid_y.shape)
        image = ax.pcolormesh(ys, zs, speed.T, cmap="viridis", vmin=0, vmax=SLICE_SPEED_MAX_MS, shading="auto")
        for line in _hot_end_cut(0, x_plane):
            ax.plot(*line.T, color="white", linewidth=1.2)
        ax.set_xlim(*SLICE_Y_MM)
        ax.set_ylim(*SLICE_Z_MM)
        ax.set_aspect("equal")
        ax.set_title(name, fontsize=10)
        ax.set_xlabel("y (mm): the nozzle axis is at 0, the blower to the right")
    axes[0].set_ylabel("z above the nozzle tip (mm)")
    fig.colorbar(image, ax=list(axes), shrink=0.8, label="speed (m/s)")
    fig.suptitle("Speed in the plane through the mouth centre; the hot end in white", fontsize=11)
    path = out / "slices.png"
    fig.savefig(path, dpi=100, facecolor="white", bbox_inches="tight")
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("designs", nargs="+", help="<design name>[=<sim folder>]")
    parser.add_argument(
        "--scenario",
        default=contact.DEFAULT_SCENARIO,
        help="run folder name of the designs given without a folder, e.g. cone12_d0.3_f2_gpu_t060",
    )
    parser.add_argument(
        "--slices", action="store_true", help="also draw the speed in the plane through the mouth centre"
    )
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    results, sims = [], []
    for item in args.designs:
        name, _, sim = item.partition("=")
        sims.append(Path(sim) if sim else contact.default_sim(name, args.scenario))
        results.append(analyse(name, sims[-1]))
    (args.out / "jet.json").write_text(json.dumps(results, indent=1))
    for result in results:
        exit_ = result["exit"]
        print(
            f"{result['name']}: aim {result['aim_elevation_deg']:.1f} deg; exit plane centre {100 * exit_['floor_share']:+.0f} % of the half height toward the floor, peak {exit_['peak_forward_ms']:.1f} m/s"
        )
        for p in result["planes"]:
            print(
                f"   {p['distance_mm']:5.1f} mm: jet {p['elevation_deg']:5.1f} deg ({p['elevation_deg'] - result['aim_elevation_deg']:+.1f}), centre floor {p['floor_mm']:+.2f} mm side {p['side_mm']:+.2f} mm, peak {p['peak_ms']:.1f} m/s"
            )
    print(render(results, args.out))
    if args.slices:
        print(render_slices([(r["name"], sim) for r, sim in zip(results, sims, strict=True)], args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
