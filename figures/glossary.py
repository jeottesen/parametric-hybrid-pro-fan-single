"""Pictures of docs/GLOSSARY.md: the parts of the printhead and of the duct, named on the real geometry of the best v0 duct (nozzle frame, mm, origin at the nozzle tip, z up)"""

import base_v2_cq as builder
import blower
import numpy as np
import trimesh
from geom import mesher
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import proj3d
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from mpl_toolkits.mplot3d.axes3d import Axes3D
from scipy.spatial import cKDTree

from designs import DESIGNS, load_parts
from figures import core, style
from figures.common import FloatArray, Spec, outline_2d

DESIGN = "v2_fs_t35_fl05_rect"
LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
COLORS = {
    "nozzle": "#c0392b",
    "heater block": "#e6b800",
    "heat break": "#7f7f7f",
    "heatsink": "#9aa5b1",
    "blower": "#4c78a8",
    "mount base": "#c9b28a",
    "duct": style.OUTER,
}
STOCK_DESIGN = "stock_owner7_s0"
BASE_STL = "data/alt/split/base_stock.stl"
HOT_END_STEP = "data/e3d_v6_grabcad.step"
VIEW = (
    18,
    60,
)  # elevation, azimuth of the 3D pictures: from the fan side, so the duct and the blower are in front of the hot end


