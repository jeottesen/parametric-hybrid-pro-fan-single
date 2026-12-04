"""Pictures of docs/single-duct/FINDINGS_0.1.0.md: the airflow of three ducts, which way the mouth can face, and which paths fold.

The airflow pictures read stored simulation results from the artifact root (they are never re-run here); the aim
pictures come from the builder and from an aim scan that `duct/mouth_study.py angles` stores in the artifact root."""

import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import base_v2_cq as builder
import mount_base
import mouth_study
import numpy as np
import trimesh
from geom import paths as design_paths
from geom import printframe as print_frame
from matplotlib.axes import Axes
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon, Rectangle
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.spatial import ConvexHull

from figures import core, style
from figures.common import FloatArray, Spec

# ---------------------------------------------------------------- airflow of three ducts

V0_DESIGN = "v2_fs_t35_fl05_rect"
RUN_NAME = "cone12_f2_gpu_t060"  # one simulation setup for all three ducts: GPU, 0.5 mm grid, cone scenario, 0.06 s
SPEED_SCALE = 75.0  # m/s per lattice unit (sim/post_v2.py)
HALF_WIDTH_MM = 28.0
Z_RANGE_MM = (-14.0, 14.0)  # above the usual bed plane
BAND_HEIGHT_MM = 0.75  # the middle of the cooling band, above the cone's top disc
V_MAX_MS = 8.0
SOLID_GREY = "0.55"


@dataclass(frozen=True)
class Run:
    """One stored run: its speed field in m/s (NaN inside solids) and the grid it lives on"""

    label: str
    speed: FloatArray
    dx: float
    origin: FloatArray
    nozzle: FloatArray
    bed_flat: float

    def axis(self, k: int) -> FloatArray:
        """Cell-centre coordinates along axis `k` (assembly frame, mm)"""
        return self.origin[k] + (np.arange(self.speed.shape[k]) + 0.5) * self.dx

    def index(self, value: float, k: int) -> int:
        """Index of the cell of axis `k` that holds `value`"""
        return int(np.clip(round((value - self.origin[k]) / self.dx - 0.5), 0, self.speed.shape[k] - 1))


def _stored_runs() -> list[tuple[str, Path]]:
    """(label, run folder) of the v0 duct, the stock duct and the semicircular duct in the artifact root"""
    spec = core.use_design(V0_DESIGN)
    root = Path(design_paths.OUT)
    return [
        ("the v0 duct", Path(design_paths.design_dir(V0_DESIGN, create=False, P=spec)) / "sim" / RUN_NAME),
        ("the stock duct", root / "assemblies" / "stock_owner7_s0" / RUN_NAME),
        ("the semicircular duct", root / "assemblies" / "bbdual_owner7_s0" / RUN_NAME),
    ]


def _load_run(label: str, folder: Path) -> Run:
    meta = json.loads(core.use_file(folder / "res.json").read_text())
    fields = np.load(core.use_file(folder / "res_res.npz"))
    speed = np.sqrt(fields["ux"] ** 2 + fields["uy"] ** 2 + fields["uz"] ** 2) * SPEED_SCALE
    speed[fields["solid"]] = np.nan
    return Run(
        label,
        speed,
        float(meta["dx"]),
        np.array(meta["origin"], float),
        np.array(meta["nozzles"][0], float),
        float(meta["bed_z_flat"]),
    )


def _vertical_plane(run: Run, along: int) -> FloatArray:
    """Speed in the plane through the nozzle axis that varies along axis `along` (0 = X, 1 = Y) and Z, cut to the picture"""
    fixed = 1 - along
    i_fixed = run.index(run.nozzle[fixed], fixed)
    plane = run.speed[i_fixed, :, :] if fixed == 0 else run.speed[:, i_fixed, :]
    a = run.axis(along) - run.nozzle[along]
    z = run.axis(2) - run.bed_flat
    rows = np.where(np.abs(a) <= HALF_WIDTH_MM)[0]
    cols = np.where((z >= Z_RANGE_MM[0]) & (z <= Z_RANGE_MM[1]))[0]
    return plane[np.ix_(rows, cols)]


