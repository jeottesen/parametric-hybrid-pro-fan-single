"""A 3D render of the assembly with the simulated air: the duct, the V6 hot end turned 270 degrees, the bed cone and streamlines of the velocity field of a stored run (issue #21).

    scripts/py -I duct/render_assembly_flow.py <out folder> <design>[,<design> ...] [--scenario cone12_d0.3_f2_gpu_t060]

Streamlines start on a grid across the passage just behind the mouth and across the entry, are followed forward through the field (fourth-order Runge-Kutta, STEP_MM steps) until the air is slower than STOP_MS or leaves the grid, and are coloured by speed. The
duct is drawn translucent so the streamlines inside it show; the view is from the front left and from the side. Nozzle frame, millimetres."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

import base_v2_cq as builder
import exit_region
import mouth_contact as contact

from designs import DESIGNS, load_parts

STEP_MM = 0.3
MAX_STEPS = 700
STOP_MS = 0.4
SPEED_MAX_MS = 12.0
SEEDS_ACROSS = (7, 5)  # seeds across the width and the height of a section
SEED_T = (0.04, 0.9)  # path positions of the seed sections: just behind the entry, just behind the mouth
VIEW_MIN, VIEW_MAX = np.array([-46.0, -22.0, -12.3]), np.array([26.0, 52.0, 24.0])
CLIP_Z_MM = 24.0  # the heat sink above this is cut off in the picture
CONE = dict(bed_z=-12.3, top_z=-0.3, top_radius=2.5, slope_degrees=45.0)


def seeds(spec: dict) -> np.ndarray:
    """points on grids across the passage at the SEED_T sections (nozzle frame)"""
    points = []
    for t in SEED_T:
        centre, _, side, up, (w0, h0) = builder.frame_at(spec, t)
        width, height = builder.size_at(spec, t, w0, h0)
        for a in np.linspace(-0.4, 0.4, SEEDS_ACROSS[0]):
            for b in np.linspace(-0.4, 0.4, SEEDS_ACROSS[1]):
                points.append(centre + side * a * width + up * b * height)
    return np.array(points)


def streamline(at, start: np.ndarray) -> np.ndarray:
    """one streamline from `start` (assembly frame), followed forward"""
    path = [start]
    point = start
    for _ in range(MAX_STEPS):
        k1 = at(point[None])[0]
        speed = np.linalg.norm(k1)
        if speed < STOP_MS:
            break
        step = STEP_MM
        k2 = at((point + 0.5 * step * k1 / speed)[None])[0]
        k3 = at((point + 0.5 * step * k2 / max(np.linalg.norm(k2), 1e-9))[None])[0]
        k4 = at((point + step * k3 / max(np.linalg.norm(k3), 1e-9))[None])[0]
        direction = (
            k1 / speed
            + 2 * k2 / max(np.linalg.norm(k2), 1e-9)
            + 2 * k3 / max(np.linalg.norm(k3), 1e-9)
            + k4 / max(np.linalg.norm(k4), 1e-9)
        )
        point = point + step * direction / 6.0
        path.append(point)
    return np.array(path)


def _mesh_collection(mesh: trimesh.Trimesh, colour: str, alpha: float) -> Poly3DCollection:
    shade = np.clip(
        0.55 + 0.45 * np.abs(mesh.face_normals @ np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])),
        0.3,
        1.0,
    )
    base = np.array(matplotlib_rgb(colour))
    colours = np.hstack([base[None, :] * shade[:, None], np.full((len(shade), 1), alpha)])
    return Poly3DCollection(mesh.triangles, facecolors=colours, linewidths=0)


def matplotlib_rgb(colour: str) -> tuple[float, float, float]:
    from matplotlib.colors import to_rgb

    return to_rgb(colour)


def assembly(design: str) -> list[tuple[trimesh.Trimesh, str, float]]:
    """(mesh in the nozzle frame, colour, opacity) of the duct, the hot end and the cone"""
    _, folder = contact.load_design(design)
    duct = exit_region._to_nozzle_frame(trimesh.load(folder / "duct.stl"))
    parts = [(duct, "#b0b0b0", 0.3)]
    for mesh in load_parts(dict(DESIGNS[exit_region.STOCK_DESIGN]))["v6"]:
        shape = exit_region._to_nozzle_frame(mesh)
        shape = trimesh.intersections.slice_mesh_plane(shape, [0.0, 0.0, -1.0], [0.0, 0.0, CLIP_Z_MM], cap=False)
        parts.append((shape, "#c9a227", 1.0))
    height = CONE["top_z"] - CONE["bed_z"]
    bottom = CONE["top_radius"] + height / np.tan(np.radians(CONE["slope_degrees"]))
    profile = np.array(
        [[0.0, CONE["bed_z"]], [bottom, CONE["bed_z"]], [CONE["top_radius"], CONE["top_z"]], [0.0, CONE["top_z"]]]
    )
    parts.append((trimesh.creation.revolve(profile, sections=48), "#d98cb3", 0.9))
    return parts


def render(designs: list[str], scenario: str, out: Path) -> Path:
    fig = Figure(figsize=(9.5 * len(designs), 8.5))
    FigureCanvasAgg(fig)
    norm = Normalize(0, SPEED_MAX_MS)
    for column, design in enumerate(designs):
        spec, _ = contact.load_design(design)
        at = contact.speed_field(contact.default_sim(design, scenario))
        starts = seeds(spec) + builder.NOZ
        lines = [streamline(at, s) - builder.NOZ for s in starts]
        speeds = [
            np.linalg.norm(at(line[:-1] + builder.NOZ), axis=1) if len(line) > 1 else np.zeros(0) for line in lines
        ]
        segments = np.concatenate([np.stack([line[:-1], line[1:]], axis=1) for line in lines if len(line) > 1])
        colours = ScalarMappable(norm=norm, cmap="viridis").to_rgba(np.concatenate([s for s in speeds if len(s)]))
        for row, (elev, azim, label) in enumerate(
            ((24, -58, "from the front left"), (0, 0, "from the side, the blower to the right"))
        ):
            ax = fig.add_subplot(2, len(designs), row * len(designs) + column + 1, projection="3d")
            for mesh, colour, alpha in assembly(design):
                ax.add_collection3d(_mesh_collection(mesh, colour, alpha))
            ax.add_collection3d(Line3DCollection(segments, colors=colours, linewidths=1.5))
            ax.set_xlim(VIEW_MIN[0], VIEW_MAX[0])
            ax.set_ylim(VIEW_MIN[1], VIEW_MAX[1])
            ax.set_zlim(VIEW_MIN[2], VIEW_MAX[2])
            ax.set_box_aspect(tuple(VIEW_MAX - VIEW_MIN))
            ax.view_init(elev=elev, azim=azim)
            ax.set_title(f"{design} ({label})", fontsize=9)
    fig.colorbar(
        ScalarMappable(norm=norm, cmap="viridis"), ax=fig.axes, shrink=0.5, label="speed along the streamline (m/s)"
    )
    fig.suptitle(
        f"The assembly with the simulated air ({scenario}): duct (grey, translucent), V6 hot end (gold), bed cone (pink)",
        fontsize=11,
    )
    path = out / "assembly_flow.png"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("designs", help="design names, comma separated")
    parser.add_argument("--scenario", default=contact.DEFAULT_SCENARIO)
    args = parser.parse_args(argv)
    print(render(args.designs.split(","), args.scenario, args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
