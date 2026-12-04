"""The machinery behind the doc pictures: a registry of figure functions, a PNG writer that stamps tags, and the checks.

A figure function is registered with `@figure(name, out)`, takes no arguments, and returns a matplotlib Figure. Its
docstring is the picture's description for agents. Inputs (designs, data files) are loaded through `use_design` and
`use_file` so that the tags of the PNG say what it was drawn from."""

import datetime
import functools
import hashlib
import inspect
import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import unquote

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from figures import style

ROOT = Path(__file__).resolve().parent.parent
IMAGES = ROOT / "docs" / "images"
IMAGE_SUFFIXES = (".png", ".gif")  # pictures a doc may link; a GIF carries its tags as JSON in the comment extension
REQUIRED_TAGS = ("figure", "source", "commit", "date", "description", "inputs", "frozen")
COMMIT_ENV = "FIGURE_COMMIT"  # set by the mise task: the python container has no git
MARKDOWN_ENV = "FIGURE_TRACKED_MD"  # newline-separated tracked .md paths, set by the mise task for the same reason
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)|(?:src|href)=[\"']([^\"']+)[\"']")


@dataclass(frozen=True)
class Animation:
    """What a `.gif` figure function returns: the frames (RGB images) and how long each is shown"""

    frames: list[Image.Image]
    durations_ms: list[int]


@dataclass(frozen=True)
class Entry:
    """A registered figure"""

    name: str
    out: str
    func: Callable[[], Figure | Animation]
    description: str
    source: str

    @property
    def page(self) -> str:
        return self.name.split(".")[0]


@dataclass
class Inputs:
    """What one drawing read: designs with their identity, and data files"""

    designs: dict[str, dict[str, Any]] = field(default_factory=dict)
    files: list[str] = field(default_factory=list)

    def as_json(self) -> str:
        return json.dumps({"designs": self.designs, "files": sorted(set(self.files))}, sort_keys=True)


REGISTRY: dict[str, Entry] = {}
_current = Inputs()


def figure(name: str, out: str) -> Callable[[Callable[[], Figure | Animation]], Callable[[], Figure | Animation]]:
    """Register a figure function as `name` ("page.picture") that writes `out` (path under docs/images, .png or .gif)

    A `.png` function returns a matplotlib Figure, a `.gif` function returns an `Animation`."""

    def register(func: Callable[[], Figure | Animation]) -> Callable[[], Figure | Animation]:
        if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", name):
            raise ValueError(f"figure name {name!r} must look like 'page.picture'")
        if not out.endswith(IMAGE_SUFFIXES):
            raise ValueError(f"figure {name}: out {out!r} must end in .png or .gif")
        if name in REGISTRY:
            raise ValueError(f"figure {name} is registered twice")
        doc = inspect.getdoc(func)
        if not doc:
            raise ValueError(
                f"figure {name}: write a docstring that describes the picture for a reader who cannot see it"
            )
        REGISTRY[name] = Entry(name, out, func, " ".join(doc.split()), f"{func.__module__}:{func.__name__}")
        return func

    return register


def use_design(name: str) -> dict[str, Any]:
    """The resolved spec of design `name` (duct/params/<name>.json), recorded as an input of the picture being drawn"""
    import base_v2_cq as builder
    from geom import spec as spec_module

    spec = builder.load_resolved(str(ROOT / "duct" / "params" / f"{name}.json"))
    _current.designs[name] = {"design_id": spec_module.design_id(spec), "builder_rev": spec_module.BUILDER_REV}
    return spec


def use_file(path: str | Path) -> Path:
    """`path` (absolute, or relative to the repo), recorded as an input of the picture being drawn; it must exist"""
    full = Path(path) if Path(path).is_absolute() else ROOT / path
    if not full.exists():
        raise FileNotFoundError(
            f"{path} is missing: see the figure function's docstring or data/NOTES.md for how to make it"
        )
    _current.files.append(os.path.relpath(full, ROOT) if full.is_relative_to(ROOT) else str(full))
    return full


