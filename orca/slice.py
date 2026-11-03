"""Headless OrcaSlicer: slice an STL (optionally rotated to a print orientation) with the BigBox profiles and report support/time/filament from the G-code.
usage: python3 orca/slice.py <label> <stl> [<stl> ...] [--up x,y,z] [--no-support] [--out orca/out]
--up: the direction that should point up on the build plate (default: as modelled). Several STLs are unioned into one object file first (base + duct)."""
import os, sys, json, re, subprocess, argparse, math
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = "/home/claude/workspace/third_party/orca-2.4.2"; APP = ROOT + "/squashfs-root"
ap = argparse.ArgumentParser(); ap.add_argument("label"); ap.add_argument("stl", nargs="+"); ap.add_argument("--up", default=None); ap.add_argument("--no-support", action="store_true"); ap.add_argument("--out", default=os.path.join(HERE, "out")); a = ap.parse_args()
import numpy as np, trimesh
os.makedirs(a.out, exist_ok=True); work = os.path.join(a.out, a.label); os.makedirs(work, exist_ok=True)
m = trimesh.util.concatenate([trimesh.load(f) for f in a.stl])
if a.up:
    up = np.array([float(v) for v in a.up.split(",")]); up /= np.linalg.norm(up); z = up; x = np.cross(z, [0.3, 0.5, 0.8]); x /= np.linalg.norm(x); y = np.cross(z, x); m.vertices = m.vertices @ np.stack([x, y, z]).T
m.vertices -= [m.vertices[:, 0].mean(), m.vertices[:, 1].mean(), m.vertices[:, 2].min()]; m.vertices += [150, 100, 0]          # centre on the 300x200 bed, sit on it
stl = os.path.join(work, "part.stl"); m.export(stl)
prof = os.path.join(HERE, "profiles"); proc = json.load(open(prof + "/process.json"))
if a.no_support: proc["enable_support"] = "0"; json.dump(proc, open(work + "/process.json", "w")); procf = work + "/process.json"
else: procf = prof + "/process.json"
env = dict(os.environ, LC_ALL="C", APPDIR=APP, LD_LIBRARY_PATH="%s/lib/orca-runtime:%s/bin:%s/stubs" % (APP, APP, ROOT)); env.pop("DISPLAY", None)
cmd = [APP + "/bin/orca-slicer", "--slice", "0", "--load-settings", prof + "/machine.json;" + procf, "--load-filaments", prof + "/filament.json", "--outputdir", work, "--arrange", "0", "--allow-newer-file", stl]
r = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=1200); log = r.stdout + r.stderr; open(work + "/orca.log", "w").write(log)
gc = [f for f in os.listdir(work) if f.endswith(".gcode")]
if r.returncode != 0 or not gc: print("slicing failed (exit %s); log tail:\n%s" % (r.returncode, "\n".join(log.strip().splitlines()[-12:]))); sys.exit(1)
g = os.path.join(work, gc[0]); typ = "none"; rel = True; pos_e = 0.0; vol = {}; layers = 0; t_est = None; fil_g = None; fil_mm = None; maxz = 0.0
area = math.pi * (1.75 / 2) ** 2
for line in open(g, errors="ignore"):
    if line.startswith(";TYPE:"): typ = line[6:].strip(); continue
    if line.startswith("; estimated printing time"): t_est = line.split("=")[-1].strip()
    elif line.startswith("; total filament weight") or line.startswith("; filament used [g]"): fil_g = line.split("=")[-1].strip()
    elif line.startswith("; total layers count"): layers = line.split("=")[-1].strip()
    if line.startswith("M82"): rel = False
    elif line.startswith("M83"): rel = True
    elif line.startswith("G92") and "E" in line:
        mm = re.search(r"E(-?[\d.]+)", line); pos_e = float(mm.group(1)) if mm else 0.0
    elif line.startswith(("G1", "G0")) and " E" in line:
        mm = re.search(r" E(-?[\d.]+)", line)
        if mm:
            e = float(mm.group(1)); de = e if rel else e - pos_e
            if not rel: pos_e = e
            if de > 0: vol[typ] = vol.get(typ, 0.0) + de * area
tot = sum(vol.values()); sup = sum(v for k, v in vol.items() if "upport" in k); part = tot - sup
res = dict(label=a.label, layers=layers, est_time=t_est, filament_g=fil_g, extruded_mm3=round(tot), support_mm3=round(sup), part_mm3=round(part), support_pct_of_part=round(100 * sup / part, 1) if part else None, by_feature={k: round(v) for k, v in sorted(vol.items(), key=lambda kv: -kv[1])})
json.dump(res, open(work + "/result.json", "w"), indent=1); print(json.dumps(res, indent=1))
