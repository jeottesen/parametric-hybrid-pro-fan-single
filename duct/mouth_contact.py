"""Where does the air touch the faces around the mouth? (issue #21)

    scripts/py -I duct/mouth_contact.py <design name> <sim folder> <out folder>

Takes the printed duct (duct.stl), tags every face within RADIUS_MM of the mouth centre and samples the simulated velocity a little way out from it, on the fluid side. Tags:
  inside   the face lies on the passage surface (air.stl): floor, roof or side of the passage, the +u side being the floor at the exit (the side that faces down)
  outside  every other face of the printed duct: the underside (floor), the top (roof), the sides and the back of the exterior
  rim      the end face of the mouth: a face that looks along the flow at the exit plane
The contact of a face is the speed of the air SAMPLE_OFFSETS_MM from it (area-weighted over the group), the share of that speed that runs along the face (a jet skimming a wall) and the share of the area that sees more than TOUCHED_MS.
The mouth's own parameters (exit.w, exit.h, section.n, the aim, the floor height) are drawn on the pictures. Speeds are in m/s with the project's 75 m/s per lattice unit scale."""

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize
from matplotlib.figure import Figure
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.ndimage import map_coordinates

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

RADIUS_MM = 14.0  # faces within this distance of the mouth centre
INSIDE_DISTANCE_MM = 0.05  # a face this close to the passage surface is an inside face
SAMPLE_OFFSETS_MM = (0.6, 1.0, 1.6)  # how far out from a face the speed is read (the grid is 0.5 mm)
TOUCHED_MS = 1.0  # a face "sees" the air above this speed
METRES_PER_SECOND_PER_LATTICE = 75.0  # sim/post_v2.py
FACING = 0.7  # |cos| above which a face counts as looking along an axis of the mouth frame
RIM_DEPTH_MM = 0.4  # the rim is the end face: faces looking along the flow this close to the exit plane
SPEED_MAX_MS = 12.0  # top of the colour scale
LAST_MM = 3.0  # "the last millimetres": faces this close to the exit plane (upstream of it) are the lip of the mouth, the rest of the window is the passage and exterior behind it


def load_design(name: str) -> tuple[dict, Path]:
    """(spec, artifact folder of the design)"""
    from geom import paths as PA
    from geom import spec as SPEC

    spec = SPEC.load_spec(ROOT / "duct" / "params" / f"{name}.json")
    return spec, Path(PA.design_dir(name, create=False))


DEFAULT_SCENARIO = "cone12_f2_gpu_t060"


def default_sim(name: str, scenario: str = DEFAULT_SCENARIO) -> Path:
    """the simulation folder of run `scenario` (by default the standard 0.5 mm run) of design `name`"""
    return load_design(name)[1] / "sim" / scenario


def mouth_frame(spec: dict) -> dict:
    """the mouth in the assembly frame: centre, flow direction, side and floor (+u) directions, half width and half height"""
    import base_v2_cq as builder

    centre, flow, side, up, _ = builder.frame_at(spec, 1.0)
    return {
        "centre": np.asarray(centre) + builder.NOZ,
        "flow": np.asarray(flow),
        "side": np.asarray(side),
        "u": np.asarray(up),
        "a": spec["exit"]["w"] / 2,
        "b": spec["exit"]["h"] / 2,
    }


def tag_faces(duct: trimesh.Trimesh, air: trimesh.Trimesh, frame: dict) -> dict:
    """for the faces of `duct` within RADIUS_MM of the mouth: indices, tag (inside / outside / rim), place (floor / roof / side / other) and the coordinates (side, u, flow) of the centroids in the mouth frame"""
    centroids = duct.triangles_center
    offset = centroids - frame["centre"]
    near = np.nonzero(np.linalg.norm(offset, axis=1) < RADIUS_MM)[0]
    normals = duct.face_normals[near]
    local = np.stack([offset[near] @ frame["side"], offset[near] @ frame["u"], offset[near] @ frame["flow"]], axis=1)
    distance = np.abs(trimesh.proximity.signed_distance(air, centroids[near]))
    inside = distance < INSIDE_DISTANCE_MM
    along_u = normals @ frame["u"]
    along_side = normals @ frame["side"]
    along_flow = normals @ frame["flow"]
    rim = ~inside & (along_flow > FACING) & (np.abs(local[:, 2]) < RIM_DEPTH_MM)
    tag = np.where(rim, "rim", np.where(inside, "inside", "outside"))
    # the floor is the +u side: the outward normal of an outside floor face points +u, of an inside floor face (into the passage) -u
    sign = np.where(inside, -1.0, 1.0)
    place = np.full(len(near), "other", dtype=object)
    place[np.abs(along_side) > FACING] = "side"
    place[sign * along_u > FACING] = "floor"
    place[sign * along_u < -FACING] = "roof"
    return {"index": near, "tag": tag, "place": place, "local": local, "normals": normals}


