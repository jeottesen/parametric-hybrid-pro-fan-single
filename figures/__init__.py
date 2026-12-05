"""Pictures of the docs: one small registered function per picture, one module per doc page.

    mise run figure --list            what is registered
    mise run figure --page builder    draw a page's pictures into docs/images
    mise run figure-info <png>        the tags of a picture (what it shows, where it came from)
    mise run figure --check           the rules below, offline (part of `mise run check`)

Rules: only pictures that a doc page links get a function; the module is named after the page; the function's docstring
describes the picture for an agent that cannot see it; every PNG carries tags (`core.save`); a picture that cannot be
redrawn is frozen with tags (`figure freeze`). `figures.core` holds the machinery, `figures.style` the look."""

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# the pictures import the builder, the mesher and the part models, which live in duct/ and sim/ (and run under `python -I`)
for folder in (ROOT, ROOT / "sim", ROOT / "duct"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

PAGES = (
    "builder",
    "glossary",
    "search",
    "findings",
    "evolution",
)  # modules of figures/ that hold figures; a new page is added here


def load_pages() -> None:
    """Import every page module so that its figures are registered"""
    for page in PAGES:
        importlib.import_module(f"figures.{page}")
