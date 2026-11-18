"""Pictures of the GrabCAD V6 hot end in the printhead, against the stock V6 files, seen from the front, from above and from the right.

    mise run render-v6 [--out <dir>] [--design v2_fs_t35_fl05_rect]

The hot end is drawn with the carriage, the blower mount, the blower and the duct (default: the best v0 duct). Front is -y (the 4020 blower mount is behind the nozzle),
so the fan of the heat sink duct points to the right of the front view. Writes v6_grabcad.png (the GrabCAD hot end) and v6_stock.png (the stock V6 files) to the folder."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "duct"), str(ROOT / "sim")]
from blower import NOZZLE_TIP  # noqa: E402
from geom import artroot, paths  # noqa: E402

from designs import DESIGNS, load_parts  # noqa: E402

LIGHT = np.array([0.35, -0.5, 0.8]) / np.linalg.norm([0.35, -0.5, 0.8])
VIEWS = (("from the front", 10, -90), ("from above", 90, -90), ("from the right", 10, 0))
HALF_WIDTH_MM = 45.0
COLORS = {
    "heat_break": (0.5, 0.5, 0.5),
    "heater_block": (0.90, 0.72, 0.0),
    "heat_sink": (0.60, 0.65, 0.70),
    "nozzle": (0.75, 0.22, 0.17),
    "hot_end_fan": (0.30, 0.55, 0.80),
    "body": (0.80, 0.78, 0.74),
    "duct": (0.85, 0.37, 0.01),
    "blower": (0.35, 0.45, 0.6),
}


def _shade(mesh: trimesh.Trimesh, color: tuple[float, float, float]) -> np.ndarray:
    light = 0.55 + 0.45 * np.abs(mesh.face_normals @ LIGHT)
    return np.clip(np.array(color)[None, :] * light[:, None], 0, 1)


def _scene(parts: dict, duct: trimesh.Trimesh) -> list[tuple[trimesh.Trimesh, tuple[float, float, float]]]:
    scene = [(m, COLORS["body"]) for _, m in parts["body"]]
    scene += [(parts["fan"], COLORS["blower"]), (duct, COLORS["duct"])]
    scene += [(m, COLORS[name]) for name, m in zip(("heat_break", "heater_block", "heat_sink", "nozzle"), parts["v6"])]
    scene += [(m, COLORS["hot_end_fan"]) for m in parts.get("hot_end_fan", [])]
    return scene


def render(parts: dict, duct: trimesh.Trimesh, title: str, path: Path) -> Path:
    centre = np.array(NOZZLE_TIP) + np.array([0.0, 0.0, 20.0])
    fig = Figure(figsize=(15, 5.5))
    for column, (label, elev, azim) in enumerate(VIEWS):
        ax = fig.add_subplot(1, 3, column + 1, projection="3d")
        for mesh, color in _scene(parts, duct):
            ax.add_collection3d(
                Poly3DCollection(mesh.triangles, facecolors=_shade(mesh, color), edgecolors="none", linewidths=0)
            )
        for axis, setter in enumerate((ax.set_xlim, ax.set_ylim, ax.set_zlim)):
            setter(centre[axis] - HALF_WIDTH_MM, centre[axis] + HALF_WIDTH_MM)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_title(label, fontsize=10)
    fig.suptitle(title, fontsize=12)
    path.parent.mkdir(parents=True, exist_ok=True)
    FigureCanvasAgg(fig)
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    default_out = Path(artroot.default_root(str(ROOT))) / "v6_grabcad"
    parser.add_argument("--out", type=Path, default=default_out)
    parser.add_argument("--design", default="v2_fs_t35_fl05_rect")
    args = parser.parse_args(argv)
    duct = trimesh.load(paths.design_dir(args.design, create=False) + "/duct.stl")
    for design, name, title in (
        (
            "stock_owner7_s0_v6g",
            "v6_grabcad.png",
            "GrabCAD V6 hot end: block turned like the stock one, heat sink fan to the right seen from the front",
        ),
        ("stock_owner7_s0", "v6_stock.png", "Stock V6 files (block turned to HOT_END_DEGREES), no heat sink fan duct"),
    ):
        print(render(load_parts(dict(DESIGNS[design])), duct, title, args.out / name))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
