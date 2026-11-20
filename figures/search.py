"""Pictures of docs/search/WALKTHROUGH.md: what one trial does, the space it draws from, and what the first full search found.

The last three read the stored Optuna study `full_search_v1.db` (the first full search, 55 trials with a simulation)."""

import json
import sqlite3
from typing import Any

import base_v2_cq as builder
import numpy as np
import search_space as space
from geom import mesher
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # registers the 3d projection

from figures import core, style

DESIGN = "v2_fs_t35_fl05_rect"  # the reference design marked in the search space
STUDY = "designs/split_duct_v0/evidence/full_search_v1.db"
STUDY_HINT = (
    "restore it with `git checkout HEAD -- designs/split_duct_v0/evidence/full_search_v1.db`; "
    "it is made by `duct/run_search.sh` (hours: ask the owner first)"
)
FEASIBLE = "#2c7bb6"
INFEASIBLE = style.FOLD
UNMET = style.MUTED
STEP_FILL = "#e8e8e8"
BUILD_FILL = "#fdd9a3"
SIMULATE_FILL = style.AIR_FILL
CONSTRAINTS = (  # in the order the full search stores them (duct/search_v2.py): (label, the limit)
    ("passage ceiling\nunder 30 degrees", "at most 350 mm2"),
    ("clearance to the\nheater block", "at least 3.0 mm"),
    ("lowest point above\nthe nozzle tip", "at least 0.9 mm"),
    ("exit area", "at least 40 mm2"),
    ("flow through\nthe fan slab", "at least 0.6 L/s"),
)
OBJECTIVES = (
    "net score (higher is better)",
    "front coverage (higher is better)",
    "passage ceiling under 30 degrees, mm2 (lower is better)",
)
PARAMETER_NAMES = {  # plain words for the keys of duct/search_space.py
    "exit_y": "exit position along y",
    "exit_z_bottom": "exit bottom height",
    "exit_w": "exit width",
    "exit_h": "exit height",
    "exit_x_center": "exit sideways position",
    "lead_in": "straight run at the blower",
    "lead_out": "straight run at the exit",
    "shrink_start": "where the narrowing starts",
    "shrink_exp": "narrowing curve exponent",
    "wall": "wall thickness",
    "floor_wall": "floor wall thickness",
    "floor_blend": "floor blend",
    "lip_frac": "lip fraction",
    "aim_elev": "aim elevation",
}
UNITS = {  # unit of each range label; fractions and exponents have none
    "exit_y": "mm",
    "exit_z_bottom": "mm",
    "exit_w": "mm",
    "exit_h": "mm",
    "exit_x_center": "mm",
    "lead_in": "mm",
    "lead_out": "mm",
    "wall": "mm",
    "floor_wall": "mm",
    "aim_elev": "degrees",
}
LIGHT = np.array([0.4, -0.5, 0.75]) / np.linalg.norm([0.4, -0.5, 0.75])
STEPS = (
    ("1  Draw", "pick about 16 numbers"),
    ("2  Repair", "fix a draw that would fold"),
    ("3  Build", "build the duct and check it"),
    ("4  Fit", "check fit and overhangs"),
    ("5  Simulate", "airflow on the GPU"),
    ("6  Score", "three goals, five limits"),
    ("7  Learn", "choose the next draw"),
)


def _study_path() -> str:
    """The stored study, recorded as an input; a missing file names the command that makes it"""
    try:
        return str(core.use_file(STUDY))
    except FileNotFoundError as error:
        raise FileNotFoundError(f"{STUDY} is missing: {STUDY_HINT}") from error


def _full_trials() -> list[dict[str, Any]]:
    """The completed trials of the first full search: objectives, the five constraint values (<= 0 is met), reject"""
    db = sqlite3.connect(_study_path())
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
    db.close()
    return trials


def _was_simulated(trial: dict[str, Any]) -> bool:
    """A trial whose geometry passed and whose simulation gave all five constraint values"""
    return (
        trial["reject"] is None and trial["constraints"] is not None and len(trial["constraints"]) == len(CONSTRAINTS)
    )


