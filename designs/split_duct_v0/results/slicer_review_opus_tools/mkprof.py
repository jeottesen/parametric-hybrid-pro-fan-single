# build profiles with same-vendor inheritance (Custom / OrcaFilamentLibrary) + bigbox_params overrides + extra overrides from a json given as argv[2]
import json, glob, os, sys
PROF="/home/claude/workspace/third_party/orca-2.4.2/squashfs-root/resources/profiles"
P=json.load(open("/home/claude/workspace/worktrees/hybrid-fan-airflow-hybrid-v2/orca/bigbox_params.json"))
outdir=sys.argv[1]; extra=json.load(open(sys.argv[2])) if len(sys.argv)>2 else {}
vend={"machine":"Custom","process":"Custom","filament":"OrcaFilamentLibrary"}
def find(kind,name):
    for f in glob.glob(PROF+"/%s/%s/*.json"%(vend[kind],kind))+glob.glob(PROF+"/%s/%s/*/*.json"%(vend[kind],kind)):
        d=json.load(open(f))
        if d.get("name")==name: return d
    raise SystemExit("missing %s %s"%(kind,name))
def flat(kind,name):
    d=find(kind,name); par=d.pop("inherits",None); b=flat(kind,par) if par else {}; b.update(d); return b
os.makedirs(outdir+"/profiles",exist_ok=True)
for kind in ("machine","process","filament"):
    d=flat(kind,P["bases"][kind]); cp=d.get("compatible_printers"); d.update(P[kind]); d.update(extra.get(kind,{}))
    d.update({"from":"User","instantiation":"true","type":kind,"inherits":P["bases"][kind]})
    if kind=="process": d["compatible_printers"]=cp or [P["bases"]["machine"]]
    if kind=="filament": d["compatible_printers"]=cp or []
    d["version"]="2.4.2.0"
    if kind=="machine": d["printer_settings_id"]=d["name"]
    if kind=="process": d["print_settings_id"]=d["name"]
    if kind=="filament": d["filament_settings_id"]=[d["name"]]
    json.dump(d,open(outdir+"/profiles/%s.json"%kind,"w"),indent=1); print(kind,len(d))
