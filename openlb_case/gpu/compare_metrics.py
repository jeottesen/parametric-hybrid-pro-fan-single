"""Compare two res.metrics_v2.json files (e.g. a GPU run against the stored CPU run of the same design, scenario and grid).

Prints every numeric metric with both values and the relative difference, largest first; exits 1 if any |rel diff| exceeds
--tol on a metric whose reference magnitude is at least --floor (tiny values such as near-zero sector speeds give
meaningless ratios).
usage: python -I compare_metrics.py <reference.json> <candidate.json> [--tol 0.05] [--floor 0.05]
"""

import argparse
import json
import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any

Metrics = dict[str, float]


@dataclass(frozen=True)
class Row:
    """One metric present in both files."""

    name: str
    reference: float
    candidate: float
    # (candidate - reference) / |reference|: 0 when both are 0, inf when only the reference is 0
    rel: float
    # |rel|, or 0 when the reference magnitude is under the floor (too small for a ratio to mean anything)
    ranked: float


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def flatten(tree: dict[str, Any], prefix: str = "") -> Iterator[tuple[str, float]]:
    """Yield (dotted name, value) for every number in a metrics tree; lists of numbers become name[i], booleans and strings are skipped."""
    for key, value in tree.items():
        name = f"{prefix}{key}"
        if _is_number(value):
            yield name, float(value)
        elif isinstance(value, list) and value and all(_is_number(x) for x in value):
            for i, x in enumerate(value):
                yield f"{name}[{i}]", float(x)
        elif isinstance(value, dict):
            yield from flatten(value, name + ".")


def relative_difference(reference: float, candidate: float) -> float:
    """(candidate - reference) / |reference|, with 0 for two zeros and inf for a zero reference against a non-zero candidate."""
    if reference:
        return (candidate - reference) / abs(reference)
    return 0.0 if candidate == reference else math.inf


def compare(reference: Metrics, candidate: Metrics, floor: float) -> list[Row]:
    """Rows for the metrics both files have, largest ranked difference first (ties by name, so the order is stable)."""
    rows = []
    for name in sorted(reference.keys() & candidate.keys()):
        r, c = reference[name], candidate[name]
        rel = relative_difference(r, c)
        rows.append(Row(name, r, c, rel, abs(rel) if abs(r) >= floor else 0.0))
    return sorted(rows, key=lambda row: -row.ranked)


def load(path: str) -> Metrics:
    with open(path) as handle:
        return dict(flatten(json.load(handle)))


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reference")
    parser.add_argument("candidate")
    parser.add_argument("--tol", type=float, default=0.05, help="relative difference that counts as a mismatch")
    parser.add_argument("--floor", type=float, default=0.05, help="smallest reference magnitude a ratio is judged on")
    args = parser.parse_args(argv)
    ref, cand = load(args.reference), load(args.candidate)
    rows = compare(ref, cand, args.floor)
    beyond = [row for row in rows if row.ranked > args.tol]
    print(
        f"{len(rows)} common metrics, {len(beyond)} beyond {args.tol:.0%} (reference magnitude >= {args.floor}); "
        f"only in reference: {len(ref.keys() - cand.keys())}, only in candidate: {len(cand.keys() - ref.keys())}"
    )
    print(f"{'metric':44s} {'reference':>11s} {'candidate':>11s} {'rel':>8s}")
    for row in rows:
        print(f"{row.name:44s} {row.reference:11.4g} {row.candidate:11.4g} {row.rel:+8.1%}")
    return 1 if beyond else 0


if __name__ == "__main__":
    raise SystemExit(main())
