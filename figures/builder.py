"""Pictures of docs/single-duct/BUILDER_WALKTHROUGH.md: one per stage of the builder, for the best v0 duct (nozzle frame, mm, z up)"""

from typing import Any

import base_v2_cq as builder
import numpy as np
from geom import mesher
from matplotlib.axes import Axes
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # registers the 3d projection

from figures import core, style
from figures.common import FloatArray, Spec, closed, outline_2d

DESIGN = "v2_fs_t35_fl05_rect"
SECTION_TS = (0.0, 0.12, 0.25, 0.4, 0.6, 0.8, 1.0)
FRAME_TS = (0.1, 0.37, 0.63, 0.9)
LABELLED_FRAME = 1  # index into FRAME_TS: the station that gets word labels and is drawn face-on at the right
ARROW_MM = 5.0  # both arrows of a frame are drawn equally long
LIGHT = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])


def _frame_samples(spec: Spec, count: int = 200) -> FloatArray:
    """Centre line sampled at `count` positions, as the builder places its sections (lift, floor cut and roll included)"""
    return np.array([builder.frame_at(spec, t)[0] for t in np.linspace(0, 1, count)])


def _path_points(spec: Spec) -> tuple[FloatArray, FloatArray]:
    """(Bezier control points, sampled centre line): the analytic curve before the lift"""
    c0, n0, _, _ = builder._entry(spec)
    exit_ = spec["exit"]
    c3 = np.array([exit_["x_center"], exit_["y"], exit_["z_center"]])
    n3 = builder._exit_dir(spec)
    lead_in, lead_out = spec["path"]["lead_in"], spec["path"]["lead_out"]
    controls = np.array([c0, c0 + n0 * lead_in, c3 - n3 * lead_out, c3])
    curve, _ = builder._curve(spec)
    return controls, np.array([curve(t)[0] for t in np.linspace(0, 1, 200)])


def _draw_path_view(
    ax: Axes, controls: FloatArray, line: FloatArray, axes: tuple[int, int], names: tuple[str, str]
) -> None:
    i, j = axes
    ax.plot(
        controls[:, i], controls[:, j], "--o", color=style.MUTED, markersize=4, linewidth=1, label="control polygon"
    )
    ax.plot(line[:, i], line[:, j], color=style.PATH, linewidth=2, label="centre line")
    ax.plot(0, 0, marker="x", color="red", markersize=9, label="nozzle")
    ax.annotate(
        "blower outlet", controls[0, [i, j]], textcoords="offset points", xytext=(8, -6), fontsize=style.FONT_SMALL
    )
    ax.annotate("exit", controls[3, [i, j]], textcoords="offset points", xytext=(6, -12), fontsize=style.FONT_SMALL)
    ax.set_xlabel(f"{names[0]} (mm)")
    ax.set_ylabel(f"{names[1]} (mm)")
    ax.set_title(f"{names[1]} against {names[0]}")
    ax.set_aspect("equal")
    ax.grid(color=style.GRID, linewidth=0.5)


@core.figure("builder.path", "builder/01_path.png")
def path() -> Figure:
    """Stage 1, the path. Two panels side by side: the side view (z against y) and the top view (y against x), in mm.
    A thick black line is the duct's centre line from the blower outlet to the exit; a dashed grey polygon through four
    dots is the cubic Bezier's control polygon that shapes it; a red cross is the nozzle at the origin. The legend sits
    in the side view; "blower outlet" and "exit" mark the two ends. Look at how the curve leaves the outlet along the
    outlet normal and arrives at the exit along the aim direction."""
    spec = core.use_design(DESIGN)
    controls, line = _path_points(spec)
    fig = style.new_figure(4.4)
    side, top = fig.subplots(1, 2)
    _draw_path_view(side, controls, line, (1, 2), ("y", "z"))
    _draw_path_view(top, controls, line, (0, 1), ("x", "y"))
    side.legend(loc="upper left")
    fig.suptitle("Stage 1: the path")
    fig.tight_layout()
    return fig


def _arrow(ax: Axes, start: FloatArray, vector: FloatArray, color: str) -> None:
    ax.annotate(
        "",
        xy=start + vector,
        xytext=start,
        arrowprops={"arrowstyle": "-|>", "color": color, "linewidth": 3, "mutation_scale": 20},
        zorder=10,
    )


