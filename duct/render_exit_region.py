"""3D pictures of the spots where the exit point P3 may be (duct/exit_region.py): the assembly without the stock shroud, the extrusion point PX, and the valid spots shaded by the angle of the line to PX.

    mise run render-exit-region <exit_region.npz> [--docs]

Coordinates are the nozzle frame (millimetres, origin at the nozzle tip, z up)."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize, to_rgb
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
from scipy.ndimage import binary_erosion

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sim"))

import aim_sweep
import exit_region

from designs import DESIGNS, load_parts

DPI = 130
BAND_TEXT = f"{exit_region.AIM_BAND_DEGREES[0]:g} to {exit_region.AIM_BAND_DEGREES[1]:g}"
LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])
PART_COLORS = {
    "heater block": "#e6b800",
    "heat break": "#7f7f7f",
    "heatsink": "#9aa5b1",
    "nozzle": "#c0392b",
    "blower housing": "#4c78a8",
}
VIEWS = ((22, -55, "from the front left"), (88, -90, "from above"), (4, 10, "from the right"))
DEFAULT_HALF_WIDTH_MM = 40.0  # half the side of the default study box
Z_AXIS = 2
CLIP_Z = 24.0  # parts are cut off above this height in the pictures: the region of interest is around the nozzle


def _save(fig: Figure, path: Path) -> Path:
    FigureCanvasAgg(fig)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight")
    return path


def assembly_meshes(design: str, hot_end_degrees: float) -> dict[str, trimesh.Trimesh]:
    """the parts that matter for P3 by name in the nozzle frame (no stock shroud), the hot end turned by `hot_end_degrees`"""
    parts = load_parts(
        dict(DESIGNS[design], hot_end_degrees=0.0)
    )  # as in duct/exit_region.py: angles are from the stock files' 0
    meshes = {}
    hot_end = [exit_region._to_nozzle_frame(m) for m in parts["v6"]]
    for name, mesh in zip(exit_region.hot_end_part_names(hot_end), hot_end, strict=True):
        meshes[name] = exit_region.rotate_about_vertical(mesh, hot_end_degrees)
    if parts.get("fan") is not None:
        meshes["blower housing"] = exit_region._to_nozzle_frame(parts["fan"])
    return meshes


def _assembly_collection(meshes: dict[str, trimesh.Trimesh]) -> Poly3DCollection:
    triangles, colors = [], []
    for name, mesh in meshes.items():
        mesh = trimesh.intersections.slice_mesh_plane(
            mesh, plane_normal=[0.0, 0.0, -1.0], plane_origin=[0.0, 0.0, CLIP_Z], cap=False
        )
        if len(mesh.faces) == 0:
            continue
        triangles.append(mesh.vertices[mesh.faces])
        shade = np.clip(0.45 + 0.55 * np.abs(mesh.face_normals @ LIGHT), 0.25, 1.0)
        base = np.array(to_rgb(PART_COLORS.get(name, "#999999")))
        colors.append(
            np.hstack(
                [
                    base[None, :] * shade[:, None],
                    np.full((len(shade), 1), 0.6 if name == "blower housing" else 1.0),
                ]
            )
        )
    return Poly3DCollection(np.concatenate(triangles), facecolors=np.concatenate(colors), linewidths=0)


def _spots(data: dict, config: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(centres, angle of the line to PX in degrees, line crosses the hot end) of the allowed spots of `config` below the clip height"""
    angle, crossing = data["aim_angle"][config], data["crossing"][config]
    indices = np.argwhere(~np.isnan(angle))
    centres = data["box_min"] + (indices + 0.5) * float(data["pitch"])
    keep = centres[:, 2] < CLIP_Z
    indices, centres = indices[keep], centres[keep]
    return centres, angle[tuple(indices.T)], crossing[tuple(indices.T)]


def _band_grid(data: dict, config: int) -> np.ndarray:
    """boolean grid: the spot is allowed, its line to PX is clear and it aims within the aim band down"""
    angle, crossing = data["aim_angle"][config], data["crossing"][config]
    low, high = exit_region.AIM_BAND_DEGREES
    with np.errstate(invalid="ignore"):
        return (~np.isnan(angle)) & ~crossing & (angle >= low) & (angle <= high)


