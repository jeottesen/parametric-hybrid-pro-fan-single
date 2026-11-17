"""How close is our own fan mount (duct/mount_cq.py) to the stock mount base, and does it leave the blower's air alone?

    scripts/py -I duct/mount_compare.py [--reference data/alt/split/base_stock.stl]

Prints, in the assembly frame: the two volumes, the volume they share, their overlap (shared volume over the volume of either, the Jaccard index: 1 is identical) and
the volume of each that the other lacks; then the same for the owner's blower (data/blower/owner_blower.stl): how much of the blower each mount fills, which is zero when the
mount keeps clear of it, and how much of the opening cylinder (the blower's footprint, through the whole height of the mount) each mount fills. The reference file is the stock
mount base: it stays a local measurement reference and is never copied into the design."""

import argparse
import sys
from pathlib import Path

import manifold3d as m3
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "duct"), str(ROOT / "sim")]
import mount_cq  # noqa: E402


def _solid(mesh: trimesh.Trimesh) -> m3.Manifold:
    return m3.Manifold(
        m3.Mesh(vert_properties=np.asarray(mesh.vertices, np.float32), tri_verts=np.asarray(mesh.faces, np.uint32))
    )


def shared_volume(a: trimesh.Trimesh, b: trimesh.Trimesh) -> float:
    return float((_solid(a) ^ _solid(b)).volume())


def compare(own: trimesh.Trimesh, reference: trimesh.Trimesh) -> dict[str, float]:
    """volumes, shared volume and overlap of two meshes in one frame"""
    shared = shared_volume(own, reference)
    own_volume, reference_volume = abs(own.volume), abs(reference.volume)
    union = own_volume + reference_volume - shared
    return {
        "own_mm3": own_volume,
        "reference_mm3": reference_volume,
        "shared_mm3": shared,
        "overlap": shared / union,
        "own_only_mm3": own_volume - shared,
        "reference_only_mm3": reference_volume - shared,
    }


def opening_cylinder(spec: mount_cq.FanMount, design: str = "stock_owner7_s0") -> trimesh.Trimesh:
    """the blower's opening as a solid cylinder through the height of the mount, in the assembly frame"""
    cylinder = trimesh.creation.cylinder(
        radius=spec.opening_radius - 0.05, height=spec.z_top - spec.z_arm_end + 2.0, sections=180
    )
    cylinder.apply_translation([spec.opening_centre[0], spec.opening_centre[1], (spec.z_top + spec.z_arm_end) / 2])
    return mount_cq.to_assembly(cylinder, design)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reference", type=Path, default=ROOT / "data" / "alt" / "split" / "base_stock.stl")
    args = parser.parse_args(argv)
    spec = mount_cq.FanMount()
    own = mount_cq.to_assembly(mount_cq.mesh(spec))
    reference = trimesh.load(args.reference)
    result = compare(own, reference)
    print("mount against the stock base (assembly frame):")
    for key, value in result.items():
        print(f"  {key:20s} {value:10.4f}")
    blower_path = ROOT / "data" / "blower" / "owner_blower.stl"
    blower = trimesh.load(blower_path)
    rotation, shift = mount_cq.assembly_frame()
    blower.vertices = np.asarray(blower.vertices) @ rotation.T + shift
    cylinder = opening_cylinder(spec)
    for label, mesh in (("own", own), ("reference", reference)):
        print(
            f"{label:10s} fills the blower by {shared_volume(mesh, blower):8.2f} mm3, the opening cylinder by {shared_volume(mesh, cylinder):8.2f} mm3"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