def _to_nozzle_frame(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    shifted = mesh.copy()
    shifted.vertices = shifted.vertices - builder.NOZ
    return shifted


def assembly_meshes(spec: Spec) -> dict[str, trimesh.Trimesh]:
    """the printhead parts around the duct and the duct itself, by name, in the nozzle frame"""
    core.use_file(HOT_END_STEP)
    parts = load_parts(dict(DESIGNS[STOCK_DESIGN]))
    heat_break, heater_block, heatsink, nozzle = parts["v6"]
    base = trimesh.load(str(core.use_file(BASE_STL)))
    outer_vertices, outer_faces = mesher.shells(spec)["outer"]
    duct = trimesh.Trimesh(outer_vertices, outer_faces, process=False)
    meshes = {
        "nozzle": nozzle,
        "heater block": heater_block,
        "heat break": heat_break,
        "heatsink": heatsink,
        "blower": parts["fan"],
        "mount base": base,
        "duct": duct,
    }
    return {name: _to_nozzle_frame(mesh) for name, mesh in meshes.items()}


def _collection(meshes: dict[str, trimesh.Trimesh], colors: dict[str, str]) -> Poly3DCollection:
    """one collection for all parts, so the faces are depth-sorted together (separate collections are sorted as whole objects and overlap wrongly)"""
    triangles, face_colors = [], []
    for name, mesh in meshes.items():
        triangles.append(mesh.vertices[mesh.faces])
        shade = np.clip(0.45 + 0.55 * np.abs(mesh.face_normals @ LIGHT), 0.25, 1.0)
        face_colors.append(np.array(to_rgb(colors[name]))[None, :] * shade[:, None])
    return Poly3DCollection(np.concatenate(triangles), facecolors=np.concatenate(face_colors), linewidths=0)


def _set_scene(ax: Axes3D, low: FloatArray, high: FloatArray, show_axes: bool = True) -> None:
    ax.set_xlim(low[0], high[0])
    ax.set_ylim(low[1], high[1])
    ax.set_zlim(low[2], high[2])
    ax.set_box_aspect(tuple(float(v) for v in high - low))
    ax.view_init(elev=VIEW[0], azim=VIEW[1])
    if show_axes:
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z")
    else:
        ax.set_axis_off()


def _label(ax: Axes3D, point: FloatArray, text: str, offset: tuple[float, float]) -> None:
    """text with an arrow to a 3D point, the text placed `offset` points away from the point's place on the picture"""
    x2, y2, _ = proj3d.proj_transform(point[0], point[1], point[2], ax.get_proj())
    ax.annotate(
        text,
        xy=(x2, y2),
        xytext=offset,
        textcoords="offset points",
        fontsize=style.FONT_SMALL,
        ha="center",
        arrowprops={"arrowstyle": "->", "color": "#333333", "linewidth": 0.9},
        bbox={"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "#999999", "alpha": 0.9},
    )


def _centre(mesh: trimesh.Trimesh) -> FloatArray:
    return np.asarray(mesh.vertices.mean(axis=0))


def _fan_point(local: tuple[float, float, float]) -> FloatArray:
    """a point given in the fan's own frame, in the nozzle frame"""
    rotation, translation = builder.fan_pose()
    return rotation @ np.array(local) + translation - builder.NOZ


def _visible_anchor(mesh: trimesh.Trimesh, others: list[trimesh.Trimesh], clearance: float = 2.0) -> FloatArray:
    """a vertex of `mesh` that faces the camera and is not hidden right next to another part: where an arrow to the part can end"""
    elev, azim = np.radians(VIEW[0]), np.radians(VIEW[1])
    towards_camera = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    other_vertices = np.vstack([m.vertices for m in others])
    far_enough = cKDTree(other_vertices).query(mesh.vertices)[0] > clearance
    candidates = np.where(far_enough)[0] if far_enough.any() else np.arange(len(mesh.vertices))
    return np.asarray(mesh.vertices[candidates[np.argmax(mesh.vertices[candidates] @ towards_camera)]])


def _spout_end_outline() -> FloatArray:
    """the rectangle where the blower's spout ends and the duct begins (fan frame y = -20), closed, in the nozzle frame"""
    x_lo, x_hi = blower.SPOUT_X_LO, blower.spout_x_hi(blower.SPOUT_END_Y)
    corners = [(x_lo, -20.0, 1.2), (x_hi, -20.0, 1.2), (x_hi, -20.0, 18.8), (x_lo, -20.0, 18.8), (x_lo, -20.0, 1.2)]
    return np.array([_fan_point(c) for c in corners])


@core.figure("glossary.assembly", "glossary/g1_assembly.png")
def assembly() -> Figure:
    """The printhead around the duct: a shaded 3D view (x, y, z in mm, nozzle tip at the origin) from the fan side.
    Parts are coloured and each is named by a callout with an arrow: red nozzle at the origin, yellow heater block, grey
    heat sink above it, blue blower, tan mount base, orange duct under the blower. A black rectangle marks where the
    blower's spout ends and the duct begins (the duct entry). Needs data/alt/split/base_stock.stl and
    data/e3d_v6_grabcad.step (owner's local third-party files, data/NOTES.md); fails with their name when missing."""
    spec = core.use_design(DESIGN)
    meshes = assembly_meshes(spec)
    fig = style.new_figure(7.0)
    ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False  # the outline is drawn on top of the parts
    ax.add_collection3d(_collection(meshes, COLORS))
    everything = np.vstack([m.vertices for m in meshes.values()])
    _set_scene(ax, everything.min(axis=0), everything.max(axis=0))
    outline = _spout_end_outline()
    ax.plot(outline[:, 0], outline[:, 1], outline[:, 2], color="black", linewidth=2.5, zorder=10)
    offsets = {
        "nozzle": (-90, -50),
        "heater block": (-120, 20),
        "heatsink": (-110, 90),
        "blower": (40, 150),
        "mount base": (110, 90),
        "duct": (60, -110),
    }
    for name, offset in offsets.items():
        others = [m for n, m in meshes.items() if n != name]
        point = np.zeros(3) if name == "nozzle" else _visible_anchor(meshes[name], others)
        _label(ax, point, "nozzle (tip at the origin)" if name == "nozzle" else name, offset)
    _label(ax, outline[2], "spout end = duct entry (black)", (100, 60))
    fig.suptitle("The printhead around the duct (nozzle frame, mm)")
    return fig


def _ring(ax: Axes3D, spec: Spec, t: float, color: str, width: float, **kwargs: bool | float) -> FloatArray:
    """draw the section outline at t as a closed 3D line; returns its points"""
    points = np.asarray(builder.section_pts(spec, t, **kwargs))
    closed = np.vstack([points, points[:1]])
    ax.plot(closed[:, 0], closed[:, 1], closed[:, 2], color=color, linewidth=width, zorder=10)
    return points


def _shell_axes(
    fig: Figure, position: int, mesh_vertices: FloatArray, faces: np.ndarray, color: str, title: str
) -> Axes3D:
    """a 3D axes holding one shell, drawn opaque and shaded, limits from `mesh_vertices` (all in the nozzle frame)"""
    ax = fig.add_subplot(1, 2, position, projection="3d")
    ax.computed_zorder = False
    mesh = trimesh.Trimesh(mesh_vertices, faces, process=False)
    ax.add_collection3d(_collection({"shell": mesh}, {"shell": color}))
    _set_scene(ax, mesh_vertices.min(axis=0), mesh_vertices.max(axis=0), show_axes=False)
    ax.set_title(title)
    return ax


@core.figure("glossary.duct_parts", "glossary/g2_duct_parts.png")
def duct_parts() -> Figure:
    """The duct's parts: two shaded 3D renders side by side without axes. Left, the outer shell (light orange) with three
    rings drawn on it: green at the entry end and at the end of the flange blend, blue at the exit, and callouts naming the
    flange (the plate on the base), the wall and the exit (mouth). Right, the air passage (blue) with a black ring at its
    entry (where it meets the spout) and an orange ring at its mouth (where the air leaves)."""
    spec = core.use_design(DESIGN)
    shells = mesher.shells(spec)
    fig = style.new_figure(4.6)
    outer_v, outer_f = shells["outer"]
    air_v, air_f = shells["air"]
    outer_v, air_v = outer_v - builder.NOZ, air_v - builder.NOZ
    outer_ax = _shell_axes(fig, 1, outer_v, outer_f, "#e8a46f", "outer shell")
    has_flange = (
        spec.get("exterior", {}).get("mode", "flange") != "offset"
    )  # the offset exterior is the passage grown by the wall: no plate on the base
    start = _ring(outer_ax, spec, 0.0, "#1b7837", 3.0, grow=True)
    if has_flange:
        _ring(outer_ax, spec, spec["flange"]["end"], "#1b7837", 3.0, grow=True)
    exit_ring = _ring(outer_ax, spec, 1.0, "#2166ac", 3.0, grow=True)
    middle = np.asarray(builder.section_pts(spec, 0.55, grow=True))
    elev, azim = np.radians(VIEW[0]), np.radians(VIEW[1])
    towards_camera = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    entry_label = "flange (the plate on the base)" if has_flange else "entry end of the wall (no flange plate)"
    _label(outer_ax, start[np.argmax(start @ towards_camera)], entry_label, (-110, 85))
    _label(outer_ax, middle[np.argmin(middle[:, 2])], "wall (the shell around the passage)", (80, -90))
    _label(outer_ax, exit_ring[np.argmax(exit_ring @ towards_camera)], "exit (mouth)", (-100, -50))
    air_ax = _shell_axes(fig, 2, air_v, air_f, "#4c78a8", "air passage (what the air flows through)")
    entry = _ring(air_ax, spec, 0.0, "black", 3.0)
    mouth = _ring(air_ax, spec, 1.0, "#d95f02", 3.0)
    _label(air_ax, entry[np.argmax(entry @ towards_camera)], "entry (meets the spout)", (-110, 85))
    _label(air_ax, mouth[np.argmax(mouth @ towards_camera)], "mouth (air leaves here)", (-100, -50))
    fig.suptitle("The duct's parts")
    return fig


@core.figure("glossary.section", "glossary/g3_section.png")
def section() -> Figure:
    """One section cut across the duct at t = 0.4, in mm with the floor down: a blue air outline inside an orange outer
    outline, callouts for the floor wall and roof wall thickness (with mm values), the air outline, the outer outline and
    the section centre (a black cross, on the path), and two arrows: green "side" and blue "u (toward the floor)"."""
    t = 0.4
    spec = core.use_design(DESIGN)
    outer = outline_2d(spec, t, grow=True)
    air = outline_2d(spec, t)
    floor_wall, roof_wall, side_wall = builder.walls_at(spec, t)
    fig = style.new_figure(5.6)
    ax = fig.add_subplot(111)
    for pts, face, edge in ((outer, "#f6d3b8", "#d95f02"), (air, "#bcd6ea", "#1f77b4")):
        closed = np.vstack([pts, pts[:1]])
        ax.fill(closed[:, 0], closed[:, 1], facecolor=face, edgecolor=edge, linewidth=1.5)
    bottom, top = air[:, 1].max(), air[:, 1].min()
    ax.plot([0, 0], [bottom, bottom + floor_wall], color="black", linewidth=2.5)
    arrow = {"arrowstyle": "->", "color": "#333333", "linewidth": 0.9}
    box = {"boxstyle": "round,pad=0.2", "facecolor": "white", "edgecolor": "#999999"}
    ax.annotate(
        f"floor wall, {floor_wall:.2f} mm",
        (0, bottom + floor_wall / 2),
        (8, bottom + 5.5),
        arrowprops=arrow,
        bbox=box,
        fontsize=style.FONT_SMALL,
    )
    ax.annotate(
        f"roof wall, {roof_wall:.2f} mm",
        (0, top - roof_wall / 2),
        (6, top - 5),
        arrowprops=arrow,
        bbox=box,
        fontsize=style.FONT_SMALL,
    )
    ax.annotate(
        "air outline: the passage",
        (air[:, 0].max() - 2, 0),
        (air[:, 0].max() + 3, -4),
        arrowprops=arrow,
        bbox=box,
        fontsize=style.FONT_SMALL,
    )
    ax.annotate(
        "outer outline",
        (outer[:, 0].max(), 3.5),
        (outer[:, 0].max() + 3, 5),
        arrowprops=arrow,
        bbox=box,
        fontsize=style.FONT_SMALL,
    )
    ax.plot(0, 0, "k+", markersize=12)
    ax.annotate(
        "section centre (on the path)", (0, 0), (-16, -2.2), arrowprops=arrow, bbox=box, fontsize=style.FONT_SMALL
    )
    ax.annotate(
        "",
        (-air[:, 0].max() * 0.9, 0),
        (-air[:, 0].max() * 0.9 + 8, 0),
        arrowprops={"arrowstyle": "<-", "color": "#2ca02c", "linewidth": 2},
    )
    ax.text(-air[:, 0].max() * 0.9 + 1, 0.4, "side", color="#2ca02c", fontsize=style.FONT_SMALL, va="top")
    ax.annotate(
        "",
        (air[:, 0].min() * 0.5, bottom * 0.2),
        (air[:, 0].min() * 0.5, bottom * 0.2 + 4.5),
        arrowprops={"arrowstyle": "<-", "color": "#1f77b4", "linewidth": 2},
    )
    ax.text(
        air[:, 0].min() * 0.5 + 0.6,
        bottom * 0.2 + 3.5,
        "u (toward the floor)",
        color="#1f77b4",
        fontsize=style.FONT_SMALL,
    )
    ax.set_aspect("equal")
    ax.invert_yaxis()
    ax.set_xlabel("side (mm)")
    ax.set_ylabel("u (mm), floor down")
    ax.grid(color="#dddddd", linewidth=0.5)
    ax.set_title(f"A section at t = {t}, cut across the duct")
    return fig


@core.figure("glossary.loft", "glossary/g4_loft.png")
def loft() -> Figure:
    """A loft: a shaded 3D view without axes of three consecutive stations (black outline loops) joined by tan ruled
    strips, each strip a ring of straight facets between two stations. Callouts name the three stations and one strip."""
    spec = core.use_design(DESIGN)
    outer_specs, _ = builder.station_specs(spec)
    first = 6
    rings = [np.asarray(builder.section_pts(spec, t, **kw)) for t, kw in outer_specs[first : first + 3]]
    fig = style.new_figure(6.0)
    ax = fig.add_subplot(111, projection="3d")
    ax.computed_zorder = False
    for lower, upper in zip(rings[:-1], rings[1:], strict=True):
        n = len(lower)
        quads = [[lower[i], lower[(i + 1) % n], upper[(i + 1) % n], upper[i]] for i in range(n)]
        shade = [
            0.55
            + 0.4
            * abs(np.cross(q[1] - q[0], q[3] - q[0]) @ LIGHT)
            / max(np.linalg.norm(np.cross(q[1] - q[0], q[3] - q[0])), 1e-9)
            for q in quads
        ]
        colors = [np.array(to_rgb("#e8a46f")) * v for v in shade]
        ax.add_collection3d(
            Poly3DCollection(quads, facecolors=colors, edgecolors="#aa6a30", linewidths=0.3, alpha=0.95)
        )
    for ring in rings:
        closed = np.vstack([ring, ring[:1]])
        ax.plot(closed[:, 0], closed[:, 1], closed[:, 2], color="black", linewidth=2.2, zorder=10)
    points = np.vstack(rings)
    _set_scene(ax, points.min(axis=0), points.max(axis=0), show_axes=False)
    elev, azim = np.radians(VIEW[0]), np.radians(VIEW[1])
    towards_camera = np.array([np.cos(elev) * np.cos(azim), np.cos(elev) * np.sin(azim), np.sin(elev)])
    picks = (np.argmin, np.argmax, np.argmax)  # a different vertex of each ring, so the arrows do not run together
    columns = (0, 2, 0)
    for k, (ring, offset) in enumerate(zip(rings, ((-110, 60), (0, 95), (110, 40)), strict=True)):
        _label(ax, ring[picks[k](ring[:, columns[k]])], "station", offset)
    mid = (rings[0] + rings[1]) / 2
    _label(ax, mid[np.argmax(mid @ towards_camera)], "ruled strip between two stations: straight facets", (0, -110))
    fig.suptitle("A loft is the strips between consecutive stations", y=1.0)
    return fig