def _bed_level(run: Run) -> FloatArray:
    """Speed in the horizontal plane `BAND_HEIGHT_MM` above the cone's top disc, cut to the picture"""
    k = run.index(run.bed_flat + BAND_HEIGHT_MM, 2)
    x = run.axis(0) - run.nozzle[0]
    y = run.axis(1) - run.nozzle[1]
    rows = np.where(np.abs(x) <= HALF_WIDTH_MM)[0]
    cols = np.where(np.abs(y) <= HALF_WIDTH_MM)[0]
    return run.speed[np.ix_(rows, cols, [k])][:, :, 0]


def _speed_row(
    extract: Callable[[Run], FloatArray],
    extent: tuple[float, float, float, float],
    labels: tuple[str, str],
    height: float,
) -> Figure:
    """One row of speed maps, one panel per stored run, sharing the colour scale and the axes (nozzle frame, mm)"""
    runs = [_load_run(label, folder) for label, folder in _stored_runs()]
    fig = style.new_figure(height)
    fig.set_layout_engine("constrained")
    axes = fig.subplots(1, len(runs), sharey=True)
    cmap = matplotlib_cmap()
    image = None
    for ax, run in zip(axes, runs, strict=True):
        image = ax.imshow(
            extract(run).T, origin="lower", extent=extent, cmap=cmap, vmin=0, vmax=V_MAX_MS, aspect="equal"
        )
        ax.plot([0], [0], "w+", markersize=10)
        ax.set_title(run.label)
        ax.set_xlabel(labels[0])
    axes[0].set_ylabel(labels[1])
    fig.colorbar(image, ax=list(axes), label="speed (m/s), solids grey", shrink=0.85)
    return fig


def matplotlib_cmap():
    """Viridis with grey for the solids (NaN)"""
    from matplotlib import colormaps

    cmap = colormaps["viridis"].copy()
    cmap.set_bad(SOLID_GREY)
    return cmap


@core.figure("findings.plane_yz", "airflow/01_plane_yz_nozzle.png")
def plane_yz() -> Figure:
    """Air speed in a vertical section through the nozzle axis, along the Y axis, for three ducts side by side (the v0
    duct, the stock duct, the semicircular duct): the blower side on one end, the mouth on the other, the nozzle as a
    white cross at the origin with the cone below it. Colour is speed on one shared scale, viridis 0 to 8 m/s (yellow
    fast), solids grey. Look at where the bright jet from the mouth goes: under the nozzle tip or past it."""
    fig = _speed_row(
        lambda run: _vertical_plane(run, 1),
        (-HALF_WIDTH_MM, HALF_WIDTH_MM, *Z_RANGE_MM),
        ("y (mm)", "z (mm)"),
        2.6,
    )
    fig.suptitle("Speed in the side section through the nozzle")
    return fig


@core.figure("findings.plane_xz", "airflow/02_plane_xz_nozzle.png")
def plane_xz() -> Figure:
    """Air speed in a vertical section through the nozzle axis, across the printhead (along X), for three ducts side by
    side (the v0 duct, the stock duct, the semicircular duct), same colour scale and axes as the side section: viridis
    0 to 8 m/s (yellow fast), solids grey, nozzle as a white cross at the origin. Look at the two sides of the nozzle
    tip: how many of the three ducts have fast air on both."""
    fig = _speed_row(
        lambda run: _vertical_plane(run, 0),
        (-HALF_WIDTH_MM, HALF_WIDTH_MM, *Z_RANGE_MM),
        ("x (mm)", "z (mm)"),
        2.6,
    )
    fig.suptitle("Speed in the section across the printhead")
    return fig


