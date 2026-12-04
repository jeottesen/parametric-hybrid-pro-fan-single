"""Shared test setup. Tests are stdlib unittest (no install needed; pytest also collects them). Each file declares which venv it needs; tests/run_all.sh runs every file under the right interpreter.
Run one file:  <venv python> -I tests/test_x.py   (the -I means the repo root is added here, not by the shell)."""

import functools
import glob
import importlib.util
import json
import os
import subprocess
import sys
import unittest
import warnings

warnings.simplefilter("ignore", ResourceWarning)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "duct"), os.path.join(ROOT, "sim")):
    sys.path.insert(0, p)
os.chdir(ROOT)
if (
    "ARTIFACT_ROOT" not in os.environ
):  # tests never touch the results of real runs: their own folder next to them, kept between runs so the geometry is built once
    from geom import artroot

    os.environ["ARTIFACT_ROOT"] = os.path.join(artroot.default_root(ROOT), "tests")
    _MAIN_ROOT = artroot.default_root(ROOT)
else:
    _MAIN_ROOT = None


def seed_model_cache(main_root):
    """copy the fetched printed parts (STEP files whose SHA-256 matches data/models.lock.json) from the main artifact root into the tests' own, so the tests need no network after `mise run models:fetch` (a part that is missing or does not match is not copied)"""
    import hashlib
    import json
    import shutil

    lock = json.load(open(os.path.join(ROOT, "data", "models.lock.json")))
    src = os.path.join(main_root, "models", lock["commit"])
    dst = os.path.join(os.environ["ARTIFACT_ROOT"], "models", lock["commit"])
    for entry in lock["files"].values():
        name = os.path.basename(entry["path"])
        have_file = os.path.join(src, name)
        target = os.path.join(dst, name)
        if os.path.exists(target) or not os.path.exists(have_file):
            continue
        if hashlib.sha256(open(have_file, "rb").read()).hexdigest() == entry["sha256"]:
            os.makedirs(dst, exist_ok=True)
            shutil.copy(have_file, target)


if _MAIN_ROOT:
    seed_model_cache(_MAIN_ROOT)
os.environ.setdefault(
    "FAN_MODEL", "1"
)  # every stored result the tests read was made with fan model 1 (sim/designs.py); the default outside the tests is 2, whose runs carry _f2. Tests of model 2 set it themselves


def have(*mods):
    """True when every module imports: find_spec alone says yes for CadQuery without its native libraries (libGL), and the builder then fails far from the cause"""
    try:
        for m in mods:
            importlib.import_module(m)
    except ImportError:
        return False
    return True


def need(*mods):
    return unittest.skipUnless(
        have(*mods), "needs modules: %s (run under the venv from tests/run_all.sh)" % ", ".join(mods)
    )


def artifact(path):
    return unittest.skipUnless(os.path.exists(os.path.join(ROOT, path)), "artifact %s not built" % path)


def local_input(pattern):
    """skip unless a file matching `pattern` (relative to the repository) is there. For the third-party model files that are not in the repository (data/NOTES.md, .gitignore): they stay in the owner's working folders, so a fresh clone or worktree has none"""
    return unittest.skipUnless(
        glob.glob(os.path.join(ROOT, pattern)),
        "third-party file %s is not in the repository (data/NOTES.md); it is a local input"
        % pattern,  # tests/run_all.sh greps for "third-party file" to list these as warnings
    )


MOUNT_BED_S_MM = 394.2727503699596  # lowest print coordinate of the Hybrid fan mount's fixed base (the fetched mount cut by sim/mount_base.py), measured 2026-11-19


def pin_mount_bed(builder):
    """give the builder the bed height of the mount base without loading the mount (a third-party file that is not in the repository): the gusset only needs this one number"""
    builder._cache["bed_s"] = MOUNT_BED_S_MM


# The stock V6 hot end as the stock files had it (heat break, heater block, heat sink, nozzle; the order the code relies on), in the assembly frame: (lowest corner, highest corner) in mm, from the bounds
# in the manifest of the purged files (data/hybrid_v2/manifest.json, 2026-11-07). The heater block has a bore through it, which brings its volume (3000 to 3300 mm3) where the code looks for the block.
STOCK_HOT_END_BOUNDS_MM = (
    ("V6_0_heat_break.stl", (322.48, -262.11, 470.95), (329.38, -255.22, 493.05)),
    ("V6_1_heater_block.stl", (317.93, -266.67, 464.45), (340.93, -250.67, 475.95)),
    ("V6_2_heat_sink.stl", (315.03, -269.66, 477.65), (337.31, -247.37, 520.35)),
    ("V6_3_nozzle.stl", (322.38, -262.70, 458.45), (329.38, -254.61, 470.95)),
)
HEATER_BLOCK_BORE_MM = 11.0


def stand_in_hot_end_meshes():
    """the four stand-in boxes in the stock pose, as meshes"""
    import numpy as np
    import trimesh

    meshes = []
    for _name, low, high in STOCK_HOT_END_BOUNDS_MM:
        low, high = np.array(low), np.array(high)
        box = trimesh.creation.box(extents=high - low).apply_translation((low + high) / 2)
        meshes.append(box)
    bore = trimesh.creation.cylinder(radius=HEATER_BLOCK_BORE_MM / 2, height=40.0)
    bore.apply_translation(meshes[1].centroid)
    meshes[1] = meshes[1].difference(bore, engine="manifold")
    return meshes


def write_stand_in_hot_end(folder):
    """the four stand-in boxes in `folder` as the stock V6 files had them (not turned): a third-party model is not in the repository, and most tests only need solids where the hot end is"""
    for (name, _low, _high), mesh in zip(STOCK_HOT_END_BOUNDS_MM, stand_in_hot_end_meshes(), strict=True):
        mesh.export(os.path.join(folder, name))