def speed_field(sim: Path):
    """(interpolator of the speed vector in m/s at assembly-frame points, normalised by the fluid cells around)"""
    data = np.load(sim / "res_res.npz")
    origin, dx = data["origin"], float(data["dx"])
    fluid = (~data["solid"]).astype(np.float32)
    components = [np.where(data["solid"], 0.0, data[k]) * METRES_PER_SECOND_PER_LATTICE for k in ("ux", "uy", "uz")]

    def at(points: np.ndarray) -> np.ndarray:
        index = ((points - origin) / dx - 0.5).T
        weight = map_coordinates(fluid, index, order=1, mode="nearest")
        return np.stack([map_coordinates(c, index, order=1, mode="nearest") for c in components], axis=1) / np.maximum(
            weight[:, None], 1e-3
        )

    return at


def contact(duct: trimesh.Trimesh, tags: dict, at) -> dict:
    """per face: speed at the sample offsets, share along the face; returns arrays aligned with tags['index']"""
    centroids = duct.triangles_center[tags["index"]]
    speeds, along = [], []
    for offset in SAMPLE_OFFSETS_MM:
        velocity = at(centroids + tags["normals"] * offset)
        speed = np.linalg.norm(velocity, axis=1)
        normal_part = np.abs((velocity * tags["normals"]).sum(axis=1))
        speeds.append(speed)
        along.append(np.sqrt(np.maximum(speed**2 - normal_part**2, 0.0)) / np.maximum(speed, 1e-6))
    return {"speed": np.mean(speeds, axis=0), "along": np.mean(along, axis=0)}


def summarise(duct: trimesh.Trimesh, tags: dict, flow: dict) -> list[dict]:
    """one row per (tag, place, where): faces, area, area-weighted mean speed, the share of it along the face, the share of the area above TOUCHED_MS; `where` is the last LAST_MM before the exit plane or the part behind it"""
    area = duct.area_faces[tags["index"]]
    last = tags["local"][:, 2] > -LAST_MM
    rows = []
    for tag, place, where in itertools.product(
        ("inside", "outside", "rim"), ("floor", "roof", "side", "other"), ("last", "behind")
    ):
        pick = (tags["tag"] == tag) & (tags["place"] == place) & (last == (where == "last"))
        if not pick.any():
            continue
        weight = area[pick]
        rows.append(
            {
                "tag": tag,
                "place": place,
                "where": where,
                "faces": int(pick.sum()),
                "area_mm2": float(weight.sum()),
                "speed_ms": float(np.average(flow["speed"][pick], weights=weight)),
                "along_share": float(np.average(flow["along"][pick], weights=weight)),
                "touched_share": float(weight[flow["speed"][pick] > TOUCHED_MS].sum() / weight.sum()),
            }
        )
    return rows


def _mouth_outline(frame: dict, n: float) -> np.ndarray:
    import base_v2_cq as builder

    outline = builder.superellipse(-frame["a"], frame["a"], -frame["b"], frame["b"], n)
    return frame["centre"] + outline[:, :1] * frame["side"] + outline[:, 1:] * frame["u"]


def render(duct: trimesh.Trimesh, tags: dict, flow: dict, frame: dict, spec: dict, out: Path) -> Path:
    """two rows (inside faces, outside faces) of three views each, the faces coloured by the speed next to them, the mouth outline and the aim in red"""
    fig = Figure(figsize=(21, 11))
    FigureCanvasAgg(fig)
    triangles = duct.triangles[tags["index"]]
    colours = ScalarMappable(norm=Normalize(0, SPEED_MAX_MS), cmap="viridis").to_rgba(flow["speed"])
    outline = _mouth_outline(frame, spec["section"].get("n", 2.0))
    views = ((20, -60), (-25, -60), (70, -90))
    for row, tag in enumerate(("inside", "outside")):
        for col, (elev, azim) in enumerate(views):
            ax = fig.add_subplot(2, 3, row * 3 + col + 1, projection="3d")
            pick = np.isin(tags["tag"], (tag, "rim"))
            ax.add_collection3d(Poly3DCollection(triangles[pick], facecolors=colours[pick], linewidths=0))
            closed = np.vstack([outline, outline[:1]])
            ax.plot(*closed.T, color="#e41a1c", linewidth=2)
            tip = frame["centre"] + frame["flow"] * 8.0
            ax.plot(*np.stack([frame["centre"], tip]).T, color="#e41a1c", linewidth=1.5, linestyle="--")
            low, high = frame["centre"] - RADIUS_MM, frame["centre"] + RADIUS_MM
            ax.set_xlim(low[0], high[0])
            ax.set_ylim(low[1], high[1])
            ax.set_zlim(low[2], high[2])
            ax.set_box_aspect((1, 1, 1))
            ax.view_init(elev=elev, azim=azim)
            ax.set_title(f"{tag} faces ({'view below' if elev < 0 else 'view above'})", fontsize=9)
    fig.colorbar(
        ScalarMappable(norm=Normalize(0, SPEED_MAX_MS), cmap="viridis"),
        ax=fig.axes,
        shrink=0.5,
        label="speed next to the face (m/s)",
    )
    fig.suptitle(
        f"{spec['name']}: air next to the faces around the mouth (red: the mouth outline from exit.w, exit.h, section.n; dashed: the aim)",
        fontsize=11,
    )
    path = out / "contact.png"
    out.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


