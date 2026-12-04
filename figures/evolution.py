"""Pictures of docs/single-duct/DESIGN_EVOLUTION.md: four animated GIFs of how the v0 duct changed, in date order.

Every frame is one of the repository's older pictures scaled into a common canvas, with a caption band under it: the
date, the stage, what the picture shows and the run conditions decoded from its file name. The picture lists below are
taken from the tracked pictures outside docs/images (kind and stage from their reviewed descriptions). Pictures left
out of every GIF: fit checks, fan-model and solver tests, unclear section pictures and blank ones. The short GIFs
(`curated`) also leave out near-duplicates (the same design with one parameter stepped, a flat bed next to a cone bed);
the `_all` GIFs keep them; the stock mount-height sweep is a sequence in both."""

import re
from dataclasses import dataclass

from matplotlib.backends.backend_agg import FigureCanvasAgg
from PIL import Image

from figures import core, style

CANVAS_WIDTH_PX = 800
PICTURE_HEIGHT_PX = 500
BAND_HEIGHT_PX = 118
FRAME_MS = 2500
LAST_FRAME_MS = 5000
QUICK_FRAME_MS = 800
QUICK_LAST_FRAME_MS = 3000
MAX_CAPTION_CHARS = 95  # one caption line must fit in 800 px at the style's label font
PALETTE_COLORS = 256

STAGES = {
    "S0": "Stock parts",
    "S2": "Fin dropped, first search",
    "S3": "Mouth longer, lower, narrower",
    "S4": "Aim on the bed",
    "S5": "The bulge",
    "S6": "Final v0",
}

RUNS = "runs/"
SINGLE = "designs/single_exit_v1/results/images/"
SPLIT = "designs/split_duct_v0/images/"
CANDIDATES = SPLIT + "candidates_2026-11-11/"


Box = tuple[int, int, int, int]


@dataclass(frozen=True)
class Frame:
    """One picture of a GIF: where it is, when it was made, its stage and what it shows"""

    path: str
    date: str
    stage: str
    shows: str
    curated: bool = False  # in the short GIF as well as the long one
    crop: Box | None = None  # (left, top, right, bottom) pixels of the picture to show instead of all of it


def _f(path: str, date: str, stage: str, shows: str, *, curated: bool = False, crop: Box | None = None) -> Frame:
    return Frame(path, date, stage, shows, curated, crop)


_STOCK_HYBRID = "Six views of the stock Hybrid fan mount"
_SINGLE_PARTS = "Duct alone on the mount base, "
_SINGLE_ASSEMBLY = "Duct on the mount with hot end and blower, "
_CHANGED = "Trial 35 (grey) and its floor-trimmed version (orange) on the same mount base"