def _frame_labels(ax: Axes, c: FloatArray, flow_2d: FloatArray, u: FloatArray) -> None:
    style_kw = {"fontsize": style.FONT_LABEL, "fontweight": "bold"}
    ax.annotate(
        "along\nthe flow",
        xy=c + flow_2d * ARROW_MM / 2,
        xytext=c + np.array([-6.5, 4.5]),
        color=style.FLOW,
        ha="center",
        va="center",
        arrowprops={"arrowstyle": "-", "color": style.FLOW, "linewidth": 1.2},
        **style_kw,
    )
    ax.text(
        *(c + u * ARROW_MM + np.array([1.0, -0.3])),
        "toward\nthe floor",
        color=style.FLOOR,
        ha="left",
        va="top",
        **style_kw,
    )


def _draw_side_view(ax: Axes, spec: Spec, line: FloatArray) -> None:
    """The centre line in the (y, z) plane with a frame at each station: flow, floor-ward u and the section plane as a grey line"""
    ax.plot(line[:, 1], line[:, 2], color=style.PATH, linewidth=2.5, zorder=1)
    for k, t in enumerate(FRAME_TS):
        centre, flow, _, up = builder.frame_at(spec, t)[:4]
        height = float(np.ptp(outline_2d(spec, t)[:, 1]))
        c = centre[1:]
        u = up[1:] / np.linalg.norm(up[1:])
        plane = np.array([c - u * height / 2, c + u * height / 2])
        ax.plot(*plane.T, color=style.MUTED, linewidth=5, alpha=0.7, zorder=2)
        flow_2d = flow[1:] / np.linalg.norm(flow[1:])
        _arrow(ax, c, flow_2d * ARROW_MM, style.FLOW)
        _arrow(ax, c, u * ARROW_MM, style.FLOOR)
        if k == LABELLED_FRAME:
            _frame_labels(ax, c, flow_2d, u)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Side view")
    ax.text(
        0.5,
        0.0,
        "grey line: the plane each section is drawn in",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=style.FONT_SMALL,
    )


