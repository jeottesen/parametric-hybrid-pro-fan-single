"""A table of the simulated metrics of several designs side by side, with the change against the first (issue #21).

    scripts/py -I duct/mouth_compare.py <reference design> <design> [<design> ...]   [--scenario cone12_f2_gpu_t060]

Reads `res.metrics_v2.json` of each design's run (duct/geom/paths.py) and prints a markdown table. net = cooling power (0.6) - 0.5 x the hot-end wash of the shell below 22 mm (the score of duct/score_v2.py). Designs
without a finished run are listed as missing."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

NET_WASH_WEIGHT = 0.5  # duct/score_v2.py
COLUMNS = (
    ("net", "net", 3),
    ("cooling_power_0.6", "cooling power", 3),
    ("uniformity8", "uniformity8", 3),
    ("front_coverage.weakest3_cp06", "weakest front", 3),
    ("hotend_wash_z22.mean_cp06", "hot-end wash", 3),
    ("aim.low_share", "low share", 2),
    ("aim.flux_height_mm", "flux height mm", 2),
    ("duct_flow.Q_L_s", "duct Q L/s", 3),
    ("fan.Q_L_s", "fan Q L/s", 3),
    ("fan.dP_Pa", "fan dP Pa", 1),
)


def flatten(data: dict, prefix: str = "") -> dict[str, float]:
    out = {}
    for key, value in data.items():
        if isinstance(value, dict):
            out.update(flatten(value, f"{prefix}{key}."))
        elif isinstance(value, (int, float)):
            out[f"{prefix}{key}"] = float(value)
    return out


def load_metrics(name: str, scenario: str) -> dict[str, float] | None:
    """the flattened metrics of design `name`, with the net score, or None when it has no finished run"""
    from geom import paths as PA

    path = Path(PA.design_dir(name, create=False)) / "sim" / scenario / "res.metrics_v2.json"
    if not path.exists():
        return None
    metrics = flatten(json.loads(path.read_text()))
    metrics["net"] = metrics["cooling_power_0.6"] - NET_WASH_WEIGHT * metrics["hotend_wash_z22.mean_cp06"]
    return metrics


def table(names: list[str], scenario: str) -> str:
    rows = {name: load_metrics(name, scenario) for name in names}
    head = "| design | " + " | ".join(label for _, label, _ in COLUMNS) + " |"
    lines = [head, "|" + " --- |" * (len(COLUMNS) + 1)]
    reference = rows[names[0]]
    for name, metrics in rows.items():
        if metrics is None:
            lines.append(f"| {name} | " + " | ".join("missing" for _ in COLUMNS) + " |")
            continue
        cells = []
        for key, _, digits in COLUMNS:
            cell = f"{metrics[key]:.{digits}f}"
            if reference and name != names[0] and reference[key]:
                cell += f" ({100 * (metrics[key] / reference[key] - 1):+.0f} %)"
            cells.append(cell)
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("designs", nargs="+")
    parser.add_argument("--scenario", default="cone12_f2_gpu_t060")
    args = parser.parse_args(argv)
    print(table(args.designs, args.scenario))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