@functools.cache
def git_commit() -> str:
    """Short hash of HEAD, plus "-dirty" when anything outside docs/images changed (the pictures themselves do not count)"""
    if COMMIT_ENV in os.environ:
        return os.environ[COMMIT_ENV]
    git = shutil.which("git")
    if git is None:
        return "unknown"
    head = _git(git, "rev-parse", "--short", "HEAD")
    changes = _git(git, "status", "--porcelain", "--", ".", ":!docs/images")
    return f"{head}-dirty" if changes else head


def _git(git: str, *args: str) -> str:
    result = subprocess.run([git, *args], cwd=ROOT, capture_output=True, text=True, check=False)  # noqa: S603 - fixed arguments
    return result.stdout.strip()


def _now() -> str:
    return datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")


def _tags(name: str, description: str, inputs: Inputs, source: str) -> dict[str, str]:
    return {
        "figure": name,
        "source": source,
        "commit": git_commit(),
        "date": _now(),
        "description": description,
        "inputs": inputs.as_json(),
        "frozen": "no",
    }


def save(fig: Figure, out: Path, *, name: str, description: str, inputs: Inputs, source: str = "") -> Path:
    """Write `fig` to the PNG `out` with the tags `REQUIRED_TAGS` (frozen "no") and return the path"""
    tags = _tags(name, description, inputs, source)
    out.parent.mkdir(parents=True, exist_ok=True)
    FigureCanvasAgg(fig)
    # Software=None: matplotlib would add its version string, a tag that tells an agent nothing
    fig.savefig(out, dpi=style.DPI, facecolor="white", bbox_inches="tight", metadata={"Software": None, **tags})
    return out


def save_animation(
    animation: Animation, out: Path, *, name: str, description: str, inputs: Inputs, source: str = ""
) -> Path:
    """Write `animation` as a GIF that loops forever, with the tags `REQUIRED_TAGS` as JSON in its comment"""
    tags = _tags(name, description, inputs, source)
    out.parent.mkdir(parents=True, exist_ok=True)
    first, *rest = animation.frames
    first.save(
        out,
        save_all=True,
        append_images=rest,
        duration=animation.durations_ms,
        loop=0,
        optimize=True,
        comment=json.dumps(tags, sort_keys=True).encode(),
    )
    return out


def read_tags(png: Path) -> dict[str, str]:
    """The tags of a PNG (its text chunks) or of a GIF (JSON in its comment); empty when it has none"""
    with Image.open(png) as image:
        if image.format == "GIF":
            comment = image.info.get("comment", b"")
            return json.loads(comment) if comment.startswith(b"{") else {}
        return dict(getattr(image, "text", {}))


def draw(entry: Entry, out_dir: Path = IMAGES) -> Path:
    """Run one registered figure function and save its picture under `out_dir` at the registered path"""
    global _current
    _current = Inputs()
    result = entry.func()
    out = out_dir / entry.out
    tags = {"name": entry.name, "description": entry.description, "inputs": _current, "source": entry.source}
    if isinstance(result, Animation):
        return save_animation(result, out, **tags)
    return save(result, out, **tags)


def freeze(png: Path, *, description: str, source: str, commit: str) -> None:
    """Add tags to a picture that cannot be redrawn (`frozen: yes`); the pixels are written back unchanged"""
    with Image.open(png) as image:
        image.load()
        info = PngInfo()
        kept = {k: v for k, v in getattr(image, "text", {}).items() if k not in REQUIRED_TAGS}
        for key, value in kept.items():
            info.add_text(key, value)
        tags = {
            "figure": _relative_to_images(png),
            "source": source,
            "commit": commit,
            "date": _now(),
            "description": description,
            "inputs": json.dumps({"designs": {}, "files": []}),
            "frozen": "yes",
        }
        for key, value in tags.items():
            info.add_text(key, value)
        image.save(png, pnginfo=info, dpi=image.info.get("dpi"))


def _relative_to_images(png: Path) -> str:
    resolved = png.resolve()
    return str(resolved.relative_to(IMAGES)) if resolved.is_relative_to(IMAGES) else png.name


