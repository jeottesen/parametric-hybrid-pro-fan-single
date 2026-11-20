"""What shapes can the mouth take, and where does the builder stop? (issue #21, stage 2 of the parameter analysis #20)

    scripts/py -I duct/mouth_study.py scan <out.json> [--anchor centre] [--reference <design>]  build the fl05 passage with a grid of mouth sizes and exponents; per cell: the geometry gates and where a fold is
    scripts/py -I duct/mouth_study.py angles [<out.json>] [--reference <design>]  every aim elevation and azimuth: passage fold, exterior-only fold, ok (default out: <design dir>/angle_scan.json in the artifact root, where figures/findings.py reads it)
    scripts/py -I duct/mouth_study.py corners                 the superellipse corner against the printer resolution (numbers only)

The mouth is a superellipse |x/a|^n + |y/b|^n = 1 of width w = 2a and height h = 2b (exit.w, exit.h, section.n); the same exponent n shapes every section of the passage, the entry included. Everything else is fl05's (the path, the
walls, the flange, the mouth's bottom height and its distance from the nozzle). A cell is the result of `duct3d.feasible` (the gates of the check stage that need no solid) plus the fold margin of the air loft and of the outer loft
separately, so a fold is named as a passage fold or an exterior-only fold. Nozzle frame, millimetres."""

import argparse
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

REFERENCE = "v2_fs_t35_fl05"
WIDTHS_MM = (4.0, 6.0, 8.0, 10.0, 14.0, 18.0, 22.0, 26.0, 30.0)
HEIGHTS_MM = (3.0, 4.0, 5.0, 7.0, 9.0, 12.0)
EXPONENTS = (2.0, 2.5, 3.76, 6.0, 10.0, 20.0, 50.0)
AIM_ELEVATIONS_DEGREES = tuple(float(e) for e in range(-5, 61, 5))  # below horizontal, the spec allows -5 to 45
AIM_AZIMUTHS_DEGREES = tuple(
    float(a) for a in range(-180, 181, 30)
)  # 0 = toward -y, away from the blower; positive toward +x
PRINT_RESOLUTION_MM = 0.2  # how far a printed corner may stay from the sharp rectangle: half a 0.4 mm nozzle line
ANGLE_SCAN_FILE = "angle_scan.json"
CURVE_POINTS = 48  # superellipse(): points per outline (base_v2_cq.superellipse)


def corner_deficit_mm(w: float, h: float, n: float) -> float:
    """distance from the corner of the w x h box to the superellipse, along the diagonal: the curve crosses it at 2^(-1/n) of the half diagonal"""
    return (1.0 - 2.0 ** (-1.0 / n)) * math.hypot(w, h) / 2.0


def exponent_for_deficit(w: float, h: float, deficit_mm: float = PRINT_RESOLUTION_MM) -> float:
    """the exponent at which the corner of the w x h box is `deficit_mm` from the curve"""
    ratio = 1.0 - deficit_mm / (math.hypot(w, h) / 2.0)
    return -math.log(2.0) / math.log(ratio)


def chord_error_mm(w: float, h: float, n: float, points: int = CURVE_POINTS) -> float:
    """largest distance between the true superellipse and its `points`-sided polygon: what the builder draws; found on a fine sampling of the curve"""
    import base_v2_cq as builder

    polygon = builder.superellipse(-w / 2, w / 2, -h / 2, h / 2, n, points)
    fine = builder.superellipse(-w / 2, w / 2, -h / 2, h / 2, n, 4000)
    closed = np.vstack([polygon, polygon[:1]])
    start, end = closed[:-1], closed[1:]
    edge = end - start
    length2 = (edge**2).sum(axis=1)
    worst = 0.0
    for chunk in np.array_split(fine, 40):
        along = np.clip(((chunk[:, None, :] - start[None]) * edge[None]).sum(axis=2) / length2[None], 0.0, 1.0)
        nearest = start[None] + along[..., None] * edge[None]
        worst = max(worst, float(np.linalg.norm(chunk[:, None, :] - nearest, axis=2).min(axis=1).max()))
    return worst


def _variant(reference: dict, w: float, h: float, n: float, anchor: str = "bottom") -> dict:
    """fl05 with a mouth of w x h and exponent n; the mouth keeps its bottom (anchor "bottom": the way the search places it) or its centre P3 (anchor "centre": the exit point does not move, the mouth grows both ways)"""
    spec = copy.deepcopy(reference)
    exit_ = spec["exit"]
    bottom = exit_["z_center"] - exit_["h"] / 2
    exit_["w"], exit_["h"] = w, h
    if anchor == "bottom":
        exit_["z_center"] = bottom + h / 2
    spec["section"]["n"] = n
    return spec