def _is_feasible(trial: dict[str, Any]) -> bool:
    return _was_simulated(trial) and max(trial["constraints"]) <= 0.0


def _non_dominated(points: np.ndarray) -> np.ndarray:
    """Indices of the points no other point beats on all three objectives (net score and coverage up, area down)"""
    signed = points * np.array([1.0, 1.0, -1.0])
    keep = []
    for i, row in enumerate(signed):
        beaten = np.any(np.all(signed >= row, axis=1) & np.any(signed > row, axis=1))
        if not beaten:
            keep.append(i)
    return np.array(keep, dtype=int)


def _step_box(ax: Any, index: int, y: float, title: str, text: str) -> None:
    box_width, box_height = 7.8, 0.72
    fill = BUILD_FILL if index in (2, 3) else (SIMULATE_FILL if index == 4 else STEP_FILL)
    ax.add_patch(
        FancyBboxPatch(
            (0.2, y), box_width, box_height, boxstyle="round,pad=0.04", facecolor=fill, edgecolor=style.BOX_EDGE
        )
    )
    ax.text(0.45, y + box_height / 2, title, ha="left", va="center", fontsize=15, fontweight="bold")
    ax.text(3.4, y + box_height / 2, text, ha="left", va="center", fontsize=13)
    if index:
        arrow = FancyArrowPatch(
            (0.2 + box_width / 2, y + box_height + 0.28),
            (0.2 + box_width / 2, y + box_height + 0.01),
            arrowstyle="-|>",
            mutation_scale=16,
            color=style.PATH,
        )
        ax.add_patch(arrow)


@core.figure("search.s1_one_trial", "search/s1_one_trial.png")
def one_trial() -> Figure:
    """What one trial of the full search does, as seven grey boxes stacked top to bottom with arrows between them:
    1 Draw, 2 Repair, 3 Build and 4 Fit (orange: the steps that can reject a design), 5 Simulate (blue), 6 Score,
    7 Learn. Each box has its title at the left and one short phrase at the right. A curved arrow on the right side runs
    from the last box back to the first, labelled "repeat with what was learned"; a note below says a design that fails
    step 3 or 4 is not simulated and the trial ends with the worst score."""
    row_height, box_width = 1.0, 7.8
    fig = style.new_figure(7.4)
    ax = fig.add_subplot(111)
    ax.set_xlim(0, 12.2)
    ax.set_ylim(-1.5, len(STEPS) * row_height)
    ax.axis("off")
    for index, (title, text) in enumerate(STEPS):
        _step_box(ax, index, (len(STEPS) - 1 - index) * row_height, title, text)
    top = (len(STEPS) - 1) * row_height + 0.36
    loop = FancyArrowPatch(
        (0.2 + box_width + 0.1, 0.36),
        (0.2 + box_width + 0.1, top),
        connectionstyle="arc3,rad=0.35",
        arrowstyle="-|>",
        mutation_scale=16,
        color=style.MUTED,
    )
    ax.add_patch(loop)
    ax.text(10.9, 3.1, "repeat\nwith what\nwas learned", ha="center", va="center", fontsize=13, color=style.MUTED)
    note = "A design that fails step 3 or 4 is not simulated.\nThe trial still ends, with the worst score."
    ax.text(0.2, -0.55, note, ha="left", va="center", fontsize=13)
    return fig


def _shaded_shell(vertices: np.ndarray, faces: np.ndarray, color: str) -> Poly3DCollection:
    """Triangles of a mesh coloured by their angle to `LIGHT` (simple Lambert shading; the same as figures/builder.py)"""
    tris = vertices[faces]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1)[:, None], 1e-12)
    shade = 0.7 + 0.3 * np.abs(normals @ LIGHT)
    colors = np.clip(shade[:, None] * np.array(to_rgb(color))[None, :], 0, 1)
    return Poly3DCollection(tris, facecolors=np.hstack([colors, np.ones((len(tris), 1))]), linewidths=0)