@core.figure("findings.bed_level", "airflow/03_bed_level_speed.png")
def bed_level() -> Figure:
    """Air speed seen from above in the horizontal plane 0.75 mm above the cone's top disc (the cooling band), 56 by
    56 mm around the nozzle (white cross), for three ducts side by side (the v0 duct, the stock duct, the semicircular
    duct): viridis 0 to 8 m/s (yellow fast), solids grey. Look at where the bright air lands around the nozzle: one
    patch with a tail, a strip behind, or an arch."""
    fig = _speed_row(
        _bed_level,
        (-HALF_WIDTH_MM, HALF_WIDTH_MM, -HALF_WIDTH_MM, HALF_WIDTH_MM),
        ("x (mm)", "y (mm)"),
        3.3,
    )
    fig.suptitle("Speed just above the bed, seen from above")
    return fig


# ---------------------------------------------------------------- the v0 part, from several sides

BASE_COLOUR = "#c9b48a"  # the mounting base: tan, as in the earlier part renders
DUCT_COLOUR = style.OUTER  # the duct: orange
LIGHT_DIRECTION = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
MIN_SHADE = 0.3  # the darkest a face may be, so that faces turned away from the light stay visible
# (title, elevation, azimuth in degrees) of matplotlib's camera; the print frame is x = across, y = along, z = height
PART_VIEWS = (
    ("from the duct end", 15, 90),
    ("from the mount end", 15, -90),
    ("from the side", 10, 0),
    ("from above", 90, -90),
    ("from below", -90, -90),
    ("three-quarter view", 25, 55),
)


def _print_frame_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    """`mesh` (assembly frame) moved into the print frame: the mounting base lies on the bed"""
    matrix, offset = print_frame.assembly_to_print(*builder.fan_pose())
    return trimesh.Trimesh(mesh.vertices @ matrix.T + offset, mesh.faces, process=False)


def _add_mesh(ax: Axes3D, mesh: trimesh.Trimesh, colour: str) -> None:
    """Draw `mesh` as flat-shaded faces lit from one side"""
    shade = np.clip(0.5 + 0.5 * (mesh.face_normals @ LIGHT_DIRECTION), MIN_SHADE, 1.0)
    rgb = np.array(to_rgb(colour))
    ax.add_collection3d(
        Poly3DCollection(
            mesh.vertices[mesh.faces], facecolors=rgb * shade[:, None], edgecolors="none", antialiased=False
        )
    )


@core.figure("findings.part_views", "findings/part_views.png")
def part_views() -> Figure:
    """The complete v0 part as printed (the duct joined to its mounting base), standing in the print frame with the base
    on the bed, in six views of two rows: from the duct end, from the mount end, from the side, from above, from below and
    one three-quarter view. The duct is orange and the base tan; there are no axes. Look at how the duct sits at the end
    of the base and how it reaches down and forward from it."""
    spec = core.use_design(V0_DESIGN)
    folder = Path(design_paths.design_dir(V0_DESIGN, create=False, P=spec))
    duct = _print_frame_mesh(trimesh.load(core.use_file(folder / "duct.stl")))
    base = _print_frame_mesh(trimesh.load(core.use_file(mount_base.ensure())))
    bounds = trimesh.util.concatenate([duct, base]).bounds
    fig = style.new_figure(7.2)
    for index, (title, elevation, azimuth) in enumerate(PART_VIEWS):
        ax = fig.add_subplot(2, 3, index + 1, projection="3d")
        _add_mesh(ax, base, BASE_COLOUR)
        _add_mesh(ax, duct, DUCT_COLOUR)
        ax.set_xlim(bounds[0][0], bounds[1][0])
        ax.set_ylim(bounds[0][1], bounds[1][1])
        ax.set_zlim(bounds[0][2], bounds[1][2])
        ax.set_box_aspect(bounds[1] - bounds[0], zoom=1.0)
        ax.view_init(elevation, azimuth)
        ax.set_axis_off()
        ax.set_title(title, fontsize=style.FONT_LABEL)
    fig.legend(
        handles=[
            Rectangle((0, 0), 1, 1, color=DUCT_COLOUR, label="duct"),
            Rectangle((0, 0), 1, 1, color=BASE_COLOUR, label="mounting base"),
        ],
        loc="lower center",
        ncol=2,
        fontsize=style.FONT_LABEL,
        frameon=False,
    )
    fig.subplots_adjust(left=0, right=1, top=0.94, bottom=0.07, wspace=0, hspace=0.08)
    return fig


