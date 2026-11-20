"""Fix the exit distance of a spec that asks for it to be solved: exit.place = {clearance_mm, ...} becomes exit.y (the smallest y whose clearance to the heater block reaches the target), and `place` is removed.

usage: python -I duct/place_exit.py <name>      rewrites duct/params/<name>.json in place; a spec that already has exit.y is left alone

The exit is the most important parameter of a design after the constants of the machine (issue #5): nothing downstream may move it. The solver measures the clearance on the outer wall, so it runs ONCE, here, on the design as sampled; from then on the exit
distance is part of the spec and of its design id, and a later change to a wall never moves the mouth. The search calls this before the first stage of a new design."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))

import base_v2_cq


def place(spec: dict) -> dict:
    """a copy of `spec` with exit.y solved and exit.place removed (the spec itself if it has no `place`)"""
    if "place" not in spec.get("exit", {}):
        return spec
    solved = base_v2_cq.resolve_placement(spec, cache=False)
    del solved["exit"]["place"]
    return solved


def main(argv: list[str]) -> int:
    path = os.path.join(ROOT, "duct", "params", f"{argv[0]}.json")
    with open(path) as f:
        spec = json.load(f)
    placed = place(spec)
    if placed is not spec:
        with open(path, "w") as f:
            json.dump(placed, f, indent=1)
        print(f"{argv[0]}: exit.y = {placed['exit']['y']:.4f} (solved from the clearance target)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