def _draw_reference(ax: Any, spec: dict[str, Any]) -> None:
    """The reference design's outer shell in isometric view, no axes"""
    vertices, faces = mesher.shells(spec)["outer"]
    vertices = vertices - builder.NOZ
    low, high = vertices.min(axis=0), vertices.max(axis=0)
    ax.add_collection3d(_shaded_shell(vertices, faces, style.OUTER))
    ax.set_xlim(low[0], high[0])
    ax.set_ylim(low[1], high[1])
    ax.set_zlim(low[2], high[2])
    ax.set_box_aspect(tuple(float(v) for v in high - low))
    ax.view_init(elev=24, azim=-58)
    ax.set_axis_off()


@core.figure("search.s2_search_space", "search/s2_search_space.png")
def search_space() -> Figure:
    """The range of every number the search draws, left, and the reference design, right. Left: one horizontal grey bar
    per parameter (plain-word name at the left, "low to high" with its unit at the right; left end of the bar is the low
    value, right end the high). A dot on each bar marks the reference design; a red dot would mean it lies outside the
    range. Right: a shaded isometric 3D view of the reference design's outer shell (orange, no axes), labelled with its
    exit width and aim elevation. Look at how far inside or at the edge of its range the reference sits."""
    reference_spec = core.use_design(DESIGN)
    reference = space.trial_from_spec(DESIGN)
    names = list(space.SPACE)
    fig = style.new_figure(0.42 * len(names) + 1.6)
    ax = fig.add_gridspec(1, 2, width_ratios=(1.6, 1), wspace=0.02)
    bars = fig.add_subplot(ax[0, 0])
    for row, name in enumerate(names):
        low, high = space.SPACE[name]
        bars.barh(row, 1.0, color=style.GRID, height=0.55)
        value = reference.get(name)
        if value is not None:
            position = (value - low) / (high - low)
            colour = FEASIBLE if 0.0 <= position <= 1.0 else INFEASIBLE
            bars.plot(min(max(position, 0.0), 1.0), row, "o", color=colour, markersize=8)
        label = PARAMETER_NAMES.get(name, name.replace("_", " "))
        bars.text(-0.03, row, label, ha="right", va="center", fontsize=style.FONT_BASE)
        unit = f" {UNITS[name]}" if UNITS.get(name) else ""
        bars.text(1.03, row, f"{low:g} to {high:g}{unit}", ha="left", va="center", fontsize=style.FONT_BASE)
    bars.set_xlim(-0.55, 1.5)
    bars.set_ylim(len(names) - 0.4, -1.4)
    bars.axis("off")
    caption = "each bar is one number's range (left end = low, right end = high); the dot is the reference design"
    bars.text(0.2, -1.0, caption, ha="center", fontsize=style.FONT_SMALL)
    bars.set_title(f"The search space: {len(names)} numbers", fontsize=style.FONT_LABEL)
    shell = fig.add_subplot(ax[0, 1], projection="3d")
    _draw_reference(shell, reference_spec)
    shell.set_title("the reference design (v0)", fontsize=style.FONT_LABEL)
    shell.text2D(
        0.5,
        0.1,
        f"exit {reference['exit_w']:.0f} mm wide, aimed {reference['aim_elev']:.0f} degrees down",
        transform=shell.transAxes,
        ha="center",
        fontsize=style.FONT_SMALL,
    )
    return fig


