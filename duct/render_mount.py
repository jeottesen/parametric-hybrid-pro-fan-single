"""Renders of our own fan mount (duct/mount_cq.py) against the stock mount base, alone and with the duct attached.

    scripts/py -I duct/render_mount.py [--out <dir>] [--design v2_fs_t35_fl05_rect]

Writes three pictures in the assembly frame: mount_pair.png (ours in orange, the stock base in grey, from three sides), mount_deviation.png (each one coloured by its distance to the
other, 0 to 1 mm: where they differ) and mount_with_duct.png (the duct united with the stock base on the left and with ours on the right, from three sides). The stock base is a local
measuring reference (data/alt/split/base_stock.stl); `mise run render-mount --docs` writes the pictures into docs/images/mount for docs/MOUNT.md."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "duct"), str(ROOT / "sim")]
import mount_cq  # noqa: E402
from geom import paths  # noqa: E402

LIGHT = np.array([0.35, -0.5, 0.8]) / np.linalg.norm([0.35, -0.5, 0.8])
VIEWS = (("from the blower side", 25, -60), ("from the back", 25, 120), ("from below", -50, -60))
OWN_COLOR = np.array([0.85, 0.42, 0.10])
STOCK_COLOR = np.array([0.55, 0.55, 0.58])
DUCT_COLOR = np.array([0.35, 0.55, 0.78])
MAX_DEVIATION_MM = 1.0


def _shade(mesh: trimesh.Trimesh, colors: np.ndarray) -> np.ndarray:
    """per-face colours: the base colour (one RGB or one per face) darkened by the angle to a fixed light"""
    light = 0.55 + 0.45 * np.abs(mesh.face_normals @ LIGHT)
    base = np.broadcast_to(colors, (len(mesh.faces), 3))
    return np.clip(base * light[:, None], 0, 1)


def _draw(
    ax, meshes: list[tuple[trimesh.Trimesh, np.ndarray]], elev: float, azim: float, centre: np.ndarray, half: float
) -> None:
    for mesh, colors in meshes:
        collection = Poly3DCollection(mesh.triangles, facecolors=_shade(mesh, colors), edgecolors="none", linewidths=0)
        ax.add_collection3d(collection)
    ax.set_xlim(centre[0] - half, centre[0] + half)
    ax.set_ylim(centre[1] - half, centre[1] + half)
    ax.set_zlim(centre[2] - half, centre[2] + half)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off()


def _frame(meshes: list[trimesh.Trimesh]) -> tuple[np.ndarray, float]:
    bounds = np.vstack([m.bounds for m in meshes])
    low, high = bounds.min(axis=0), bounds.max(axis=0)
    return (low + high) / 2, float((high - low).max()) / 2 * 1.02


def _save(fig: Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    FigureCanvasAgg(fig)
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


def _deviation_colors(mesh: trimesh.Trimesh, other: trimesh.Trimesh) -> np.ndarray:
    """a colour per face from the distance of its centre to the other mesh (0 blue to MAX_DEVIATION_MM red)"""
    _, distance, _ = trimesh.proximity.closest_point(other, mesh.triangles_center)
    return colormaps["turbo"](np.clip(distance / MAX_DEVIATION_MM, 0, 1))[:, :3]


def render_pair(own: trimesh.Trimesh, stock: trimesh.Trimesh, out: Path) -> Path:
    centre, half = _frame([own, stock])
    fig = Figure(figsize=(15, 9))
    for row, (label, mesh, color) in enumerate(
        (("ours (drawn in code)", own, OWN_COLOR), ("the stock base", stock, STOCK_COLOR))
    ):
        for column, (view, elev, azim) in enumerate(VIEWS):
            ax = fig.add_subplot(2, 3, row * 3 + column + 1, projection="3d")
            _draw(ax, [(mesh, color)], elev, azim, centre, half)
            ax.set_title(f"{label}: {view}", fontsize=9)
    fig.suptitle("The fan mount base: ours and the stock base (assembly frame)", fontsize=12)
    return _save(fig, out / "mount_pair.png")


def render_deviation(own: trimesh.Trimesh, stock: trimesh.Trimesh, out: Path) -> Path:
    centre, half = _frame([own, stock])
    fig = Figure(figsize=(15, 9))
    for row, (label, mesh, other) in enumerate(
        (("ours, distance to the stock base", own, stock), ("the stock base, distance to ours", stock, own))
    ):
        colors = _deviation_colors(mesh, other)
        for column, (view, elev, azim) in enumerate(VIEWS):
            ax = fig.add_subplot(2, 3, row * 3 + column + 1, projection="3d")
            _draw(ax, [(mesh, colors)], elev, azim, centre, half)
            ax.set_title(f"{label}: {view}", fontsize=9)
    scale = fig.add_axes((0.92, 0.3, 0.012, 0.4))
    scale.imshow(np.linspace(1, 0, 100)[:, None], cmap="turbo", aspect="auto", extent=(0, 1, 0, MAX_DEVIATION_MM))
    scale.set_xticks([])
    scale.set_ylabel("distance, mm", fontsize=8)
    scale.yaxis.set_label_position("right")
    scale.yaxis.tick_right()
    fig.suptitle("Where the two mounts differ (blue: the surfaces agree, red: 1 mm or more apart)", fontsize=12)
    return _save(fig, out / "mount_deviation.png")


def render_with_duct(own: trimesh.Trimesh, stock: trimesh.Trimesh, duct: trimesh.Trimesh, out: Path) -> Path:
    centre, half = _frame([own, stock, duct])
    fig = Figure(figsize=(15, 9))
    for row, (label, mesh, color) in enumerate(
        (("the stock base + the duct", stock, STOCK_COLOR), ("our mount + the duct", own, OWN_COLOR))
    ):
        for column, (view, elev, azim) in enumerate(VIEWS):
            ax = fig.add_subplot(2, 3, row * 3 + column + 1, projection="3d")
            _draw(ax, [(mesh, color), (duct, DUCT_COLOR)], elev, azim, centre, half)
            ax.set_title(f"{label}: {view}", fontsize=9)
    fig.suptitle("The mount with the best v0 duct attached (duct blue)", fontsize=12)
    return _save(fig, out / "mount_with_duct.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "duct" / "out" / "mount" / "renders")
    parser.add_argument("--design", default="v2_fs_t35_fl05_rect")
    parser.add_argument("--reference", type=Path, default=ROOT / "data" / "alt" / "split" / "base_stock.stl")
    args = parser.parse_args(argv)
    own = mount_cq.to_assembly(mount_cq.mesh())
    stock = trimesh.load(args.reference)
    duct = trimesh.load(paths.design_dir(args.design, create=False) + "/duct.stl")
    for path in (
        render_pair(own, stock, args.out),
        render_deviation(own, stock, args.out),
        render_with_duct(own, stock, duct, args.out),
    ):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
