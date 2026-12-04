"""Optuna search over base v2 bezier3d duct designs with the v2 scoring (duct/score_v2.py, duct/search_space.py). Two stages, one study each:
  geometry  (no sim, about 15 s per trial): objectives passage overhang under 30 deg (min), outside overhang under 45 deg (min), heater-block clearance (max, capped 8). Infeasible geometry (fold, clash, clearance) COMPLETES the trial with worst-case
            values, so the sampler learns where the feasible region is (rejects are never silently dropped or counted as feasible).
  full      (sim, about 15 min per trial at 0.036 s on the cone): the 3 search objectives of score_v2 (net_score max, front_coverage max, passage30_mm2 min); the 30 deg passage area cap (350), flow, clearance, tip height and exit area are Optuna constraints
            (normalised, <= 0 feasible). Designs with an infeasible geometry are not simulated.
usage (optuna venv): python -I duct/search_v2.py <stage> <total_trials> [chunk_minutes=100] [cores=0,1] [threads=2]    env SCENARIO (full stage, default cone), STUDY_TAG (study name suffix: a new search space needs a new study, e.g. v2), PHYS_T, PASSAGE30_CAP, SEARCH_WORKER (0, 1, ...: parallel workers share the same study and must have different ids; start worker 0 first so only it enqueues the baseline); create duct/out/STOP to end a chunk.
Two workers on the 4 cores (cores 0,1 and 2,3): <total_trials> counts ALL trials of the study, running ones included, so the workers stop together (an overshoot of at most workers - 1 trials).
Chunked (background tasks die after 2 h): each call continues the same study (duct/out/search_v2.db); the sampler seed changes per chunk so a restart does not replay the same random start-up trials. A trial's spec is kept in duct/out/search/<study>/<name>.json
(a copy is in duct/params/ only while the pipeline runs); a design is identified by spec.design_id. Nothing here runs by itself; the first call is the owner's decision."""

import glob
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contextlib

import optuna
import repair_spec
import search_space as SS
from geom import paths as PA
from geom import spec as SPEC

STAGE = sys.argv[1] if len(sys.argv) > 1 else "geometry"
TOTAL = int(sys.argv[2]) if len(sys.argv) > 2 else 40
CHUNK = float(sys.argv[3]) if len(sys.argv) > 3 else 100
CORES = sys.argv[4] if len(sys.argv) > 4 else "0,1"
THREADS = sys.argv[5] if len(sys.argv) > 5 else "2"
WORKER = int(os.environ.get("SEARCH_WORKER", 0))
SC = os.environ.get("SCENARIO", "cone")
LOG = os.path.join(PA.OUT, "search_v2.log")
TAG = os.environ.get("STUDY_TAG", "")
STUDY = "full_" + SC + ("_" + TAG if TAG else "")
SPEC_DIR = os.path.join(PA.OUT, "search/%s") % ("geometry" if STAGE == "geometry" else STUDY)


