"""Pictures of docs/single-duct/DESIGN_EVOLUTION.md: two animated GIFs of how the v0 duct changed, in date order.

Every frame is one of the repository's older pictures scaled into a common canvas, with a caption band under it: the
date, the stage, what the picture shows and the run conditions decoded from its file name. The picture lists below are
taken from the tracked pictures outside docs/images (kind and stage from their reviewed descriptions). Pictures left
out: fit checks, fan-model and solver tests, section drawings, blank or unreadable ones, and near-duplicates (the same
design with one parameter stepped, a flat bed next to a cone bed); the stock mount-height sweep is kept as a sequence."""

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
MAX_CAPTION_CHARS = 95  # one caption line must fit in 800 px at the style's label font
PALETTE_COLORS = 256

STAGES = {
    "S0": "Stock parts",
    "S1": "Square start",
    "S2": "Fin dropped",
    "S3": "Mouth longer, lower, narrower",
    "S4": "Aim on the bed",
    "S5": "The bulge",
    "S6": "Final v0",
}

RUNS = "runs/"
SINGLE = "designs/single_exit_v1/results/images/"
SPLIT = "designs/split_duct_v0/images/"
CANDIDATES = SPLIT + "candidates_2026-11-11/"


@dataclass(frozen=True)
class Frame:
    """One picture of a GIF: where it is, when it was made, its stage and what it shows"""

    path: str
    date: str
    stage: str
    shows: str


DESIGN_FRAMES = (
    Frame(
        RUNS + "render_pro_stock.png",
        "2026-11-02",
        "S0",
        "Six views of the stock Pro bracket, a boxy duct under the carriage",
    ),
    Frame(
        RUNS + "render_hybrid_1v6_right.png",
        "2026-11-02",
        "S0",
        "Six views of the stock Hybrid fan mount with one hot end",
    ),
    Frame(
        RUNS + "alt_assembly_bb_dual_shroud.png",
        "2026-11-02",
        "S0",
        "Nine views of the semicircular BB Dual shroud on the carriage",
    ),
    Frame(
        RUNS + "linkage_views.png",
        "2026-11-02",
        "S0",
        "BB Dual shroud raised in steps of 0, 3 and 6 mm along its clamp slots",
    ),
    Frame(
        RUNS + "split_proposal_views.png",
        "2026-11-02",
        "S0",
        "Stock mount and BB Dual split into a common base and a duct",
    ),
    Frame(
        SINGLE + "d0_part_views.png",
        "2026-11-06",
        "S1",
        "First own duct: one wedge-shaped branch ending in a rectangular mouth",
    ),
    Frame(SINGLE + "d4_part_views.png", "2026-11-06", "S1", "Last of the first five ducts: a wider, flatter mouth"),
    Frame(
        SPLIT + "duct_side_profile.png",
        "2026-11-08",
        "S4",
        "Duct floor and roof along the path: first duct above, aimed thin-mouth duct below",
    ),
    Frame(
        SPLIT + "fs_t35_part_views.png",
        "2026-11-09",
        "S5",
        "A smooth, low, thin-mouthed scoop whose floor bulges toward the bed",
    ),
    Frame(
        SPLIT + "fs_t35_vs_fl10_silhouettes.png",
        "2026-11-09",
        "S6",
        "The bulge (grey) and the same duct with its floor trimmed up by about 1 mm (orange)",
    ),
    Frame(CANDIDATES + "v2_h05_part_views.png", "2026-11-11", "S6", "A final candidate with a wider, taller mouth"),
    Frame(
        CANDIDATES + "v2_fs_t35_fl05_part_views.png",
        "2026-11-11",
        "S6",
        "The final v0 duct: a smooth, thin-mouthed scoop with a trimmed floor",
    ),
)

