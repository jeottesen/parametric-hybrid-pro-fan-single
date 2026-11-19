"""One picture per stage of the duct builder, for one design (needs numpy, scipy and matplotlib; no CadQuery: the shells come from the direct mesher).

    mise run render <design name> [--docs]

Stages, in the order `base_v2_cq.py` runs them: (1) the path from the blower outlet to the exit, (2) the level-floor frames along it, (4) the air and outer outline of sections, (5) the stations the loft goes through, (6) the solid. docs/BUILDER_WALKTHROUGH.md explains each. Coordinates are the nozzle frame (millimetres, z up)."""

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


FLOW_COLOR = "#2ca02c"
FLOOR_COLOR = AIR_COLOR
SIDE_COLOR = OUTER_COLOR
FRAME_TS = (0.1, 0.37, 0.63, 0.9)
LABELLED_FRAME = 1  # index into FRAME_TS: the station that gets word labels and is drawn face-on at the right
ARROW_MM = 5.0  # both arrows of a frame are drawn equally long
FRAME_FONT = 14


def _arrow(ax: Any, start: FloatArray, vector: FloatArray, color: str) -> None:
    ax.annotate(
        "",
        xy=start + vector,
        xytext=start,
        arrowprops={"arrowstyle": "-|>", "color": color, "linewidth": 3, "mutation_scale": 20},
        zorder=10,
    )


def _draw_side_view(ax: Any, spec: Spec, line: FloatArray) -> None:
    """the centre line in the (y, z) plane with a frame at each station: flow, floor-ward u and the plane of the section as a grey line"""
    ax.plot(line[:, 1], line[:, 2], color=PATH_COLOR, linewidth=2.5, zorder=1)
    for k, t in enumerate(FRAME_TS):
        centre, flow, _, up = builder.frame_at(spec, t)[:4]
        height = float(np.ptp(_outline_2d(spec, t)[:, 1]))
        c = centre[1:]
        u = up[1:] / np.linalg.norm(up[1:])
        ax.plot(
            *np.array([c - u * height / 2, c + u * height / 2]).T, color="#888888", linewidth=5, alpha=0.7, zorder=2
        )
        flow_2d = flow[1:] / np.linalg.norm(flow[1:])
        _arrow(ax, c, flow_2d * ARROW_MM, FLOW_COLOR)
        _arrow(ax, c, u * ARROW_MM, FLOOR_COLOR)
        if k == LABELLED_FRAME:
            style = {"fontsize": FRAME_FONT, "fontweight": "bold"}
            ax.annotate(
                "along\nthe flow",
                xy=c + flow_2d * ARROW_MM / 2,
                xytext=c + np.array([-6.5, 4.5]),
                color=FLOW_COLOR,
                ha="center",
                va="center",
                arrowprops={"arrowstyle": "-", "color": FLOW_COLOR, "linewidth": 1.2},
                **style,
            )
            ax.text(
                *(c + u * ARROW_MM + np.array([1.0, -0.3])),
                "toward\nthe floor",
                color=FLOOR_COLOR,
                ha="left",
                va="top",
                **style,
            )
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Side view", fontsize=FRAME_FONT + 1)
    ax.text(
        0.5,
        0.0,
        "grey line: the plane each section is drawn in",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=FRAME_FONT - 2,
    )


def _draw_face_on(ax: Any, spec: Spec) -> None:
    """the section at the labelled station seen along the flow, in its own frame: sideways to the right, floor down"""
    outline = _outline_2d(spec, FRAME_TS[LABELLED_FRAME])
    closed = np.vstack([outline, outline[:1]])
    ax.plot(closed[:, 0], -closed[:, 1], color=AIR_COLOR, linewidth=2)
    ax.fill(closed[:, 0], -closed[:, 1], color="#bcd6ea", alpha=0.5)
    length = 1.6 * ARROW_MM
    _arrow(ax, np.zeros(2), np.array([length, 0.0]), SIDE_COLOR)
    _arrow(ax, np.zeros(2), np.array([0.0, -length]), FLOOR_COLOR)
    ax.plot(0, 0, "o", markersize=26, markerfacecolor="white", markeredgecolor=FLOW_COLOR, markeredgewidth=3, zorder=11)
    ax.plot(0, 0, "o", markersize=9, color=FLOW_COLOR, zorder=12)
    reach = float(np.abs(closed).max()) * 1.15
    ax.text(length, 0.8, "sideways", color=SIDE_COLOR, fontsize=FRAME_FONT, fontweight="bold", ha="center", va="bottom")
    ax.text(
        1.0,
        -length,
        "toward the floor",
        color=FLOOR_COLOR,
        fontsize=FRAME_FONT,
        fontweight="bold",
        ha="left",
        va="center",
    )
    ax.text(
        0,
        reach,
        "flow comes toward you",
        color=FLOW_COLOR,
        fontsize=FRAME_FONT,
        fontweight="bold",
        ha="center",
        va="bottom",
    )
    ax.set_xlim(-reach, reach)
    ax.set_ylim(-reach, reach * 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Looking along the flow", fontsize=FRAME_FONT + 1)


def render_frames(spec: Spec, out: Path) -> Path:
    """Stage 2: a frame (flow, floor-ward u, side) at each station, as the builder places its sections: u is the world's down projected into the section plane, so the floor stays level along the whole path"""
    line = _frame_samples(spec)[0]
    fig = Figure(figsize=(11, 5))
    side_view, face_on = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.3, 1]})
    _draw_side_view(side_view, spec, line)
    _draw_face_on(face_on, spec)
    fig.suptitle("A frame at each point of the path", fontsize=FRAME_FONT + 3)
    return _save(fig, out / "02_frames.png")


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
