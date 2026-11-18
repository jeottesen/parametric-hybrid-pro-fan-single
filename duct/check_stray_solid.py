"""Guard against stray solid blocks in a finished run's field: boxes of exactly zero velocity in the free air beside the nozzle tip (issue #21).

    python -I duct/check_stray_solid.py <res_res.npz>      exit 1 and a STRAY_SOLID message when too much of a box beside the tip is "solid"

post-processing defines a solid cell as one whose time-averaged velocity is exactly zero. In the 0.3 mm runs of fl05 and of fl05 without walls two boxes of 9.6 x 4.8 x 4.8 mm of such cells appeared beside the nozzle tip, in the path of
the jet, in a fluid domain whose geometry has no solid there (cause not found: not a grid alignment); every metric of such a run is wrong. The air beside the tip, between the nozzle and the mouth, is free in every design of this assembly
(the duct's mouth is at y 14 and beyond), so a solid share there is a defect. Nozzle frame (origin at the nozzle tip), millimetres."""

import sys

import numpy as np

NOZZLE_TIP = (325.88, -258.65, 458.45)  # sim/blower.py NOZZLE_TIP
BOXES = (  # (min, max) in the nozzle frame: the air in front of and behind the nozzle, above the bed cone's slope
    ((-6.0, 5.0, -2.4), (-1.0, 11.0, 1.5)),
    ((-6.0, -11.0, -2.4), (-1.0, -5.0, 1.5)),
)
MAX_SOLID_SHARE = 0.08  # the cone's slope may clip a corner of a box


def stray_solid_shares(solid: np.ndarray, origin: np.ndarray, dx: float) -> list[float]:
    """the share of solid cells in each box of BOXES"""
    shares = []
    for low, high in BOXES:
        i0 = np.floor((np.array(low) + NOZZLE_TIP - origin) / dx).astype(int)
        i1 = np.ceil((np.array(high) + NOZZLE_TIP - origin) / dx).astype(int)
        window = solid[tuple(slice(max(a, 0), b) for a, b in zip(i0, i1, strict=True))]
        shares.append(float(window.mean()) if window.size else 0.0)
    return shares


def main(argv: list[str]) -> int:
    data = np.load(argv[0])
    shares = stray_solid_shares(data["solid"], data["origin"], float(data["dx"]))
    print(
        "solid share in the boxes beside the nozzle tip:", [round(s, 3) for s in shares], f"(limit {MAX_SOLID_SHARE})"
    )
    if max(shares) > MAX_SOLID_SHARE:
        print(
            "STRAY_SOLID: boxes of exactly zero velocity in the free air beside the nozzle tip: the run's metrics are not valid"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