def pixel_digest(png: Path) -> str:
    """Hash of the decoded pixels, to show that tagging changed none"""
    with Image.open(png) as image:
        return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def stale_report(entries: Iterable[Entry], image_dir: Path = IMAGES) -> list[str]:
    """For each figure whose PNG exists: a line when a design it was drawn from has a new id or builder revision"""
    lines = []
    for entry in entries:
        png = image_dir / entry.out
        if not png.exists():
            lines.append(f"{entry.name}: not drawn yet ({entry.out} is missing)")
            continue
        lines.extend(_stale_lines(entry, read_tags(png)))
    return lines


def _stale_lines(entry: Entry, tags: dict[str, str]) -> list[str]:
    from geom import spec as spec_module

    drawn = json.loads(tags.get("inputs", "{}")).get("designs", {})
    lines = []
    for design, stamp in drawn.items():
        now = {"design_id": spec_module.design_id(_load_spec(design)), "builder_rev": spec_module.BUILDER_REV}
        if now != stamp:
            lines.append(f"{entry.name}: drawn for {design} {stamp}, the design is now {now}: redraw it")
    return lines


def _load_spec(design: str) -> dict[str, Any]:
    import base_v2_cq as builder

    return builder.load_resolved(str(ROOT / "duct" / "params" / f"{design}.json"))


def tracked_markdown(root: Path = ROOT) -> list[Path]:
    """Tracked .md files: from `FIGURE_TRACKED_MD` (the mise task sets it) or from `git ls-files`"""
    if MARKDOWN_ENV in os.environ:
        names = os.environ[MARKDOWN_ENV].split("\n")
    else:
        git = shutil.which("git")
        if git is None:
            raise RuntimeError(f"no git and {MARKDOWN_ENV} is not set: cannot tell which .md files are tracked")
        names = _git(git, "ls-files", "*.md").split("\n")
    return [root / name for name in names if name]


def linked_images(md_files: Iterable[Path]) -> dict[Path, list[Path]]:
    """Every .png or .gif a markdown file links, resolved against the file's folder: {png path: [md files that link it]}"""
    links: dict[Path, list[Path]] = {}
    for md in md_files:
        if not md.exists():
            continue
        for match in LINK.finditer(md.read_text(encoding="utf-8")):
            target = unquote((match.group(1) or match.group(2)).split("#")[0])
            if target.lower().endswith(IMAGE_SUFFIXES) and "://" not in target:
                links.setdefault(Path(os.path.normpath(md.parent / target)), []).append(md)
    return links


def check_figures(root: Path, md_files: list[Path], registry: dict[str, Entry]) -> list[str]:
    """The rules of figures/__init__.py as a list of problems (empty when all hold); draws nothing"""
    links = linked_images(md_files)
    images = root / "docs" / "images"
    problems = _unlinked_pngs(images, links, root)
    problems += _untagged_pngs(links, root)
    for entry in registry.values():
        png = Path(os.path.normpath(images / entry.out))
        if png not in links:
            problems.append(f"delete figures.{entry.name}: no doc links its picture ({png.relative_to(root)})")
        if not png.exists():
            problems.append(f"{entry.name}: {png.relative_to(root)} does not exist: run `mise run figure {entry.name}`")
    return problems


def _unlinked_pngs(images: Path, links: dict[Path, list[Path]], root: Path) -> list[str]:
    on_disk = sorted(p for p in images.rglob("*") if p.suffix in IMAGE_SUFFIXES) if images.exists() else []
    return [
        f"{p.relative_to(root)}: no .md links this picture: link it or delete the file"
        for p in on_disk
        if p not in links
    ]


def _untagged_pngs(links: dict[Path, list[Path]], root: Path) -> list[str]:
    problems = []
    for png, linkers in sorted(links.items()):
        in_archive = all(md.relative_to(root).parts[0] == "archive" for md in linkers)
        if in_archive or not png.exists():
            continue
        missing = [tag for tag in REQUIRED_TAGS if tag not in read_tags(png)]
        if missing:
            where = png.relative_to(root)
            problems.append(
                f"{where}: no tags ({', '.join(missing)}): register a figure function for it (figures/<page>.py) "
                f"or `mise run figure freeze {where} --description ... --source ... --commit ...`"
            )
    return problems