def turned_stand_in_hot_end():
    """the stand-in hot end turned about the vertical line through the nozzle tip by the `hot_end_degrees` of the stock duct design (sim/designs.py), counter-clockwise seen from above: the pose the duct assembly gives the real one"""
    import numpy as np
    import trimesh
    from designs import DESIGNS, NOZZLE_TIP

    turn = trimesh.transformations.rotation_matrix(
        np.radians(DESIGNS["stock_owner7_s0"]["hot_end_degrees"]), [0.0, 0.0, 1.0], NOZZLE_TIP
    )
    return [mesh.apply_transform(turn) for mesh in stand_in_hot_end_meshes()]


def pin_stand_in_hot_end(builder):
    """give the builder the surface samples of the stand-in heater block instead of those of the real one (it reads the model, a third-party file that is not in the repository, once and caches them)"""
    import trimesh

    block = turned_stand_in_hot_end()[1]
    builder._cache["block_points"] = trimesh.sample.sample_surface(block, 60000, seed=0)[0] - builder.NOZ


def params(name):
    with open(os.path.join(ROOT, "duct/params/%s.json" % name)) as f:
        return json.load(f)


LBM = HERO = os.path.join(
    ROOT, "scripts/py"
)  # python with the repo dependencies: the container or the pixi environment (scripts/py decides)
OPT = os.path.join(ROOT, ".pixi/envs/opt/bin/python")


def design_dir(name):
    """duct/out/d/<design id>/ of a named design (geom/paths.py)"""
    from geom import paths

    return paths.design_dir(name, create=False)


# Search-space samples with known outcomes (SS.RandomSampler(seed), placement solved): census 2026-11-09 (`duct/fold_census.py 1000 60`, after floor_blend and the wider exit height joined the space) gave 4 fold-free of 60 (7 %), so the tests pin seeds instead of hoping to draw one.
# If a change to the path layer, the section or the search space flips any of these, the tests fail and `duct/fold_census.py` must be re-run and the seeds below replaced.
FOLD_FREE_SEEDS = (
    1006,
    1047,
)  # census 2026-11-16 (`duct/fold_census.py 1000 80`) with the layered builder and the exit distance as a parameter: 2 of 80 fold-free (2 %)
FOLDED_SEEDS = (
    1000,
    1001,
    1002,
)  # census 2026-11-10 (`duct/fold_census.py 1000 80`) after the search space took the blower's entry, the 0.95 mm tip clearance by floor cut and only the flat roof / slab flange: 4 of 80 fold-free (5 %)

FIXTURES = os.path.join(ROOT, "tests/fixtures")


def shared_tmpdir():
    """a scratch folder the container and the host both see (in the tests' artifact root, not /tmp): for tests that hand files to scripts/py"""
    import tempfile

    from geom import paths

    parent = os.path.join(paths.OUT, "tmp")
    os.makedirs(parent, exist_ok=True)
    return tempfile.mkdtemp(dir=parent)


@functools.cache
def hero_has_cadquery():
    """whether the CadQuery interpreter (HERO: a venv, or the sibling container) can import it; the test's own interpreter usually cannot"""
    return subprocess.run([HERO, "-I", "-c", "import cadquery"], capture_output=True).returncode == 0


def ensure_geometry(name):
    """the geometry stages of a design (fit.json, overhang.json, meshes: about 20 s the first time, then cached in duct/out/d/<id>/); the scoring and flow tests read them next to a stored result"""
    d = design_dir(name)
    if not (
        os.path.exists(d + "/overhang.json")
        and os.path.exists(d + "/fit.json")
        and os.path.exists(d + "/duct_mesh.npz")
    ):
        if not hero_has_cadquery():
            raise unittest.SkipTest("geometry of %s is not built (duct/out) and CadQuery is not usable here" % name)
        r = subprocess.run(
            [os.path.join(ROOT, "duct/quick_v2.sh"), name, "0,1", "2"],
            env=dict(os.environ, NO_SIM="1", SCENARIO="cone"),
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        if r.returncode != 0:
            raise RuntimeError("geometry stages of %s failed: %s" % (name, (r.stdout + r.stderr)[-400:]))
    return d


def stored_run(name="v2_fs_t35_fl05", fixture="fl05_cone12_f2_gpu_t060"):
    """(name, path of res.metrics_v2.json): the small result files of the committed fixture (tests/make_fixtures.py: v2_fs_t35_fl05, cone, 0.5 mm, 0.06 s, fan model 2, GPU, double) copied into the design's run directory. The geometry stages are built first."""
    import shutil

    from geom import paths as PA

    ensure_geometry(name)
    r = PA.run_dir(name, "cone", 0.06, create=True)
    src = os.path.join(FIXTURES, fixture)
    for f in (
        "res.json",
        "res.metrics_v2.json",
        "run.json",
    ):  # always copied: the tests' artifact root outlives a regenerated fixture, and an older copy would be refused as stale
        shutil.copy(os.path.join(src, f), os.path.join(r, f))
    os.makedirs(r + "/solver", exist_ok=True)
    shutil.copy(os.path.join(src, "fan_state.txt"), r + "/solver/fan_state.txt")
    return name, r + "/res.metrics_v2.json"


def duct_window(fixture="fl05_cone12_f2_gpu_t060"):
    """the velocity and solid grid around the duct of the fixture run: (ux, uy, uz lattice units, solid, origin mm, dx mm)"""
    import numpy as np

    z = np.load(os.path.join(FIXTURES, fixture, "duct_window.npz"))
    return z["ux"], z["uy"], z["uz"], z["solid"], z["origin"], float(z["dx"])
