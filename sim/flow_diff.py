"""Where did the flow change between two simulation runs, and which geometry changed there?

    mise run flow-diff <design A> <design B> [--run cone12_f2_gpu_t060] [--out DIR]

Both runs must be on the same grid (same origin, spacing and shape). The picture shows the change of speed (B minus A) in three planes with the cells that turned from fluid to solid or back, and the text summary says: how many cells changed and
whether they lie inside the passage (the passage itself moved) or outside both passages (only the outer wall moved), how far the two passage shells and the exit positions differ, and how the difference of the flow is spread around the nozzle.
It points at where to look; which change causes a difference needs a controlled run (one change at a time). Written for the wall-thickness study of issue #5, kept for the history of the redesign."""

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "duct"))
sys.path.insert(0, str(ROOT))

FloatArray = np.ndarray
DISTANCE_BANDS_MM = ((0, 5), (5, 10), (10, 20), (20, 40), (40, 100))


@dataclass(frozen=True)
class FlowRun:
    """one finished run: speed and solid grids with their place in the assembly frame"""

    name: str
    speed: FloatArray
    solid: FloatArray
    origin: FloatArray
    spacing: float


def speed_of(fields: Any) -> FloatArray:
    """speed (lattice units) from a run's `res_res.npz` fields"""
    return np.sqrt(fields["ux"] ** 2 + fields["uy"] ** 2 + fields["uz"] ** 2)


def load_run(name: str, run: str) -> FlowRun:
    """the stored fields of design `name`, run folder `run` (for example cone12_f2_gpu_t060)"""
    from geom import paths

    folder = Path(paths.design_dir(name, create=False)) / "sim" / run
    fields = np.load(folder / "res_res.npz")
    return FlowRun(name, speed_of(fields), fields["solid"], np.asarray(fields["origin"], float), float(fields["dx"]))


def check_same_grid(a: FlowRun, b: FlowRun) -> None:
    """the two runs must share origin, spacing and shape, or cell-by-cell differences mean nothing"""
    if a.speed.shape != b.speed.shape or a.spacing != b.spacing or not np.allclose(a.origin, b.origin):
        raise ValueError(f"{a.name} and {b.name} are not on the same grid")


def speed_difference(a: FlowRun, b: FlowRun) -> FloatArray:
    """speed of B minus speed of A where both are fluid, NaN elsewhere"""
    check_same_grid(a, b)
    fluid_in_both = ~a.solid & ~b.solid
    return np.where(fluid_in_both, b.speed - a.speed, np.nan)


def cell_centres(run: FlowRun, cells: FloatArray) -> FloatArray:
    """assembly-frame centres of grid cells given as an (N, 3) array of indices"""
    return run.origin + (np.asarray(cells) + 0.5) * run.spacing


