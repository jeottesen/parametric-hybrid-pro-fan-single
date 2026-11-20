"""The fixed base of the stock Hybrid fan mount: the part of the mount (fetched third-party model `fan_mount`, `sim/models.py`) behind the split plane, in the assembly frame of the stock design. Every build fuses the duct to it, and the release part is duct + base.

    python3 -I sim/mount_base.py path       print where the base is cached (host python is enough; nothing is built)
    scripts/py -I sim/mount_base.py build   fetch the mount if needed, split it and cache the base; prints the path (`mise run models:fetch` does this too)
    scripts/py -I sim/mount_base.py ensure  the same as build, but only when the cache misses

The mount is cut as a B-rep at fan-local y = BASE_CUT_Y (`blower.py`) in the fan pose of the stock design `stock_owner7_s0`, keeping y > BASE_CUT_Y. The result is cached next to the fetched files
(`models.cache_dir()`), under a name that carries the SHA-256 of the source STEP, the cut plane and `SPLIT_REVISION`, so a changed source or plane builds a new file. The base is an adaptation of CC BY-SA
material (`data/NOTES.md`): it is generated locally and never committed. The cut needs CadQuery (the `scripts/py` container); `path` and `ensure` only read the cache, so `ensure` raises `ModelError`
with the command to run when it has to build outside the container."""

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # `python -I` leaves the script's folder off the path
import blower  # BASE_CUT_Y; imports nothing but os, so `path` works on the host
import models

SPLIT_REVISION = 2  # bump when the way the mount is repaired or cut changes: it names the cached file
STOCK_DESIGN = "stock_owner7_s0"  # the fan pose the base is expressed in


def path() -> Path:
    """where the cached base of the pinned fan mount is (it may not exist yet)"""
    key = f"{models.lock()['files']['fan_mount']['sha256']}|{blower.BASE_CUT_Y}|{SPLIT_REVISION}"
    return models.cache_dir() / f"fan_mount_base_{hashlib.sha256(key.encode()).hexdigest()[:16]}.stl"


def base_solid():
    """the base as a CadQuery workplane (B-rep, assembly frame): the fetched mount intersected with the half space fan-local y > BASE_CUT_Y of the stock design's fan pose"""
    import cadquery as cq

    from designs import DESIGNS, fan_frame

    design = DESIGNS[STOCK_DESIGN]
    if any(design.get("mount_shift", (0, 0, 0))):
        raise ValueError(f"{STOCK_DESIGN} moves its mount: the cached base would not match")
    rotation, translation = fan_frame(design)
    plane = cq.Plane(origin=tuple(translation), xDir=tuple(rotation[:, 0]), normal=tuple(rotation[:, 2]))
    half = cq.Workplane(plane).transformed(offset=(-80, blower.BASE_CUT_Y, -60)).box(160, 120, 140, centered=False)
    return cq.Workplane(obj=models.placed_step("fan_mount")).intersect(half)


def build(target: Path | None = None) -> Path:
    """fetch the mount if needed, cut the base from its B-rep and write it as a watertight STL (default: the cache); returns the file"""
    import trimesh

    # The B-rep is cut exactly and then tessellated: repairing the tessellated mount first (as duct/make_stock_base.py did) keeps a different, wrong
    # share of this mount's open mesh depending on the tessellation, which lost 400 mm3 of the base.
    solid = base_solid()
    vertices, triangles = solid.val().tessellate(models.TESSELLATION_TOLERANCE_MM, models.TESSELLATION_ANGLE_RAD)
    base = trimesh.Trimesh([(v.x, v.y, v.z) for v in vertices], triangles, process=True)
    if not base.is_watertight:
        raise models.ModelError("the base of the fan mount did not tessellate to a closed mesh")
    target = target or path()
    temporary = target.with_name(target.name + ".part")
    base.export(temporary, file_type="stl")
    temporary.replace(target)  # a half-written file never has the cached name
    print(
        f"base (y > {blower.BASE_CUT_Y}): B-rep {solid.val().Volume():.0f} mm3, mesh {abs(base.volume):.0f} mm3",
        file=sys.stderr,
    )
    return target


def ensure() -> Path:
    """the cached base, built first when it is missing (needs the container's manifold3d and pymeshfix, and the fetched mount)"""
    target = path()
    if target.exists():
        return target
    try:
        return build()
    except ImportError as error:
        raise models.ModelError(
            f"the base of the fan mount is not cached ({target}) and cannot be built here ({error}). "
            "Build it once with `mise run models:fetch` (or `scripts/py -I sim/mount_base.py build`)."
        ) from error


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "path"
    if command == "path":
        print(path())
        return 0
    if command == "build":
        print(build())
        return 0
    if command == "ensure":
        print(ensure())
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