def _shell_points(data: dict, config: int) -> tuple[np.ndarray, np.ndarray]:
    """(centres, aim angle) of the surface voxels of the good band below the clip height: the inside of the region would only hide the parts"""
    band = _band_grid(data, config)
    surface = band & ~binary_erosion(band)
    indices = np.argwhere(surface)
    centres = data["box_min"] + (indices + 0.5) * float(data["pitch"])
    keep = centres[:, 2] < CLIP_Z
    return centres[keep], data["aim_angle"][config][tuple(indices[keep].T)]


def _scene(ax: Axes3D, meshes: dict, data: dict, config: int, view: tuple) -> None:
    ax.add_collection3d(_assembly_collection(meshes))
    centres, angle = _shell_points(data, config)
    low, high = exit_region.AIM_BAND_DEGREES
    ax.scatter(
        *centres.T, c=angle, cmap="viridis", vmin=low, vmax=high, s=6, alpha=0.55, linewidths=0, depthshade=False
    )
    ax.scatter(*data["px"], marker="*", s=300, c="#e41a1c", edgecolors="black", zorder=10)
    for name, point in data.get(
        "marks", {}
    ).items():  # named reference points, e.g. the mouth centres of existing designs
        ax.scatter(*point, marker="D", s=70, edgecolors="black", zorder=10, label=name)
    half = float(data.get("half_width", DEFAULT_HALF_WIDTH_MM))  # a study narrower than the default 80 mm box zooms in
    lo, hi = np.array([-half, -half, -13.0 if half >= DEFAULT_HALF_WIDTH_MM else -3.0]), np.array([half, half, CLIP_Z])
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(hi - lo))
    ax.view_init(elev=view[0], azim=view[1])
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z")
    ax.set_title(view[2], fontsize=9)


def _angle_colorbar(fig: Figure, axes: list) -> None:
    low, high = exit_region.AIM_BAND_DEGREES
    mappable = ScalarMappable(norm=Normalize(low, high), cmap="viridis")
    fig.colorbar(mappable, ax=axes, shrink=0.55, pad=0.01, label="angle of the line to PX below horizontal (degrees)")


def render_aim(data: dict, out: Path, config: int = 0) -> Path:
    """three views of the stock assembly (hot end at 0 degrees): the surface of the region where a spot has a clear line to PX within the aim band, PX as a red star"""
    fig = Figure(figsize=(22, 8))
    meshes = assembly_meshes(exit_region.STOCK_DESIGN, float(data["angles"][config]))
    axes = [fig.add_subplot(1, 3, k + 1, projection="3d") for k in range(len(VIEWS))]
    for ax, view in zip(axes, VIEWS, strict=True):
        _scene(ax, meshes, data, config, view)
    _angle_colorbar(fig, axes)
    fig.suptitle(
        f"Where P3 may be: clear line to PX ({exit_region.PX_DEPTH_MM:.2f} mm under the tip, red star) within {BAND_TEXT} degrees down (surface of the region)",
        fontsize=10,
    )
    return _save(fig, out / "e1_aim_spots_3d.png")


def _section_segments(mesh: trimesh.Trimesh, axis: int) -> list[np.ndarray]:
    """the outline of `mesh` cut by the plane through the origin perpendicular to `axis`, as (horizontal, z) segments"""
    normal = np.zeros(3)
    normal[axis] = 1.0
    path = mesh.section(plane_origin=[0.0, 0.0, 0.0], plane_normal=normal)
    if path is None:
        return []
    horizontal = 1 - axis if axis < Z_AXIS else 0
    return [entity[:, [horizontal, 2]] for entity in (path.vertices[line.points] for line in path.entities)]


