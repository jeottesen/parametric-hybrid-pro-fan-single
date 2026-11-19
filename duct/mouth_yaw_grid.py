"""Can the mouth plane face the aim, fold-free, with the path handles and the shrink profile? (issue #21, mouth yaw)

    python -I duct/mouth_yaw_grid.py <design> <out.csv>    one row per (aim azimuth, yaw-rate limit, shrink start/exponent, lead-in, lead-out)

For each cell: the angle between the mouth plane's azimuth and the path's end tangent (`err`, degrees: 0 means the mouth faces the aim) and the fold verdict of
`mouth_study.classify_cell`. A cell counts when the verdict is ok and |err| <= 2 degrees. Docs: docs/analysis/04_turning_the_aim.md section 4 (tag analysis-v0-full)."""

import csv
import itertools
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "duct")]
import mouth_study  # noqa: E402
import render_aim_views as views  # noqa: E402

AIM_ELEVATION_DEG = 20.3
AZIMUTHS_DEG = (-45, -30, -15, 0, 15)
YAW_RATE_LIMITS = (0.45, 1.0)
SHRINK_STARTS = (0.0, 0.3, 0.6, 0.85)
SHRINK_EXPONENTS = (0.5, 1.0, 2.0, 4.0)
LEAD_IN_FACTORS = (0.7, 1.0, 1.5)
LEAD_OUT_FACTORS = (0.7, 1.0, 1.5, 2.5)
COLUMNS = ["az", "k", "shrink_start", "shrink_exp", "lead_in", "lead_out", "err", "status", "fold_air", "fold_outer"]


def azimuth_deg(vector) -> float:
    """azimuth of a direction from -y, positive toward +x (the aim convention of the spec)"""
    return math.degrees(math.atan2(vector[0], -vector[1]))


def main(design: str, out: Path) -> None:
    spec = json.loads((ROOT / "duct" / "params" / f"{design}.json").read_text())
    lead_in, lead_out = spec["path"]["lead_in"], spec["path"]["lead_out"]
    with out.open("w", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(COLUMNS)
        for az, k, start, exponent, f_in, f_out in itertools.product(
            AZIMUTHS_DEG, YAW_RATE_LIMITS, SHRINK_STARTS, SHRINK_EXPONENTS, LEAD_IN_FACTORS, LEAD_OUT_FACTORS
        ):
            variant = views._aimed(spec, AIM_ELEVATION_DEG, az, k, "offset")
            variant["path"].update(
                shrink_start=start, shrink_exp=exponent, lead_in=lead_in * f_in, lead_out=lead_out * f_out
            )
            try:
                _, normal, tangent = views._mouth_direction(variant)
                err = round(azimuth_deg(normal) - azimuth_deg(tangent), 2)
                cell = mouth_study.classify_cell(variant)
            except ValueError as error:  # a path that runs vertical has no level-floor frame
                writer.writerow(
                    [
                        az,
                        k,
                        start,
                        exponent,
                        round(lead_in * f_in, 2),
                        round(lead_out * f_out, 2),
                        "",
                        f"error: {error}"[:60],
                        "",
                        "",
                    ]
                )
                continue
            writer.writerow(
                [az, k, start, exponent, round(lead_in * f_in, 2), round(lead_out * f_out, 2), err, cell["status"]]
                + [round(cell.get(key, float("nan")), 3) for key in ("fold_air_mm", "fold_outer_mm")]
            )


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