# ---------------------------------------------------------------- the v0 duct's airflow with streamlines

PLANE_HALF_Y_MM = (-26.0, 22.0)  # side sections: y from the nozzle axis
PLANE_Z_MM = (-4.0, 26.0)  # side sections: z above the usual bed plane
TOP_X_MM = (-26.0, 20.0)  # the grid ends at 20 mm
TOP_Y_MM = (-26.0, 24.0)
STREAM_COLOUR = "white"


def _velocity(folder: Path) -> tuple[Run, FloatArray]:
    """The stored run in `folder` and its velocity field in m/s with shape (nx, ny, nz, 3), NaN inside solids"""
    run = _load_run("the v0 duct", folder)
    fields = np.load(core.use_file(folder / "res_res.npz"))
    velocity = np.stack([fields["ux"], fields["uy"], fields["uz"]], axis=-1) * SPEED_SCALE
    velocity[fields["solid"]] = np.nan
    return run, velocity


def _flow_panel(ax: Axes, run: Run, slab: FloatArray, along: tuple[int, int], extent: tuple[float, ...]) -> object:
    """Speed colours and white streamlines of a plane `slab` (shape (n0, n1, 2): the two in-plane velocity components)"""
    speed = np.linalg.norm(slab, axis=-1)
    origin = (*run.nozzle, run.bed_flat)  # x, y of the nozzle axis, z of the bed plane
    a0 = run.axis(along[0]) - origin[along[0]]
    a1 = run.axis(along[1]) - origin[along[1]]
    image = ax.imshow(
        speed.T, origin="lower", extent=extent, cmap=matplotlib_cmap(), vmin=0, vmax=V_MAX_MS, aspect="equal"
    )
    flow = np.nan_to_num(slab)
    ax.streamplot(
        a0, a1, flow[..., 0].T, flow[..., 1].T, color=STREAM_COLOUR, linewidth=0.6, density=2.0, arrowsize=0.7
    )
    return image


@core.figure("findings.airflow_streamlines", "findings/airflow_streamlines.png")
def airflow_streamlines() -> Figure:
    """The air of the v0 duct in the cone scenario, in three sections with streamlines: a side section through the
    nozzle, a side section through the mouth centre and a horizontal section just above the bed (from above), each
    coloured by speed (viridis, 0 to 8 m/s, solids grey) with white streamlines. Needs the stored run of the v0 duct
    in the artifact root (`d/<design id>/sim/cone12_f2_gpu_t060/`: res.json, res_res.npz; made by `mise run sim`).
    Look at how the streamlines leave the mouth, cross under the nozzle and spread around the cone."""
    spec = core.use_design(V0_DESIGN)
    folder = Path(design_paths.design_dir(V0_DESIGN, create=False, P=spec)) / "sim" / RUN_NAME
    run, velocity = _velocity(folder)
    mouth_x = float(spec["exit"]["x_center"])
    fig = style.new_figure(4.2)
    fig.set_layout_engine("constrained")
    axes = fig.subplots(1, 3, gridspec_kw={"width_ratios": [1.25, 1.25, 1]})
    z_index = run.index(run.bed_flat + BAND_HEIGHT_MM, 2)
    y = run.axis(1) - run.nozzle[1]
    z = run.axis(2) - run.bed_flat
    x = run.axis(0) - run.nozzle[0]
    side_extent = (y[0], y[-1], z[0], z[-1])
    for ax, x_plane, title in zip(
        axes[:2], (0.0, mouth_x), ("Side, through the nozzle", "Side, through the mouth"), strict=True
    ):
        i = run.index(run.nozzle[0] + x_plane, 0)
        _flow_panel(ax, run, velocity[i, :, :, 1:3], (1, 2), side_extent)
        ax.set_xlim(*PLANE_HALF_Y_MM)
        ax.set_ylim(*PLANE_Z_MM)
        ax.set_title(title)
        ax.set_xlabel("y (mm)")
    top = _flow_panel(axes[2], run, velocity[:, :, z_index, 0:2], (0, 1), (x[0], x[-1], y[0], y[-1]))
    axes[2].set_xlim(*TOP_X_MM)
    axes[2].set_ylim(*TOP_Y_MM)
    axes[2].set_title("From above, just over the bed")
    axes[2].set_xlabel("x (mm)")
    axes[0].set_ylabel("z (mm)")
    axes[2].set_ylabel("y (mm)")
    for ax in axes:
        ax.plot([0], [0] if ax is axes[2] else [BAND_HEIGHT_MM], "w+", markersize=10)
    fig.colorbar(top, ax=list(axes), label="speed (m/s), solids grey", location="bottom", shrink=0.5, aspect=40)
    return fig


