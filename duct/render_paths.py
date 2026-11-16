"""Pictures of the path study (duct/path_study.py): how a path is defined, every path the search space can draw, and the paths whose loft folds against those whose loft does not.

    mise run render-paths <census.json> [--docs]

Coordinates are the nozzle frame (millimetres, origin at the nozzle tip, z up); the side view shows y against z, the top view x against y."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sim"))

import path_study

DPI = 140
REFERENCE_DESIGN = "v2_fs_t35_fl05"
FREE_COLOR, FOLD_COLOR, ALL_COLOR, REFERENCE_COLOR = "#2ca02c", "#d62728", "#555555", "#000000"
VIEWS = ((1, 2, "y (mm)", "z (mm)", "side view"), (0, 1, "x (mm)", "y (mm)", "top view"))


def _save(fig: Figure, path: Path) -> Path:
    FigureCanvasAgg(fig)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=DPI, facecolor="white", bbox_inches="tight")
    return path


def reference_spec() -> dict:
    import json as json_module

    return json_module.load(open(ROOT / "duct" / "params" / f"{REFERENCE_DESIGN}.json"))


def render_definition(out: Path) -> Path:
    """the Bezier path of the reference design: four control points, how the six path parameters make them"""
    spec = reference_spec()
    controls = path_study.control_points(spec)
    curve = path_study.curve_points(controls, 200)
    values = path_study.path_values(spec)
    fig = Figure(figsize=(13, 5.6))
    axes = fig.subplots(1, 2)
    for ax, (i, j, label_i, label_j, title) in zip(axes, VIEWS, strict=True):
        ax.plot(controls[:, i], controls[:, j], "--o", color="#999999", markersize=7)
        ax.plot(curve[:, i], curve[:, j], color=REFERENCE_COLOR, linewidth=2.4)
        for k, name in enumerate(
            ("P0 entry centre", "P1 = P0 + flow * lead_in", "P2 = P3 - aim * lead_out", "P3 exit centre")
        ):
            ax.annotate(name, controls[k, [i, j]], textcoords="offset points", xytext=(8, 8 - 16 * (k % 2)), fontsize=8)
        ax.plot(0, 0 if j != 1 else 0, marker="x", color="red", markersize=9)
        ax.set_xlabel(label_i)
        ax.set_ylabel(label_j)
        ax.set_title(title, fontsize=10)
        ax.set_aspect("equal")
        ax.grid(color="#dddddd", linewidth=0.5)
    note = (
        f"{REFERENCE_DESIGN}\n"
        f"exit centre ({values['exit_x_center']:.2f}, {values['exit_y']:.2f}, {values['exit_z_center']:.2f})\n"
        f"aim {values['aim_elev']:.1f} degrees below horizontal\n"
        f"lead_in {values['lead_in']:.2f}   lead_out {values['lead_out']:.2f}\n\n"
        "B(t) = (1-t)^3 P0 + 3(1-t)^2 t P1 + 3(1-t) t^2 P2 + t^3 P3"
    )
    axes[1].text(1.03, 0.98, note, transform=axes[1].transAxes, va="top", fontsize=9, family="monospace")
    fig.suptitle("How the path is defined: one cubic Bezier curve, six numbers (red cross: the nozzle)", fontsize=11)
    return _save(fig, out / "p1_definition.png")


def sample_paths(count: int, first_seed: int = 50000) -> np.ndarray:
    """(count, points, 3) curves of designs drawn from the search space (no fold test: every path the space can make)"""
    import search_space as space

    curves = []
    for seed in range(first_seed, first_seed + count):
        values, choices = space.suggest(space.RandomSampler(seed))
        curves.append(path_study.curve_points(path_study.control_points(space.build_spec("paths", values, choices))))
    return np.array(curves)


def _bundle(ax: Any, curves: np.ndarray, view: tuple, color: str, alpha: float, reference: np.ndarray) -> None:
    i, j, label_i, label_j, title = view
    for curve in curves:
        ax.plot(curve[:, i], curve[:, j], color=color, alpha=alpha, linewidth=0.7)
    ax.plot(reference[:, i], reference[:, j], color=REFERENCE_COLOR, linewidth=2)
    ax.plot(0, 0, marker="x", color="red", markersize=8)
    ax.set_xlabel(label_i)
    ax.set_ylabel(label_j)
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.grid(color="#eeeeee", linewidth=0.5)


def render_all_paths(out: Path, count: int = 1500) -> Path:
    """every path the search space can draw, side and top view, with the reference design in black"""
    curves = sample_paths(count)
    reference = path_study.curve_points(path_study.control_points(reference_spec()))
    fig = Figure(figsize=(13, 5.6))
    for ax, view in zip(fig.subplots(1, 2), VIEWS, strict=True):
        _bundle(ax, curves, view, ALL_COLOR, 0.05, reference)
    fig.suptitle(
        f"All paths the search space can draw ({count} draws, folds ignored); black: {REFERENCE_DESIGN}", fontsize=11
    )
    return _save(fig, out / "p2_all_paths.png")


def load_census(path: Path) -> list[dict]:
    return json.loads(path.read_text())


def render_folded_and_not(rows: list[dict], out: Path, show: int = 400) -> Path:
    """the same paths split by the exact fold verdict: all, fold-free, folded (a random subset of the folded ones is drawn)"""
    reference = path_study.curve_points(path_study.control_points(reference_spec()))
    free = [np.array(r["curve"]) for r in rows if not r["folds"]]
    folded = [np.array(r["curve"]) for r in rows if r["folds"]]
    rng = np.random.default_rng(0)
    folded_shown = [folded[k] for k in rng.permutation(len(folded))[:show]]
    groups = (
        (f"all {len(rows)} draws", free + folded_shown, ALL_COLOR, 0.05),
        (f"fold-free: {len(free)} ({100 * len(free) / len(rows):.1f} %)", free, FREE_COLOR, 0.25),
        (f"folded: {len(folded)}, {len(folded_shown)} drawn", folded_shown, FOLD_COLOR, 0.06),
    )
    fig = Figure(figsize=(18, 9))
    axes = fig.subplots(2, 3)
    for column, (title, curves, color, alpha) in enumerate(groups):
        for row, view in enumerate(VIEWS):
            ax = axes[row][column]
            _bundle(ax, curves, view, color, alpha, reference)
            ax.set_title(f"{view[4]}: {title}", fontsize=9)
    fig.suptitle(
        "Paths that fold and paths that do not (exact fold test on the whole design; black: reference design)",
        fontsize=12,
    )
    return _save(fig, out / "p3_folded_and_not.png")


def render_parameter_space(rows: list[dict], out: Path) -> Path:
    """where in the space of the six path numbers the fold-free designs are: scatter of pairs of parameters, and the tightest bend of each path against the fold margin"""
    free = [r for r in rows if not r["folds"]]
    folded = [r for r in rows if r["folds"]]
    pairs = (
        ("lead_in", "lead_out"),
        ("exit_y", "aim_elev"),
        ("exit_y", "exit_z_center"),
        ("exit_x_center", "aim_elev"),
        ("lead_out", "aim_elev"),
    )
    fig = Figure(figsize=(18, 9.5))
    axes = fig.subplots(2, 3).ravel()
    for ax, (a, b) in zip(axes, pairs, strict=False):
        ax.scatter(
            [r["path"][a] for r in folded],
            [r["path"][b] for r in folded],
            s=4,
            color=FOLD_COLOR,
            alpha=0.25,
            label="folded",
        )
        ax.scatter(
            [r["path"][a] for r in free], [r["path"][b] for r in free], s=14, color=FREE_COLOR, label="fold-free"
        )
        ax.set_xlabel(a)
        ax.set_ylabel(b)
        ax.grid(color="#eeeeee", linewidth=0.5)
    axes[0].legend(fontsize=8)
    ax = axes[5]
    ax.scatter(
        [r["bend_radius"] for r in folded], [r["worst_advance"] for r in folded], s=4, color=FOLD_COLOR, alpha=0.3
    )
    ax.scatter([r["bend_radius"] for r in free], [r["worst_advance"] for r in free], s=14, color=FREE_COLOR)
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xlabel("smallest bend radius, first half of the path (mm)")
    ax.set_ylabel("fold margin (mm; below 0: folds)")
    ax.grid(color="#eeeeee", linewidth=0.5)
    fig.suptitle(
        "The six path numbers and the fold verdict: the fold-free designs are a thin region, not a box", fontsize=12
    )
    return _save(fig, out / "p4_parameter_space.png")


def classify(row: dict) -> str:
    """'free': neither loft folds; 'outer only': the passage is fine and only the outer shell folds; 'air': the passage itself folds"""
    if row["air"]["margin"] < 0:
        return "air"
    return "outer only" if row["outer"]["margin"] < 0 else "free"


CLASS_COLORS = {"free": FREE_COLOR, "outer only": "#ff7f0e", "air": FOLD_COLOR}


def render_where_folds_are(rows: list[dict], out: Path) -> Path:
    """which loft folds (the passage or only the exterior), where along the path, and which vertex of the outline"""
    counts = {name: sum(classify(r) == name for r in rows) for name in CLASS_COLORS}
    fig = Figure(figsize=(18, 5.6))
    ax_bar, ax_t, ax_vertex = fig.subplots(1, 3)
    ax_bar.bar(list(counts), list(counts.values()), color=[CLASS_COLORS[k] for k in counts])
    for position, value in enumerate(counts.values()):
        ax_bar.text(position, value, f"{value}\n{100 * value / len(rows):.0f} %", ha="center", va="bottom", fontsize=9)
    ax_bar.set_title(f"{len(rows)} designs: which loft folds", fontsize=10)
    ax_bar.set_ylabel("designs")
    for loft, color in (("air", FOLD_COLOR), ("outer", "#ff7f0e")):
        middles = [(r[loft]["t0"] + r[loft]["t1"]) / 2 for r in rows if r[loft]["margin"] < 0]
        ax_t.hist(middles, bins=40, range=(0, 1), color=color, alpha=0.6, label=f"{loft} loft ({len(middles)} folds)")
        vertices = [r[loft]["vertex"] / r[loft]["vertices"] for r in rows if r[loft]["margin"] < 0]
        ax_vertex.hist(vertices, bins=48, range=(0, 1), color=color, alpha=0.6, label=loft)
    ax_t.set_xlabel("position along the path t of the worst strip (0 entry, 1 exit)")
    ax_t.set_ylabel("designs")
    ax_t.legend(fontsize=8)
    ax_t.set_title("where along the path", fontsize=10)
    ax_vertex.set_xlabel("which vertex of the outline (fraction of the way round)")
    ax_vertex.set_title("which part of the outline", fontsize=10)
    ax_vertex.legend(fontsize=8)
    fig.suptitle(
        "Where the folds are: the loft of the passage (air) or the exterior (outer), along the path, and on the outline",
        fontsize=11,
    )
    return _save(fig, out / "p5_where_folds_are.png")


def render_air_only(rows: list[dict], out: Path, show: int = 400) -> Path:
    """the paths split by what folds when only the passage is built (the exterior ignored): passage fold-free, outer shell the only trouble, passage folds"""
    reference = path_study.curve_points(path_study.control_points(reference_spec()))
    groups = {
        name: [np.array(r["curve"]) for r in rows if classify(r) == name] for name in ("free", "outer only", "air")
    }
    rng = np.random.default_rng(1)
    shown = {name: [c[k] for k in rng.permutation(len(c))[:show]] for name, c in groups.items()}
    passage_ok = groups["free"] + groups["outer only"]
    columns = (
        (
            f"passage fold-free: {len(passage_ok)} ({100 * len(passage_ok) / len(rows):.0f} %)",
            shown["free"] + shown["outer only"],
            "#1f77b4",
            0.08,
        ),
        (f"passage fold-free, outer shell folds: {len(groups['outer only'])}", shown["outer only"], "#ff7f0e", 0.12),
        (f"passage folds: {len(groups['air'])}", shown["air"], FOLD_COLOR, 0.08),
    )
    fig = Figure(figsize=(18, 9))
    axes = fig.subplots(2, 3)
    for column, (title, curves, color, alpha) in enumerate(columns):
        for row, view in enumerate(VIEWS):
            _bundle(axes[row][column], curves, view, color, alpha, reference)
            axes[row][column].set_title(f"{view[4]}: {title}", fontsize=9)
    fig.suptitle(
        "With the exterior walls ignored: the bends the passage itself allows (up to 400 paths drawn per picture)",
        fontsize=12,
    )
    return _save(fig, out / "p6_passage_only.png")


def render_around_nozzle(rows: list[dict], out: Path) -> Path:
    """exits on the half circle around the nozzle: where the passage and the exterior can be built, and the valid paths"""
    valid = [r for r in rows if "error" not in r]
    fig = Figure(figsize=(18, 10))
    (ax_map, ax_angle, ax_side), (ax_top, ax_curves, ax_z) = fig.subplots(2, 3)
    for name, color in CLASS_COLORS.items():
        picked = [r for r in valid if classify(r) == name]
        ax_map.scatter(
            [r["path"]["exit_x_center"] for r in picked],
            [r["path"]["exit_y"] for r in picked],
            s=6,
            color=color,
            alpha=0.5,
            label=f"{name} ({len(picked)})",
        )
    ax_map.plot(0, 0, marker="x", color="black", markersize=10)
    ax_map.set_aspect("equal")
    ax_map.set_xlabel("exit x (mm)")
    ax_map.set_ylabel("exit y (mm)")
    ax_map.legend(fontsize=8)
    ax_map.set_title("exits around the nozzle (x at the nozzle)", fontsize=10)
    edges = np.linspace(-90, 90, 13)
    centres = (edges[:-1] + edges[1:]) / 2
    for label, margin_key, color in (
        ("passage fold-free", "air", "#1f77b4"),
        ("exterior fold-free", "outer", "#ff7f0e"),
    ):
        fractions = []
        for lo, hi in zip(edges[:-1], edges[1:], strict=True):
            group = [r for r in valid if lo <= r["sample"]["angle_deg"] < hi]
            fractions.append(100 * np.mean([r[margin_key]["margin"] >= 0 for r in group]) if group else np.nan)
        ax_angle.plot(centres, fractions, "-o", color=color, label=label)
    ax_angle.set_xlabel("angle of the exit around the nozzle (0 behind it, +-90 at the sides)")
    ax_angle.set_ylabel("share of draws that do not fold (%)")
    ax_angle.legend(fontsize=8)
    ax_angle.grid(color="#eeeeee")
    ax_angle.set_title("how the share changes around the nozzle", fontsize=10)
    rng = np.random.default_rng(2)
    free = [np.array(r["curve"]) for r in valid if r["air"]["margin"] >= 0]
    folded = [np.array(r["curve"]) for r in valid if r["air"]["margin"] < 0]
    for ax, view in ((ax_side, VIEWS[0]), (ax_top, VIEWS[1])):
        for curve in [folded[k] for k in rng.permutation(len(folded))[:250]]:
            ax.plot(curve[:, view[0]], curve[:, view[1]], color=FOLD_COLOR, alpha=0.05, linewidth=0.7)
        for curve in [free[k] for k in rng.permutation(len(free))[:250]]:
            ax.plot(curve[:, view[0]], curve[:, view[1]], color="#1f77b4", alpha=0.12, linewidth=0.7)
        ax.plot(0, 0, marker="x", color="black", markersize=8)
        ax.set_xlabel(view[2])
        ax.set_ylabel(view[3])
        ax.set_aspect("equal")
        ax.set_title(f"{view[4]}: passage folds (red) and does not (blue)", fontsize=9)
    side_exits = [r for r in valid if abs(r["sample"]["angle_deg"]) >= 60 and r["air"]["margin"] >= 0]
    for curve in [np.array(r["curve"]) for r in side_exits[:150]]:
        ax_curves.plot(curve[:, 0], curve[:, 1], color="#1f77b4", alpha=0.25, linewidth=0.8)
    ax_curves.plot(0, 0, marker="x", color="black", markersize=10)
    ax_curves.set_aspect("equal")
    ax_curves.set_xlabel("x (mm)")
    ax_curves.set_ylabel("y (mm)")
    ax_curves.set_title(f"valid passages with the exit at the sides (|angle| >= 60): {len(side_exits)}", fontsize=9)
    ax_z.scatter(
        [r["sample"]["z_mm"] for r in valid],
        [r["air"]["margin"] for r in valid],
        s=4,
        alpha=0.3,
        color="#1f77b4",
        label="passage",
    )
    ax_z.scatter(
        [r["sample"]["z_mm"] for r in valid],
        [r["outer"]["margin"] for r in valid],
        s=4,
        alpha=0.3,
        color="#ff7f0e",
        label="exterior",
    )
    ax_z.axhline(0, color="black", linewidth=0.8)
    ax_z.set_xlabel("exit height z (mm)")
    ax_z.set_ylabel("fold margin (mm)")
    ax_z.legend(fontsize=8)
    ax_z.set_title("fold margin against exit height", fontsize=10)
    fig.suptitle(
        "Exits anywhere on the half circle around the nozzle (the split duct's reach): passage and exterior",
        fontsize=12,
    )
    return _save(fig, out / "p7_around_the_nozzle.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("census", type=Path, help="census.json made by duct/path_study.py census")
    parser.add_argument("--around", type=Path, help="around.json made by duct/path_study.py around")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--docs", action="store_true", help="write into docs/images/paths (committed)")
    args = parser.parse_args(argv)
    out = ROOT / "docs" / "images" / "paths" if args.docs else args.out
    if out is None:
        parser.error("give --out <folder> or --docs")
    rows = load_census(args.census)
    made = [
        render_definition(out),
        render_all_paths(out),
        render_folded_and_not(rows, out),
        render_parameter_space(rows, out),
    ]
    if "air" in rows[0]:
        made += [render_where_folds_are(rows, out), render_air_only(rows, out)]
    if args.around:
        made.append(render_around_nozzle(load_census(args.around), out))
    for path in made:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
