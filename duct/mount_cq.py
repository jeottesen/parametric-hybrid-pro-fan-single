# SPDX-License-Identifier: CC-BY-SA-4.0
# The fan mount is licensed under Creative Commons Attribution-ShareAlike 4.0 (LICENSES/CC-BY-SA-4.0.txt); the rest of the repository is MIT (LICENSE).
"""Our own fan mount base: the plate that carries the blower and the duct, drawn in CadQuery from a handful of numbers.

    scripts/py -I duct/mount_cq.py [--out <dir>]      writes mount_fan_local.stl and mount_assembly.stl (the assembly frame of the simulations)

The part is a thin plate with three screw holes and two arms. It is built the way it is drawn: (1) the three screw holes (position, diameter) and a boss diameter around each
start the frame; (2) the plate outline is sketched from circles and lines (a C-shaped ring round the blower, a straight leg on one side, a slanted foot on the other, the
two ears the arms grow from), with no screw holes in the sketches; (3) the sketches are extruded to the plate's thickness; (4) the arms are sketched on the ears, without
holes, and extruded down to the plate's height; (5) the screw holes are cut through everything. The blower opening is never closed: nothing is added inside the opening
circle, and the legs only reach down to the plane where the duct attaches (`cut_y`).

Coordinates are fan-local millimetres: z along the screws (the arms point to -z, the blower sits on the +z face), x and y in the plate, the duct attaches at y = `cut_y`.
`assembly_frame()` gives the rotation and shift that put it in the assembly frame of sim/designs.py (the frame of every simulation and of the duct builder).
The dimensions were measured on the stock mount of the printhead this project is built for and rounded to 0.1 mm; the drawing is our own and the numbers are the only link
(duct/mount_compare.py measures how close it is)."""

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "sim"), str(ROOT / "duct")]


SMOOTH_NORMAL_DOT = 0.995  # two faces whose normals agree this closely join smoothly: no corner to round


@dataclass(frozen=True)
class Hole:
    """a screw hole: centre and diameter in the plate (mm)"""

    x: float
    y: float
    diameter: float


@dataclass(frozen=True)
class FanMount:
    """every number of the mount, fan-local millimetres (see the module docstring for the frame)"""

    holes: tuple[Hole, ...] = (Hole(-17.0, 17.0, 3.4), Hole(17.7, 17.0, 3.4), Hole(17.7, -17.7, 2.8))
    boss_diameter: float = 8.0  # round pad drawn round every hole: the frame starts from these
    opening_centre: tuple[float, float] = (0.3, -0.3)  # the blower opening: a circle, open toward the duct side
    opening_radius: float = 20.8
    left_radius: float = 23.3  # outer edge of the ring on the left, round the opening's centre
    left_top_y: float = 12.0  # the left outer arc stops here, the left ear takes over
    top_centre: tuple[float, float] = (1.7, -0.3)  # outer edge between the two ears
    top_radius: float = 24.7
    top_from_y: float = (
        12.0  # the top arc starts where the left arc stops (inside the ears, which hide the 0.2 mm step)
    )
    right_centre: tuple[float, float] = (0.4, -0.3)  # outer edge of the right side (thicker: it carries the third hole)
    right_radius: float = 26.0
    right_top_y: float = 19.1
    leg_inner_x: float = -20.5  # the straight left leg: its inner face is tangent to the opening
    foot_inner: tuple[float, float] = (16.7, -13.2)  # the slanted inner face of the right foot: from here ...
    foot_inner_end_x: float = 10.8  # ... to this x on the cut plane
    foot_outer_x: float = 21.2  # the foot's outer corner on the cut plane
    foot_outer_y: float = -15.2  # and where its outer edge leaves the right arc
    ear_x: tuple[float, float] = (-17.0, 17.7)  # the two ears and the arms below them
    ear_top_y: float = 23.4  # centre of the rounded top of an ear
    ear_width: float = 7.9
    ear_bottom_y: float = 12.0  # an ear joins the ring from here
    arm_bottom_y: float = 20.05  # an arm's flat bottom edge, hollowed by the screw clearance
    arm_clearance_radius: float = 3.75  # round each upper hole, so the blower's screw boss clears the arm
    z_arm_end: float = 0.15  # the arms' free ends
    z_plate_bottom: float = 13.0  # where the arms meet the plate
    z_top: float = 20.75  # the blower's face
    cut_y: float = -20.5  # the plane where the duct attaches (sim/designs.py BASE_CUT_Y)
    join_overlap: float = (
        0.5  # legs reach this far past the cut plane, into the duct, so a boolean union never leaves a sliver
    )
    corner_radius: float = 1.0  # rounding of the sharp corners of the plate (vertical edges), except the ears and the arms above the screw holes


