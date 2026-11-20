"""One line per run (probe box, flow, pressure drop, sector speeds): runs/summary.tsv. usage: python -I sim/summary.py [glob]"""

import glob
import json
import os
import sys

os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rows = []
for f in sorted(glob.glob(sys.argv[1] if len(sys.argv) > 1 else "runs/*_0.5_g*.metrics.json")):
    m = json.load(open(f))
    r = m["nozzles"][0]
    pb = m.get("probe_box")
    if not pb:
        continue
    rows.append(
        [
            os.path.basename(f)[:-13],
            "%.2f" % pb["mean_speed_ms"],
            "%.2f" % pb["mean_horizontal_speed_ms"],
            "%.3f" % m["flow_rate_L_s_imposed"],
            "%.0f" % m["pressure_drop_Pa_relative"],
            "%.2f" % r["ring"],
            "%.2f" % r["tip8"],
            *("%.2f" % r[k] for k in ("+X", "+Y", "-X", "-Y")),
        ]
    )
hdr = [
    "run",
    "probe_mean_speed_ms",
    "probe_horizontal_ms",
    "flow_L_s_imposed",
    "plenum_Pa_relative",
    "ring_mean_ms",
    "tip8_ms",
    "+X",
    "+Y",
    "-X",
    "-Y",
]
open("runs/summary.tsv", "w").write("\t".join(hdr) + "\n" + "\n".join("\t".join(r) for r in rows) + "\n")
print("\t".join(hdr))
[print("\t".join(r)) for r in rows]
