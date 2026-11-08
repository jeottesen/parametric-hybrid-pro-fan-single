"""Shared test setup. Tests are stdlib unittest (no install needed; pytest also collects them). Each file declares which venv it needs; tests/run_all.sh runs every file under the right interpreter.
Run one file:  <venv python> -I tests/test_x.py   (the -I means the repo root is added here, not by the shell)."""
import os, sys, json, unittest, importlib.util, subprocess, warnings
warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "duct"), os.path.join(ROOT, "sim")): sys.path.insert(0, p)
os.chdir(ROOT)
def have(*mods): return all(importlib.util.find_spec(m) is not None for m in mods)
def need(*mods): return unittest.skipUnless(have(*mods), "needs modules: %s (run under the venv from tests/run_all.sh)" % ", ".join(mods))
def artifact(path): return unittest.skipUnless(os.path.exists(os.path.join(ROOT, path)), "artifact %s not built" % path)
def params(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f: return json.load(f)
LBM = os.path.join(ROOT, ".venv-lbm/bin/python"); HERO = "/home/claude/workspace/herome-analysis/.venv/bin/python"; OPT = os.path.join(ROOT, ".venv-opt/bin/python")

def design_dir(name):
    """duct/out/d/<design id>/ of a named design (geom/paths.py)"""
    from geom import paths; return paths.design_dir(name, create=False)
