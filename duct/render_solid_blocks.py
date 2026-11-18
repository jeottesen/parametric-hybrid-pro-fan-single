"""Close-up renders of the solid blocks beside the nozzle tip of the 0.3 mm run of fl05 (issue #21), without any air: the cells that are solid in that run and in no clean run, drawn as voxels with the nozzle, the heater block and the bed cone around them.

    scripts/py -I duct/render_solid_blocks.py <out folder> [--run v2_fs_t35_fl05_off] [--clean mo_aim_30] [--scenario cone12_d0.3_f2_gpu_t060]

The blocks are found as solid(run) and not solid(clean) in the region around the nozzle tip where no duct is, so nothing but the stray cells remains. Every mesh is drawn with its edges and every voxel with its outline, and the nozzle tip is marked, so no thin
edge or vertex disappears; faces are drawn from both sides. Nozzle frame, millimetres."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

import base_v2_cq as builder
import exit_region
import mouth_contact as contact

from designs import DESIGNS, load_parts

REGION_MIN = np.array([-12.0, -14.0, -4.0])  # around the tip, away from the duct
REGION_MAX = np.array([12.0, 13.0, 9.0])
CONE = dict(bed_z=-12.3, top_z=-0.3, top_radius=2.5, slope_degrees=45.0)
VIEWS = (
    (26, -58, "from the front left"),
    (90, -90, "from above"),
    (0, 0, "from the side (the blower to the right)"),
    (0, -90, "from the front"),
)


def solid_cells(sim: Path) -> tuple[np.ndarray, np.ndarray, float]:
    data = np.load(sim / "res_res.npz")
    return data["solid"], data["origin"] - builder.NOZ, float(data["dx"])


def region_slice(origin: np.ndarray, dx: float, shape: tuple) -> tuple[tuple[slice, ...], np.ndarray]:
    low = np.floor((REGION_MIN - origin) / dx).astype(int)
    high = np.ceil((REGION_MAX - origin) / dx).astype(int)
    low, high = np.maximum(low, 0), np.minimum(high, np.array(shape))
    return tuple(slice(a, b) for a, b in zip(low, high, strict=True)), origin + low * dx


def mesh_parts() -> list[tuple[trimesh.Trimesh, str]]:
    parts = []
    for mesh in load_parts(dict(DESIGNS[exit_region.STOCK_DESIGN]))["v6"]:
        parts.append((exit_region._to_nozzle_frame(mesh), "#c9a227"))
    height = CONE["top_z"] - CONE["bed_z"]
    bottom = CONE["top_radius"] + height / np.tan(np.radians(CONE["slope_degrees"]))
    profile = np.array(
        [[0.0, CONE["bed_z"]], [bottom, CONE["bed_z"]], [CONE["top_radius"], CONE["top_z"]], [0.0, CONE["top_z"]]]
    )
    parts.append((trimesh.creation.revolve(profile, sections=48), "#d98cb3"))
    return parts


def draw_meshes(ax, parts: list[tuple[trimesh.Trimesh, str]]) -> None:
    """every mesh with its edges (dark lines) and translucent faces seen from both sides, clipped to the view region"""
    for mesh, colour in parts:
        box = trimesh.creation.box(
            extents=REGION_MAX - REGION_MIN,
            transform=trimesh.transformations.translation_matrix((REGION_MIN + REGION_MAX) / 2),
        )
        keep = np.all((mesh.triangles_center > REGION_MIN - 1.0) & (mesh.triangles_center < REGION_MAX + 1.0), axis=1)
        triangles = mesh.triangles[keep]
        if len(triangles) == 0:
            continue
        ax.add_collection3d(
            Poly3DCollection(triangles, facecolors=(*to_rgb(colour), 0.35), edgecolors="#333333", linewidths=0.35)
        )
        del box


CLOSEUP_PAD_MM = 3.5
CLOSEUP_VIEWS = ((24, -58, "oblique"), (0, 0, "from the side"), (90, -90, "from above"))


def render_closeups(run: str, clean: str, scenario: str, out: Path) -> Path:
    """one close-up per stray block (its bounding box plus CLOSEUP_PAD_MM), in three views, the voxels of the block with their outlines and every mesh near it with its edges"""
    from scipy import ndimage

    solid_run, origin, dx = solid_cells(contact.default_sim(run, scenario))
    solid_clean, _, _ = solid_cells(contact.default_sim(clean, scenario))
    window, corner = region_slice(origin, dx, solid_run.shape)
    extra = solid_run[window] & ~solid_clean[window]
    labels, count = ndimage.label(extra)
    sizes = ndimage.sum(extra, labels, range(1, count + 1))
    blocks = [int(i) + 1 for i in np.argsort(sizes)[::-1][:2]]
    parts = mesh_parts()
    fig = Figure(figsize=(6.5 * len(CLOSEUP_VIEWS), 6.5 * len(blocks)))
    FigureCanvasAgg(fig)
    for row, label in enumerate(blocks):
        cells = np.argwhere(labels == label)
        low = corner + cells.min(axis=0) * dx - CLOSEUP_PAD_MM
        high = corner + (cells.max(axis=0) + 1) * dx + CLOSEUP_PAD_MM
        block = labels == label
        x, y, z = (corner[a] + np.arange(extra.shape[a] + 1) * dx for a in range(3))
        grid = np.meshgrid(x, y, z, indexing="ij")
        for col, (elev, azim, view) in enumerate(CLOSEUP_VIEWS):
            ax = fig.add_subplot(len(blocks), len(CLOSEUP_VIEWS), row * len(CLOSEUP_VIEWS) + col + 1, projection="3d")
            ax.voxels(*grid, block, facecolors=(0.85, 0.15, 0.15, 0.6), edgecolor="#660000", linewidth=0.3)
            for mesh, colour in parts:
                near = np.all((mesh.triangles_center > low - 1.0) & (mesh.triangles_center < high + 1.0), axis=1)
                if near.any():
                    ax.add_collection3d(
                        Poly3DCollection(
                            mesh.triangles[near],
                            facecolors=(*to_rgb(colour), 0.3),
                            edgecolors="#333333",
                            linewidths=0.4,
                        )
                    )
            ax.scatter([0.0], [0.0], [0.0], marker="v", s=70, color="#c0392b", depthshade=False)
            ax.set_xlim(low[0], high[0])
            ax.set_ylim(low[1], high[1])
            ax.set_zlim(low[2], high[2])
            ax.set_box_aspect(tuple(high - low))
            ax.view_init(elev=elev, azim=azim)
            size = (cells.max(axis=0) - cells.min(axis=0) + 1) * dx
            ax.set_title(f"block {row + 1}: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm, {view}", fontsize=10)
    fig.suptitle(
        f"{run} ({scenario}): the stray solid blocks beside the nozzle tip, close up, without air (red voxels with outlines; the nozzle tip is the red marker)",
        fontsize=11,
    )
    path = out / "solid_blocks_closeup.png"
    fig.savefig(path, dpi=100, facecolor="white", bbox_inches="tight")
    return path


def render(run: str, clean: str, scenario: str, out: Path) -> Path:
    solid_run, origin, dx = solid_cells(contact.default_sim(run, scenario))
    solid_clean, _, _ = solid_cells(contact.default_sim(clean, scenario))
    window, corner = region_slice(origin, dx, solid_run.shape)
    extra = solid_run[window] & ~solid_clean[window]
    print(f"{int(extra.sum())} stray solid cells in the region ({extra.sum() * dx**3:.0f} mm3)")
    parts = mesh_parts()
    fig = Figure(figsize=(7.0 * len(VIEWS), 6.8))
    FigureCanvasAgg(fig)
    for k, (elev, azim, label) in enumerate(VIEWS):
        ax = fig.add_subplot(1, len(VIEWS), k + 1, projection="3d")
        x, y, z = (corner[a] + np.arange(extra.shape[a] + 1) * dx for a in range(3))
        grid = np.meshgrid(x, y, z, indexing="ij")
        ax.voxels(*grid, extra, facecolors=(0.85, 0.15, 0.15, 0.55), edgecolor="#660000", linewidth=0.25)
        draw_meshes(ax, parts)
        ax.scatter([0.0], [0.0], [0.0], marker="v", s=60, color="#c0392b", depthshade=False)
        ax.set_xlim(REGION_MIN[0], REGION_MAX[0])
        ax.set_ylim(REGION_MIN[1], REGION_MAX[1])
        ax.set_zlim(REGION_MIN[2], REGION_MAX[2])
        ax.set_box_aspect(tuple(REGION_MAX - REGION_MIN))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(label, fontsize=10)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
        ax.set_zlabel("z")
    fig.suptitle(
        f"{run} ({scenario}): the stray solid cells (red voxels, {extra.sum() * dx**3:.0f} mm3) beside the nozzle tip (marked), with the heater block, nozzle and bed cone (edges drawn); no air",
        fontsize=11,
    )
    path = out / "solid_blocks.png"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=100, facecolor="white", bbox_inches="tight")
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--run", default="v2_fs_t35_fl05_off")
    parser.add_argument("--clean", default="mo_aim_30")
    parser.add_argument("--scenario", default="cone12_d0.3_f2_gpu_t060")
    args = parser.parse_args(argv)
    print(render(args.run, args.clean, args.scenario, args.out))
    print(render_closeups(args.run, args.clean, args.scenario, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
