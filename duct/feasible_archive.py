"""Archive of designs that pass duct3d.feasible, grown by random draws and local mutation (herome venv; about 1 to 2 s per evaluation, so minutes give hundreds). Replaces blind sampling of the search space, where 0.7 % of draws pass the geometry gates
(300 draws 2026-11-10: 9 fold-free, 2 of those pass the check stage). usage: python -I duct/feasible_archive.py <seed> <minutes> <out.json> [<in.json> ...]   (the in files seed the archive: earlier archives, fold_anchors.json)
Each entry: {"v", "c", "numbers"}. Mutation: every continuous parameter moves by N(0, SIGMA x range), clipped to the space; 20 % of draws are fresh random designs so the archive does not collapse onto one region."""

import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
import search_space as SS
from geom import duct3d as D3

SIGMA = 0.07


def mutate(v, rnd):
    return {
        k: (
            min(max(x + rnd.gauss(0, SIGMA * (SS.SPACE[k][1] - SS.SPACE[k][0])), SS.SPACE[k][0]), SS.SPACE[k][1])
            if k in SS.SPACE
            else x
        )
        for k, x in v.items()
    }


def main():
    seed, minutes, out = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
    rnd = random.Random(seed)  # noqa: S311 - reproducible search sampling, not security
    arch = []
    tried = ok = 0
    for f in sys.argv[4:]:
        for e in json.load(open(f)):
            if "numbers" in e or "v" in e:
                arch.append({"v": e["v"], "c": e["c"], "numbers": e.get("numbers")})
    t_end = time.time() + 60 * minutes
    while time.time() < t_end:
        if not arch or rnd.random() < 0.2:
            v, c = SS.suggest(SS.RandomSampler(rnd.randrange(10**9)))
        elif os.environ.get(
            "PUSH"
        ):  # PUSH=<parameter>: climb: the parent is one of the 15 % of the archive with the largest value of it, and the child is nudged upward (the designs that aim the mouth down are the ones the simulations favoured, and almost none of the first archive aims)
            k0 = os.environ["PUSH"]
            top = sorted(arch, key=lambda e: -e["v"][k0])[: max(3, len(arch) // 7)]
            p = rnd.choice(top)
            v, c = mutate(p["v"], rnd), p["c"]
            v[k0] = min(
                SS.SPACE[k0][1],
                max(SS.SPACE[k0][0], v[k0] + abs(rnd.gauss(0, 0.05 * (SS.SPACE[k0][1] - SS.SPACE[k0][0])))),
            )
        else:
            p = rnd.choice(arch)
            v, c = mutate(p["v"], rnd), p["c"]
        tried += 1
        try:
            fails, num = D3.feasible(SS.build_spec("fa", v, c))
        except Exception:  # noqa: S112 - a sample the builder rejects is not feasible
            continue
        if not fails:
            ok += 1
            arch.append({"v": v, "c": c, "numbers": num})
        if tried % 10 == 0:
            json.dump(arch, open(out, "w"))
            print("tried %d feasible %d archive %d" % (tried, ok, len(arch)), flush=True)
    json.dump(arch, open(out, "w"))
    print("done: tried %d feasible %d archive %d" % (tried, ok, len(arch)))


if __name__ == "__main__":
    main()
