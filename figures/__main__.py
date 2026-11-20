"""Command line of the doc pictures (`mise run figure`, `mise run figure-info`).

figure --list                              names, output paths and one-line descriptions
figure <name>... | --page <page> | --all   draw into docs/images (or into --out <dir>)
figure --stale                             report pictures whose design changed since they were drawn (draws nothing)
figure --check                             the rules of figures/__init__.py, offline (draws nothing)
figure info <png>...                       print the tags of pictures
figure freeze <png> --description TEXT --source TEXT --commit HASH
                                           tag a picture that cannot be redrawn (frozen: yes)"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # under `python -I` neither the cwd nor this folder's parent is on the path

import figures
from figures import core

ONE_LINE = 90  # characters of a description in --list


def _select(args: argparse.Namespace) -> list[core.Entry]:
    registry = core.REGISTRY
    if args.all:
        return list(registry.values())
    if args.page:
        chosen = [e for e in registry.values() if e.page == args.page]
        if not chosen:
            raise SystemExit(f"no figures for page {args.page!r}; pages: {', '.join(figures.PAGES)}")
        return chosen
    unknown = [n for n in args.names if n not in registry]
    if unknown:
        raise SystemExit(f"unknown figure(s) {', '.join(unknown)}; `mise run figure --list` shows the names")
    return [registry[n] for n in args.names]


def _list() -> int:
    for entry in core.REGISTRY.values():
        text = entry.description
        short = text if len(text) <= ONE_LINE else text[: ONE_LINE - 3] + "..."
        print(f"{entry.name:28} {entry.out:36} {short}")
    return 0


def _check() -> int:
    problems = core.check_figures(core.ROOT, core.tracked_markdown(), core.REGISTRY)
    for problem in problems:
        print(problem)
    print(f"figure check: {len(problems)} problem(s)")
    return 1 if problems else 0


def _info(pngs: list[str]) -> int:
    for png in pngs:
        print(png)
        tags = core.read_tags(Path(png))
        for key, value in tags.items():
            print(f"  {key}: {value}")
        if not tags:
            print("  (no tags)")
    return 0


def _freeze(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="figure freeze", description="tag a picture that cannot be redrawn")
    parser.add_argument("png", type=Path)
    parser.add_argument("--description", required=True)
    parser.add_argument(
        "--source", required=True, help="what made the picture, e.g. a script name and the commit it was in"
    )
    parser.add_argument("--commit", required=True, help="the commit the picture was made at")
    args = parser.parse_args(argv)
    core.freeze(args.png, description=args.description, source=args.source, commit=args.commit)
    print(f"froze {args.png}")
    return 0


def main(argv: list[str]) -> int:
    if argv[:1] == ["freeze"]:
        return _freeze(argv[1:])
    if argv[:1] == ["info"]:
        return _info(argv[1:])
    parser = argparse.ArgumentParser(
        prog="figure", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("names", nargs="*", help="figure names (page.picture)")
    parser.add_argument("--page", help="draw every figure of this page")
    parser.add_argument("--all", action="store_true", help="draw every figure")
    parser.add_argument("--out", type=Path, help="draw into this folder instead of docs/images")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--stale", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    figures.load_pages()
    if args.list:
        return _list()
    if args.check:
        return _check()
    if args.stale:
        lines = core.stale_report(core.REGISTRY.values())
        print("\n".join(lines) if lines else "no stale pictures")
        return 1 if lines else 0
    chosen = _select(args)
    if not chosen:
        parser.error("give figure names, --page, --all, --list, --stale or --check")
    for entry in chosen:
        print(core.draw(entry, args.out or core.IMAGES))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
