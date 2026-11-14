"""One picture per stage of the duct builder, for one design (needs numpy, scipy and matplotlib; no CadQuery: the shells come from the direct mesher).

    mise run render <design name> [--docs]

Stages, in the order `base_v2_cq.py` runs them: (1) the path from the blower outlet to the exit, (2) the level-floor frames along it, (3) size and wall thickness along it,
(4) the air and outer outline of sections, (5) the stations the loft goes through, (6) the solid. docs/BUILDER_WALKTHROUGH.md explains each. Coordinates are the nozzle frame (millimetres, z up)."""

import argparse
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # registers the 3d projection

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))

import base_v2_cq as builder
from geom import mesher

Spec = dict[str, Any]
FloatArray = np.ndarray

AIR_COLOR = "#1f77b4"
OUTER_COLOR = "#d95f02"
PATH_COLOR = "#222222"
GRID_COLOR = "#dddddd"
DPI = 150
SECTION_TS = (0.0, 0.12, 0.25, 0.4, 0.6, 0.8, 1.0)
FRAME_EVERY = 10  # one frame tick per 10 of the 200 path samples


def _save(fig: Figure, path: Path) -> Path:
    FigureCanvasAgg(fig)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight")
    return path


def _frame_samples(spec: Spec, count: int = 200) -> tuple[FloatArray, FloatArray, FloatArray, FloatArray]:
    """(centres, flow directions, sides, ups) at `count` positions along the path, as the builder places its sections (lift, floor cut and roll included; every path mode)"""
    frames = [builder.frame_at(spec, t)[:4] for t in np.linspace(0, 1, count)]
    centres, flows, sides, ups = (np.array(column) for column in zip(*frames, strict=True))
    return centres, flows, sides, ups


def _path_points(spec: Spec) -> tuple[FloatArray | None, FloatArray]:
    """(Bezier control points or None, sampled centre line): the analytic curve before the lift for bezier3d designs, the legacy path as placed otherwise"""
    if builder.prm(spec)["mode"] != "bezier3d":
        return None, _frame_samples(spec)[0]
    c0, n0, _, _ = builder._entry(spec)
    exit_ = spec["exit"]
    c3 = np.array([exit_["x_center"], exit_["y"], exit_["z_center"]])
    n3 = builder._exit_dir(spec)
    lead_in, lead_out = spec["path"]["lead_in"], spec["path"]["lead_out"]
    controls = np.array([c0, c0 + n0 * lead_in, c3 - n3 * lead_out, c3])
    curve, _ = builder._curve(spec)
    line = np.array([curve(t)[0] for t in np.linspace(0, 1, 200)])
    return controls, line


def _style_axes(ax: Any, xlabel: str, ylabel: str, title: str) -> None:
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    ax.grid(color=GRID_COLOR, linewidth=0.5)


def _draw_path_view(
    ax: Any, controls: FloatArray | None, line: FloatArray, axes: tuple[int, int], names: tuple[str, str]
) -> None:
    i, j = axes
    if controls is not None:
        ax.plot(
            controls[:, i], controls[:, j], "--o", color="#999999", markersize=4, linewidth=1, label="control polygon"
        )
    controls = np.array([line[0], line[0], line[-1], line[-1]]) if controls is None else controls
    ax.plot(line[:, i], line[:, j], color=PATH_COLOR, linewidth=2, label="centre line")
    ax.plot(0, 0, marker="x", color="red", markersize=9, label="nozzle")
    ax.annotate("blower outlet", controls[0, [i, j]], textcoords="offset points", xytext=(6, 6), fontsize=8)
    ax.annotate("exit", controls[3, [i, j]], textcoords="offset points", xytext=(6, -12), fontsize=8)
    _style_axes(ax, names[0] + " (mm)", names[1] + " (mm)", f"{names[1]} against {names[0]}")


def render_path(spec: Spec, out: Path) -> Path:
    """Stage 1: the centre line is one cubic Bezier from the blower outlet (start, leaving along the outlet normal) to the exit (arriving along the aim direction), shaped by lead_in and lead_out"""
    controls, line = _path_points(spec)
    fig = Figure(figsize=(10, 4.2))
    side, top = fig.subplots(1, 2)
    _draw_path_view(side, controls, line, (1, 2), ("y", "z"))
    _draw_path_view(top, controls, line, (0, 1), ("x", "y"))
    side.legend(fontsize=8, loc="upper right")
    fig.suptitle(f"{spec['name']}: stage 1, the path", fontsize=11)
    return _save(fig, out / "01_path.png")


