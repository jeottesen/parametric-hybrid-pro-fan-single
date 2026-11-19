"""Which solid of the GrabCAD V6 model (data/e3d_v6_grabcad.step) is which, by its bounding box. Plain Python with no imports: sim/v6_grabcad.py (CadQuery) and cfd/build_case.py (FreeCAD) both read it."""

# the file's frame: nozzle axis along y, tip at y = -6.25, heater block's long part toward -x, heat sink fan toward +x
FILE_TIP_Y = -6.25
FILE_BLOCK_LONG_DEGREES = 180.0  # the heater block reaches 15.5 mm to -x and 4.5 mm to +x of the nozzle axis
FILE_FAN_DEGREES = 0.0

# role -> test on the box (dx, dy, dz, xmin, xmax, ymin) in mm
ROLES = {
    "nozzle": lambda dx, dy, dz, x0, x1, y0: y0 < -5.0,
    "heater_block": lambda dx, dy, dz, x0, x1, y0: 19.0 < dx < 21.0 and 15.0 < dz < 17.0,
    "heat_break": lambda dx, dy, dz, x0, x1, y0: dx < 8.0 and dy > 20.0,
    "heat_sink": lambda dx, dy, dz, x0, x1, y0: abs(dx - 22.3) < 0.1 and dy > 40.0,
    "duct": lambda dx, dy, dz, x0, x1, y0: abs(dz - 30.0) < 0.1 and x1 < 15.1 and dy > 29.0,
    "fan": lambda dx, dy, dz, x0, x1, y0: abs(dz - 30.0) < 0.1 and abs(x0 - 15.0) < 0.1 and abs(x1 - 25.0) < 0.1,
    "fan_rotor": lambda dx, dy, dz, x0, x1, y0: abs(x0 - 15.0) < 0.1 and abs(x1 - 23.5) < 0.1,
}
DUCT_ROLES = (
    "duct",
    "fan",
    "fan_rotor",
)  # the heat sink shroud, its fan and the fan's rotor: they turn apart from the heater block


def classify(boxes: list[tuple[float, float, float, float, float, float]]) -> dict[str, int]:
    """role -> index into `boxes` (dx, dy, dz, xmin, xmax, ymin); a file that does not hold each role exactly once is refused"""
    found: dict[str, int] = {}
    for index, box in enumerate(boxes):
        roles = [name for name, test in ROLES.items() if test(*box) and name not in found]
        if len(roles) != 1:
            raise ValueError(f"cannot tell what the solid with box {[round(v, 2) for v in box]} is (matches {roles})")
        found[roles[0]] = index
    missing = set(ROLES) - set(found)
    if missing:
        raise ValueError(f"the file has no {sorted(missing)}")
    return found