def render_slices(data: dict, out: Path, config: int = 0) -> Path:
    """two sections through PX (y = 0 and x = 0): every allowed spot coloured by its angle, grey where the line crosses the hot end, with the cut outline of the parts"""
    pitch, box_min = float(data["pitch"]), data["box_min"]
    half = float(data.get("half_width", DEFAULT_HALF_WIDTH_MM))
    angle, crossing = data["aim_angle"][config], data["crossing"][config]
    meshes = assembly_meshes(exit_region.STOCK_DESIGN, float(data["angles"][config]))
    px = data["px"]
    fig = Figure(figsize=(15, 6))
    axes = fig.subplots(1, 2)
    for ax, axis, label in zip(
        axes, (1, 0), ("section y = 0 (looking along y)", "section x = 0 (looking along x)"), strict=True
    ):
        index = int(np.floor((0.0 - box_min[axis]) / pitch))
        plane_angle = np.take(angle, index, axis=axis)
        plane_cross = np.take(crossing, index, axis=axis)
        other = 0 if axis == 1 else 1
        horizontal = box_min[other] + (np.arange(plane_angle.shape[0]) + 0.5) * pitch
        height = box_min[2] + (np.arange(plane_angle.shape[1]) + 0.5) * pitch
        h, z = np.meshgrid(horizontal, height, indexing="ij")
        spot = ~np.isnan(plane_angle)
        ax.scatter(h[spot & plane_cross], z[spot & plane_cross], s=5, c="#cccccc", linewidths=0)
        ok = spot & ~plane_cross
        ax.scatter(h[ok], z[ok], s=5, c=plane_angle[ok], cmap="viridis", vmin=0, vmax=90, linewidths=0)
        for name, mesh in meshes.items():
            for segment in _section_segments(mesh, axis):
                ax.plot(*segment.T, color=PART_COLORS.get(name, "#999999"), linewidth=1.4)
        ax.plot(px[other], px[2], marker="*", markersize=16, color="#e41a1c", markeredgecolor="black")
        for name, point in data.get("marks", {}).items():
            ax.plot(point[other], point[2], marker="D", markersize=8, markeredgecolor="black", linestyle="", label=name)
        for band in exit_region.AIM_BAND_DEGREES:
            r = np.array([0.0, 40.0])
            for sign in (-1, 1):
                ax.plot(sign * r, px[2] + r * np.tan(np.radians(band)), color="black", linewidth=0.7, linestyle="--")
        ax.set_xlim(-half, half)
        ax.set_ylim(-3, CLIP_Z)
        ax.set_aspect("equal")
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("horizontal (mm)")
        ax.set_ylabel("height above the nozzle tip (mm)")
    mappable = ScalarMappable(norm=Normalize(0, 90), cmap="viridis")
    fig.colorbar(
        mappable,
        ax=list(axes),
        label="angle of the line to PX below horizontal (degrees); grey: line crosses the hot end",
    )
    fig.suptitle(f"Sections through PX: the wedge between the dashed lines is the {BAND_TEXT} degree band", fontsize=11)
    return _save(fig, out / "e2_sections.png")


def render_by_rotation(data: dict, out: Path) -> Path:
    """the good-band surface for the hot end at 0 and at 180 degrees (90 and 270 behave like them), same view"""
    fig = Figure(figsize=(16, 7))
    axes = []
    for position, (config, angle) in enumerate(((0, 0.0), (2, 180.0))):
        ax = fig.add_subplot(1, 2, position + 1, projection="3d")
        axes.append(ax)
        count = int(_band_grid(data, config).sum())
        _scene(
            ax,
            assembly_meshes(exit_region.STOCK_DESIGN, angle),
            data,
            config,
            (40, -60, f"hot end at {angle:.0f} degrees: {count} spots"),
        )
    _angle_colorbar(fig, axes)
    fig.suptitle("Good-band region for two hot-end rotations", fontsize=11)
    return _save(fig, out / "e3_aim_by_rotation_3d.png")