def render_frames(spec: Spec, out: Path) -> Path:
    """Stage 2: at each station the section plane is perpendicular to the path, with its floor direction u pointing down in the world and the side vector across; the yaw rate is limited so the far edge of a wide section never moves backwards"""
    centres, normals, sides, ups = _frame_samples(spec)
    fig = Figure(figsize=(10, 4.2))
    side_view, top_view = fig.subplots(1, 2)
    scale = 5.0
    for ax, (i, j), names in ((side_view, (1, 2), ("y", "z")), (top_view, (0, 1), ("x", "y"))):
        ax.plot(centres[:, i], centres[:, j], color=PATH_COLOR, linewidth=1.5)
        for k in range(0, len(centres), FRAME_EVERY):
            c = centres[k]
            for vec, color in ((ups[k], AIR_COLOR), (sides[k], OUTER_COLOR), (normals[k], "#2ca02c")):
                ax.plot([c[i], c[i] + vec[i] * scale], [c[j], c[j] + vec[j] * scale], color=color, linewidth=1.3)
        _style_axes(ax, names[0] + " (mm)", names[1] + " (mm)", f"{names[1]} against {names[0]}")
    side_view.plot([], [], color=AIR_COLOR, label="u (floor direction)")
    side_view.plot([], [], color=OUTER_COLOR, label="side")
    side_view.plot([], [], color="#2ca02c", label="flow direction")
    side_view.legend(fontsize=8, loc="upper right")
    fig.suptitle(f"{spec['name']}: stage 2, the frames along the path (every {FRAME_EVERY}th sample)", fontsize=11)
    return _save(fig, out / "02_frames.png")


def render_sizes(spec: Spec, out: Path) -> Path:
    """Stage 3: passage width and height shrink from the blower outlet to the exit (after shrink_start); wall thickness blends from the wall to the floor wall; the floor cut raises the floor where the path would bow down"""
    _, _, w0, h0 = builder._entry(spec)
    ts = np.linspace(0, 1, 200)
    sizes = np.array([builder.size_at(spec, t, w0, h0) for t in ts])
    walls = np.array([builder.walls_at(spec, t) for t in ts])
    cuts = np.array([builder.cut_at(spec, t) for t in ts])
    fig = Figure(figsize=(10, 4.2))
    size_ax, wall_ax = fig.subplots(1, 2)
    size_ax.plot(ts, sizes[:, 0], color=AIR_COLOR, label="width")
    size_ax.plot(ts, sizes[:, 1], color=OUTER_COLOR, label="height")
    size_ax.plot(ts, cuts, color="#2ca02c", label="floor cut")
    wall_ax.plot(ts, walls[:, 0], color=OUTER_COLOR, label="floor side")
    wall_ax.plot(ts, walls[:, 1], color=AIR_COLOR, linestyle="--", label="roof side")
    wall_ax.plot(ts, walls[:, 2], color="#999999", linestyle=":", label="sides")
    flange = spec.get("flange")
    for ax, ylabel in ((size_ax, "passage size (mm)"), (wall_ax, "wall thickness (mm)")):
        ax.set_xlabel("position along the path t (0 outlet, 1 exit)")
        ax.set_ylabel(ylabel)
        ax.grid(color=GRID_COLOR, linewidth=0.5)
        ax.legend(fontsize=8)
        if flange:
            ax.axvspan(flange["hold"], flange["end"], color="#eeeeee", zorder=0)
    fig.suptitle(f"{spec['name']}: stage 3, size and walls (grey: the flange blend)", fontsize=11)
    return _save(fig, out / "03_sizes.png")


def _outline_2d(spec: Spec, t: float, **kwargs: Any) -> FloatArray:
    """section outline at t in the section plane: (side, u) coordinates relative to the section centre"""
    centre, _, side, up, _ = builder.frame_at(spec, t)
    pts = np.asarray(builder.section_pts(spec, t, **kwargs))
    return np.stack([(pts - centre) @ side, (pts - centre) @ up], axis=1)


def render_sections(spec: Spec, out: Path) -> Path:
    """Stage 4: at each position the air outline (the passage) and the outer outline (passage plus walls, blended into the flange rectangle near the blower) in the section plane; u points down, so the figure is drawn with u downward as printed"""
    fig = Figure(figsize=(11, 5.2))
    axes = fig.subplots(2, 4).ravel()
    axes[-1].axis("off")
    for ax, t in zip(axes, SECTION_TS, strict=False):
        for kwargs, color, face in (({"grow": True}, OUTER_COLOR, "#f6d3b8"), ({}, AIR_COLOR, "#bcd6ea")):
            pts = _outline_2d(spec, t, **kwargs)
            closed = np.vstack([pts, pts[:1]])
            ax.fill(closed[:, 0], closed[:, 1], facecolor=face, edgecolor=color, linewidth=1.2)
        ax.set_title(f"t = {t:.2f}", fontsize=9)
        ax.set_aspect("equal")
        ax.invert_yaxis()
        ax.tick_params(labelsize=7)
        ax.grid(color=GRID_COLOR, linewidth=0.5)
    fig.suptitle(f"{spec['name']}: stage 4, section outlines (blue air, orange outer; mm, floor down)", fontsize=11)
    fig.tight_layout()
    return _save(fig, out / "04_sections.png")


