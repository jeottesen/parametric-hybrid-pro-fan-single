"""Repair instead of reject (a design is FREE when it passes duct3d.feasible: fold-free loft, passage at least 3 mm, 3D wall, entry and mouth as specified): a sampled design that does not is moved toward the nearest known fold-free design until it builds (external review 2026-11-10: only 3 to 5 % of random draws of the search space fold-free, so most trials were rejected and the sampler learned slowly).
`fold` = the outline of a section moves BACKWARD along the flow between two stations of the loft (duct/geom/invariants.fold_report): the surface doubles back on itself and the solid is invalid. Folded specs are never built or simulated; this is about search efficiency, not about the integrity of any result.
usage (herome venv, needs CadQuery):  python -I duct/repair_spec.py <values.json> <out.json>     values.json = {"v": {...}, "c": {...}} as search_space.suggest returns; out.json = {"v", "c", "repaired": bool, "lambda", "anchor", "free": bool, "moved": normalised distance moved}
         python -I duct/repair_spec.py --anchors <first_seed> <n> <out.json>   draws n designs (RandomSampler seeds), keeps the fold-free ones as anchors
The anchors (duct/fold_anchors.json) are values of designs that fold-free under the CURRENT builder and search space: re-make them whenever the path layer, the sections or the space change (the tests check that every anchor is still fold-free)."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
import search_space as SS

ANCHORS = os.path.join(HERE, "fold_anchors.json")
LAMBDAS = (0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0)


def is_free(v, c):
    """True when the design built from these values has a fold-free loft (a failed placement counts as not free)"""
    from geom import duct3d as D3
    from geom import foldbound as FB

    try:
        spec = SS.build_spec("rp", v, c)
        if FB.bends_too_tightly(
            spec
        ):  # milliseconds: about 60 % of the folded designs are refused here, before the 0.2 s exact test
            return False
        fails, _ = D3.feasible(spec)
    except Exception:
        return False
    return not fails


def dist(a, b):
    return (sum(((a[k] - b[k]) / (SS.SPACE[k][1] - SS.SPACE[k][0])) ** 2 for k in SS.SPACE) / len(SS.SPACE)) ** 0.5


def blend(v, a, lam):
    return {
        k: ((1 - lam) * v[k] + lam * a[k]) if k in a else v[k] for k in v
    }  # a parameter the anchor does not have (the superellipse exponent) stays as sampled


def repair(v, c, anchors, free=is_free, max_anchors=2):
    """-> dict(v, c, repaired, free, lambda, anchor, moved). Unchanged when it already builds; else the smallest blend toward one of the nearest anchors that does"""
    if free(v, c):
        return {"v": v, "c": c, "repaired": False, "free": True, "lambda": 0.0, "anchor": None, "moved": 0.0}
    near = sorted(range(len(anchors)), key=lambda i: dist(v, anchors[i]["v"]))[:max_anchors]
    for lam in LAMBDAS:
        for i in near:
            w = blend(v, anchors[i]["v"], lam)
            if free(w, c):
                return {"v": w, "c": c, "repaired": True, "free": True, "lambda": lam, "anchor": i, "moved": dist(v, w)}
    return {"v": v, "c": c, "repaired": False, "free": False, "lambda": None, "anchor": None, "moved": 0.0}


if __name__ == "__main__":
    if sys.argv[1] == "--anchors":
        s0, n, out = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
        keep = []
        for seed in range(s0, s0 + n):
            v, c = SS.suggest(SS.RandomSampler(seed))
            if is_free(v, c):
                keep.append({"seed": seed, "v": v, "c": c})
        json.dump(keep, open(out, "w"), indent=1)
        print("anchors: %d of %d fold-free" % (len(keep), n))
    else:
        d = json.load(open(sys.argv[1]))
        A = json.load(open(ANCHORS))
        r = repair(d["v"], d["c"], A)
        json.dump(r, open(sys.argv[2], "w"))
        print("repaired %s free %s lambda %s moved %.3f" % (r["repaired"], r["free"], r["lambda"], r["moved"]))
