"""The print frame of the mount piece (issue #4): millimetres from the piece's back-left corner as it sits on the bed.

    across  along the width of the mount (the fan's x axis), 0 at the straight-arm side (Face1)
    along   from the back of the mount toward the split plane, the plane the duct starts at (47.8)
    height  above the bed plane, 0 at the mount's bottom (Face8)

It is a fixed rigid transform of the fan frame (across = x + 23.01, along = 27.3 - y, height = 20.75 - z), found by matching the mount mesh
(the base of the fetched mount, `sim/mount_base.py`: across -0.0 to 49.4, along 0.0 to 47.8, height 0.0 to 20.6) and the numbers measured on the STEP model: the blower's opening (across 4.21 to 31.48, height 1.95 to 19.55), the
screw holes and the split plane. `tests/test_printframe.py` checks each of them. Only numpy and the measured blower constants are used, so every environment can import it."""

import blower  # sim/blower.py: measured spout, base cut plane (BASE_CUT_Y)
import numpy as np

ACROSS_OFFSET = 23.01  # across = fan x + this (the mount's low-x face is at fan x = -23.01)
ALONG_ORIGIN = 27.3  # along = this - fan y
HEIGHT_ORIGIN = 20.75  # height = this - fan z (the mount's bottom is at fan z = 20.75)
SPLIT_ALONG = ALONG_ORIGIN - blower.BASE_CUT_Y  # 47.8: the plane the duct starts at, flush with the mount's end faces

# the blower's measured opening in the print frame: across (low, high) and height (low, high)
OPENING_ACROSS = (blower.SPOUT_X_LO + ACROSS_OFFSET, blower.spout_x_hi(blower.SPOUT_END_Y) + ACROSS_OFFSET)
OPENING_HEIGHT = (HEIGHT_ORIGIN - blower.SPOUT_Z[1], HEIGHT_ORIGIN - blower.SPOUT_Z[0])

# screw holes next to the join, measured on the STEP model (issue #4): (across, along, diameter). Keep-outs: the duct's outer wall must stay a radius + 1 mm away from their axes.
SCREW_HOLES = ((5.9, 10.2, 3.4), (40.6, 10.2, 3.4), (40.6, 44.9, 2.8))
KEEP_OUT_MARGIN = 1.0


def from_fan(points: np.ndarray) -> np.ndarray:
    """(N, 3) or (3,) points in the fan frame -> (across, along, height)"""
    p = np.asarray(points, float)
    return np.stack([p[..., 0] + ACROSS_OFFSET, ALONG_ORIGIN - p[..., 1], HEIGHT_ORIGIN - p[..., 2]], axis=-1)


def to_fan(points: np.ndarray) -> np.ndarray:
    """(across, along, height) -> fan frame; the inverse of from_fan"""
    p = np.asarray(points, float)
    return np.stack([p[..., 0] - ACROSS_OFFSET, ALONG_ORIGIN - p[..., 1], HEIGHT_ORIGIN - p[..., 2]], axis=-1)


def assembly_to_print(rotation: np.ndarray, translation: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """the rigid map assembly frame -> print frame as (matrix, offset): print = matrix @ assembly + offset, given the fan pose (`base_v2_cq.fan_pose()`: assembly = rotation @ fan + translation); a proper rotation (det +1), so a solid keeps its handedness"""
    rotation = np.asarray(rotation, float)
    translation = np.asarray(translation, float)
    # the stored pose is orthonormal only to about 5e-6 (single-precision source); snap it to the nearest rotation so the map is exactly rigid
    left, _, right = np.linalg.svd(rotation)
    rotation = left @ right
    flip = np.diag([1.0, -1.0, -1.0])  # from_fan's axis part: along = const - y, height = const - z
    origin = np.array([ACROSS_OFFSET, ALONG_ORIGIN, HEIGHT_ORIGIN])
    matrix = flip @ rotation.T
    return matrix, origin - matrix @ translation


def from_nozzle(points: np.ndarray, rotation: np.ndarray, translation: np.ndarray, nozzle: np.ndarray) -> np.ndarray:
    """points in the nozzle frame -> print frame, given the fan pose (`base_v2_cq.fan_pose()`: assembly = rotation @ fan + translation) and the nozzle position in the assembly frame"""
    assembly = np.asarray(points, float) + nozzle
    return from_fan((assembly - translation) @ rotation)


def outer_rectangle(side_offset_mm: float = 4.21) -> tuple[float, float, float, float]:
    """the outer rectangle of the inlet (issue #4) in the print frame, as (across low, across high, height low, height high): the straight-arm side on the plane of Face1 (across 0), the curved-arm side `side_offset_mm` beyond the opening,
    the bottom on the bed plane (height 0) and the top as far above the opening as the opening's bottom is above the bed"""
    return (0.0, OPENING_ACROSS[1] + side_offset_mm, 0.0, OPENING_HEIGHT[1] + OPENING_HEIGHT[0])


def to_section_coordinates(
    across: tuple[float, float], height: tuple[float, float], entry_centre_fan: tuple[float, float, float]
) -> dict[str, float]:
    """a print-frame rectangle -> the `flange` keys side_lo, side_hi, u_lo, u_hi (section coordinates at the entry: side = fan x - entry centre x, u = fan z - entry centre z; u grows downward in the print, so height_high is u_lo)"""
    x_centre, _, z_centre = entry_centre_fan
    return {
        "side_lo": across[0] - ACROSS_OFFSET - x_centre,
        "side_hi": across[1] - ACROSS_OFFSET - x_centre,
        "u_lo": HEIGHT_ORIGIN - height[1] - z_centre,
        "u_hi": HEIGHT_ORIGIN - height[0] - z_centre,
    }


def flange_rectangle(
    flange: dict, entry_centre_fan: tuple[float, float, float]
) -> tuple[tuple[float, float], tuple[float, float]]:
    """a spec's `flange` keys -> its rectangle in the print frame as ((across low, high), (height low, high)); the inverse of to_section_coordinates"""
    x_centre, _, z_centre = entry_centre_fan
    across = (flange["side_lo"] + x_centre + ACROSS_OFFSET, flange["side_hi"] + x_centre + ACROSS_OFFSET)
    height = (HEIGHT_ORIGIN - (flange["u_hi"] + z_centre), HEIGHT_ORIGIN - (flange["u_lo"] + z_centre))
    return across, height