def render_angle_map(data: dict, out: Path, config: int = 0) -> Path:
    """the angle of the line to PX against horizontal distance and height of the spot, valid and crossing: why the region looks as it does"""
    centres, angle, crossing = _spots(data, config)
    radius = np.hypot(centres[:, 0], centres[:, 1])
    fig = Figure(figsize=(14, 5.5))
    ax_valid, ax_cross = fig.subplots(1, 2)
    for ax, mask, title in (
        (ax_valid, ~crossing, "line to PX is clear"),
        (ax_cross, crossing, "line to PX crosses the hot end"),
    ):
        scatter = ax.scatter(radius[mask], centres[mask, 2], c=angle[mask], s=3, cmap="viridis", vmin=0, vmax=90)
        ax.set_xlabel("horizontal distance from the nozzle axis (mm)")
        ax.set_ylabel("height above the tip (mm)")
        ax.set_title(title, fontsize=10)
        for band in exit_region.AIM_BAND_DEGREES:
            r = np.linspace(0, 40, 2)
            ax.plot(
                r, -exit_region.PX_DEPTH_MM + r * np.tan(np.radians(band)), color="black", linewidth=0.8, linestyle="--"
            )
    fig.colorbar(scatter, ax=[ax_valid, ax_cross], label="angle below horizontal of the line to PX (degrees)")
    fig.suptitle("Allowed spots by distance and height (dashed: the band edges)", fontsize=11)
    return _save(fig, out / "e4_aim_angle_map.png")


def render_rotation_sweep(data: dict, out: Path) -> Path:
    """can the hot end be turned that far in the stock assembly: overlap of the turned hot end with the fixed parts"""
    fig = Figure(figsize=(7.5, 4.6))
    ax = fig.subplots()
    ax.plot(data["sweep"], data["collisions"], "-o", color="#e41a1c")
    ax.set_xlabel("hot end turned by (degrees)")
    ax.set_ylabel("overlap with the fixed parts (mm3, voxel estimate)")
    ax.set_title("can the hot end be turned that far in the stock assembly?", fontsize=10)
    ax.grid(color="#eeeeee")
    return _save(fig, out / "e5_hot_end_rotation.png")


MOUTHS = {
    "fl05 mouth centre": np.array([-3.67, 14.77, 3.84]),
    "stock Hybrid slot centre": np.array([-1.5, 12.2, 3.0]),
}  # nozzle frame; fl05 from its spec, the stock slot read off the mount mesh (y 12.2, z 1.4 to 4.7, x -13 to 10)
MOUTH_COLOURS = ("#d95f02", "#7570b3")


def render_distributions(data: dict, out: Path) -> Path:
    """histograms of the kept spots by height above the tip, distance from the heater block and distance from PX, with fl05 and the stock slot marked"""
    block_of = {"fl05 mouth centre": 7.2, "stock Hybrid slot centre": 5.4}
    px_of = {"fl05 mouth centre": 16.0, "stock Hybrid slot centre": 13.0}
    fig = Figure(figsize=(15, 5.5))
    axes = fig.subplots(1, 3)
    panels = (
        (data["centres"][:, 2], "height of P3 above the nozzle tip (mm)", {k: v[2] for k, v in MOUTHS.items()}),
        (data["block_distance"], "distance of P3 from the heater block (mm)", block_of),
        (data["px_distance"], "distance of P3 from PX (mm)", px_of),
    )
    for ax, (values, label, marks) in zip(axes, panels, strict=True):
        ax.hist(values, bins=40, color="#1b9e77")
        for (name, value), colour in zip(marks.items(), MOUTH_COLOURS, strict=True):
            ax.axvline(value, color=colour, label=name)
        ax.set_xlabel(label)
    axes[0].set_ylabel("spots")
    axes[0].legend(fontsize=8)
    fig.suptitle("Remaining search space: where fl05 and the stock Hybrid mouth sit in it", fontsize=11)
    return _save(fig, out / "g3_distributions.png")


def render_constrained(data: dict, out: Path) -> list[Path]:
    """the constrained search space (duct/exit_constraints.py): the 3D surface, the sections and the distributions, with the mouth centres of fl05 and the stock Hybrid marked"""
    data["marks"] = MOUTHS
    return [render_aim(data, out), render_slices(data, out), render_distributions(data, out)]