RING_DEPTHS_MM = (0.3, 1.5, 3.0, 6.0)  # sections this far upstream of the exit plane
RING_STEP_MM = 0.25


def _wall_loops(duct: trimesh.Trimesh, frame: dict, depth: float) -> list[np.ndarray]:
    """the closed outlines (points in the assembly frame) in which the duct is cut by the plane `depth` mm upstream of the exit plane, the inner one (the passage) and the outer one (the exterior), resampled every RING_STEP_MM"""
    section = duct.section(plane_origin=frame["centre"] - frame["flow"] * depth, plane_normal=frame["flow"])
    loops = []
    for line in section.discrete if section is not None else []:
        closed = np.asarray(line)
        length = np.linalg.norm(np.diff(closed, axis=0), axis=1)
        if len(closed) < 8 or np.linalg.norm(closed[0] - closed[-1]) > 1e-6:
            continue
        along = np.concatenate([[0.0], np.cumsum(length)])
        count = max(16, int(along[-1] / RING_STEP_MM))
        loops.append(
            np.stack(
                [np.interp(np.linspace(0, along[-1], count, endpoint=False), along, closed[:, k]) for k in range(3)],
                axis=1,
            )
        )
    loops.sort(key=lambda loop: np.ptp(loop @ frame["side"]) * np.ptp(loop @ frame["u"]))
    return loops


def render_rings(duct: trimesh.Trimesh, frame: dict, spec: dict, at, out: Path) -> Path:
    """sections of the mouth region seen along the flow: for four distances behind the exit plane the passage wall (inside faces, the inner loop) and the exterior (outside faces, the outer loop), each point coloured by the speed of the air next to it, the mouth outline of the parameters in red.
    Side offsets are drawn to scale; the floor (+u side) is at the bottom"""
    fig = Figure(figsize=(5 * len(RING_DEPTHS_MM), 5.2))
    FigureCanvasAgg(fig)
    axes = fig.subplots(1, len(RING_DEPTHS_MM))
    norm = Normalize(0, SPEED_MAX_MS)
    outline = _mouth_outline(frame, spec["section"].get("n", 2.0)) - frame["centre"]
    for ax, depth in zip(axes, RING_DEPTHS_MM, strict=True):
        loops = _wall_loops(duct, frame, depth)
        for loop, direction in zip(loops[:2], (+1.0, -1.0), strict=False):
            centre = loop.mean(axis=0)
            outward = loop - centre
            outward /= np.maximum(np.linalg.norm(outward, axis=1, keepdims=True), 1e-9)
            # the fluid of the inner loop is inside it (toward the centre), the fluid of the outer loop outside
            speed = np.linalg.norm(at(loop - direction * outward * 1.0), axis=1)
            local = loop - frame["centre"]
            ax.scatter(
                local @ frame["side"], -(local @ frame["u"]), c=speed, cmap="viridis", norm=norm, s=14, linewidths=0
            )
        ax.plot(outline @ frame["side"], -(outline @ frame["u"]), color="#e41a1c", linewidth=1.5)
        ax.set_aspect("equal")
        ax.set_title(f"{depth:g} mm behind the exit plane", fontsize=9)
        ax.set_xlabel("side (mm)")
    axes[0].set_ylabel("height, floor at the bottom (mm)")
    fig.colorbar(
        ScalarMappable(norm=norm, cmap="viridis"), ax=list(axes), shrink=0.7, label="speed 1 mm from the wall (m/s)"
    )
    fig.suptitle(
        f"{spec['name']}: inner ring = inside faces (passage), outer ring = outside faces (exterior); red = the mouth outline of exit.w, exit.h, section.n",
        fontsize=10,
    )
    path = out / "rings.png"
    fig.savefig(path, dpi=110, facecolor="white", bbox_inches="tight")
    return path


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("name")
    parser.add_argument("sim", type=Path, help="the simulation folder, or - for the design's standard run")
    parser.add_argument("out", type=Path)
    args = parser.parse_args(argv)
    sim = default_sim(args.name) if str(args.sim) == "-" else args.sim
    spec, folder = load_design(args.name)
    duct = trimesh.load(folder / "duct.stl")
    air = trimesh.load(folder / "parts" / "air.stl")
    frame = mouth_frame(spec)
    tags = tag_faces(duct, air, frame)
    flow = contact(duct, tags, speed_field(sim))
    rows = summarise(duct, tags, flow)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "contact.json").write_text(json.dumps(rows, indent=1))
    for row in rows:
        print(
            f"{row['tag']:8s} {row['place']:6s} {row['where']:6s} faces {row['faces']:5d} area {row['area_mm2']:7.1f} mm2  speed {row['speed_ms']:5.2f} m/s  along {100 * row['along_share']:3.0f} %  touched {100 * row['touched_share']:3.0f} %"
        )
    print(render(duct, tags, flow, frame, spec, args.out))
    print(render_rings(duct, frame, spec, speed_field(sim), args.out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