AIRFLOW_FRAMES = (
    Frame(
        RUNS + "pro_stock_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "Air speed under the stock Pro bracket: bed, side and front views",
    ),
    Frame(
        RUNS + "stock_owner7_s0_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "Air speed of the stock Hybrid mount at its original height",
    ),
    Frame(
        RUNS + "stock_owner7_s2_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "The stock Hybrid mount raised one step: the jet changes",
    ),
    Frame(RUNS + "stock_owner7_s4_0.5_g0.3.flow.png", "2026-11-02", "S0", "The stock Hybrid mount raised two steps"),
    Frame(RUNS + "stock_owner7_s6_0.5_g0.3.flow.png", "2026-11-02", "S0", "The stock Hybrid mount raised three steps"),
    Frame(
        RUNS + "bbdual_owner7_s6_0.5_g0.3.flow.png",
        "2026-11-02",
        "S0",
        "Air speed of the BB Dual shroud: one curved band sweeps the bed",
    ),
    Frame(
        SINGLE + "flow_d0_vs_pro_bbdual.png",
        "2026-11-06",
        "S1",
        "First own duct (bottom) against the Pro bracket and BB Dual",
    ),
    Frame(
        SINGLE + "airflow_streamlines_compare.png",
        "2026-11-06",
        "S1",
        "Streamlines of the five first ducts against the Pro bracket and BB Dual",
    ),
    Frame(
        SPLIT + "d0_cone_vs_flat.png",
        "2026-11-07",
        "S3",
        "First duct over a flat bed (left) and a 45 degree cone bed (right)",
    ),
    Frame(
        SPLIT + "geo_w55_flat_vs_cone.png", "2026-11-07", "S3", "A narrower-mouth duct over a flat bed and a cone bed"
    ),
    Frame(
        SPLIT + "aim_a10t_vs_control_flat.png",
        "2026-11-07",
        "S4",
        "A duct aimed 10 degrees (left) against the control (right), flat bed",
    ),
    Frame(
        SPLIT + "cmb_c20x_vs_control_cone.png",
        "2026-11-07",
        "S4",
        "Aim 20 degrees with a thin mouth (left) against the control (right), cone bed",
    ),
    Frame(
        SPLIT + "refold_c20x_vs_control_cone.png",
        "2026-11-08",
        "S4",
        "The same aimed duct with its path refolded (left) against the control",
    ),
    Frame(
        SPLIT + "fs_t35_cone_vs_flat.png",
        "2026-11-09",
        "S5",
        "The bulge duct over a flat bed (left) and a cone bed (right)",
    ),
    Frame(
        CANDIDATES + "v2_h05_airflow.png",
        "2026-11-11",
        "S6",
        "A final candidate over a cone bed: two vertical planes and a bed plane",
    ),
    Frame(
        CANDIDATES + "v2_fs_t35_fl05_airflow.png", "2026-11-11", "S6", "Airflow of the final v0 duct over a cone bed"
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
        picture = _letterbox(source.convert("RGB"))
    canvas = Image.new("RGB", (CANVAS_WIDTH_PX, PICTURE_HEIGHT_PX + BAND_HEIGHT_PX), "white")
    canvas.paste(picture, (0, 0))
    canvas.paste(_caption_band(frame), (0, PICTURE_HEIGHT_PX))
    # one palette per frame: the pictures differ a lot in colour; no dithering keeps the text sharp and the file small
    return canvas.quantize(PALETTE_COLORS, dither=Image.Dither.NONE)


def _animation(frames: tuple[Frame, ...]) -> core.Animation:
    images = [_frame_image(f) for f in frames]
    durations = [FRAME_MS] * (len(images) - 1) + [LAST_FRAME_MS]
    return core.Animation(images, durations)


@core.figure("evolution.design", "evolution/design.gif")
def design() -> core.Animation:
    """Animation, 2.5 s a frame and 5 s on the last, looping: twelve geometry pictures (renders) of the ducts in date
    order, from the stock Pro bracket and Hybrid mount through the first wedge-shaped ducts, the aimed thin-mouth duct and
    the bulge to the final v0 duct. Each frame has a caption band: date, stage, what the picture shows, file name."""
    return _animation(DESIGN_FRAMES)


@core.figure("evolution.airflow", "evolution/airflow.gif")
def airflow() -> core.Animation:
    """Animation, 2.5 s a frame and 5 s on the last, looping: sixteen airflow results (air speed, streamlines) in date
    order, from the stock ducts (with the mount-height sweep) through the first own ducts, the aim studies and the
    bulge to the final v0 duct. Each frame has a caption band: date, stage, what it shows, run conditions, file name."""
    return _animation(AIRFLOW_FRAMES)
