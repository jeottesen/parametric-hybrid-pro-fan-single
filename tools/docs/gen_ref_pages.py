"""Generate one mkdocstrings reference page per module of duct/ and sim/ (run by mkdocs-gen-files while building the docs)."""

from pathlib import Path

import mkdocs_gen_files

SOURCE_FOLDERS = ("duct", "sim")
SKIPPED_PARTS = {"__pycache__", "history", "out"}  # frozen history and per-design outputs are not documented


def module_pages(root: Path) -> list[tuple[Path, str]]:
    """The (page path, import name) of every documented module under `root`; folders are looked up as source roots, so `duct/geom/spec.py` is `geom.spec`."""
    pages: list[tuple[Path, str]] = []
    for folder in SOURCE_FOLDERS:
        for path in sorted((root / folder).rglob("*.py")):
            relative = path.relative_to(root / folder)
            if SKIPPED_PARTS & set(relative.parts):
                continue
            parts = relative.with_suffix("").parts
            if parts[-1] == "__init__":  # a package: its page is the folder's index
                parts = parts[:-1]
                if not parts:
                    continue
                target = Path("reference") / folder / Path(*parts) / "index.md"
            else:
                target = Path("reference") / folder / relative.with_suffix(".md")
            pages.append((target, ".".join(parts)))
    return pages


def main() -> None:
    for page, name in module_pages(Path()):
        with mkdocs_gen_files.open(page, "w") as out:
            out.write(f"# {name}\n\n::: {name}\n")


if __name__ in {"__main__", "<run_path>"}:  # mkdocs-gen-files executes this file with run_path
    main()
