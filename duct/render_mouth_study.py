"""Pictures of the mouth study (duct/mouth_study.py scan): which mouth sizes and exponents the builder supports, the corner against the printer resolution, the shapes at the ends of the ranges.

scripts/py -I duct/render_mouth_study.py <scan.json> <out folder>
scripts/py -I duct/render_mouth_study.py <angles scan.json> <out folder> --findings    only the first aim map, in words, as findings/aim_directions.png"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
for folder in (ROOT, ROOT / "duct", ROOT / "sim"):
    sys.path.insert(0, str(folder))

import mouth_study
import search_space

STATUS_COLOURS = {
    "ok": "#1b9e77",
    "exterior-only fold": "#d95f02",
    "passage fold": "#e7298a",
    "spec rejected": "#bbbbbb",
    "other": "#7570b3",
}
SEARCH_N = search_space.COND["super"]["n"]
SEARCH_W, SEARCH_H = search_space.SPACE["exit_w"], search_space.SPACE["exit_h"]
DPI = 120


def _status_key(status: str) -> str:
    for key in ("ok", "exterior-only fold", "passage fold", "spec rejected"):
        if status.startswith(key):
            return key
    return "other"


def _save(fig: Figure, path: Path) -> Path:
    FigureCanvasAgg(fig)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight")
    return path


def render_status_maps(rows: list[dict], out: Path) -> Path:
    """one map of mouth width against height per exponent, each cell coloured by what stopped it; the box is the search range"""
    anchor = rows[0].get("anchor", "bottom")
    exponents = sorted({r["n"] for r in rows})
    widths, heights = sorted({r["w"] for r in rows}), sorted({r["h"] for r in rows})
    fig = Figure(figsize=(3.3 * len(exponents), 4.2))
    axes = fig.subplots(1, len(exponents), sharey=True)
    for ax, n in zip(axes, exponents, strict=True):
        for r in (r for r in rows if r["n"] == n):
            colour = STATUS_COLOURS[_status_key(r["status"])]
            ax.add_patch(Rectangle((widths.index(r["w"]) - 0.45, heights.index(r["h"]) - 0.45), 0.9, 0.9, color=colour))
        ax.set_xticks(range(len(widths)), [f"{w:g}" for w in widths], fontsize=7)
        ax.set_yticks(range(len(heights)), [f"{h:g}" for h in heights], fontsize=7)
        ax.set_xlim(-0.6, len(widths) - 0.4)
        ax.set_ylim(-0.6, len(heights) - 0.4)
        in_search = SEARCH_N[0] <= n <= SEARCH_N[1]
        ax.set_title(f"n = {n:g}" + ("" if in_search else " (outside the search)"), fontsize=9)
        ax.set_xlabel("mouth width w (mm)")
    axes[0].set_ylabel("mouth height h (mm)")
    legend = [Rectangle((0, 0), 1, 1, color=c, label=k) for k, c in STATUS_COLOURS.items()]
    fig.legend(handles=legend, loc="lower center", ncol=len(legend), fontsize=8)
    fig.suptitle(
        f"{rows[0].get('reference', 'fl05')}: a mouth of w x h and exponent n, the mouth keeping its {anchor}"
        f" (search range: w {SEARCH_W[0]:g}-{SEARCH_W[1]:g}, h {SEARCH_H[0]:g}-{SEARCH_H[1]:g}, n {SEARCH_N[0]:g}-{SEARCH_N[1]:g})",
        fontsize=10,
    )
    return _save(fig, out / f"m1_status_maps_{rows[0].get('reference', 'v2_fs_t35_fl05')}_{anchor}.png")


def render_shapes(out: Path) -> Path:
    """mouth outlines at the corners of the search range and at the extremes asked for: a small circle and a large rectangle, with the rectangle each outline is compared to"""
    import base_v2_cq as builder

    cases = [
        ("search: smallest", SEARCH_W[0], SEARCH_H[0], SEARCH_N[0]),
        ("search: fl05", 16.05, 3.71, 3.76),
        ("search: widest, n 6", SEARCH_W[1], SEARCH_H[0], SEARCH_N[1]),
        ("search: tallest, n 6", SEARCH_W[1], SEARCH_H[1], SEARCH_N[1]),
        ("small circle", 6.0, 6.0, 2.0),
        ("large rectangle, n 6", 26.0, 7.0, 6.0),
        ("large rectangle, n 20 (spec limit)", 26.0, 7.0, 20.0),
    ]
    fig = Figure(figsize=(3.2 * len(cases), 3.4))
    axes = fig.subplots(1, len(cases))
    for ax, (label, w, h, n) in zip(axes, cases, strict=True):
        outline = builder.superellipse(-w / 2, w / 2, -h / 2, h / 2, n, 400)
        ax.add_patch(Rectangle((-w / 2, -h / 2), w, h, fill=False, edgecolor="#999999", linestyle="--"))
        ax.plot(*np.vstack([outline, outline[:1]]).T, color="#1b9e77", linewidth=1.6)
        ax.set_xlim(-16, 16)
        ax.set_ylim(-8, 8)
        ax.set_aspect("equal")
        ax.set_title(
            f"{label}\n{w:g} x {h:g} mm, n {n:g}\ncorner {mouth_study.corner_deficit_mm(w, h, n):.2f} mm in", fontsize=8
        )
        ax.tick_params(labelsize=6)
    fig.suptitle("Mouth outlines (green) against the rectangle of the same box (dashed); the grid is 1 mm", fontsize=10)
    return _save(fig, out / "m2_shapes.png")


def render_corner_curve(out: Path) -> Path:
    """how far the corner of the box is from the curve, against the exponent, for the mouth sizes of interest; the printer resolution and the exponent limits of the search and of the spec"""
    fig = Figure(figsize=(8, 5))
    ax = fig.subplots()
    exponents = np.linspace(2.0, 60.0, 300)
    for w, h in ((16.05, 3.71), (26.0, 7.0), (14.0, 3.0), (6.0, 6.0)):
        ax.plot(exponents, [mouth_study.corner_deficit_mm(w, h, n) for n in exponents], label=f"{w:g} x {h:g} mm")
    ax.axhline(mouth_study.PRINT_RESOLUTION_MM, color="black", linestyle="--", label="half a 0.4 mm line")
    ax.axvspan(*SEARCH_N, color="#1b9e77", alpha=0.15, label="search range of n")
    ax.axvline(20.0, color="#d95f02", linestyle=":", label="spec limit of n (20)")
    ax.set_ylim(0, 4)
    ax.set_xlabel("exponent n")
    ax.set_ylabel("distance from the box corner to the curve (mm)")
    ax.grid(color="#eeeeee")
    ax.legend(fontsize=8)
    ax.set_title("How square can the mouth get?", fontsize=10)
    return _save(fig, out / "m3_corner_curve.png")


def angle_limits(rows: list[dict]) -> dict[float, dict[str, float | None]]:
    """per azimuth: the lowest and the highest aim elevation that builds, and the highest one before the passage itself folds (None: never in the scanned range)"""
    limits = {}
    for azimuth in sorted({r["az"] for r in rows}):
        line = sorted((r for r in rows if r["az"] == azimuth), key=lambda r: r["elev"])
        built = [r["elev"] for r in line if r["status"] == "ok"]
        passage_ok = [r["elev"] for r in line if _status_key(r["status"]) != "passage fold"]
        limits[azimuth] = {
            "lowest_ok": min(built) if built else None,
            "highest_ok": max(built) if built else None,
            "highest_before_passage_fold": max(passage_ok) if passage_ok else None,
        }
    return limits


def render_angle_maps(scans: dict[str, list[dict]], out: Path) -> Path:
    """one polar map per exterior construction: the aim (azimuth around, elevation outward) coloured by what stopped it. 0 degrees azimuth is the direction away from the blower (-y), positive toward +x"""
    fig = Figure(figsize=(6.2 * len(scans), 6.4))
    for k, (label, rows) in enumerate(scans.items()):
        ax = fig.add_subplot(1, len(scans), k + 1, projection="polar")
        ax.set_theta_zero_location("N")
        ax.set_theta_direction(-1)
        for r in rows:
            colour = STATUS_COLOURS[_status_key(r["status"])]
            ax.bar(
                np.radians(r["az"]),
                5.0,
                width=np.radians(30),
                bottom=r["elev"] - 2.5,
                color=colour,
                edgecolor="white",
                linewidth=0.3,
            )
        ax.set_ylim(-5, 60)
        ax.set_rlabel_position(135)
        ax.set_title(label, fontsize=10, pad=14)
    legend = [
        Rectangle((0, 0), 1, 1, color=STATUS_COLOURS[k], label=k)
        for k in ("ok", "exterior-only fold", "passage fold", "spec rejected")
    ]
    fig.legend(handles=legend, loc="lower center", ncol=4, fontsize=9)
    fig.suptitle(
        "How far the aim can turn (elevation below horizontal outward, azimuth around: 0 = away from the blower) before the loft folds",
        fontsize=11,
    )
    return _save(fig, out / "m4_angle_maps.png")


RIM_WORDS = (  # azimuth in degrees (0 = away from the blower, positive toward +x) -> what a reader calls that direction
    (0, "away from\nthe blower"),
    (90, "right"),
    (180, "toward\nthe blower"),
    (270, "left"),
)
FINDINGS_LEGEND = (
    ("ok", "the mouth can face this way"),
    ("exterior-only fold", "only the outer shell folds"),
    ("passage fold", "the passage folds"),
    ("spec rejected", "outside what the design allows"),
    ("other", "cannot be built for another reason"),
)
FINDINGS_FONT = 15


def render_aim_directions(rows: list[dict], out: Path) -> Path:
    """the directions a mouth can face, seen from above: the way round the rim is the direction (in words), the distance from the centre is how steeply the mouth points down; coloured by what stops that direction"""
    fig = Figure(figsize=(8, 8.6))
    ax = fig.add_subplot(111, projection="polar")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    for r in rows:
        ax.bar(
            np.radians(r["az"]),
            5.0,
            width=np.radians(30),
            bottom=r["elev"] - 2.5,
            color=STATUS_COLOURS[_status_key(r["status"])],
            edgecolor="white",
            linewidth=0.3,
        )
    ax.set_ylim(-5, 60)
    ax.set_xticks(np.radians([a for a, _ in RIM_WORDS]), [word for _, word in RIM_WORDS], fontsize=FINDINGS_FONT)
    ax.tick_params(axis="x", pad=14)
    ax.set_yticks([])
    ax.grid(False)
    fig.text(
        0.5,
        -0.215,
        "in the map: centre = pointing level, rim = pointing steeply down",
        ha="center",
        fontsize=FINDINGS_FONT - 3,
        color="#555555",
    )
    legend = [Rectangle((0, 0), 1, 1, color=STATUS_COLOURS[key], label=label) for key, label in FINDINGS_LEGEND]
    fig.legend(
        handles=legend,
        loc="lower center",
        ncol=2,
        fontsize=FINDINGS_FONT - 1,
        frameon=False,
        bbox_to_anchor=(0.5, -0.19),
    )
    fig.suptitle("Which way can the v0 mouth face?", fontsize=FINDINGS_FONT + 3, y=0.96)
    return _save(fig, out / "aim_directions.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "scan", type=Path, nargs="+", help="a scan json (the aim scans of `angles` are drawn together as polar maps)"
    )
    parser.add_argument("out", type=Path)
    parser.add_argument("--status-only", action="store_true")
    parser.add_argument(
        "--findings",
        action="store_true",
        help="draw only the first aim map, in words, for the findings page (<out>/aim_directions.png)",
    )
    args = parser.parse_args(argv)
    data = [json.loads(path.read_text()) for path in args.scan]
    if args.findings:
        print(render_aim_directions(data[0], args.out))
        return 0
    if "az" in data[0][0]:
        print(render_angle_maps({rows[0]["reference"]: rows for rows in data}, args.out))
        return 0
    print(render_status_maps(data[0], args.out))
    if not args.status_only:
        print(render_shapes(args.out), render_corner_curve(args.out), sep="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