# every render that is not a fit check or an unclear picture, in date order; `curated` marks the ones in the short GIF
DESIGN_FRAMES = (
    _f(
        RUNS + "render_pro_stock.png",
        "2026-11-02",
        "S0",
        "Six views of the stock Pro bracket, a boxy duct under the carriage",
        curated=True,
    ),
    _f(
        RUNS + "inlet_views_pro_stock.png",
        "2026-11-02",
        "S0",
        "Twelve see-through views of the stock Pro bracket with its fan and air inlet",
    ),
    _f(RUNS + "render_hybrid_1v6_right.png", "2026-11-02", "S0", _STOCK_HYBRID + " with one hot end", curated=True),
    _f(
        RUNS + "render_hybrid_1v6_right_seat.png",
        "2026-11-02",
        "S0",
        _STOCK_HYBRID + ", fan moved 4.5 mm onto the mount holes",
    ),
    _f(RUNS + "render_hybrid_1v6_left.png", "2026-11-02", "S0", _STOCK_HYBRID + " with the hot end in the left slot"),
    _f(
        RUNS + "render_hybrid_1v6_left_seat.png",
        "2026-11-02",
        "S0",
        _STOCK_HYBRID + ", left slot, fan moved onto the holes",
    ),
    _f(RUNS + "render_hybrid_2v6.png", "2026-11-02", "S0", _STOCK_HYBRID + " with both hot ends fitted"),
    _f(
        RUNS + "render_hybrid_2v6_seat.png",
        "2026-11-02",
        "S0",
        _STOCK_HYBRID + ", both hot ends, fan moved onto the holes",
    ),
    _f(
        RUNS + "alt_assembly_bb_dual_shroud.png",
        "2026-11-02",
        "S0",
        "Nine views of the semicircular BB Dual shroud on the carriage",
        curated=True,
    ),
    _f(
        RUNS + "alt_assembly2_bb_dual_shroud.png",
        "2026-11-02",
        "S0",
        "Nine more views of the BB Dual shroud, hanging low beside the nozzle",
    ),
    _f(
        RUNS + "linkage_views.png",
        "2026-11-02",
        "S0",
        "BB Dual shroud raised in steps of 0, 3 and 6 mm along its clamp slots",
        curated=True,
    ),
    _f(RUNS + "sec_pro.png", "2026-11-02", "S0", "Six line-drawn cross-sections through the stock Pro assembly"),
    _f(
        RUNS + "split_proposal_views.png",
        "2026-11-02",
        "S0",
        "Stock mount and BB Dual split into a common base and a duct",
        curated=True,
    ),
    _f(
        RUNS + "split_sections.png",
        "2026-11-02",
        "S0",
        "Cross-sections comparing the stock mount outline with the BB Dual outline",
    ),
    _f(SINGLE + "d0_assembly_views.png", "2026-11-06", "S2", _SINGLE_ASSEMBLY + "17 x 6.7 mm exit"),
    _f(
        SINGLE + "d0_part_views.png",
        "2026-11-06",
        "S2",
        "First own duct: one wedge-shaped branch ending in a rectangular mouth",
        curated=True,
    ),
    _f(SINGLE + "d1_assembly_views.png", "2026-11-06", "S2", _SINGLE_ASSEMBLY + "27 x 5.8 mm exit"),
    _f(SINGLE + "d1_part_views.png", "2026-11-06", "S2", _SINGLE_PARTS + "27 x 5.8 mm exit"),
    _f(SINGLE + "d2_assembly_views.png", "2026-11-06", "S2", _SINGLE_ASSEMBLY + "26 x 6.5 mm exit"),
    _f(SINGLE + "d2_part_views.png", "2026-11-06", "S2", _SINGLE_PARTS + "26 x 6.5 mm exit"),
    _f(SINGLE + "d3_assembly_views.png", "2026-11-06", "S2", _SINGLE_ASSEMBLY + "18 x 6.9 mm exit"),
    _f(SINGLE + "d3_part_views.png", "2026-11-06", "S2", _SINGLE_PARTS + "18 x 6.9 mm exit"),
    _f(SINGLE + "d4_assembly_views.png", "2026-11-06", "S2", _SINGLE_ASSEMBLY + "20 x 5.0 mm exit"),
    _f(
        SINGLE + "d4_part_views.png",
        "2026-11-06",
        "S2",
        "Last of the first five ducts: a wider, flatter mouth",
        curated=True,
    ),
    _f(
        SPLIT + "duct_side_profile.png",
        "2026-11-08",
        "S4",
        "Duct floor and roof along the path: first duct above, aimed thin-mouth duct below",
        curated=True,
    ),
    _f(
        SPLIT + "fs_t35_assembly_views.png",
        "2026-11-09",
        "S5",
        "Six views of the bulge duct on the mount: a smooth, rounded floor",
    ),
    _f(
        SPLIT + "fs_t35_part_views.png",
        "2026-11-09",
        "S5",
        "A smooth, low, thin-mouthed scoop whose floor bulges toward the bed",
        curated=True,
    ),
    _f(SPLIT + "fs_t35_vs_fl10_parts.png", "2026-11-09", "S6", _CHANGED),
    _f(
        SPLIT + "fs_t35_vs_fl10_silhouettes.png",
        "2026-11-09",
        "S6",
        "The bulge (grey) and the same duct with its floor trimmed up by about 1 mm (orange)",
        curated=True,
    ),
    _f(
        CANDIDATES + "v2_h13_assembly_views.png",
        "2026-11-11",
        "S6",
        "A final candidate (h13) on the mount, much like the others",
    ),
    _f(CANDIDATES + "v2_h13_part_views.png", "2026-11-11", "S6", "The h13 candidate alone: a slightly taller mouth"),
    _f(
        CANDIDATES + "v2_h13_joint.png",
        "2026-11-11",
        "S6",
        "Cross-sections of the blower-to-duct joint of the h13 candidate",
    ),
    _f(
        CANDIDATES + "v2_h05_assembly_views.png",
        "2026-11-11",
        "S6",
        "A final candidate (h05) on the mount, with a wider mouth",
    ),
    _f(
        CANDIDATES + "v2_h05_part_views.png",
        "2026-11-11",
        "S6",
        "A final candidate with a wider, taller mouth",
        curated=True,
    ),
    _f(
        CANDIDATES + "v2_h05_joint.png",
        "2026-11-11",
        "S6",
        "Cross-sections of the blower-to-duct joint of the h05 candidate",
    ),
    _f(
        CANDIDATES + "v2_fs_t35_fl05_assembly_views.png",
        "2026-11-11",
        "S6",
        "Six views of the final v0 duct on the mount: a low scoop close to the bed",
    ),
    _f(
        CANDIDATES + "v2_fs_t35_fl05_part_views.png",
        "2026-11-11",
        "S6",
        "The final v0 duct: a smooth, thin-mouthed scoop with a trimmed floor",
        curated=True,
    ),
)