def _draw_face_on(ax: Axes, spec: Spec) -> None:
    """The section at the labelled station seen along the flow, in its own frame: sideways to the right, floor down"""
    outline = closed(outline_2d(spec, FRAME_TS[LABELLED_FRAME]))
    ax.plot(outline[:, 0], -outline[:, 1], color=style.AIR, linewidth=2)
    ax.fill(outline[:, 0], -outline[:, 1], color=style.AIR_FILL, alpha=0.5)
    length = 1.6 * ARROW_MM
    _arrow(ax, np.zeros(2), np.array([length, 0.0]), style.SIDEWAYS)
    _arrow(ax, np.zeros(2), np.array([0.0, -length]), style.FLOOR)
    ax.plot(0, 0, "o", markersize=26, markerfacecolor="white", markeredgecolor=style.FLOW, markeredgewidth=3, zorder=11)
    ax.plot(0, 0, "o", markersize=9, color=style.FLOW, zorder=12)
    reach = float(np.abs(outline).max()) * 1.15
    word = {"fontsize": style.FONT_LABEL, "fontweight": "bold"}
    ax.text(length, 0.8, "sideways", color=style.SIDEWAYS, ha="center", va="bottom", **word)
    ax.text(1.0, -length, "toward the floor", color=style.FLOOR, ha="left", va="center", **word)
    ax.text(0, reach, "flow comes toward you", color=style.FLOW, ha="center", va="bottom", **word)
    ax.set_xlim(-reach, reach)
    ax.set_ylim(-reach, reach * 1.2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("Looking along the flow")


@core.figure("builder.frames", "builder/02_frames.png")
def frames() -> Figure:
    """Stage 2, the frames: a flat two-panel diagram. Left, the side view: the black centre line with a grey bar at four
    stations (the plane of the section there) and at each a green arrow along the flow and a blue arrow toward the floor,
    drawn at right angles; the second station is labelled in words. Right, the section of that station seen along the
    flow: a blue outline with a green dot (the flow comes toward you), an orange arrow "sideways" to the right and a blue
    arrow "toward the floor" downward. Look at the floor arrow staying vertical along the whole path."""
    spec = core.use_design(DESIGN)
    fig = style.new_figure(4.6)
    side_view, face_on = fig.subplots(1, 2, gridspec_kw={"width_ratios": [1.3, 1]})
    _draw_side_view(side_view, spec, _frame_samples(spec))
    _draw_face_on(face_on, spec)
    fig.suptitle("A frame at each point of the path")
    return fig


@core.figure("builder.sections", "builder/04_sections.png")
def sections() -> Figure:
    """Stage 4, section outlines: seven small panels (t = 0 to 1 along the path, an eighth cell is empty) on one common
    scale in mm with the floor down. Each shows the air outline (blue) inside the outer outline (orange, the passage plus
    the walls, blended into the wide flange rectangle near the blower). The first panel is a wide rounded rectangle; the
    shapes shrink and flatten toward a small flat slot at t = 1. Look at how much smaller the last panels are."""
    spec = core.use_design(DESIGN)
    fig = style.new_figure(5.4)
    axes = fig.subplots(2, 4, sharex=True, sharey=True).ravel()
    axes[-1].axis("off")
    for ax, t in zip(axes, SECTION_TS, strict=False):
        for kwargs, color, face in (({"grow": True}, style.OUTER, style.OUTER_FILL), ({}, style.AIR, style.AIR_FILL)):
            points = closed(outline_2d(spec, t, **kwargs))
            ax.fill(points[:, 0], points[:, 1], facecolor=face, edgecolor=color, linewidth=1.2)
        ax.set_title(f"t = {t:.2f}")
        ax.set_aspect("equal")
        ax.grid(color=style.GRID, linewidth=0.5)
    axes[0].invert_yaxis()  # the axes share y, so this flips them all: floor down
    fig.suptitle("Stage 4: section outlines (blue air, orange outer; mm, floor down)")
    fig.tight_layout()
    return fig


@core.figure("builder.stations", "builder/05_stations.png")
def stations() -> Figure:
    """Stage 5, stations: a 3D wire drawing (axes x, y, z in mm, equal scale) of the section outline at every station the
    loft goes through, outer outlines in orange and air outlines in blue, stacked along the duct from the wide flat flange
    at the blower to the small mouth. Look at the rings following the path's bend; the shell is the ruled surface between
    neighbouring rings."""
    spec = core.use_design(DESIGN)
    outer_specs, air_specs = builder.station_specs(spec)
    fig = style.new_figure(6.0)
    ax = fig.add_subplot(111, projection="3d")
    for specs, color in ((outer_specs, style.OUTER), (air_specs, style.AIR)):
        for t, kwargs in specs:
            ring = closed(np.asarray(builder.section_pts(spec, t, **kwargs)))
            ax.plot(ring[:, 0], ring[:, 1], ring[:, 2], color=color, linewidth=0.8)
    ax.set_box_aspect(_box_aspect(outer_specs, spec))
    ax.view_init(elev=24, azim=-58)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z")
    ax.set_title(f"Stage 5: {len(outer_specs)} outer and {len(air_specs)} air stations")
    return fig


def _box_aspect(station_specs: list[tuple[float, dict[str, Any]]], spec: Spec) -> tuple[float, float, float]:
    """x : y : z extents of the outer outlines, so a 3D axis is not stretched"""
    points = np.vstack([builder.section_pts(spec, t, **kwargs) for t, kwargs in station_specs])
    extent = points.max(axis=0) - points.min(axis=0)
    return float(extent[0]), float(extent[1]), float(extent[2])


def _shaded(vertices: FloatArray, faces: np.ndarray, color: str) -> Poly3DCollection:
    """Triangles of a mesh coloured by their angle to `LIGHT` (simple Lambert shading)"""
    from matplotlib.colors import to_rgb

    tris = vertices[faces]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-12)
    shade = 0.45 + 0.55 * np.abs(normals @ LIGHT)
    colors = np.clip(shade[:, None] * np.array(to_rgb(color))[None, :], 0, 1)
    return Poly3DCollection(tris, facecolors=np.hstack([colors, np.ones((len(tris), 1))]), linewidths=0)


@core.figure("builder.solid", "builder/06_solid.png")
def solid() -> Figure:
    """Stage 6, the solid: two shaded 3D renders side by side on the same axes limits (x, y, z in mm). Left, the outer
    shell in orange, the passage plus the walls and the flange plate at the blower; right, the air passage in blue, the
    space the air flows through. Meshes come from the direct ruled-loft mesher. Look at the passage being the shell's
    inside without the plate."""
    spec = core.use_design(DESIGN)
    shells = mesher.shells(spec)
    fig = style.new_figure(4.6)
    outer = shells["outer"][0] - builder.NOZ
    low, high = outer.min(axis=0), outer.max(axis=0)
    for k, (key, color, label) in enumerate((("outer", style.OUTER, "outer shell"), ("air", style.AIR, "air passage"))):
        vertices, faces = shells[key]
        ax = fig.add_subplot(1, 2, k + 1, projection="3d")
        ax.add_collection3d(_shaded(vertices - builder.NOZ, faces, color))
        ax.set_xlim(low[0], high[0])
        ax.set_ylim(low[1], high[1])
        ax.set_zlim(low[2], high[2])
        ax.set_box_aspect(tuple(float(v) for v in high - low))
        ax.view_init(elev=24, azim=-58)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z")
        ax.set_title(label)
    fig.suptitle("Stage 6: the solid")
    return fig