def _prism(z0: float, z1: float) -> cq.Workplane:
    return cq.Workplane("XY").workplane(offset=z0)


def _disc(z0: float, z1: float, centre: tuple[float, float], radius: float) -> cq.Workplane:
    return _prism(z0, z1).center(*centre).circle(radius).extrude(z1 - z0)


def _box(z0: float, z1: float, x0: float, y0: float, x1: float, y1: float) -> cq.Workplane:
    return _prism(z0, z1).center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(z1 - z0)


def _polygon(z0: float, z1: float, points: list[tuple[float, float]]) -> cq.Workplane:
    return _prism(z0, z1).polyline(points).close().extrude(z1 - z0)


def _foot_inner_on_circle(m: FanMount) -> tuple[float, float]:
    """the foot's inner point moved along its radius onto the opening circle, so the slanted face starts exactly where the arc ends"""
    centre = np.array(m.opening_centre)
    direction = np.array(m.foot_inner) - centre
    return tuple(centre + direction / np.linalg.norm(direction) * m.opening_radius)


def _opening(m: FanMount, z0: float, z1: float) -> cq.Workplane:
    """the blower opening: the circle, and the slot below it between the straight leg and the slanted foot"""
    cx, cy = m.opening_centre
    end = np.array([m.foot_inner_end_x, m.cut_y - m.join_overlap])
    start = np.array(_foot_inner_on_circle(m))
    direction = (end - start) / np.linalg.norm(end - start)
    beyond = end + direction * 2.0  # runs on past the cut plane so the cut leaves a clean face
    slot = [
        (cx - m.opening_radius, m.cut_y - m.join_overlap - 2.0),
        (cx - m.opening_radius, cy),
        tuple(start),
        tuple(beyond),
    ]
    return _disc(z0, z1, m.opening_centre, m.opening_radius).union(_polygon(z0, z1, slot))


def _ear_outline(m: FanMount, z0: float, z1: float, x: float) -> cq.Workplane:
    r = m.ear_width / 2
    return _disc(z0, z1, (x, m.ear_top_y), r).union(_box(z0, z1, x - r, m.ear_bottom_y, x + r, m.ear_top_y))


def plate_sketches(m: FanMount) -> cq.Workplane:
    """the frame, extruded to the plate's thickness, without the screw holes"""
    z0, z1 = m.z_plate_bottom, m.z_top
    cut = m.cut_y - m.join_overlap
    parts = [_disc(z0, z1, (h.x, h.y), m.boss_diameter / 2) for h in m.holes]
    parts.append(_disc(z0, z1, m.top_centre, m.top_radius).intersect(_box(z0, z1, -40, m.top_from_y, 40, 40)))
    parts.append(
        _disc(z0, z1, m.right_centre, m.right_radius).intersect(_box(z0, z1, m.right_centre[0], cut, 40, m.right_top_y))
    )
    parts.append(
        _disc(z0, z1, m.opening_centre, m.left_radius).intersect(
            _box(z0, z1, -40, cut, m.opening_centre[0], m.left_top_y)
        )
    )
    parts.append(_box(z0, z1, m.opening_centre[0] - m.left_radius, cut, m.leg_inner_x, m.opening_centre[1]))
    foot = [
        (m.foot_inner_end_x, cut),
        (m.foot_outer_x, cut),
        (m.foot_outer_x + 0.5, m.foot_outer_y),
        _foot_inner_on_circle(m),
    ]
    parts.append(_polygon(z0, z1, foot))
    parts.extend(_ear_outline(m, z0, z1, x) for x in m.ear_x)
    frame = parts[0]
    for part in parts[1:]:
        frame = frame.union(part)
    return frame.intersect(_box(z0, z1, -60, cut, 60, 60)).cut(_opening(m, z0 - 1, z1 + 1))