_STOCK_SPEED = "Air speed of the stock Hybrid mount"
_BED_SECTION = ": bed map and vertical section"
_EARLIER_FAN = "Stock Hybrid mount, earlier weaker fan"

# the largest grid picture: five views in each of seven rows (Pro bracket, BB Dual, then d0 to d4); rows are 198 px tall
GRID_ROW_D0 = (0, 419, 1008, 599)

AIRFLOW_FRAMES = (
    _f(
        RUNS + "pro_stock_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "Air speed under the stock Pro bracket: bed, side and front views",
        curated=True,
    ),
    _f(RUNS + "pro_stock_0.5_g0.3.png", "2026-11-02", "S0", "Stock Pro bracket" + _BED_SECTION),
    _f(
        RUNS + "pro_stock_0.5_g3.0.png",
        "2026-11-02",
        "S0",
        "Stock Pro bracket with the bed 3 mm below the nozzle" + _BED_SECTION,
    ),
    _f(RUNS + "stock_owner_s2_0.5_g0.3.flow.png", "2026-11-02", "S0", _EARLIER_FAN + ": bed, side and front views"),
    _f(RUNS + "stock_owner_s2_0.5_g0.3.png", "2026-11-02", "S0", _EARLIER_FAN + _BED_SECTION),
    _f(RUNS + "stock_owner_s4_0.5_g0.3.flow.png", "2026-11-02", "S0", _EARLIER_FAN + ", raised one more step"),
    _f(RUNS + "stock_owner_s4_0.5_g0.3.png", "2026-11-02", "S0", _EARLIER_FAN + ", raised" + _BED_SECTION),
    _f(RUNS + "stock_owner_s6_0.5_g0.3.flow.png", "2026-11-02", "S0", _EARLIER_FAN + ", highest step"),
    _f(
        RUNS + "stock_owner7_s0_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        _STOCK_SPEED + " at its original height",
        curated=True,
    ),
    _f(
        RUNS + "stock_owner7_s0_0.5_g0.3.png",
        "2026-11-02",
        "S0",
        "Stock Hybrid mount at its original height" + _BED_SECTION,
    ),
    _f(
        RUNS + "stock_owner7_s2_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "The stock Hybrid mount raised one step: the jet changes",
        curated=True,
    ),
    _f(RUNS + "stock_owner7_s2_0.5_g0.3.png", "2026-11-02", "S0", "Stock Hybrid mount raised one step" + _BED_SECTION),
    _f(
        RUNS + "stock_owner7_s4_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "The stock Hybrid mount raised two steps",
        curated=True,
    ),
    _f(RUNS + "stock_owner7_s4_0.5_g0.3.png", "2026-11-02", "S0", "Stock Hybrid mount raised two steps" + _BED_SECTION),
    _f(
        RUNS + "stock_owner7_s6_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "The stock Hybrid mount raised three steps",
        curated=True,
    ),
    _f(
        RUNS + "stock_owner7_s6_0.5_g0.3.png",
        "2026-11-02",
        "S0",
        "Stock Hybrid mount raised three steps" + _BED_SECTION,
    ),
    _f(
        RUNS + "bbdual_owner7_s6_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "Air speed of the BB Dual shroud: one curved band sweeps the bed",
        curated=True,
    ),
    _f(RUNS + "flow_compare_3x3.png", "2026-11-02", "S0", "Two Hybrid mount variants and the Pro bracket side by side"),
    _f(
        RUNS + "openlb_stock_owner7_s0_0.5_g0.3.flow.png",
        "2026-11-03",
        "S0",
        "Stock Hybrid mount re-run with the OpenLB solver: bed, side and front views",
    ),
    _f(
        RUNS + "openlb_stock_owner7_s0_0.5_g0.3.png",
        "2026-11-03",
        "S0",
        "Stock Hybrid mount, OpenLB solver" + _BED_SECTION,
    ),
    _f(
        SINGLE + "airflow_sections_compare.png",
        "2026-11-06",
        "S2",
        "Vertical air-speed sections of the Pro bracket, BB Dual and the five first ducts",
    ),
    _f(
        SINGLE + "airflow_streamlines_compare.png",
        "2026-11-06",
        "S2",
        "One row of a larger comparison: streamlines of the first own duct",
        curated=True,
        crop=GRID_ROW_D0,
    ),
    _f(
        SINGLE + "flow_all_compare.png",
        "2026-11-06",
        "S2",
        "Bed, side and front air speed: Pro bracket, BB Dual and the first ducts",
    ),
    _f(
        SINGLE + "flow_d0_vs_pro_bbdual.png",
        "2026-11-06",
        "S2",
        "First own duct (bottom) against the Pro bracket and BB Dual",
        curated=True,
    ),
    _f(
        SINGLE + "flow_d1_vs_pro_bbdual.png",
        "2026-11-06",
        "S2",
        "Second own duct (bottom) against the Pro bracket and BB Dual",
    ),
    _f(
        SINGLE + "flow_d2_vs_pro_bbdual.png",
        "2026-11-06",
        "S2",
        "Third own duct (bottom) against the Pro bracket and BB Dual",
    ),
    _f(
        SINGLE + "flow_d3_vs_pro_bbdual.png",
        "2026-11-06",
        "S2",
        "Fourth own duct (bottom) against the Pro bracket and BB Dual",
    ),
    _f(
        SINGLE + "flow_d4_vs_pro_bbdual.png",
        "2026-11-06",
        "S2",
        "Fifth own duct (bottom) against the Pro bracket and BB Dual",
    ),
    _f(
        SINGLE + "layer_slices_compare.png",
        "2026-11-06",
        "S2",
        "Air speed at three heights above the bed: Pro bracket, BB Dual, first ducts",
    ),
    _f(
        SPLIT + "d0_cone_vs_flat.png",
        "2026-11-07",
        "S3",
        "First duct over a flat bed (left) and a 45 degree cone bed (right)",
        curated=True,
    ),
    _f(
        SPLIT + "d0_spire_vs_flat.png",
        "2026-11-07",
        "S3",
        "First duct over a flat bed (left) and a steep narrow spire (right)",
    ),
    _f(SPLIT + "geo_w138_flat_vs_cone.png", "2026-11-07", "S3", "A wide-mouth duct over a flat bed and a cone bed"),
    _f(
        SPLIT + "geo_w55_flat_vs_cone.png",
        "2026-11-07",
        "S3",
        "A narrower-mouth duct over a flat bed and a cone bed",
        curated=True,
    ),
    _f(
        SPLIT + "aim_a10t_vs_control_flat.png",
        "2026-11-07",
        "S4",
        "A duct aimed 10 degrees (left) against the control (right), flat bed",
        curated=True,
    ),
    _f(
        SPLIT + "cmb_c20x_vs_control_cone.png",
        "2026-11-07",
        "S4",
        "Aim 20 degrees with a thin mouth (left) against the control (right), cone bed",
        curated=True,
    ),
    _f(
        SPLIT + "cmb_c20x_vs_control_flat.png",
        "2026-11-07",
        "S4",
        "Aim 20 degrees with a thin mouth (left) against the control (right), flat bed",
    ),
    _f(
        SPLIT + "refold_c20x_vs_control_cone.png",
        "2026-11-08",
        "S4",
        "The same aimed duct with its path refolded (left) against the control",
        curated=True,
    ),
    _f(
        SPLIT + "refold_c20x_vs_control_flat.png",
        "2026-11-08",
        "S4",
        "The refolded aimed duct (left) against the control (right), flat bed",
    ),
    _f(
        SPLIT + "fs_t35_cone_vs_flat.png",
        "2026-11-09",
        "S5",
        "The bulge duct over a flat bed (left) and a cone bed (right)",
        curated=True,
    ),
    _f(
        SPLIT + "fs_t35_vs_c20x_layer_slices.png",
        "2026-11-09",
        "S5",
        "Air speed at three heights over the bed: bulge duct against the aimed duct",
    ),
    _f(
        CANDIDATES + "v2_h13_airflow.png",
        "2026-11-11",
        "S6",
        "A final candidate (h13) over a cone bed: two vertical planes and a bed plane",
    ),
    _f(
        CANDIDATES + "v2_h05_airflow.png",
        "2026-11-11",
        "S6",
        "A final candidate over a cone bed: two vertical planes and a bed plane",
        curated=True,
    ),
    _f(
        CANDIDATES + "v2_fs_t35_fl05_airflow.png",
        "2026-11-11",
        "S6",
        "Airflow of the final v0 duct over a cone bed",
        curated=True,
    ),
)

