"""Pictures of the design search for docs/SEARCH_WALKTHROUGH.md: what one trial does, the space it draws from, the requirements, and what the first full search found.

    scripts/py -I duct/render_search.py [--out <dir>] [--docs] [--design <name>]

Reads the two stored Optuna studies in designs/split_duct_v0/evidence (geometry_search_v2.db: 200 geometry-only trials; full_search_v1.db: 55 trials with a simulation)
and the search space in duct/search_space.py. Figures: s1 one trial step by step, s2 the search space with the reference design marked, s3 the five constraints of the
full search (room each trial had), s4 the three objectives against each other, s5 the best score found as the search went on."""

import argparse
import json
import sqlite3
import sys
from pathlib import Path

import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "duct"), str(ROOT / "sim")]
import search_space as space  # noqa: E402

EVIDENCE = ROOT / "designs" / "split_duct_v0" / "evidence"
DOCS_OUT = ROOT / "docs" / "images" / "search"
FEASIBLE_COLOR = "#2c7bb6"
INFEASIBLE_COLOR = "#d7191c"
CONSTRAINTS = (  # in the order the full search stores them (duct/search_v2.py): (label, the limit)
    ("passage ceiling under 30 degrees", "at most 350 mm2"),
    ("clearance to the heater block", "at least 3.0 mm"),
    ("lowest point above the nozzle tip", "at least 0.9 mm"),
    ("exit area", "at least 40 mm2"),
    ("flow through the fan slab", "at least 0.6 L/s"),
)
OBJECTIVES = (
    "net score (higher is better)",
    "front coverage (higher is better)",
    "passage ceiling under 30 degrees, mm2 (lower is better)",
)


