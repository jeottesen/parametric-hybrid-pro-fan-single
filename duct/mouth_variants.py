"""Variants of the reference design fl05 for the mouth analysis (issue #21): one thing changed at a time, written as specs in duct/params/.

    python3 -I duct/mouth_variants.py [--write] [--reference v2_fs_t35_fl05_er --prefix me_]     list the variants (and write duct/params/<prefix>*.json)

Distance of the mouth from the nozzle (`exit.y`; the `px_` ones also choose the aim so that it stays on the nozzle axis), aim elevation (`path.aim.elev`), superellipse exponent (`section.n`, which is the shape of every section, entry included) and two extreme mouths (a small circle, a large
rectangle). The mouth's bottom stays at the height of fl05's (z_center = bottom + h / 2), the way duct/search_space.py places it. Nothing else changes: the path handles, the walls and the flange are fl05's."""

import argparse
import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REFERENCE = "v2_fs_t35_fl05"
EXIT_Y_MM = (11.0, 12.5, 13.0, 13.5, 15.4, 16.0, 16.8, 17.5, 19.0, 21.0)
AIM_ELEV_DEGREES = (10.0, 15.0, 25.0, 30.0, 35.0, 40.0)
# a shallower aim lowers the underside of the passage, so the mouth is raised by this much to keep the duct above the tip-clearance limit (measured on the first build: lowest point 0.77 mm at aim 10, 0.83 mm at aim 15, limit 0.9)
AIM_LIFT_MM = {10.0: 0.2, 15.0: 0.15}
SECTION_N = (2.5, 6.0, 10.0)
PX_DEPTH_MM = 1.25  # the aim point on the nozzle axis for the distance variants that hold it (docs/analysis/05_path_study.md section 6 (tag single-duct-v0.1.0-beta-analysis-full))
EXIT_Y_AT_FIXED_PX_MM = (13.5, 15.0, 16.5, 18.0)
PX_LIFT_MM = {
    15.0: 0.06,
    16.5: 0.09,
}  # the same small raise of the mouth as AIM_LIFT_MM (lowest point 0.885 and 0.858 mm on the first builds, limit 0.9)
EXTREME_MOUTHS = {"circle_6": dict(w=6.0, h=6.0, n=2.0), "rect_26x7": dict(w=26.0, h=7.0, n=6.0)}  # mm, exponent


def _tag(value: float) -> str:
    return f"{value:g}".replace(".", "p")


def _with_mouth(spec: dict, w: float, h: float) -> None:
    """set the mouth size keeping its bottom where it is"""
    exit_ = spec["exit"]
    bottom = exit_["z_center"] - exit_["h"] / 2
    exit_["w"], exit_["h"], exit_["z_center"] = w, h, bottom + h / 2


def _with_aim_point(spec: dict, y: float) -> None:
    """exit.y = y with the aim chosen so that the line from the mouth centre along the aim crosses the nozzle axis PX_DEPTH_MM under the tip"""
    spec["exit"]["y"] = y
    spec["exit"]["z_center"] += PX_LIFT_MM.get(y, 0.0)
    spec["path"]["aim"]["elev"] = round(math.degrees(math.atan((spec["exit"]["z_center"] + PX_DEPTH_MM) / y)), 3)


def _with_aim(spec: dict, elevation: float) -> None:
    spec["path"]["aim"]["elev"] = elevation
    spec["exit"]["z_center"] += AIM_LIFT_MM.get(elevation, 0.0)


def variants(reference: dict, prefix: str = "m_") -> dict[str, dict]:
    """name -> spec of every variant of `reference`, the names starting with `prefix`"""
    out = {}
    for name, edit in (
        [(f"{prefix}ey_{_tag(y)}", lambda s, y=y: s["exit"].update(y=y)) for y in EXIT_Y_MM]
        + [(f"{prefix}aim_{_tag(a)}", lambda s, a=a: _with_aim(s, a)) for a in AIM_ELEV_DEGREES]
        + [(f"{prefix}n_{_tag(n)}", lambda s, n=n: s["section"].update(n=n)) for n in SECTION_N]
        + [(f"{prefix}px_{_tag(y)}", lambda s, y=y: _with_aim_point(s, y)) for y in EXIT_Y_AT_FIXED_PX_MM]
    ):
        spec = copy.deepcopy(reference)
        edit(spec)
        out[name] = spec
    for tag, mouth in EXTREME_MOUTHS.items():
        spec = copy.deepcopy(reference)
        _with_mouth(spec, mouth["w"], mouth["h"])
        spec["section"]["n"] = mouth["n"]
        out[f"{prefix}{tag}"] = spec
    for name, spec in out.items():
        spec["name"] = name
        spec["note"] = f"mouth analysis variant of {reference['name']} (duct/mouth_variants.py)"
    return out


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--reference", default=REFERENCE)
    parser.add_argument("--prefix", default="m_")
    args = parser.parse_args(argv)
    reference = json.loads((ROOT / "duct" / "params" / f"{args.reference}.json").read_text())
    for name, spec in variants(reference, args.prefix).items():
        print(name)
        if args.write:
            (ROOT / "duct" / "params" / f"{name}.json").write_text(json.dumps(spec, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