# (file name pattern, plain words), applied in order to a picture's file name
CONDITION_RULES = (
    (r"^pro_stock", "Pro bracket"),
    (r"^stock_owner", "stock mount"),
    (r"^bbdual", "BB Dual shroud"),
    (r"owner7", "fan seated 7 mm deeper"),
    (r"_s(\d+)_", "slot {0} mm"),
    (r"_(\d\.\d+)_g", "{0} mm grid"),
    (r"_g(\d+\.\d+)", "bed gap {0} mm"),
    (r"(?:^|_)fs_t(\d+)", "full search trial {0}"),
    (r"_fl05", "floor blend 0.5"),
    (r"_fl10", "floor blend 1.0"),
    (r"_cmb_c20x|^cmb_c20x|_c20x", "combined batch, 20 degree aim and thin mouth"),
)


def run_conditions(file_name: str) -> str:
    """The run conditions a picture's file name encodes, in plain words ("" when it encodes none)"""
    parts = []
    for pattern, words in CONDITION_RULES:
        match = re.search(pattern, file_name)
        if match:
            parts.append(words.format(*match.groups()))
    return ", ".join(parts)


def _long_date(iso: str) -> str:
    year, month, day = iso.split("-")
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    return f"{int(day)} {names[int(month) - 1]} {year}"


