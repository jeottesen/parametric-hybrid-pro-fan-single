"""The aim seen from PX outward: for each direction leaving PX, how far does the air have a clear path, and where along it may P3 be? (the reverse of duct/exit_region.py's per-spot test)

    python3 -I duct/aim_sweep.py <out.npz> [--pitch 0.75]

Rays leave PX at every azimuth and at elevations 5 to 70 degrees above horizontal (the aim angle of a P3 on that ray is that elevation), for PX 0.5, 1.25 and 2 mm under the nozzle tip and for the hot end turned by 0 and 180 degrees. A ray is clear until it enters the hot end; P3 may be on the clear part wherever
exit_region marks the spot ALLOWED. Nozzle frame, millimetres."""

import argparse
import sys
from pathlib import Path

import numpy as np
import trimesh

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / "sim"))

import exit_region

PX_DEPTHS_MM = (0.5, 1.25, 2.0)
HOT_END_ROTATIONS = (0.0, 90.0, 180.0, 270.0)
AZIMUTH_STEP_DEGREES = 5.0
ELEVATIONS_DEGREES = np.arange(5.0, 70.5, 1.0)
RAY_CHUNK = 250
MAX_RANGE_MM = 45.0  # rays are followed this far from PX: past the study box anyway


def ray_directions(azimuths: np.ndarray, elevations: np.ndarray) -> np.ndarray:
    """unit vectors, shape (azimuth, elevation, 3), pointing away from PX and up"""
    az, el = np.radians(azimuths)[:, None], np.radians(elevations)[None, :]
    return np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el) * np.ones_like(az)], axis=-1)


def first_hits(hot_end: trimesh.Trimesh, px: np.ndarray, directions: np.ndarray) -> np.ndarray:
    """distance from PX to the first surface of `hot_end` along each direction (inf where a ray misses); exact on the mesh, not on voxels: the nozzle tip is far thinner than a voxel"""
    flat = directions.reshape(-1, 3)
    origins = np.broadcast_to(px, flat.shape)
    distance = np.full(len(flat), np.inf)
    for start in range(0, len(flat), RAY_CHUNK):  # the candidate pairs of one call must fit in the container's memory
        chunk = slice(start, start + RAY_CHUNK)
        locations, ray_index, _ = hot_end.ray.intersects_location(origins[chunk], flat[chunk], multiple_hits=False)
        distance[start + ray_index] = np.linalg.norm(locations - px, axis=1)
    return distance.reshape(directions.shape[:-1])


def sweep_rays(
    grid: exit_region.Grid, hit_mm: np.ndarray, code: np.ndarray, px: np.ndarray, directions: np.ndarray
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(distance from PX to the first hot-end surface or the box edge, distance of the first and of the last spot where P3 may be on the clear stretch; NaN when there is none), in mm, shape of `directions` without the last axis"""
    step = grid.pitch / 2
    distance = np.arange(0.0, MAX_RANGE_MM, step)
    samples = px + directions[..., None, :] * distance[:, None]
    index = np.floor((samples - grid.box_min) / grid.pitch).astype(int)
    inside = np.all((index >= 0) & (index < np.array(grid.shape)), axis=-1)
    flat = tuple(np.clip(index, 0, np.array(grid.shape) - 1).reshape(-1, 3).T)
    # PX itself is below the study box (z < -1): that part of a ray is free, leaving the box anywhere else ends it
    left_box = ~inside & (samples[..., 2] > grid.box_min[2])
    clear = ~np.maximum.accumulate(left_box | (distance >= hit_mm[..., None]), axis=-1)
    allowed = (code[flat].reshape(inside.shape) == exit_region.ALLOWED) & inside & clear
    any_allowed = allowed.any(axis=-1)
    first = np.where(any_allowed, allowed.argmax(axis=-1) * step, np.nan)
    last = np.where(any_allowed, (allowed.shape[-1] - 1 - allowed[..., ::-1].argmax(axis=-1)) * step, np.nan)
    return clear.sum(axis=-1) * step, first, last


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out", type=Path)
    parser.add_argument("--pitch", type=float, default=0.75)
    args = parser.parse_args(argv)
    grid = exit_region.Grid(args.pitch)
    assembly = exit_region.Assembly(grid)
    azimuths = np.arange(0.0, 360.0, AZIMUTH_STEP_DEGREES)
    directions = ray_directions(azimuths, ELEVATIONS_DEGREES)
    clear = np.zeros((len(HOT_END_ROTATIONS), len(PX_DEPTHS_MM), len(azimuths), len(ELEVATIONS_DEGREES)))
    first, last = np.zeros_like(clear), np.zeros_like(clear)
    for r, degrees in enumerate(HOT_END_ROTATIONS):
        code, _, _ = assembly.classify(degrees)
        hot_end = trimesh.util.concatenate([exit_region.rotate_about_vertical(m, degrees) for m in assembly.hot_end])
        for d, depth in enumerate(PX_DEPTHS_MM):
            px = exit_region.extrusion_point(depth)
            clear[r, d], first[r, d], last[r, d] = sweep_rays(
                grid, first_hits(hot_end, px, directions), code, px, directions
            )
    np.savez_compressed(
        args.out,
        clear_mm=clear,
        first_mm=first,
        last_mm=last,
        azimuths=azimuths,
        elevations=ELEVATIONS_DEGREES,
        depths=np.array(PX_DEPTHS_MM),
        rotations=np.array(HOT_END_ROTATIONS),
        pitch=grid.pitch,
    )
    band = (exit_region.AIM_BAND_DEGREES[0] <= ELEVATIONS_DEGREES) & (
        exit_region.AIM_BAND_DEGREES[1] >= ELEVATIONS_DEGREES
    )
    for r, degrees in enumerate(HOT_END_ROTATIONS):
        for d, depth in enumerate(PX_DEPTHS_MM):
            share = (last[r, d][:, band] > 0).mean()
            print(
                f"hot end {degrees:.0f} deg, PX {depth} mm under the tip: {100 * share:.0f} % of the (azimuth, aim band) rays leave a place for P3"
            )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
