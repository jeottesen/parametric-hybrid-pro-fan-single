"""Shared test setup. Tests are stdlib unittest (no install needed; pytest also collects them). Each file declares which venv it needs; tests/run_all.sh runs every file under the right interpreter.
Run one file:  <venv python> -I tests/test_x.py   (the -I means the repo root is added here, not by the shell)."""
import os, sys, json, unittest, importlib.util, subprocess, warnings
warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "duct"), os.path.join(ROOT, "sim")): sys.path.insert(0, p)
os.chdir(ROOT)
os.environ.setdefault("FAN_MODEL", "1")           # every stored result the tests read was made with fan model 1 (sim/designs.py); the default outside the tests is 2, whose runs carry _f2. Tests of model 2 set it themselves
def have(*mods): return all(importlib.util.find_spec(m) is not None for m in mods)
def need(*mods): return unittest.skipUnless(have(*mods), "needs modules: %s (run under the venv from tests/run_all.sh)" % ", ".join(mods))
def artifact(path): return unittest.skipUnless(os.path.exists(os.path.join(ROOT, path)), "artifact %s not built" % path)
def params(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f: return json.load(f)
LBM = os.path.join(ROOT, ".venv-lbm/bin/python"); HERO = "/home/claude/workspace/herome-analysis/.venv/bin/python"; OPT = os.path.join(ROOT, ".venv-opt/bin/python")

def design_dir(name):
    """duct/out/d/<design id>/ of a named design (geom/paths.py)"""
    from geom import paths; return paths.design_dir(name, create=False)

# Search-space samples with known outcomes (SS.RandomSampler(seed), placement solved): census 2026-11-09 (`duct/fold_census.py 1000 60`, after floor_blend and the wider exit height joined the space) gave 4 fold-free of 60 (7 %), so the tests pin seeds instead of hoping to draw one.
# If a change to the path layer, the section or the search space flips any of these, the tests fail and `duct/fold_census.py` must be re-run and the seeds below replaced.
FOLD_FREE_SEEDS = (1006, 1021, 1047, 1049); FOLDED_SEEDS = (1000, 1001, 1002)       # census 2026-11-10 (`duct/fold_census.py 1000 80`) after the search space took the blower's entry, the 0.95 mm tip clearance by floor cut and only the flat roof / slab flange: 4 of 80 fold-free (5 %)
