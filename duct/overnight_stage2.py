"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Stage 2 of the overnight study: pick up to 6 candidates from the Pareto front (best first-layer speed, best uniformity, best clearance with at least 60% of the best speed, best balanced, runner-up) plus the baseline, re-run each as a settled 0.06 s sim with the Orca slice and renders, and write duct/out/overnight_report.md.
usage (optuna venv): python -I duct/overnight_stage2.py [cores] [threads]"""
import os, sys, json, subprocess, shutil, glob
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.chdir(ROOT)
import optuna; optuna.logging.set_verbosity(optuna.logging.ERROR)
CORES = sys.argv[1] if len(sys.argv) > 1 else "0,1,2,3"; THREADS = sys.argv[2] if len(sys.argv) > 2 else "4"; HP = "/home/claude/workspace/herome-analysis/.venv/bin/python"; G = "/home/claude/workspace/bin/guard"
s = optuna.load_study(study_name="overnight", storage="sqlite:///duct/out/optuna_s1.db"); C = [t for t in s.trials if t.state.name == "COMPLETE"]; front = s.best_trials
if not C: sys.exit("no completed trials")
A = lambda t: t.values[0]; U = lambda t: t.values[1]; K = lambda t: t.values[2]; amax = max(map(A, C)); umax = max(map(U, C))
front = [t for t in front if A(t) >= 0.4 * amax] or front                 # ignore degenerate designs with almost no first-layer airflow (their uniformity ratio is meaningless)
pick = []
def add(t, why):
    if t is not None and t.number not in [p[0].number for p in pick]: pick.append((t, why))
add(max(front, key=A), "best first-layer speed"); add(max(front, key=U), "best uniformity")
ok = [t for t in front if A(t) >= 0.6 * amax]; add(max(ok, key=K) if ok else None, "best clearance with >= 60% of the best speed")
add(max(front, key=lambda t: A(t) / amax + U(t) / umax + 0.5 * K(t) / 8.0), "best balanced (speed + uniformity + clearance)")
rest = sorted([t for t in front if t.number not in [p[0].number for p in pick]], key=A, reverse=True); add(rest[0] if rest else None, "runner-up on the front")
add(C[0], "baseline (s1 raised to 0.5 mm above the tip)"); pick = pick[:6]
rows = []
for k, (t, why) in enumerate(pick):
    name = "d%d" % k; P = json.load(open("duct/params/n%d.json" % t.number)); P["name"] = name; json.dump(P, open("duct/params/%s.json" % name, "w"), indent=1)
    r = subprocess.run(["duct/quick_stock.sh", name, CORES, THREADS], env=dict(os.environ, PHYS_T="0.06"), capture_output=True, text=True); summ = open("duct/out/%s_summary.txt" % name).read() if os.path.exists("duct/out/%s_summary.txt" % name) else r.stdout[-500:]
    img = []
    subprocess.run([G, "-q", "--mem", "2500", "--time", "300", "--", HP, "-I", "sim/render_flow.py", "runs/flow_%s" % name, "runs/openlb_fan_actuator_0.5_g0.3", "runs/duct_%s_0.5_g0.3" % name], capture_output=True, env=dict(os.environ, MPLCONFIGDIR=os.environ.get("TMPDIR", "/tmp") + "/mpl"))
    subprocess.run([G, "-q", "--mem", "2500", "--time", "300", "--", HP, "-I", "duct/render_duct.py", name], capture_output=True, env=dict(os.environ, MPLCONFIGDIR=os.environ.get("TMPDIR", "/tmp") + "/mpl", DESIGN="stock_owner7_s0", BASE="duct/out/base_stock.stl"))
    mj = "runs/duct_%s_0.5_g0.3.metrics.json" % name; m = json.load(open(mj))["nozzles"][0] if os.path.exists(mj) else None; q = [x for x in open("openlb_case/stock_fan/duct_%s/fan_state.txt" % name).read().split("\n") if x.strip()][-1].split() if os.path.exists("openlb_case/stock_fan/duct_%s/fan_state.txt" % name) else None
    pb = json.load(open(mj))["probe_box"]["mean_speed_ms"] if m else None
    rows.append((name, t, why, P, m, q, pb, summ)); shutil.rmtree("openlb_case/stock_fan/duct_%s/tmp" % name, ignore_errors=True)
ref = []
for lab, b in (("stock Hybrid", "openlb_fan_actuator"), ("BB Dual (slot 3)", "openlb_fan_bbdual"), ("Pro bracket", "pro_stock_isofan"), ("s0", "duct_s0"), ("s1", "duct_s1")):
    f = "runs/%s_0.5_g0.3.metrics.json" % b
    if os.path.exists(f): j = json.load(open(f)); z = j["nozzles"][0]; ref.append("| %s | %.2f | %.2f | %.2f | %.2f | %.2f |" % (lab, z.get("layer", float("nan")), z.get("layer_min_over_max", float("nan")), z["ring"], z["tip8"], j["probe_box"]["mean_speed_ms"]))
L = ["# Overnight duct search report", "", "Search: %d trials started, %d completed, %d rejected, Pareto front %d. Objectives: first-layer speed (0-1 mm above the bed, r 3-12 mm), uniformity (weakest/strongest quadrant), heater-block clearance. Hard limits: clearance >= 3.0 mm, duct >= 0.5 mm above the tip, no clash." % (len(s.trials), len(C), len([t for t in s.trials if t.state.name == "PRUNED"]), len(front)), "",
     "## Reference designs (same metrics, older quick runs)", "| design | first-layer m/s | uniformity | ring | tip8 | probe |", "|---|---|---|---|---|---|"] + ref + ["", "## Candidates, settled 0.06 s runs", "| name | why | trial | first-layer | uniformity | clearance mm | Q L/s | dP Pa | ring | tip8 | probe | support / time / g |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
for name, t, why, P, m, q, pb, summ in rows:
    sl = [l for l in summ.splitlines() if l.startswith("slice")]; sl = sl[0].split(";")[0].replace("slice (best orientation): ", "") if sl else "-"; cl = t.user_attrs.get("clearance_mm", float("nan"))
    L.append("| %s | %s | %d | %s | %s | %.1f | %s | %s | %s | %s | %s | %s |" % (name, why, t.number, "%.2f" % m["layer"] if m else "-", "%.2f" % m["layer_min_over_max"] if m else "-", cl, q[0][:4] if q else "-", ("%.0f" % float(q[1])) if q else "-", "%.2f" % m["ring"] if m else "-", "%.2f" % m["tip8"] if m else "-", "%.2f" % pb if pb else "-", sl))
L += ["", "## Parameters of the candidates", "| name | exit y | exit bottom z | exit w | exit h | exit x | lead in | lead out | shrink start | splitter |", "|---|---|---|---|---|---|---|---|---|---|"]
for name, t, why, P, m, q, pb, summ in rows: e = P["exit"]; L.append("| %s | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f | %.2f | %d |" % (name, e["y"], e["z_center"] - e["h"] / 2, e["w"], e["h"], e["x_center"], P["path"]["lead_in"], P["path"]["lead_out"], P["path"]["shrink_start"], P["splitter"]["count"]))
L += ["", "## Images (under duct/out and runs)"] + ["- %s: duct/out/%s_views.png, runs/flow_%s.png" % (r[0], r[0], r[0]) for r in rows] + ["", "Param files: duct/params/d*.json (candidates) and duct/params/n*.json (every trial). Study database: duct/out/optuna_s1.db."]
open("duct/out/overnight_report.md", "w").write("\n".join(L) + "\n"); print("wrote duct/out/overnight_report.md")
