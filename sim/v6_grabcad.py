"""The E3D V6 hot end with its heat sink fan duct, from the owner's GrabCAD model "E3D V6 hotend 3", placed in the assembly frame.

The model (`data/e3d_v6_grabcad.step`, a local input: GrabCAD is not reachable from the build machine and its page names no licence, so the file is
not in the repository) is one STEP with seven solids: nozzle, heater block, heat break, heat sink, the duct round the heat sink, the 30 mm fan on it and
that fan's rotor. In its own frame the nozzle axis is y, the tip is at y = -6.25 and the heater block's long part points to -x, the fan to +x.

Directions are angles in degrees, counter-clockwise seen from above, 0 = +x. The front of the printer is -y (the 4020 blower mount is behind the
nozzle, at +y), so seen from the front 0 degrees is to the right. `HOT_END_DEGREES` (sim/blower.py) is where the heater block's long part points;
the duct and its fan turn on their own about the same axis.
"""

import functools
from pathlib import Path

import numpy as np
import trimesh
from blower import HOT_END_DEGREES, NOZZLE_TIP

SOURCE_URL = "https://grabcad.com/library/e3d-v6-hotend-3"
STEP_PATH = Path(__file__).resolve().parent.parent / "data" / "e3d_v6_grabcad.step"
FAN_TO_RIGHT_DEGREES = 0.0  # the duct's fan side seen from the front: to the right (+x), the owner's printer set-up
V6_ORDER = (
    "heat_break",
    "heater_block",
    "heat_sink",
    "nozzle",
)  # the order sim/designs.py and its users index the hot end by
DUCT_PARTS = ("duct", "fan", "fan_rotor")
TESSELLATION_TOLERANCE_MM, TESSELLATION_ANGLE_RAD = 0.02, 0.1
FILE_TIP_Y = -6.25  # nozzle tip in the file's frame
FILE_BLOCK_LONG_DEGREES = 180.0  # the file's heater block reaches 15.5 mm to -x and 4.5 mm to +x of the nozzle axis
FILE_FAN_DEGREES = 0.0

# how a solid of the file is told from the others by its bounding box: name -> test on (dx, dy, dz, xmin, xmax, ymin) in mm
_ROLES = {
    "nozzle": lambda dx, dy, dz, x0, x1, y0: y0 < -5.0,
    "heater_block": lambda dx, dy, dz, x0, x1, y0: 19.0 < dx < 21.0 and 15.0 < dz < 17.0,
    "heat_break": lambda dx, dy, dz, x0, x1, y0: dx < 8.0 and dy > 20.0,
    "heat_sink": lambda dx, dy, dz, x0, x1, y0: abs(dx - 22.3) < 0.1 and dy > 40.0,
    "duct": lambda dx, dy, dz, x0, x1, y0: abs(dz - 30.0) < 0.1 and x1 < 15.1 and dy > 29.0,
    "fan": lambda dx, dy, dz, x0, x1, y0: abs(dz - 30.0) < 0.1 and abs(x0 - 15.0) < 0.1 and abs(x1 - 25.0) < 0.1,
    "fan_rotor": lambda dx, dy, dz, x0, x1, y0: abs(x0 - 15.0) < 0.1 and abs(x1 - 23.5) < 0.1,
}


def _classify(solids: list) -> dict:
    """the solids of the file by role; a file that does not hold each role exactly once is refused"""
    found: dict = {}
    for solid in solids:
        box = solid.BoundingBox()
        size = (box.xlen, box.ylen, box.zlen, box.xmin, box.xmax, box.ymin)
        roles = [name for name, test in _ROLES.items() if test(*size) and name not in found]
        # "fan" and "fan_rotor" both start at x = 15: the one that reaches x = 25 is the fan
        if len(roles) != 1:
            raise ValueError(f"cannot tell what the solid with box {np.round(size, 2).tolist()} is (matches {roles})")
        found[roles[0]] = solid
    missing = set(_ROLES) - set(found)
    if missing:
        raise ValueError(f"the file has no {sorted(missing)}")
    return found


@functools.cache
def _file_meshes(path: Path) -> dict[str, trimesh.Trimesh]:
    import cadquery as cq

    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: it is the owner's local copy of {SOURCE_URL}")
    solids = cq.importers.importStep(str(path)).val().Solids()
    meshes = {}
    for name, solid in _classify(solids).items():
        vertices, triangles = solid.tessellate(TESSELLATION_TOLERANCE_MM, TESSELLATION_ANGLE_RAD)
        meshes[name] = trimesh.Trimesh([(v.x, v.y, v.z) for v in vertices], triangles, process=True)
    return meshes


def _place(mesh: trimesh.Trimesh, yaw_degrees: float) -> trimesh.Trimesh:
    """the file's mesh in the assembly frame: file y up becomes z up, turned by `yaw_degrees` about the nozzle axis, the tip on NOZZLE_TIP"""
    to_vertical = np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 0.0, -1.0, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 0.0, 1.0]])
    yaw = trimesh.transformations.rotation_matrix(np.radians(yaw_degrees), [0.0, 0.0, 1.0])
    shift = trimesh.transformations.translation_matrix((NOZZLE_TIP[0], NOZZLE_TIP[1], NOZZLE_TIP[2] - FILE_TIP_Y))
    return mesh.copy().apply_transform(shift @ yaw @ to_vertical)


def placed(
    block_long_toward: float = HOT_END_DEGREES,
    fan_toward: float = FAN_TO_RIGHT_DEGREES,
    path: Path = STEP_PATH,
) -> dict[str, list[trimesh.Trimesh]]:
    """the hot end in the assembly frame: "v6" (heat break, heater block, heat sink, nozzle, as `V6_ORDER`) with the heater block's long part pointing
    toward `block_long_toward`, and "hot_end_fan" (duct, fan, fan rotor) with the fan on the side `fan_toward`"""
    meshes = _file_meshes(path)
    block_yaw = block_long_toward - FILE_BLOCK_LONG_DEGREES
    fan_yaw = fan_toward - FILE_FAN_DEGREES
    return {
        "v6": [_place(meshes[name], block_yaw) for name in V6_ORDER],
        "hot_end_fan": [_place(meshes[name], fan_yaw) for name in DUCT_PARTS],
    }