def render_stations(spec: Spec, out: Path) -> Path:
    """Stage 5: the loft passes through one outline per station (outer in orange, air in blue); the shell is the ruled surface between consecutive outlines"""
    outer_specs, air_specs = builder.station_specs(spec)
    fig = Figure(figsize=(8, 6))
    ax = fig.add_subplot(111, projection="3d")
    for specs, color in ((outer_specs, OUTER_COLOR), (air_specs, AIR_COLOR)):
        for t, kwargs in specs:
            pts = np.asarray(builder.section_pts(spec, t, **kwargs))
            closed = np.vstack([pts, pts[:1]])
            ax.plot(closed[:, 0], closed[:, 1], closed[:, 2], color=color, linewidth=0.8)
    ax.set_box_aspect(_box_aspect(outer_specs, spec))
    ax.view_init(elev=24, azim=-58)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z")
    ax.set_title(f"{spec['name']}: stage 5, {len(outer_specs)} outer and {len(air_specs)} air stations", fontsize=10)
    return _save(fig, out / "05_stations.png")


def _box_aspect(station_specs: list[tuple[float, dict[str, Any]]], spec: Spec) -> tuple[float, float, float]:
    """x : y : z extents of the outer outlines, so a 3D axis is not stretched"""
    pts = np.vstack([builder.section_pts(spec, t, **kwargs) for t, kwargs in station_specs])
    extent = pts.max(axis=0) - pts.min(axis=0)
    return float(extent[0]), float(extent[1]), float(extent[2])


def _shaded(vertices: FloatArray, faces: np.ndarray, color: str, light: FloatArray, alpha: float) -> Poly3DCollection:
    """triangles of a mesh coloured by their angle to `light` (simple Lambert shading)"""
    tris = vertices[faces]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-12)
    shade = 0.45 + 0.55 * np.abs(normals @ light)
    base = np.array(matplotlib_rgb(color))
    colors = np.clip(shade[:, None] * base[None, :], 0, 1)
    collection = Poly3DCollection(tris, facecolors=np.hstack([colors, np.full((len(tris), 1), alpha)]), linewidths=0)
    return collection


def matplotlib_rgb(color: str) -> tuple[float, float, float]:
    from matplotlib.colors import to_rgb

    return to_rgb(color)


def render_solid(spec: Spec, out: Path) -> Path:
    """Stage 6: the outer shell (left) and the air passage (right) as meshes from the direct ruled-loft mesher (exact topology), in the nozzle frame; the shell is the passage plus the walls and the flange plate at the blower"""
    shells = mesher.shells(spec)
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    fig = Figure(figsize=(11, 5))
    outer_v = shells["outer"][0] - builder.NOZ
    low, high = outer_v.min(axis=0), outer_v.max(axis=0)
    for k, (key, color, label) in enumerate((("outer", OUTER_COLOR, "outer shell"), ("air", AIR_COLOR, "air passage"))):
        vertices, faces = shells[key]
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        ax.add_collection3d(_shaded(vertices - builder.NOZ, faces, color, light, 1.0))
        ax.set_xlim(low[0], high[0])
        ax.set_ylim(low[1], high[1])
        ax.set_zlim(low[2], high[2])
        ax.set_box_aspect(tuple(float(v) for v in high - low))
        ax.view_init(elev=24, azim=-58)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z")
        ax.set_title(label, fontsize=10)
    fig.suptitle(f"{spec['name']}: stage 6, the solid", fontsize=11)
    return _save(fig, out / "06_solid.png")


STAGES: tuple[Callable[[Spec, Path], Path], ...] = (
    render_path,
    render_frames,
    render_sizes,
    render_sections,
    render_stations,
    render_solid,
)


def render_all(spec: Spec, out: Path) -> list[Path]:
    """Every stage picture of one design into `out`"""
    return [stage(spec, out) for stage in STAGES]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name", help="design name: duct/params/<name>.json")
    parser.add_argument("--out", type=Path, help="folder for the pictures (default: <design dir>/renders/builder)")
    parser.add_argument(
        "--docs",
        action="store_true",
        help="write into docs/images/builder (committed, used by docs/BUILDER_WALKTHROUGH.md)",
    )
    args = parser.parse_args(argv)
    spec = builder.load_resolved(str(ROOT / "duct" / "params" / f"{args.name}.json"))
    if args.docs:
        out = ROOT / "docs" / "images" / "builder"
    elif args.out:
        out = args.out
    else:
        from geom import paths

        out = Path(paths.design_dir(args.name, P=spec)) / "renders" / "builder"
    for path in render_all(spec, out):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