def arm_sketches(m: FanMount) -> cq.Workplane:
    """the two arms, extruded from the plate down to their free ends, without the screw holes"""
    z0, z1 = m.z_arm_end, m.z_plate_bottom
    r = m.ear_width / 2
    arms = None
    for x, hole in zip(m.ear_x, m.holes[:2], strict=True):
        arm = _disc(z0, z1, (x, m.ear_top_y), r).union(_box(z0, z1, x - r, m.arm_bottom_y - 1.0, x + r, m.ear_top_y))
        arm = arm.cut(_disc(z0 - 1, z1 + 1, (hole.x, hole.y), m.arm_clearance_radius))
        arms = arm if arms is None else arms.union(arm)
    return arms


def _round_corners(solid: cq.Workplane, m: FanMount) -> cq.Workplane:
    """round the sharp vertical corners of the plate: straight edges along z, between two faces that meet at an angle, below the ears (the ears and the arms stay as drawn)"""
    shape = solid.val()
    corners = []
    for edge in shape.Edges():
        start, end = edge.startPoint(), edge.endPoint()
        along_z = edge.geomType() == "LINE" and abs(start.x - end.x) < 1e-6 and abs(start.y - end.y) < 1e-6
        if not along_z or edge.Center().y >= m.ear_bottom_y:
            continue
        faces = edge.ancestors(shape, "Face").Faces()
        if len(faces) != 2:  # the seam of a round hole has one face on both sides
            continue
        first, second = (face.normalAt(edge.Center()) for face in faces)
        if abs(first.dot(second)) < SMOOTH_NORMAL_DOT:  # a corner, not a smooth join of two arcs
            corners.append(edge)
    return cq.Workplane(obj=shape.fillet(m.corner_radius, corners))


def build(m: FanMount | None = None) -> cq.Workplane:
    """the finished mount: frame and arms, then the screw holes through both"""
    m = m or FanMount()
    solid = plate_sketches(m).union(arm_sketches(m))
    for hole in m.holes:
        solid = solid.cut(_disc(m.z_arm_end - 1, m.z_top + 1, (hole.x, hole.y), hole.diameter / 2))
    if m.corner_radius > 0:
        solid = _round_corners(solid, m)
    return solid


def mesh(m: FanMount | None = None, tolerance: float = 0.02) -> trimesh.Trimesh:
    """the mount as a triangle mesh in fan-local millimetres"""
    vertices, triangles = build(m).val().tessellate(tolerance, 0.1)
    return trimesh.Trimesh([(v.x, v.y, v.z) for v in vertices], triangles, process=True)


def assembly_frame(design: str = "stock_owner7_s0") -> tuple[np.ndarray, np.ndarray]:
    """(R, t): assembly point = R @ fan-local point + t, for the design's fan (the frame of every simulation)"""
    import designs

    return designs.fan_frame(designs.DESIGNS[design])


def to_assembly(local: trimesh.Trimesh, design: str = "stock_owner7_s0") -> trimesh.Trimesh:
    rotation, shift = assembly_frame(design)
    moved = local.copy()
    moved.vertices = np.asarray(local.vertices) @ rotation.T + shift
    return moved


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=ROOT / "duct" / "out" / "mount")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    local = mesh()
    assembly = to_assembly(local)
    local.export(args.out / "mount_fan_local.stl")
    assembly.export(args.out / "mount_assembly.stl")
    print(
        f"volume {local.volume:.0f} mm3, watertight {local.is_watertight}, bounds {np.round(local.bounds, 1).tolist()} -> {args.out}"
    )
    return 0


if __name__ == "__main__":
    os.chdir(ROOT)
    sys.exit(main(sys.argv[1:]))