@core.figure("search.s3_constraints", "search/s3_constraints.png")
def constraints() -> Figure:
    """The five constraints of the first full search, one small dot plot each, side by side. Every dot is a simulated
    trial (x: trial order); y is the room it had, and below the black zero line means the requirement is met. Blue dots
    met it, red crosses did not; each panel says how many of the trials met it. Nearly all dots sit below zero: the
    requirements were mostly easy, and only one panel has a few failures."""
    trials = [t for t in _full_trials() if _was_simulated(t)]
    fig = style.new_figure(3.8)
    axes = fig.subplots(1, len(CONSTRAINTS))
    for index, (ax, (label, limit)) in enumerate(zip(axes, CONSTRAINTS, strict=True)):
        values = np.array([t["constraints"][index] for t in trials])
        met = values <= 0.0
        x = np.arange(len(values))
        ax.axhline(0.0, color=style.PATH, linewidth=1.0)
        ax.scatter(x[met], values[met], s=14, color=FEASIBLE)
        ax.scatter(x[~met], values[~met], s=22, color=INFEASIBLE, marker="x")
        ax.set_title(f"{label}\n{limit}", fontsize=style.FONT_SMALL)
        ax.set_xlabel("trial")
        ax.text(
            0.97,
            0.04,
            f"{int(met.sum())} of {len(values)} met",
            transform=ax.transAxes,
            ha="right",
            fontsize=style.FONT_SMALL,
        )
    axes[0].set_ylabel("room (below 0 = met)")
    fig.suptitle(f"The five constraints in the first full search: each dot is one of {len(trials)} simulated trials")
    fig.tight_layout()
    return fig


@core.figure("search.s4_objectives", "search/s4_objectives.png")
def objectives() -> Figure:
    """The three objectives of the first full search against each other. Each point is a simulated trial: x is the net
    score, y the front coverage (both higher is better), colour the passage ceiling area under 30 degrees (darker is
    smaller, which is better). Black rings mark trials no other trial beats on all three; grey crosses are trials
    that failed a constraint. The ringed points show the trade-off between the objectives."""
    trials = [t for t in _full_trials() if _was_simulated(t)]
    points = np.array([t["objectives"] for t in trials])
    feasible = np.array([_is_feasible(t) for t in trials])
    fig = style.new_figure(6.0)
    ax = fig.add_subplot(111)
    scatter = ax.scatter(
        points[feasible, 0], points[feasible, 1], c=points[feasible, 2], cmap="viridis_r", s=40, edgecolors="none"
    )
    ax.scatter(
        points[~feasible, 0], points[~feasible, 1], s=26, color=UNMET, marker="x", label="a constraint was not met"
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
    fig.colorbar(scatter, ax=ax).set_label(OBJECTIVES[2])
    ax.set_xlabel(OBJECTIVES[0])
    ax.set_ylabel(OBJECTIVES[1])
    ax.legend(loc="best")
    ax.set_title(f"The three objectives of the first full search: {len(trials)} simulated trials")
    return fig


@core.figure("search.s5_progress", "search/s5_progress.png")
def progress() -> Figure:
    """The net score of every simulated trial of the first full search as the trials went on (x: trial number).
    Blue dots met every constraint, grey crosses did not; a black step line is the best score so far among the blue
    ones. It jumps early (to about 1.2 by trial 3) and then stays flat. The subtitle gives how many more trials were
    rejected before the simulation and are not drawn."""
    all_trials = _full_trials()
    rejected = sum(1 for t in all_trials if not _was_simulated(t))
    trials = [t for t in all_trials if _was_simulated(t)]
    numbers = np.array([t["number"] for t in trials])
    scores = np.array([t["objectives"][0] for t in trials])
    feasible = np.array([_is_feasible(t) for t in trials])
    best = np.maximum.accumulate(np.where(feasible, scores, -np.inf))
    shown = np.isfinite(best)
    fig = style.new_figure(4.6)
    ax = fig.add_subplot(111)
    ax.scatter(numbers[feasible], scores[feasible], s=18, color=FEASIBLE, label="met every constraint")
    ax.scatter(numbers[~feasible], scores[~feasible], s=18, color=UNMET, marker="x", label="did not")
    ax.step(numbers[shown], best[shown], where="post", color="black", linewidth=1.6, label="best so far")
    ax.set_xlabel("trial number")
    ax.set_ylabel("net score")
    ax.legend(loc="lower left", bbox_to_anchor=(0.12, 0.0))
    # the note is a subtitle: inside the axes it sat on the step line
    ax.set_title(
        f"{rejected} more trials were rejected before the simulation and are not drawn",
        fontsize=style.FONT_SMALL,
        loc="left",
    )
    fig.suptitle("The best score found as the search went on (first full search)")
    fig.tight_layout()
    return fig