def _letterbox(picture: Image.Image) -> Image.Image:
    """The picture scaled to fit the picture area without stretching, centred on white"""
    scale = min(CANVAS_WIDTH_PX / picture.width, PICTURE_HEIGHT_PX / picture.height)
    size = (max(1, round(picture.width * scale)), max(1, round(picture.height * scale)))
    area = Image.new("RGB", (CANVAS_WIDTH_PX, PICTURE_HEIGHT_PX), "white")
    area.paste(
        picture.resize(size, Image.Resampling.LANCZOS),
        ((CANVAS_WIDTH_PX - size[0]) // 2, (PICTURE_HEIGHT_PX - size[1]) // 2),
    )
    return area


def _caption_band(frame: Frame) -> Image.Image:
    """The caption band: date and stage, what the picture shows, run conditions, file name"""
    shows, name = frame.shows, frame.path.rsplit("/", 1)[-1]
    conditions = run_conditions(name)
    for line in (shows, conditions):
        if len(line) > MAX_CAPTION_CHARS:
            raise ValueError(f"caption too long for {name} ({len(line)} characters): {line}")
    dpi = CANVAS_WIDTH_PX / style.WIDTH  # fonts in points then land at the size the style gives for an 800 px page
    height_in = BAND_HEIGHT_PX / dpi
    fig = style.new_figure(height_in)
    fig.set_dpi(dpi)
    fig.patch.set_facecolor("white")
    fig.add_artist(fig.add_axes((0, 0, 1, 1), frameon=False).axhline(1 - 1 / BAND_HEIGHT_PX, color=style.GRID, lw=1))
    rows = (
        (f"{_long_date(frame.date)}  ·  {STAGES[frame.stage]}", style.FONT_TITLE, "bold", "black", 0.80),
        (shows, style.FONT_LABEL, "normal", "black", 0.56),
        (conditions, style.FONT_LABEL, "normal", style.PATH, 0.33),
        (name, style.FONT_SMALL, "normal", style.MUTED, 0.12),
    )
    for text, size, weight, color, y in rows:
        fig.text(0.02, y, text, fontsize=size, fontweight=weight, color=color, va="center")
    FigureCanvasAgg(fig).draw()
    band = Image.frombuffer("RGBA", fig.canvas.get_width_height(), bytes(fig.canvas.buffer_rgba()), "raw", "RGBA", 0, 1)
    return band.convert("RGB").resize((CANVAS_WIDTH_PX, BAND_HEIGHT_PX))


def _frame_image(frame: Frame) -> Image.Image:
    """One finished GIF frame: the letterboxed picture above its caption band"""
    with Image.open(core.use_file(frame.path)) as source:
        shown = source.convert("RGB")
        picture = _letterbox(shown.crop(frame.crop) if frame.crop else shown)
    canvas = Image.new("RGB", (CANVAS_WIDTH_PX, PICTURE_HEIGHT_PX + BAND_HEIGHT_PX), "white")
    canvas.paste(picture, (0, 0))
    canvas.paste(_caption_band(frame), (0, PICTURE_HEIGHT_PX))
    # one palette per frame: the pictures differ a lot in colour; no dithering keeps the text sharp and the file small
    return canvas.quantize(PALETTE_COLORS, dither=Image.Dither.NONE)


def _animation(frames: tuple[Frame, ...], *, quick: bool) -> core.Animation:
    images = [_frame_image(f) for f in frames]
    each, last = (QUICK_FRAME_MS, QUICK_LAST_FRAME_MS) if quick else (FRAME_MS, LAST_FRAME_MS)
    return core.Animation(images, [each] * (len(images) - 1) + [last])


def _curated(frames: tuple[Frame, ...]) -> tuple[Frame, ...]:
    return tuple(f for f in frames if f.curated)


@core.figure("evolution.design", "evolution/design.gif")
def design() -> core.Animation:
    """Animation, 2.5 s a frame and 5 s on the last, looping: twelve geometry pictures (renders) of the ducts in date
    order, from the stock Pro bracket and Hybrid mount through the first wedge-shaped ducts, the aimed thin-mouth duct and
    the bulge to the final v0 duct. Each frame has a caption band: date, stage, what the picture shows, file name."""
    return _animation(_curated(DESIGN_FRAMES), quick=False)


@core.figure("evolution.airflow", "evolution/airflow.gif")
def airflow() -> core.Animation:
    """Animation, 2.5 s a frame and 5 s on the last, looping: sixteen airflow results (air speed, streamlines) in date
    order, from the stock ducts (with the mount-height sweep) through the first own ducts, the aim studies and the
    bulge to the final v0 duct. Each frame has a caption band: date, stage, what it shows, run conditions, file name."""
    return _animation(_curated(AIRFLOW_FRAMES), quick=False)


@core.figure("evolution.design_all", "evolution/design_all.gif")
def design_all() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: every geometry picture (render) of the ducts in date
    order, near-duplicates included, so a quick pass shows the small shape changes of the search. Frames have the same
    caption band as the short animation: date, stage, what the picture shows, file name."""
    return _animation(DESIGN_FRAMES, quick=True)


@core.figure("evolution.airflow_all", "evolution/airflow_all.gif")
def airflow_all() -> core.Animation:
    """Animation, 0.8 s a frame and 3 s on the last, looping: every airflow result in date order, near-duplicates
    included (bed maps next to their three-panel views, flat bed next to cone bed, each single-exit duct). Same caption
    band as the short animation: date, stage, what it shows, run conditions, file name."""
    return _animation(AIRFLOW_FRAMES, quick=True)