def aimed(spec: dict, elev: float, az: float, yaw_rate_k: float | None = None, exterior: str | None = None) -> dict:
    """`spec` with the aim turned, optionally with another yaw-rate limit of the section frames (path.yaw_rate_k) and exterior construction"""
    out = copy.deepcopy(spec)
    out["path"]["aim"] = {"elev": elev, "az": az}
    if yaw_rate_k is not None:
        out["path"]["yaw_rate_k"] = yaw_rate_k
    if exterior:
        out["exterior"] = {"mode": exterior}
    return out


def mouth_direction(spec: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(centre of the mouth, unit normal of the mouth plane: the way the walls point, unit end tangent of the path)"""
    import base_v2_cq as builder

    centre, normal, *_ = builder.frame_at(spec, 1.0)
    curve, _ = builder._curve(spec)
    tangent = np.array(curve(1.0)[0]) - np.array(curve(0.999)[0])
    return centre, normal / np.linalg.norm(normal), tangent / np.linalg.norm(tangent)


def classify_cell(spec: dict) -> dict:
    """the gates and the fold verdict of one design: {status, fold_air_mm, fold_outer_mm, ...numbers of duct3d.feasible}"""
    from geom import duct3d
    from geom import spec as SPEC
    from path_study import fold_margins

    cell = {}
    try:
        SPEC.validate(spec)
    except SPEC.SpecError as error:
        return {"status": f"spec rejected: {error.code}"}
    try:
        margins = fold_margins(spec)
        cell["fold_air_mm"], cell["fold_outer_mm"] = margins["air"]["margin"], margins["outer"]["margin"]
        failures, numbers = duct3d.feasible(spec)
    except (ValueError, RuntimeError, np.linalg.LinAlgError) as error:
        return {**cell, "status": f"builder error: {type(error).__name__}: {error}"[:160]}
    cell.update(numbers=numbers, failures=failures)
    if cell["fold_air_mm"] < 0:
        cell["status"] = "passage fold"
    elif cell["fold_outer_mm"] < 0:
        cell["status"] = "exterior-only fold"
    else:
        cell["status"] = "ok" if not failures else "fails: " + ", ".join(failures)
    return cell


def scan(out: Path, anchor: str = "bottom", reference_name: str = REFERENCE) -> None:
    reference = json.loads((ROOT / "duct" / "params" / f"{reference_name}.json").read_text())
    rows = []
    for w in WIDTHS_MM:
        for h in HEIGHTS_MM:
            for n in EXPONENTS:
                cell = classify_cell(_variant(reference, w, h, n, anchor))
                rows.append({"w": w, "h": h, "n": n, "anchor": anchor, "reference": reference_name, **cell})
                print(w, h, n, cell["status"], flush=True)
    out.write_text(json.dumps(rows, indent=1))


def angle_scan_path(reference_name: str = REFERENCE) -> Path:
    """Where the `angles` scan of a design is stored: <design directory>/angle_scan.json in the artifact root"""
    from geom import paths as design_paths

    return Path(design_paths.design_dir(reference_name)) / ANGLE_SCAN_FILE


def scan_angles(out: Path, reference_name: str = REFERENCE) -> None:
    """every aim (elevation, azimuth) of `reference_name`'s path, the exit point and the rest unchanged: where the passage folds and where only the exterior does"""
    reference = json.loads((ROOT / "duct" / "params" / f"{reference_name}.json").read_text())
    rows = []
    for elevation in AIM_ELEVATIONS_DEGREES:
        for azimuth in AIM_AZIMUTHS_DEGREES:
            spec = copy.deepcopy(reference)
            spec["path"]["aim"] = {"elev": elevation, "az": azimuth}
            cell = classify_cell(spec)
            rows.append({"elev": elevation, "az": azimuth, "reference": reference_name, **cell})
            print(elevation, azimuth, cell["status"], flush=True)
    out.write_text(json.dumps(rows, indent=1))


def corners() -> None:
    print("mouth w x h (mm): exponent for a corner within", PRINT_RESOLUTION_MM, "mm of the rectangle")
    for w, h in ((16.05, 3.71), (26.0, 7.0), (14.0, 3.0), (30.0, 12.0), (6.0, 6.0)):
        print(
            f"  {w:5.2f} x {h:5.2f}: n = {exponent_for_deficit(w, h):6.1f}; at n = 6: corner {corner_deficit_mm(w, h, 6):.2f} mm away"
        )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("scan", "angles", "corners"))
    parser.add_argument("out", type=Path, nargs="?")
    parser.add_argument("--anchor", choices=("bottom", "centre"), default="bottom")
    parser.add_argument("--reference", default=REFERENCE, help="the design the mouth is changed on")
    args = parser.parse_args(argv)
    if args.command == "scan":
        scan(args.out, args.anchor, args.reference)
    elif args.command == "angles":
        scan_angles(args.out or angle_scan_path(args.reference), args.reference)
    else:
        corners()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