# ---------------------------------------------------------------- which way can the mouth face

AIM_DESIGN = "v2_fs_t35_fl05"
STATUS_COLOURS = {
    "ok": style.OK,
    "exterior-only fold": style.OUTER,
    "passage fold": style.FOLD,
    "spec rejected": "#bbbbbb",
    "other": "#7570b3",
}
STATUS_WORDS = {
    "ok": "the mouth can face this way",
    "exterior-only fold": "only the outer shell folds",
    "passage fold": "the passage folds",
    "spec rejected": "outside what the design allows",
    "other": "cannot be built for another reason",
}
RIM_WORDS = (  # azimuth in degrees (0 = away from the blower, positive toward +x) -> what a reader calls that direction
    (0, "away from\nthe blower"),
    (90, "right"),
    (180, "toward\nthe blower"),
    (270, "left"),
)
CELL_ELEVATION_STEP = 5.0  # the scan's grid: degrees of elevation per cell, 30 degrees of azimuth
CELL_AZIMUTH_STEP = 30.0


def _status_key(status: str) -> str:
    for key in STATUS_COLOURS:
        if status.startswith(key):
            return key
    return "other"


@core.figure("findings.aim_directions", "findings/aim_directions.png")
def aim_directions() -> Figure:
    """The directions the duct's mouth can face, seen from above as a round map. Going round the rim is the direction
    in words (away from the blower at the top, right, toward the blower, left); the distance from the centre is how
    steeply the mouth points down (centre level, rim steeply down). Each cell is coloured by what stops that direction:
    green where it builds, orange where only the outer shell folds, red where the passage folds, grey where the design
    does not allow it. Look at how small the green area is and that it lies to the right of straight ahead."""
    path = core.use_file(mouth_study.angle_scan_path(AIM_DESIGN))
    rows = json.loads(path.read_text())
    fig = style.new_figure(6.6)
    ax = fig.add_subplot(111, projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    for row in rows:
        ax.bar(
            np.radians(row["az"]),
            CELL_ELEVATION_STEP,
            width=np.radians(CELL_AZIMUTH_STEP),
            bottom=row["elev"] - CELL_ELEVATION_STEP / 2,
            color=STATUS_COLOURS[_status_key(row["status"])],
            edgecolor="white",
            linewidth=0.3,
        )
    ax.set_ylim(-5, 60)
    ax.set_xticks(np.radians([a for a, _ in RIM_WORDS]), [word for _, word in RIM_WORDS], fontsize=style.FONT_LABEL)
    ax.tick_params(axis="x", pad=10)
    ax.set_yticks([])
    ax.grid(False)
    legend = [Rectangle((0, 0), 1, 1, color=STATUS_COLOURS[key], label=STATUS_WORDS[key]) for key in STATUS_COLOURS]
    fig.legend(
        handles=legend, loc="lower center", ncol=2, fontsize=style.FONT_BASE, frameon=False, bbox_to_anchor=(0.5, -0.1)
    )
    ax.set_title(
        "Which way can the mouth face?\n(centre: pointing level, rim: pointing steeply down)",
        fontsize=style.FONT_TITLE,
        pad=24,
    )
    return fig


# ---------------------------------------------------------------- the mouth cannot turn left

ASKED_AZIMUTHS = (-60.0, 0.0, 90.0)
ASKED_COLOUR = style.AIR
FACES_COLOUR = style.FOLD
ARROW_MM = 16.0
OUTER_GREY = "#c8c8c8"


def _turn_words(azimuth: float) -> str:
    """A turn from straight away from the blower in words: '60 degrees left', '9 degrees right', 'straight ahead'"""
    if round(azimuth) == 0:
        return "straight ahead"
    return f"{abs(azimuth):.0f} degrees {'right' if azimuth > 0 else 'left'}"


def _outer_outlines(spec: Spec) -> list[FloatArray]:
    import base_v2_cq as builder

    outer_specs, _ = builder.station_specs(spec)
    return [np.array(builder.section_pts(spec, t, **kw)) for t, kw in outer_specs]


def _draw_outer_path(ax: object, outer: list[FloatArray]) -> None:
    """The duct's outer outline from above: the hulls of each pair of neighbouring stations as one grey shape"""
    for first, second in zip(outer[:-1], outer[1:], strict=True):
        points = np.vstack([first[:, :2], second[:, :2]])
        hull = points[ConvexHull(points).vertices]
        ax.add_patch(Polygon(hull, closed=True, facecolor=OUTER_GREY, edgecolor=OUTER_GREY, linewidth=0.6))  # type: ignore[attr-defined]


@core.figure("findings.mouth_cannot_turn_left", "findings/mouth_cannot_turn_left.png")
def mouth_cannot_turn_left() -> Figure:
    """Three top views of the duct (grey outline, the blower at the top, the mouth at the bottom), asked to aim 60
    degrees left, straight ahead and 90 degrees right. A blue arrow from the mouth centre is the direction asked for,
    a red arrow is the direction the mouth really faces; each panel's title says both in words. Look at the left
    panel: the blue arrow points left and the red one does not follow it."""
    spec = core.use_design(AIM_DESIGN)
    elevation = spec["path"]["aim"]["elev"]
    fig = style.new_figure(4.2)
    axes = fig.subplots(1, len(ASKED_AZIMUTHS), sharey=True)
    for ax, azimuth in zip(axes, ASKED_AZIMUTHS, strict=True):
        variant = mouth_study.aimed(spec, elevation, azimuth)
        _draw_outer_path(ax, _outer_outlines(variant))
        centre, normal, _ = mouth_study.mouth_direction(variant)
        asked = np.array([np.sin(np.radians(azimuth)), -np.cos(np.radians(azimuth))])
        faces = normal[:2] / max(np.linalg.norm(normal[:2]), 1e-9)
        for vector, colour in ((asked, ASKED_COLOUR), (faces, FACES_COLOUR)):
            arrow = {"arrowstyle": "-|>", "color": colour, "linewidth": 3, "mutation_scale": 22}
            ax.annotate("", xy=centre[:2] + vector * ARROW_MM, xytext=centre[:2], arrowprops=arrow)
        mouth_az = float(np.degrees(np.arctan2(normal[0], -normal[1])))
        ax.set_xlim(-40, 26)
        ax.set_ylim(-2, 52)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(f"asked {_turn_words(azimuth)}\nfaces {_turn_words(mouth_az)}", fontsize=style.FONT_LABEL)
    fig.legend(
        handles=[
            Line2D([0], [0], color=ASKED_COLOUR, linewidth=3, label="direction asked for"),
            Line2D([0], [0], color=FACES_COLOUR, linewidth=3, label="direction the mouth faces"),
        ],
        loc="lower center",
        ncol=2,
        fontsize=style.FONT_LABEL,
        frameon=False,
        bbox_to_anchor=(0.5, -0.04),
    )
    return fig
