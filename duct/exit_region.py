"""Where may the exit point P3 of a duct be? The spots around the nozzle that the fixed parts of the assembly leave free (issue #17, #20).

    python3 -I duct/exit_region.py <out.npz> [--pitch 0.75]      compute the allowed-spot grids for the stock assembly with the hot end turned by 0, 90, 180 and 270 degrees
    mise run render-exit-region <out.npz> [--docs]               the pictures (3D, with the assembly)

Only the point P3 (the centre of the mouth) is tested, not the size or shape of the mouth. The mount/shroud of the stock Hybrid is not an obstacle (the new duct replaces it and is fused to the mount); the blower, the hot end and the rest are.
Then the aim: the air has to reach the extrusion point PX, just below the nozzle tip (`PX_DEPTH_MM`, the middle of 0.5 to 2 mm), at a downward angle in AIM_BAND_DEGREES (15 to 45: short nozzles like 30, long melt zones 15 to 25). For every allowed spot the straight line to PX is tested against the V6 hot end (a line that crosses it would blast the heater block or the
nozzle: invalid). A spot is allowed when it is (1) at least TIP_MIN_MM above the nozzle tip, (2) at least CLEAR_MIN_MM from the heater block, (3) at least POINT_CLEARANCE_MM from every
other part of the assembly and not inside one (the rest of the hot end, the carriage, the bearing traps, the IR mount, the fan mount and the blower housing), all as distance fields of
voxelised parts. For every blocked spot the part that blocks it is recorded. The whole V6 hot end can be turned about the nozzle axis (`rotate_about_vertical`); the stock Hybrid is at 0 degrees and the BB Dual shroud (not modelled: it only replaces the stock mount) needs 270 degrees.
Everything is in the nozzle frame (millimetres, origin at the nozzle tip, z up)."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.ndimage import distance_transform_edt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "duct"))
sys.path.insert(0, str(ROOT / "sim"))
sys.path.insert(0, str(ROOT))

from geom import limits

import designs
from designs import DESIGNS, load_parts

NOZZLE_TIP = np.array(designs.NOZZLE_TIP)  # the nozzle tip in the assembly frame (sim/blower.py)
POINT_CLEARANCE_MM = 0.5
HEATER_BLOCK_VOLUME_MM3 = (3000, 3300)  # the parts of the V6 files are told apart by their volume
HEATSINK_MIN_VOLUME_MM3 = 5000
HEAT_BREAK_MIN_VOLUME_MM3 = 400
STOCK_DESIGN = "stock_owner7_s0"
BOX_MIN = np.array([-40.0, -40.0, -1.0])
BOX_MAX = np.array([40.0, 40.0, 30.0])
ALLOWED, UNDER_TIP, NEAR_BLOCK, NEAR_PART = 0, 1, 2, 3  # codes of a spot
PX_DEPTH_MM = 1.25  # PX is this far below the nozzle tip, on the nozzle axis: the middle of the usual 0.5 to 2 mm (higher blasts the heater block and nozzle, lower the first layer)
AIM_BAND_DEGREES = (
    15.0,
    45.0,
)  # the wanted downward angle of the air toward PX (short nozzles about 30, long melt zones 15 to 25; not settled)
LINE_CLEARANCE_MM = 0.0  # how far the line to PX has to stay from the hot end (0: it only must not cross it)
EXCLUDED_PARTS = {
    STOCK_DESIGN: ("fan mount",)
}  # the stock Hybrid shroud / mount is replaced by the new duct: not an obstacle for P3


def hot_end_part_names(meshes: list[trimesh.Trimesh]) -> list[str]:
    """the name of each V6 mesh: heater block, heatsink, heat break or nozzle (by volume)"""
    names = []
    for mesh in meshes:
        volume = abs(mesh.volume)
        if HEATER_BLOCK_VOLUME_MM3[0] < volume < HEATER_BLOCK_VOLUME_MM3[1]:
            names.append("heater block")
        elif volume > HEATSINK_MIN_VOLUME_MM3:
            names.append("heatsink")
        elif volume > HEAT_BREAK_MIN_VOLUME_MM3:
            names.append("heat break")
        else:
            names.append("nozzle")
    return names


def rotate_about_vertical(mesh: trimesh.Trimesh, degrees: float) -> trimesh.Trimesh:
    """a copy of `mesh` turned about the vertical line through the nozzle axis (x = y = 0 in the nozzle frame)"""
    angle = np.radians(degrees)
    rotation = np.array([[np.cos(angle), -np.sin(angle), 0.0], [np.sin(angle), np.cos(angle), 0.0], [0.0, 0.0, 1.0]])
    turned = mesh.copy()
    turned.vertices = turned.vertices @ rotation.T
    return turned


def _to_nozzle_frame(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    shifted = mesh.copy()
    shifted.vertices = shifted.vertices - NOZZLE_TIP
    return shifted


def _part_name(file_name: str) -> str:
    stem = Path(file_name).stem.lower()
    for key, name in (
        ("carriage", "carriage"),
        ("trap_front", "bearing trap front"),
        ("trap_rear", "bearing trap rear"),
        ("bearing_trap_front", "bearing trap front"),
        ("bearing_trap_rear", "bearing trap rear"),
        ("ir_mount", "IR mount"),
        ("fan_mount", "fan mount"),
    ):
        if key in stem:
            return name
    return stem


class Grid:
    """the voxel grid of the study: origin, pitch and shape, and conversion of voxelised meshes to occupancy arrays"""

    def __init__(self, pitch: float, box_min: np.ndarray = BOX_MIN, box_max: np.ndarray = BOX_MAX) -> None:
        self.pitch = pitch
        self.box_min = np.asarray(box_min, dtype=float)
        self.shape = tuple(int(np.ceil(extent / pitch)) for extent in np.asarray(box_max) - self.box_min)

    def centres(self, axis: int) -> np.ndarray:
        return self.box_min[axis] + (np.arange(self.shape[axis]) + 0.5) * self.pitch

    def occupancy(self, mesh: trimesh.Trimesh) -> np.ndarray:
        """boolean array of the voxels inside `mesh` (a hollow part counts as solid: nothing may be placed inside it)"""
        low, high = mesh.bounds
        grid_high = self.box_min + np.array(self.shape) * self.pitch
        if (high < self.box_min).any() or (low > grid_high).any():
            return np.zeros(
                self.shape, dtype=bool
            )  # a part outside the grid blocks nothing in it, and voxelising it whole costs gigabytes
        solid = mesh.voxelized(self.pitch).fill()
        points = np.asarray(solid.points)
        index = np.floor((points - self.box_min) / self.pitch).astype(int)
        keep = np.all((index >= 0) & (index < np.array(self.shape)), axis=1)
        occupied = np.zeros(self.shape, dtype=bool)
        occupied[tuple(index[keep].T)] = True
        return occupied

    def distance(self, occupied: np.ndarray) -> np.ndarray:
        """distance (mm) from every voxel to the nearest occupied voxel (0 inside); a large value when nothing is occupied"""
        if not occupied.any():
            return np.full(self.shape, 1e3)
        return distance_transform_edt(~occupied, sampling=self.pitch)


class Assembly:
    """the parts of one assembly as voxel occupancy: the V6 hot end (turnable about the nozzle axis), and the fixed parts by name"""

    def __init__(self, grid: Grid, design: str = STOCK_DESIGN) -> None:
        parts = load_parts(
            dict(DESIGNS[design], hot_end_degrees=0.0)
        )  # the study turns the hot end itself, from the stock files' 0 degrees
        self.grid = grid
        self.design = design
        hot_end = [_to_nozzle_frame(m) for m in parts["v6"]]
        self.block_index = hot_end_part_names(hot_end).index("heater block")
        self.hot_end = hot_end
        self.fixed: dict[str, np.ndarray] = {}
        for file_name, mesh in parts["body"]:
            name = _part_name(file_name)
            if name not in EXCLUDED_PARTS.get(design, ()):
                self.fixed[name] = grid.occupancy(_to_nozzle_frame(mesh))
        if parts.get("fan") is not None:
            self.fixed["blower housing"] = grid.occupancy(_to_nozzle_frame(parts["fan"]))
        self._fixed_distance = {name: grid.distance(occ) for name, occ in self.fixed.items()}

    def classify(self, hot_end_degrees: float) -> tuple[np.ndarray, list[str], np.ndarray]:
        """(code of every voxel, names of the parts that can block, index of the nearest blocking part for the voxels that are NEAR_PART) for the hot end turned by `hot_end_degrees`"""
        grid = self.grid
        turned = [grid.occupancy(rotate_about_vertical(mesh, hot_end_degrees)) for mesh in self.hot_end]
        block_distance = grid.distance(turned[self.block_index])
        names = ["rest of the hot end"] + list(self.fixed)
        part_distances = [
            grid.distance(np.logical_or.reduce([t for i, t in enumerate(turned) if i != self.block_index]))
        ] + [self._fixed_distance[n] for n in self.fixed]
        stacked = np.stack(part_distances)
        nearest_part = stacked.argmin(axis=0).astype(np.int8)
        nearest_distance = stacked.min(axis=0)
        z = np.broadcast_to(grid.centres(2)[None, None, :], grid.shape)
        code = np.full(grid.shape, ALLOWED, dtype=np.uint8)
        code[nearest_distance < POINT_CLEARANCE_MM] = NEAR_PART
        code[block_distance < limits.CLEAR_MIN_MM] = NEAR_BLOCK
        code[z < limits.TIP_MIN_MM] = UNDER_TIP
        return code, names, nearest_part

    def hot_end_collision_mm3(self, hot_end_degrees: float) -> float:
        """volume of the turned hot end that lies inside the fixed parts (0 means it can be turned that far in this assembly)"""
        grid = self.grid
        turned = np.logical_or.reduce([grid.occupancy(rotate_about_vertical(m, hot_end_degrees)) for m in self.hot_end])
        fixed = np.logical_or.reduce(list(self.fixed.values()))
        return float((turned & fixed).sum() * grid.pitch**3)


def extrusion_point(depth: float = PX_DEPTH_MM) -> np.ndarray:
    """PX: on the nozzle axis, `depth` mm below the nozzle tip"""
    return np.array([0.0, 0.0, -depth])


def aim_angle_degrees(points: np.ndarray, px: np.ndarray) -> np.ndarray:
    """downward angle (degrees below horizontal) of the straight line from each point to PX"""
    delta = points - px
    return np.degrees(np.arctan2(delta[:, 2], np.hypot(delta[:, 0], delta[:, 1])))


def line_crosses(
    grid: Grid, occupied: np.ndarray, points: np.ndarray, px: np.ndarray, chunk: int = 20000
) -> np.ndarray:
    """for each point, whether the straight line to `px` passes through an occupied voxel (sampled every half voxel); with LINE_CLEARANCE_MM the occupancy is first grown by that distance"""
    if LINE_CLEARANCE_MM > 0:
        occupied = grid.distance(occupied) < LINE_CLEARANCE_MM
    crosses = np.zeros(len(points), dtype=bool)
    shape = np.array(grid.shape)
    for start in range(0, len(points), chunk):
        part = points[start : start + chunk]
        length = np.linalg.norm(part - px, axis=1).max()
        count = int(np.ceil(length / (grid.pitch / 2))) + 1
        steps = np.linspace(0.0, 1.0, count)
        samples = px[None, None, :] + (part[:, None, :] - px[None, None, :]) * steps[None, :, None]
        index = np.floor((samples - grid.box_min) / grid.pitch).astype(int)
        inside = np.all((index >= 0) & (index < shape), axis=2)
        hit = np.zeros(inside.shape, dtype=bool)
        valid = np.where(inside)
        hit[valid] = occupied[tuple(index[valid].T)]
        crosses[start : start + chunk] = hit.any(axis=1)
    return crosses


def aim_grid(
    assembly: Assembly, code: np.ndarray, hot_end_degrees: float, px: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """(angle of the line to PX in degrees, NaN where the spot is not allowed; True where that line crosses the hot end) for the voxels of `code`"""
    grid = assembly.grid
    allowed = np.argwhere(code == ALLOWED)
    centres = grid.box_min + (allowed + 0.5) * grid.pitch
    hot_end = np.logical_or.reduce(
        [grid.occupancy(rotate_about_vertical(m, hot_end_degrees)) for m in assembly.hot_end]
    )
    angle = np.full(grid.shape, np.nan, dtype=np.float32)
    crossing = np.zeros(grid.shape, dtype=bool)
    angle[tuple(allowed.T)] = aim_angle_degrees(centres, px)
    crossing[tuple(allowed.T)] = line_crosses(grid, hot_end, centres, px)
    return angle, crossing


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--pitch", type=float, default=0.75)
    args = parser.parse_args(argv)
    grid = Grid(args.pitch)
    stock = Assembly(grid, STOCK_DESIGN)
    angles = [0.0, 90.0, 180.0, 270.0]
    codes, nearest, names, aim_angles, crossings = [], [], [], [], []
    px = extrusion_point()
    for assembly, degrees in [(stock, a) for a in angles]:
        code, part_names, nearest_part = assembly.classify(degrees)
        angle, crossing = aim_grid(assembly, code, degrees, px)
        codes.append(code)
        nearest.append(nearest_part)
        names.append(part_names)
        aim_angles.append(angle)
        crossings.append(crossing)
    sweep = np.arange(0.0, 360.0, 15.0)
    collisions = np.array([stock.hot_end_collision_mm3(a) for a in sweep])
    np.savez_compressed(
        args.out,
        aim_angle=np.stack(aim_angles),
        crossing=np.stack(crossings),
        px=px,
        codes=np.stack(codes),
        nearest=np.stack(nearest),
        part_names=np.array(names, dtype=object),
        pitch=grid.pitch,
        box_min=grid.box_min,
        angles=np.array(angles),
        sweep=sweep,
        collisions=collisions,
    )
    labels = [f"hot end at {a:.0f} degrees" for a in angles]
    for label, code, part_names, nearest_part in zip(labels, codes, names, nearest, strict=True):
        free = (code == ALLOWED).mean()
        blocked_by_part = {
            name: int(((code == NEAR_PART) & (nearest_part == i)).sum()) for i, name in enumerate(part_names)
        }
        print(
            f"{label}: {100 * free:.1f} % of the box allowed; blocked by a part: {dict(sorted(blocked_by_part.items(), key=lambda kv: -kv[1]))}"
        )
    for label, angle, crossing in zip(labels, aim_angles, crossings, strict=True):
        spots = ~np.isnan(angle)
        valid = spots & ~crossing
        good = valid & (angle >= AIM_BAND_DEGREES[0]) & (angle <= AIM_BAND_DEGREES[1])
        print(
            f"{label}: {spots.sum()} allowed spots, line to PX crosses the hot end for {(spots & crossing).sum()}, valid {valid.sum()}, valid with the aim in 30 to 45 degrees: {good.sum()} ({good.sum() * grid.pitch**3:.0f} mm3)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
