"""The blower and the plane the duct starts at: measured constants with no dependencies (sim/designs.py re-exports them; duct/search_space.py imports them under the Optuna venv)."""

import os

NOZZLE_TIP = (
    325.88,
    -258.65,
    458.45,
)  # the nozzle tip in the assembly frame (mm); the nozzle frame of the duct code has its origin here, z up
HOT_END_DEGREES = 270.0  # how the V6 hot end is turned about the vertical nozzle axis in every duct build, simulation and search (owner decision 2026-11-16: the heater block's long part then points away from the blower, which leaves the room beside the nozzle open for a split duct); the stock files have it at 0
OUT_FACE_Y, OUT_X, OUT_Z = (
    -17.0,
    (-18.5, 8.5),
    (1.0, 19.0),
)  # the solid fan block of the E3D file: outlet face, and the 27 x 18 mm rectangle first taken as its opening
# The owner's hollow blower (data/blower/owner_blower.stl), spout measured 2026-11-10 on a 0.05 mm raster of the model (fan-local mm). The spout is a tube with four walls from about y = -16.5 to SPOUT_END_Y:
# inside z 1.18 .. 18.83 (walls 1.2 mm), -x wall inside face at -18.80 (wall to -20.0), +x wall slanted and 1.5 mm thick: inside face at x = 10.75 at y = -17.0, 8.55 at y = -19.9.
# Everything that needs the opening takes it from here: the actuator slab (fan_slab) and the entry of a searched duct (duct_entry). OUT_X, OUT_Z below are the first guess that fan model 1 used.
SPOUT_Z, SPOUT_X_LO, SPOUT_END_Y, SPOUT_WALL = (1.2, 18.8), -18.8, -20.0, 1.2


def spout_x_hi(y):
    return 10.75 + (10.75 - 8.55) / 2.9 * (y + 17.0)


BASE_CUT_Y = (
    -20.5
)  # the stock mount is cut here (duct/make_stock_base.py): the base is y > BASE_CUT_Y, the duct starts at this plane


def duct_entry():
    """entry of a duct that meets the spout without a step: the plane the base is cut at, the spout's inside at its end (x) and its inside height (z)"""
    return {"y": BASE_CUT_Y, "x": [SPOUT_X_LO, round(spout_x_hi(SPOUT_END_Y), 2)], "z": list(SPOUT_Z)}


# FAN MODEL = which cells carry the fan's body force (openlb_case/stock_fan, material 3 = fluid cells inside the oriented box written to inlet.txt).
#   1  the rectangle OUT_X x OUT_Z (27 x 18 mm): narrower than the spout by 0.3 mm on -x and about 2 mm on +x, so a third of the slab's flow came back around it inside the blower (external review 2026-11-10:
#      slab 0.61 to 0.68 L/s, duct 0.37 to 0.45). All results before 2026-11-10.
#   2  the whole spout section: the box reaches to the middle of the walls on all four sides, so every fluid cell of the section is driven and the slab's flow is the flow that leaves the blower.
# Results of the two models are not comparable; the run directory of model 2 carries _f2 (duct/geom/paths.py) and the metrics record the model.
FAN_SLAB = {
    1: (OUT_X, OUT_Z),
    2: ((SPOUT_X_LO - SPOUT_WALL / 2, 11.0), (SPOUT_Z[0] - SPOUT_WALL / 2, SPOUT_Z[1] + SPOUT_WALL / 2)),
}  # x up to 11.0: inside the slanted +x wall (10.5 .. 12.0 at the slab's upstream face, 9.75 .. 11.25 at its downstream face)


def fan_model():
    return int(os.environ.get("FAN_MODEL") or 2)


def fan_slab(model=None):
    """((x0, x1), (z0, z1)) of the actuator slab's box in the fan frame for the fan model (FAN_MODEL env, default 2)"""
    return FAN_SLAB[model if model is not None else fan_model()]
