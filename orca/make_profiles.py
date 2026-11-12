"""Flatten Orca's bundled generic presets and apply orca/bigbox_params.json -> orca/profiles/{machine,process,filament}.json (self-contained, no 'inherits').
usage: python3 orca/make_profiles.py [orca root = /home/claude/workspace/third_party/orca-2.4.2/squashfs-root]"""

import glob
import json
import os
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else "/home/claude/workspace/third_party/orca-2.4.2/squashfs-root"
HERE = os.path.dirname(os.path.abspath(__file__))
PROF = os.path.join(ROOT, "resources/profiles")
P = json.load(open(os.path.join(HERE, "bigbox_params.json")))
VENDOR = {
    "machine": "Custom",
    "process": "Custom",
    "filament": "OrcaFilamentLibrary",
}  # base presets AND their whole inherits chain come from ONE vendor folder (names such as fdm_process_common exist in dozens of vendor folders with different contents)
index = {}
for kind in ("machine", "process", "filament"):
    for f in sorted(
        glob.glob(PROF + "/%s/%s/*.json" % (VENDOR[kind], kind))
        + glob.glob(PROF + "/%s/%s/*/*.json" % (VENDOR[kind], kind))
    ):
        try:
            d = json.load(open(f))
        except (OSError, ValueError) as e:
            print("skipping unreadable preset %s: %s" % (f, e), file=sys.stderr)
            continue
        if "name" in d:
            index.setdefault((kind, d["name"]), f)


def flatten(kind, name, seen=()):
    f = index.get((kind, name))
    if not f:
        raise KeyError("preset not found: %s %s" % (kind, name))
    d = json.load(open(f))
    parent = d.pop("inherits", None)
    base = flatten(kind, parent) if parent else {}
    base.update(d)
    return base


out = {}
for kind in ("machine", "process", "filament"):
    d = flatten(kind, P["bases"][kind])
    base_compat = d.get("compatible_printers")
    d.update(P[kind])
    d["from"] = "User"
    d["instantiation"] = "true"
    d["type"] = kind
    d["inherits"] = P["bases"][
        kind
    ]  # Orca resolves printer/process/filament compatibility through the inherited system preset names
    if kind == "process":
        d["compatible_printers"] = base_compat or [P["bases"]["machine"]]
    if kind == "filament":
        d["compatible_printers"] = base_compat or []
    d["version"] = d.get("version", "2.4.2.0")
    out[kind] = d
    if kind == "machine":
        d["printer_settings_id"] = P["machine"]["name"]
    if kind == "process":
        d["print_settings_id"] = P["process"]["name"]
    if kind == "filament":
        d["filament_settings_id"] = [P["filament"]["name"]]
    json.dump(d, open(os.path.join(HERE, "profiles", kind + ".json"), "w"), indent=1)
    print("%-9s %3d settings -> orca/profiles/%s.json" % (kind, len(d), kind))