def log(msg):
    with open(LOG, "a") as f:
        f.write("%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg))


def clean(name):
    """after scoring a trial: delete the trial's own scratch (the fluid/ folder and the solver scratch of its run directories, by explicit path; fan_state.txt stays) and its spec file; the verdicts (JSON, logs, metrics) stay. A design directory is keyed by geometry, so a trial that equals an existing design (a warm start, a repeat) shares it with that design; only the scratch folders below are removed, never its grids or meshes."""
    for d in (
        "openlb_case/stock_fan/duct_%s",
        "openlb_case/stock_fan/duct_%s_cone12",
        "openlb_case/stock_stl/run_duct_%s",
        "openlb_case/stock_stl/run_duct_%s_cone12",
    ):
        shutil.rmtree(d % name, ignore_errors=True)  # old flat layout (no longer written)
    if os.path.exists("duct/params/%s.json" % name):
        for run in glob.glob(os.path.join(PA.design_dir(name, create=False), "sim", "*")):  # runs of this design only
            for scratch in ("fluid", "solver/tmp", "solver/stock_fan", "solver/stock_crop"):
                shutil.rmtree(os.path.join(run, scratch), ignore_errors=True)
            with contextlib.suppress(FileNotFoundError):
                os.remove(os.path.join(run, "solver", "libolbcuda.so"))
        os.remove("duct/params/%s.json" % name)


_ANCHORS = []


def anchors():
    """the fold-free designs of the current builder and space (duct/fold_anchors.json), read once"""
    if not _ANCHORS:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fold_anchors.json")) as f:
            _ANCHORS.extend(json.load(f))
    return _ANCHORS


def make_design(trial):
    """spec for this trial, validated; written to duct/params/<name>.json for the pipeline (removed by clean) and kept under SPEC_DIR"""
    name = "w%d" % trial.number
    v, c = SS.suggest(trial)
    repaired = repair_spec.repair(
        v, c, anchors()
    )  # a draw whose loft would fold is moved toward the nearest design that does not (duct/repair_spec.py), not run and rejected
    trial.set_user_attr("repaired", repaired["repaired"])
    trial.set_user_attr("repair_moved", repaired["moved"])
    if not repaired["free"]:
        return name, None, "FOLD"
    v = repaired["v"]
    P = SS.build_spec(name, v, c)
    try:
        SPEC.validate(P, expect_name=name)
    except SPEC.SpecError as e:
        return name, None, e.code
    json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    os.makedirs(SPEC_DIR, exist_ok=True)
    json.dump(P, open("%s/%s.json" % (SPEC_DIR, name), "w"), indent=1)
    return name, P, None


def reason_code(text):
    """machine reason for a failed geometry run, from the stage that stopped it"""
    for pat, c in (
        ("WALL_THIN", "WALL"),
        ("FOLD", "FOLD"),
        ("TOO CLOSE", "CLEARANCE"),
        ("below the 3.0 mm limit", "CLEARANCE"),
        ("clash", "CLASH"),
        ("under the tip-clearance limit", "LOW"),
        ("under 0.5 mm above the tip", "LOW"),
        ("INVARIANT", "BOOLEAN"),
        ("FAILED at bool", "BOOLEAN"),
    ):
        if pat in text:
            return c
    return "PIPELINE"


def geometry(name, extra_env=None):
    """run the geometry stages of the loop; returns (ok, reason_code, info)"""
    r = subprocess.run(  # noqa: S603 - fixed argument list, the repo's own script
        ["duct/quick_v2.sh", name, CORES, THREADS],  # noqa: S607
        env=dict(os.environ, NO_SIM="1", SCENARIO=SC, **(extra_env or {})),
        capture_output=True,
        text=True,
    )
    D = PA.design_dir(name, create=False)
    texts = [r.stdout + r.stderr] + [
        open(f).read()
        for f in (D + "/summary_%s.txt" % SC, D + "/check.log", D + "/bool.log", D + "/mesh.log")
        if os.path.exists(f)
    ]
    if r.returncode == 0 and os.path.exists(D + "/overhang.json") and os.path.exists(D + "/fit.json"):
        import score_v2

        clr, low = score_v2.read_fit(name)
        with open(D + "/overhang.json") as f:
            O = json.load(f)["overhang"]
        return (
            True,
            None,
            {
                "clearance": clr,
                "lowest": low,
                "o30": O["30"]["passage_mm2"],
                "o45": O["45"]["passage_mm2"],
                "out45": O["45"]["outside_mm2"],
            },
        )
    return False, reason_code("\n".join(texts)), {}


WORST_GEOM = (2000.0, 2000.0, 0.0)


def objective_geometry(trial):
    name, P, err = make_design(trial)
    if P is None:
        trial.set_user_attr("reject", err)
        log("geometry trial %d SPEC %s" % (trial.number, err))
        return WORST_GEOM
    ok, code, info = geometry(name)
    if not ok:
        trial.set_user_attr("reject", code)
        log("geometry trial %d REJECT %s" % (trial.number, code))
        clean(name)
        return WORST_GEOM
    for k, val in info.items():
        trial.set_user_attr(k, val)
    log(
        "geometry trial %d passage30 %.1f outside45 %.1f clearance %.2f"
        % (trial.number, info["o30"], info["out45"], info["clearance"])
    )
    clean(name)
    return info["o30"], info["out45"], min(info["clearance"], 8.0)


def worst_full():
    import score_v2

    return tuple(0.0 if d == "max" else 2000.0 for d in score_v2.SEARCH_OBJECTIVES.values())


def objective_full(trial):
    import score_v2

    name, P, err = make_design(trial)
    if P is None:
        trial.set_user_attr("reject", err)
        set_cons(trial, {"rejected": 1.0})
        log("trial %d SPEC %s" % (trial.number, err))
        return worst_full()
    ok, code, info = geometry(name)
    if (
        not ok
    ):  # infeasible geometry: recorded as infeasible (violation 1 = one full scale), not pruned and not feasible
        trial.set_user_attr("reject", code)
        set_cons(trial, {"rejected": 1.0})
        trial.set_user_attr("simulated", False)
        log("trial %d REJECT %s" % (trial.number, code))
        clean(name)
        return worst_full()
    gc = score_v2.normalise(
        score_v2.geometry_constraints(
            info["o30"], info["o45"], info["clearance"], info["lowest"], score_v2.exit_area_of(name, P)
        )
    )
    if any(
        v > 0 for v in gc.values()
    ):  # not simulated: worst-case objectives except the passage overhang we know; the violation guides the sampler
        set_cons(trial, gc)
        trial.set_user_attr("simulated", False)
        log(
            "trial %d geometry infeasible (%s): not simulated"
            % (trial.number, ",".join(k for k, v in gc.items() if v > 0))
        )
        w = list(worst_full())
        w[2] = info["o30"]
        clean(name)
        return tuple(w)  # the 3rd objective is the 30 degree passage overhang, known without a sim
    r = subprocess.run(  # noqa: S603 - fixed argument list, the repo's own script
        ["duct/quick_v2.sh", name, CORES, THREADS],  # noqa: S607
        env=dict(os.environ, SCENARIO=SC, PHYS_T=os.environ.get("PHYS_T", "0.036"), REUSE_GEOMETRY="1"),
        capture_output=True,
        text=True,
    )
    try:
        if r.returncode != 0:
            raise RuntimeError(
                "quick_v2.sh exit %d: %s"
                % (r.returncode, ((r.stdout + r.stderr).strip().split("\n") or [""])[-1][:200])
            )  # never score what an earlier run left in the directory
        ev = score_v2.evaluate(name, SC)
    except Exception as ex:
        trial.set_user_attr("reject", "sim/score failed: %s" % ex)
        set_cons(trial, {"rejected": 1.0})
        clean(name)
        log("trial %d sim failed: %s" % (trial.number, ex))
        return worst_full()
    set_cons(trial, ev["constraints_norm"])
    trial.set_user_attr("simulated", True)
    trial.set_user_attr("eval", ev)
    log(
        "trial %d net %.3f front %.3f unif8 %.3f outside45 %.0f | %s"
        % (
            trial.number,
            ev["net_score"],
            ev["objectives"]["front_coverage"],
            ev["objectives"]["uniformity8"],
            ev["objectives"]["support_outside_mm2"],
            "feasible" if ev["feasible"] else "violates " + ",".join(ev["violated"]),
        )
    )
    clean(name)
    return score_v2.search_values(ev)


def set_cons(trial, d):
    """Optuna 5 constraints: one trial.set_constraint(name, value) per named constraint (feasible when all values are <= 0); the list is also kept as a user attribute for inspection. `constraints_func` is deprecated since Optuna 5.0."""
    for k, v in d.items():
        trial.set_constraint(k, float(v))
    trial.set_user_attr("constraints", [float(v) for v in d.values()])


def done(study):
    return len([t for t in study.trials if t.state.name in ("COMPLETE", "PRUNED", "FAIL")])


def stopper(study, trial):
    if len(study.get_trials(deepcopy=False)) >= TOTAL:
        log("total of %d trials reached (running ones included): worker %s stops" % (TOTAL, WORKER))
        study.stop()  # shared across parallel workers
    if os.path.exists(os.path.join(PA.OUT, "STOP")):
        log("STOP file found, ending the chunk")
        study.stop()
    if shutil.disk_usage(".").free < 5e9:
        log("less than 5 GB free disk, ending")
        study.stop()


def make_sampler(n_done, constraints=True):
    """a new seed per chunk and per worker (restarting with a fixed seed replays the same random start-up trials, and two parallel workers with the same seed would draw the same ones). Constraints reach the sampler through trial.set_constraint (Optuna 5), so no constraints_func is passed."""
    return optuna.samplers.TPESampler(seed=7 + n_done + 1000 * WORKER, n_startup_trials=20, multivariate=True)


if __name__ == "__main__":
    import score_v2

    if STAGE == "geometry":
        dirs, fn, name, cons = ["minimize", "minimize", "maximize"], objective_geometry, "geometry", False
    else:
        dirs = ["maximize" if d == "max" else "minimize" for d in score_v2.SEARCH_OBJECTIVES.values()]
        fn, name, cons = objective_full, STUDY, True
    st = optuna.create_study(
        study_name=name,
        storage="sqlite:///" + os.path.join(PA.OUT, "search_v2.db"),
        directions=dirs,
        load_if_exists=True,
    )
    study = optuna.load_study(
        study_name=name,
        storage="sqlite:///" + os.path.join(PA.OUT, "search_v2.db"),
        sampler=make_sampler(len(st.trials), cons),
    )
    if len(study.get_trials(deepcopy=False)) == 0:
        for tr in SS.warm_start_trials():
            study.enqueue_trial(tr)
        log("study %s created: %d known fold-free designs enqueued (%s)" % (name, len(SS.WARM), ", ".join(SS.WARM)))
    remaining = TOTAL - len(study.get_trials(deepcopy=False))
    log(
        "chunk start (%s, worker %d): %d trials so far, %d remaining, chunk %.0f min, seed %d"
        % (name, WORKER, len(study.trials), max(0, remaining), CHUNK, 7 + len(study.trials) + 1000 * WORKER)
    )
    if remaining > 0:
        study.optimize(fn, n_trials=None, timeout=CHUNK * 60, callbacks=[stopper], catch=(Exception,))
    print("DONE %d/%d trials" % (done(study), TOTAL))
    log("chunk end: %d/%d done" % (done(study), TOTAL))
