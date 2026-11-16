"""The search space of the exit point P3 with the constraints so far, on a fine grid around PX (issue #20).

    python3 -I duct/exit_constraints.py <sweep.npz> <out.npz> [--rotation 270] [--block-min 5] [--px-max 20] [--z-min 3] [--pitch 0.5]
    mise run render-exit-region <out.npz> --constrained  (the pictures)

A spot of the grid is kept when (1) the parts of the assembly leave it free (exit_region: at least TIP_MIN_MM above the tip, CLEAR_MIN_MM from the heater block, POINT_CLEARANCE_MM from the other parts), (2) the straight
line to PX does not meet the hot end (looked up in the exact ray table of aim_sweep.py: the voxels are too coarse for the nozzle tip), (3) the line is inside AIM_BAND_DEGREES below horizontal, (4) it is at least
`--block-min` from the heater block and (5) at most `--px-max` from PX and (6) at least `--z-min` above the nozzle tip. PX is `exit_region.PX_DEPTH_MM` under the nozzle tip. The hot end is turned by `--rotation` degrees (the duct assembly uses `HOT_END_DEGREES`);
the ray table must contain that rotation. Nozzle frame, millimetres."""

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "sim"))

import exit_region

from designs import HOT_END_DEGREES

BLOCK_MIN_MM = 5.0  # the stock Hybrid mouth centre is 5.4 mm from the heater block, fl05's 7.2 mm
PX_MAX_MM = 20.0  # the stock mouth centre is 13 mm from PX, fl05's 16 mm
Z_MIN_MM = 3.0  # duct underside 1.5 to 2.5 mm above the tip plus half a 3 to 3.7 mm mouth
PITCH_MM = 0.5
GRID_HALF_WIDTH_MM = (
    PX_MAX_MM + 1.0
)  # the grid covers the range around PX only: a finer grid over the whole study box does not fit in memory
GRID_TOP_MM = 20.0


@dataclass(frozen=True)
class Limits:
    """the static limits on P3 (mm): distance from the heater block, from PX, and height above the tip"""

    block_min: float = BLOCK_MIN_MM
    px_max: float = PX_MAX_MM
    z_min: float = Z_MIN_MM


def _clear_limit(clear_mm: np.ndarray, azimuth: np.ndarray, elevation: np.ndarray, sweep: dict) -> np.ndarray:
    """the shortest clear distance of the four ray-table cells around each (azimuth, elevation): conservative at the edges of the table's 5 degree and 1 degree steps"""
    az_step = float(sweep["azimuths"][1] - sweep["azimuths"][0])
    el_first, el_step = float(sweep["elevations"][0]), float(sweep["elevations"][1] - sweep["elevations"][0])
    a0 = np.floor(azimuth / az_step).astype(int)
    e0 = np.clip(np.floor((elevation - el_first) / el_step).astype(int), 0, clear_mm.shape[1] - 2)
    cells = [clear_mm[(a0 + da) % clear_mm.shape[0], e0 + de] for da in (0, 1) for de in (0, 1)]
    return np.minimum.reduce(cells)


def constrained_spots(
    sweep: dict, rotation: float, limits: Limits, pitch: float
) -> tuple[exit_region.Grid, np.ndarray, dict[str, np.ndarray]]:
    """(grid, indices of the kept voxels, per-spot arrays: centre, height, distance to PX, distance to the block, aim angle) for the hot end turned by `rotation` degrees"""
    half = GRID_HALF_WIDTH_MM
    grid = exit_region.Grid(pitch, [-half, -half, -1.0], [half, half, GRID_TOP_MM])
    assembly = exit_region.Assembly(grid)
    code, _, _ = assembly.classify(rotation)
    turned_block = grid.occupancy(exit_region.rotate_about_vertical(assembly.hot_end[assembly.block_index], rotation))
    block_distance = grid.distance(turned_block)
    px = exit_region.extrusion_point()
    depth = int(np.argmin(np.abs(sweep["depths"] - exit_region.PX_DEPTH_MM)))
    clear_mm = sweep["clear_mm"][int(np.argmin(np.abs(sweep["rotations"] - rotation))), depth]
    indices = np.argwhere(code == exit_region.ALLOWED)
    centres = grid.box_min + (indices + 0.5) * pitch
    delta = centres - px
    distance = np.linalg.norm(delta, axis=1)
    near = distance <= limits.px_max
    indices, centres, delta, distance = indices[near], centres[near], delta[near], distance[near]
    azimuth = np.degrees(np.arctan2(delta[:, 1], delta[:, 0])) % 360.0
    elevation = np.degrees(np.arctan2(delta[:, 2], np.hypot(delta[:, 0], delta[:, 1])))
    in_table = (elevation >= sweep["elevations"][0]) & (elevation <= sweep["elevations"][-1])
    line_clear = in_table & (distance <= _clear_limit(clear_mm, azimuth, elevation, sweep))
    in_band = (elevation >= exit_region.AIM_BAND_DEGREES[0]) & (elevation <= exit_region.AIM_BAND_DEGREES[1])
    block = block_distance[tuple(indices.T)]
    steps = {
        "free of the parts": np.ones(len(indices), dtype=bool),
        "clear line to PX": line_clear,
        "aim in the band": line_clear & in_band,
        "block distance": line_clear & in_band & (block >= limits.block_min),
        "height above the tip": line_clear & in_band & (block >= limits.block_min) & (centres[:, 2] >= limits.z_min),
    }
    for name, kept in steps.items():
        print(f"{name}: {int(kept.sum())} spots")
    keep = steps["height above the tip"]
    spots = {
        "centres": centres[keep],
        "px_distance": distance[keep],
        "block_distance": block[keep],
        "aim": elevation[keep],
    }
    return grid, indices[keep], spots


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sweep", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--rotation", type=float, default=HOT_END_DEGREES)
    parser.add_argument("--block-min", type=float, default=BLOCK_MIN_MM)
    parser.add_argument("--px-max", type=float, default=PX_MAX_MM)
    parser.add_argument("--z-min", type=float, default=Z_MIN_MM)
    parser.add_argument("--pitch", type=float, default=PITCH_MM)
    args = parser.parse_args(argv)
    grid, indices, spots = constrained_spots(
        dict(np.load(args.sweep)), args.rotation, Limits(args.block_min, args.px_max, args.z_min), args.pitch
    )
    aim = np.full(grid.shape, np.nan, dtype=np.float32)
    aim[tuple(indices.T)] = spots["aim"]
    np.savez_compressed(
        args.out,
        aim_angle=aim[None],
        crossing=np.zeros((1, *grid.shape), dtype=bool),
        px=exit_region.extrusion_point(),
        box_min=grid.box_min,
        pitch=grid.pitch,
        angles=np.array([args.rotation]),
        half_width=GRID_HALF_WIDTH_MM,
        block_min=args.block_min,
        px_max=args.px_max,
        z_min=args.z_min,
        **spots,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