def _save(fig: Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    FigureCanvasAgg(fig)
    fig.savefig(path, dpi=100, facecolor="white", bbox_inches="tight")
    return path


def _full_trials() -> list[dict]:
    """the completed trials of the first full search: objectives, the five normalised constraint values (<= 0 is feasible), whether the geometry was rejected before the simulation"""
    db = sqlite3.connect(EVIDENCE / "full_search_v1.db")
    trials = []
    for trial_id, number in db.execute("select trial_id, number from trials where state = 'COMPLETE' order by number"):
        values = dict(
            db.execute("select objective, value from trial_values where trial_id = ?", (trial_id,)).fetchall()
        )
        attrs = {
            key: json.loads(raw)
            for key, raw in db.execute(
                "select key, value_json from trial_user_attributes where trial_id = ?", (trial_id,)
            )
        }
        trials.append(
            {
                "number": number,
                "objectives": [values[0], values[1], values[2]],
                "constraints": attrs.get("constraints"),
                "reject": attrs.get("reject"),
            }
        )
    return trials


def _was_simulated(trial: dict) -> bool:
    """a trial whose geometry passed and whose simulation gave all five constraint values"""
    return (
        trial["reject"] is None and trial["constraints"] is not None and len(trial["constraints"]) == len(CONSTRAINTS)
    )


def _is_feasible(trial: dict) -> bool:
    return _was_simulated(trial) and max(trial["constraints"]) <= 0.0


def _non_dominated(points: np.ndarray) -> np.ndarray:
    """indices of the points no other point beats on all three objectives (net score and front coverage up, passage area down)"""
    signed = points * np.array([1.0, 1.0, -1.0])
    keep = []
    for i, row in enumerate(signed):
        beaten = np.any(np.all(signed >= row, axis=1) & np.any(signed > row, axis=1))
        if not beaten:
            keep.append(i)
    return np.array(keep, dtype=int)


def render_trial_steps(out: Path) -> Path:
    """Figure 1: what one trial of the full search does, in order, and where it can leave early"""
    # Few, large words: the figure is read at about 800 px page width.
    steps = (
        ("1  Draw", "pick about 16 numbers"),
        ("2  Repair", "fix a draw that would fold"),
        ("3  Build", "build the duct and check it"),
        ("4  Fit", "check fit and overhangs"),
        ("5  Simulate", "airflow on the GPU"),
        ("6  Score", "three goals, five limits"),
        ("7  Learn", "choose the next draw"),
    )
    row_height, box_height, box_width = 1.0, 0.72, 7.8
    fig = Figure(figsize=(8, 7.4))
    ax = fig.add_subplot(111)
    ax.set_xlim(0, 12.2)
    ax.set_ylim(-1.5, len(steps) * row_height)
    ax.axis("off")
    for k, (title, text) in enumerate(steps):
        y = (len(steps) - 1 - k) * row_height
        color = "#fdd9a3" if k in (2, 3) else ("#bcd6ea" if k == 4 else "#e8e8e8")
        ax.add_patch(
            FancyBboxPatch(
                (0.2, y), box_width, box_height, boxstyle="round,pad=0.04", facecolor=color, edgecolor="#555555"
            )
        )
        ax.text(0.45, y + box_height / 2, title, ha="left", va="center", fontsize=15, fontweight="bold")
        ax.text(3.4, y + box_height / 2, text, ha="left", va="center", fontsize=13)
        if k:
            ax.add_patch(
                FancyArrowPatch(
                    (0.2 + box_width / 2, y + box_height + 0.28),
                    (0.2 + box_width / 2, y + box_height + 0.01),
                    arrowstyle="-|>",
                    mutation_scale=16,
                    color="#333333",
                )
            )
    ax.add_patch(
        FancyArrowPatch(
            (0.2 + box_width + 0.1, 0.36),
            (0.2 + box_width + 0.1, (len(steps) - 1) * row_height + 0.36),
            connectionstyle="arc3,rad=0.35",
            arrowstyle="-|>",
            mutation_scale=16,
            color="#555555",
        )
    )
    ax.text(10.9, 3.1, "repeat\nwith what\nwas learned", ha="center", va="center", fontsize=13, color="#555555")
    ax.text(
        0.2,
        -0.55,
        "A design that fails step 3 or 4 is not simulated.\nThe trial still ends, with the worst score.",
        ha="left",
        va="center",
        fontsize=13,
    )
    return _save(fig, out / "s1_one_trial.png")


def render_space(out: Path, design: str) -> Path:
    """Figure 2: the range of every number the search draws, with the reference design's value"""
    reference = space.trial_from_spec(design)
    names = list(space.SPACE)
    fig = Figure(figsize=(9, 0.45 * len(names) + 1.8))
    ax = fig.add_subplot(111)
    for row, name in enumerate(names):
        low, high = space.SPACE[name]
        ax.barh(row, 1.0, color="#dddddd", height=0.55)
        value = reference.get(name)
        if value is not None:
            position = (value - low) / (high - low)
            inside = 0.0 <= position <= 1.0
            ax.plot(
                min(max(position, 0.0), 1.0), row, "o", color="#2c7bb6" if inside else INFEASIBLE_COLOR, markersize=8
            )
        ax.text(-0.03, row, name, ha="right", va="center", fontsize=8)
        ax.text(1.03, row, f"{low:g} to {high:g}", ha="left", va="center", fontsize=8)
    ax.set_xlim(-0.35, 1.3)
    ax.set_ylim(len(names) - 0.4, -1.2)
    ax.axis("off")
    ax.text(
        0.5,
        -0.9,
        "each bar is one parameter's range (left end = low, right end = high); the dot is the reference design",
        ha="center",
        fontsize=8,
    )
    fig.suptitle(f"The search space (v0): {len(names)} numbers, {design} marked", fontsize=11)
    return _save(fig, out / "s2_search_space.png")


def render_constraints(out: Path, trials: list[dict]) -> Path:
    """Figure 3: for each of the five constraints, how much room each simulated trial had (below 0: the requirement is met)"""
    simulated = [t for t in trials if _was_simulated(t)]
    fig = Figure(figsize=(13, 3.4))
    axes = fig.subplots(1, len(CONSTRAINTS), sharey=False)
    for index, (ax, (label, limit)) in enumerate(zip(axes, CONSTRAINTS, strict=True)):
        values = np.array([t["constraints"][index] for t in simulated])
        met = values <= 0.0
        ax.axhline(0.0, color="#333333", linewidth=1.0)
        x = np.arange(len(values))
        ax.scatter(x[met], values[met], s=14, color=FEASIBLE_COLOR)
        ax.scatter(x[~met], values[~met], s=18, color=INFEASIBLE_COLOR, marker="x")
        ax.set_title(f"{label}\n{limit}", fontsize=8)
        ax.set_xlabel("trial", fontsize=8)
        ax.tick_params(labelsize=7)
        ax.text(0.97, 0.04, f"{int(met.sum())} of {len(values)} met", transform=ax.transAxes, ha="right", fontsize=7)
    axes[0].set_ylabel("room (below 0 = requirement met)", fontsize=8)
    fig.suptitle("The five constraints in the first full search (v0): each dot is a simulated trial", fontsize=11)
    fig.tight_layout()
    return _save(fig, out / "s3_constraints.png")


def render_objectives(out: Path, trials: list[dict]) -> Path:
    """Figure 4: the three objectives against each other; the non-dominated trials are ringed"""
    simulated = [t for t in trials if _was_simulated(t)]
    points = np.array([t["objectives"] for t in simulated])
    feasible = np.array([_is_feasible(t) for t in simulated])
    fig = Figure(figsize=(8.6, 6.0))
    ax = fig.add_subplot(111)
    scatter = ax.scatter(
        points[feasible, 0], points[feasible, 1], c=points[feasible, 2], cmap="viridis_r", s=40, edgecolors="none"
    )
    ax.scatter(
        points[~feasible, 0], points[~feasible, 1], s=26, color="#999999", marker="x", label="a constraint was not met"
    )
    if feasible.any():
        best = _non_dominated(points[feasible])
        ax.scatter(
            points[feasible][best, 0],
            points[feasible][best, 1],
            s=130,
            facecolors="none",
            edgecolors="black",
            linewidths=1.4,
            label="not beaten on all three objectives",
        )
    colorbar = fig.colorbar(scatter, ax=ax)
    colorbar.set_label(OBJECTIVES[2], fontsize=8)
    ax.set_xlabel(OBJECTIVES[0], fontsize=9)
    ax.set_ylabel(OBJECTIVES[1], fontsize=9)
    ax.legend(fontsize=8, loc="best")
    fig.suptitle(f"The three objectives of the first full search (v0): {len(simulated)} simulated trials", fontsize=11)
    return _save(fig, out / "s4_objectives.png")


def render_progress(out: Path, trials: list[dict]) -> Path:
    """Figure 5: the best net score among trials that met every constraint, as the trials went on"""
    rejected = sum(1 for t in trials if not _was_simulated(t))
    trials = [t for t in trials if _was_simulated(t)]
    numbers = np.array([t["number"] for t in trials])
    scores = np.array([t["objectives"][0] for t in trials])
    feasible = np.array([_is_feasible(t) for t in trials])
    best = np.maximum.accumulate(np.where(feasible, scores, -np.inf))
    fig = Figure(figsize=(8.6, 4.2))
    ax = fig.add_subplot(111)
    ax.scatter(numbers[feasible], scores[feasible], s=18, color=FEASIBLE_COLOR, label="met every constraint")
    ax.scatter(numbers[~feasible], scores[~feasible], s=18, color="#999999", marker="x", label="did not")
    shown = np.isfinite(best)
    ax.step(numbers[shown], best[shown], where="post", color="black", linewidth=1.6, label="best so far")
    ax.set_xlabel("trial number", fontsize=9)
    ax.set_ylabel("net score", fontsize=9)
    ax.legend(fontsize=8, loc="lower right")
    ax.text(
        0.02,
        0.96,
        f"{rejected} more trials were rejected before the simulation",
        transform=ax.transAxes,
        fontsize=8,
        va="top",
    )
    fig.suptitle("The best score found as the search went on (first full search, v0)", fontsize=11)
    return _save(fig, out / "s5_progress.png")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, help="folder for the pictures (inside the workspace)")
    parser.add_argument("--docs", action="store_true", help="write into docs/images/search")
    parser.add_argument(
        "--design", default="v2_fs_t35_fl05_rect", help="the reference design marked in the search space"
    )
    args = parser.parse_args(argv)
    out = DOCS_OUT if args.docs else (args.out or ROOT / "duct" / "out" / "search_pictures")
    trials = _full_trials()
    written = [
        render_trial_steps(out),
        render_space(out, args.design),
        render_constraints(out, trials),
        render_objectives(out, trials),
        render_progress(out, trials),
    ]
    for path in written:
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