def inside_mesh(vertices: FloatArray, faces: FloatArray, points: FloatArray, chunk: int = 400) -> FloatArray:
    """which points lie inside a closed triangle mesh: ray parity along a slightly tilted +x ray (Moller-Trumbore, vectorised in chunks)"""
    triangles = np.asarray(vertices)[np.asarray(faces)]
    v0 = triangles[:, 0]
    edge1, edge2 = triangles[:, 1] - v0, triangles[:, 2] - v0
    direction = np.array([1.0, 1e-4, 2e-4])  # tilted so rays do not run along mesh edges of an axis-aligned grid
    h = np.cross(direction, edge2)
    det = np.einsum("ij,ij->i", edge1, h)
    inverse = 1.0 / np.where(np.abs(det) < 1e-12, np.inf, det)
    inside = np.zeros(len(points), bool)
    for start in range(0, len(points), chunk):
        s = np.asarray(points[start : start + chunk])[:, None, :] - v0[None]
        u = inverse[None] * np.einsum("pij,ij->pi", s, h)
        q = np.cross(s, edge1[None])
        v = inverse[None] * (q @ direction)
        t = inverse[None] * np.einsum("pij,ij->pi", q, edge2)
        crossings = (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
        inside[start : start + chunk] = crossings.sum(axis=1) % 2 == 1
    return inside


def energy_by_distance(
    difference: FloatArray,
    centres: FloatArray,
    point: FloatArray,
    bands: tuple[tuple[float, float], ...] = DISTANCE_BANDS_MM,
) -> list[tuple[tuple[float, float], float]]:
    """share of the squared speed difference in each band of distance from `point` (the shares add up to 1 over the bands that cover all cells)"""
    energy = np.nan_to_num(difference.reshape(-1)) ** 2
    distance = np.linalg.norm(centres - point, axis=1)
    total = energy.sum()
    return [((lo, hi), float(energy[(distance >= lo) & (distance < hi)].sum() / total)) for lo, hi in bands]


def shell_distance(vertices_a: FloatArray, vertices_b: FloatArray) -> tuple[float, float]:
    """(largest, mean) distance from the vertices of shell B to the nearest vertex of shell A"""
    from scipy.spatial import cKDTree

    distance = cKDTree(vertices_a).query(vertices_b)[0]
    return float(distance.max()), float(distance.mean())


def passage_shells(name: str) -> tuple[FloatArray, FloatArray, dict]:
    """(vertices, faces, resolved spec) of the air shell of a design, built by the direct mesher"""
    import base_v2_cq as builder
    from geom import mesher

    spec = builder.resolve_placement(json.load(open(ROOT / "duct" / "params" / f"{name}.json")))
    builder._cache.clear()
    vertices, faces = mesher.shells(spec)["air"]
    return vertices, faces, spec


def summary(a: FlowRun, b: FlowRun) -> list[str]:
    """the text summary of the comparison of two runs"""
    difference = speed_difference(a, b)
    changed = a.solid != b.solid
    cells = np.argwhere(changed)
    centres = cell_centres(a, cells)
    air_a, faces_a, spec_a = passage_shells(a.name)
    air_b, faces_b, spec_b = passage_shells(b.name)
    in_a = inside_mesh(air_a, faces_a, centres)
    in_b = inside_mesh(air_b, faces_b, centres)
    outside = ~in_a & ~in_b
    far, mean = shell_distance(air_a, air_b)
    import base_v2_cq as builder

    lines = [
        f"{a.name} -> {b.name}",
        f"exit distance y: {spec_a['exit']['y']:.4f} -> {spec_b['exit']['y']:.4f} mm",
        f"passage shells: largest vertex distance {far:.3f} mm, mean {mean:.3f} mm",
        f"cells that changed between solid and fluid: {len(cells)}; outside both passages (outer wall only): {int(outside.sum())}; on the passage boundary: {int((~outside).sum())}",
        "share of the squared speed difference by distance from the nozzle tip:",
    ]
    all_centres = cell_centres(a, np.indices(a.speed.shape).reshape(3, -1).T) - builder.NOZ
    for (lo, hi), share in energy_by_distance(difference, all_centres, np.zeros(3)):
        lines.append(f"  {lo:3d} to {hi:3d} mm: {100 * share:5.1f} %")
    return lines


def render(a: FlowRun, b: FlowRun, out: Path) -> Path:
    """the speed difference (B minus A) in three planes, with the cells that changed state in green and the solids of A as a black outline"""
    import base_v2_cq as builder

    difference = speed_difference(a, b)
    scale = float(np.nanpercentile(np.abs(difference), 99.5))
    changed = a.solid != b.solid
    planes = (
        ("through the mouth, side view (x = -4.5)", 0, -4.5, (1, 2), ("y", "z"), ((-15, 55), (-5, 25))),
        ("1 mm above the tip, from above", 2, 1.0, (0, 1), ("x", "y"), ((-45, 15), (-20, 55))),
        ("across the duct, front view (y = 22)", 1, 22.0, (0, 2), ("x", "z"), ((-45, 15), (-5, 25))),
    )
    fig = Figure(figsize=(16, 5.2))
    axes = fig.subplots(1, 3)
    image = None
    for ax, (title, axis, world, (i, j), (name_i, name_j), (limit_i, limit_j)) in zip(axes, planes, strict=True):
        k = int(round((world + builder.NOZ[axis] - a.origin[axis]) / a.spacing - 0.5))
        selector: list[Any] = [slice(None)] * 3
        selector[axis] = k
        remaining = [d for d in range(3) if d != axis]
        orient = (lambda arr: arr) if remaining == [i, j] else (lambda arr: arr.T)  # (i, j) indexing
        extent_i = (a.origin[i] - builder.NOZ[i], a.origin[i] - builder.NOZ[i] + a.speed.shape[i] * a.spacing)
        extent_j = (a.origin[j] - builder.NOZ[j], a.origin[j] - builder.NOZ[j] + a.speed.shape[j] * a.spacing)
        image = ax.imshow(
            orient(difference[tuple(selector)]).T,
            origin="lower",
            extent=(*extent_i, *extent_j),
            cmap="RdBu_r",
            vmin=-scale,
            vmax=scale,
            interpolation="nearest",
        )
        solid = orient(a.solid[tuple(selector)]).astype(float)
        xs = np.linspace(extent_i[0] + a.spacing / 2, extent_i[1] - a.spacing / 2, solid.shape[0])
        ys = np.linspace(extent_j[0] + a.spacing / 2, extent_j[1] - a.spacing / 2, solid.shape[1])
        ax.contour(xs, ys, solid.T, levels=[0.5], colors="k", linewidths=0.6)
        rows, cols = np.nonzero(orient(changed[tuple(selector)]).T)
        ax.scatter(xs[cols], ys[rows], s=3, c="lime", marker="s", linewidths=0)
        ax.set_title(title, fontsize=9)
        ax.set_xlabel(name_i)
        ax.set_ylabel(name_j)
        ax.set_aspect("equal")
        ax.set_xlim(*limit_i)
        ax.set_ylim(*limit_j)
    fig.colorbar(image, ax=list(axes), shrink=0.7, label=f"speed change {b.name} - {a.name} (lattice units)")
    fig.suptitle(
        f"Where the flow changed, {a.name} to {b.name} (red faster, blue slower; green: cells that changed state; black: solids of A)",
        fontsize=10,
    )
    FigureCanvasAgg(fig)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=130, bbox_inches="tight", facecolor="white")
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("design_a")
    parser.add_argument("design_b")
    parser.add_argument("--run", default="cone12_f2_gpu_t060", help="run folder name in both designs' sim/ folders")
    parser.add_argument(
        "--out", type=Path, help="folder for the picture (default: renders/ of design B in the artifact root)"
    )
    args = parser.parse_args(argv)
    run_a, run_b = load_run(args.design_a, args.run), load_run(args.design_b, args.run)
    for line in summary(run_a, run_b):
        print(line)
    if args.out is None:
        from geom import paths

        args.out = Path(paths.design_dir(args.design_b, create=False)) / "renders"
    print(render(run_a, run_b, args.out / f"flow_diff_{args.design_a}_to_{args.design_b}.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