def render_ray_map(sweep: dict, out: Path, rotation: int = 0) -> Path:
    """how far a ray from PX stays clear of the hot end, by azimuth (across) and elevation (up), one panel per PX depth; the aim band between the lines"""
    azimuths, elevations = sweep["azimuths"], sweep["elevations"]
    fig = Figure(figsize=(20, 5.5))
    axes = fig.subplots(1, len(sweep["depths"]), sharey=True)
    for ax, depth, clear in zip(axes, sweep["depths"], sweep["clear_mm"][rotation], strict=True):
        image = ax.pcolormesh(azimuths, elevations, clear.T, cmap="magma", vmin=0, vmax=45, shading="auto")
        for band in exit_region.AIM_BAND_DEGREES:
            ax.axhline(band, color="white", linewidth=1.0, linestyle="--")
        ax.set_title(f"PX {depth:.2f} mm under the tip", fontsize=10)
        ax.set_xlabel("azimuth around the nozzle axis (degrees)")
    axes[0].set_ylabel("elevation of the ray above horizontal = aim angle (degrees)")
    fig.colorbar(image, ax=list(axes), label="distance along the ray before it meets the hot end (mm, 45 = never)")
    fig.suptitle(
        f"Reverse sweep from PX, hot end at {sweep['rotations'][rotation]:.0f} degrees: where the {BAND_TEXT} degree rays are blocked",
        fontsize=11,
    )
    return _save(fig, out / "e6_ray_map.png")


def render_ray_fans(sweep: dict, out: Path, rotation: int = 0) -> Path:
    """the rays leaving PX at 15, 30 and 45 degrees (every 10 degrees of azimuth) up to where they meet the hot end, for the three PX depths"""
    elevations = sweep["elevations"]
    colours = {15.0: "#1b9e77", 30.0: "#7570b3", 45.0: "#d95f02"}
    meshes = assembly_meshes(exit_region.STOCK_DESIGN, float(sweep["rotations"][rotation]))
    fig = Figure(figsize=(22, 7.5))
    for k, depth in enumerate(sweep["depths"]):
        ax = fig.add_subplot(1, len(sweep["depths"]), k + 1, projection="3d")
        ax.add_collection3d(_assembly_collection(meshes))
        px = exit_region.extrusion_point(float(depth))
        for elevation, colour in colours.items():
            column = int(np.argmin(np.abs(elevations - elevation)))
            directions = aim_sweep.ray_directions(sweep["azimuths"][::2], np.array([elevations[column]]))[:, 0]
            lengths = np.minimum(sweep["clear_mm"][rotation, k][::2, column], 30.0)
            lengths = np.minimum(lengths, (CLIP_Z - px[2]) / directions[:, 2])
            ax.add_collection3d(
                Line3DCollection(
                    [[px, px + d * n] for d, n in zip(directions, lengths, strict=True)], colors=colour, linewidths=0.9
                )
            )
        ax.scatter(*px, marker="*", s=260, c="#e41a1c", edgecolors="black", zorder=10)
        ax.set_xlim(-30, 30)
        ax.set_ylim(-30, 30)
        ax.set_zlim(-3, CLIP_Z)
        ax.set_box_aspect((60, 60, CLIP_Z + 3))
        ax.view_init(elev=22, azim=-55)
        ax.set_title(f"PX {depth:.2f} mm under the tip", fontsize=10)
    fig.suptitle("Rays from PX up to the hot end: green 15, purple 30, orange 45 degrees", fontsize=10)
    return _save(fig, out / "e7_ray_fans_3d.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("npz", type=Path)
    parser.add_argument("--constrained", action="store_true", help="the npz is a result of duct/exit_constraints.py")
    parser.add_argument("--sweep", type=Path, help="the reverse-sweep npz of duct/aim_sweep.py")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--docs", action="store_true")
    args = parser.parse_args(argv)
    out = ROOT / "docs" / "images" / "exit_region" if args.docs else args.out
    if out is None:
        parser.error("give --out <folder> or --docs")
    data = dict(np.load(args.npz, allow_pickle=True))
    if args.constrained:
        print(*render_constrained(data, out), sep="\n")
        return 0
    sweep = dict(np.load(args.sweep)) if args.sweep else None
    extra = [render_ray_map(sweep, out), render_ray_fans(sweep, out)] if sweep else []
    for path in extra + [
        render_aim(data, out),
        render_slices(data, out),
        render_by_rotation(data, out),
        render_angle_map(data, out),
        render_rotation_sweep(data, out),
    ]:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
