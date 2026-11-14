"""Extract-method with rope: the parameters and return values of the new function are worked out by rope, not by hand.

    mise run refactor:extract <file> <first line> <last line> <new name> [--apply]

Lines are 1-based, inclusive, whole statements. Without --apply the diff is printed. The result is a plain mechanical extraction: rename the parameters, fold long parameter lists into a dataclass and run `mise run fmt` afterwards; the characterization tests (tests/test_sections_golden.py) say whether behavior moved.
"""

import argparse
import difflib
import sys

from rope.base.project import Project
from rope.refactor.extract import ExtractMethod


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file")
    parser.add_argument("first", type=int)
    parser.add_argument("last", type=int)
    parser.add_argument("name")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    project = Project(".", ropefolder=None)
    resource = project.get_resource(args.file)
    text = resource.read()
    lines = text.splitlines(keepends=True)
    first_line = lines[args.first - 1]
    # rope wants the offset of the statement's first character (not the line start) and the last character before the newline
    start = sum(len(line) for line in lines[: args.first - 1]) + len(first_line) - len(first_line.lstrip())
    end = sum(len(line) for line in lines[: args.last]) - 1
    changes = ExtractMethod(project, resource, start, end).get_changes(args.name, similar=False)
    if args.apply:
        project.do(changes)
        print("applied")
    else:
        new_text = changes.changes[0].new_contents
        sys.stdout.writelines(
            difflib.unified_diff(text.splitlines(True), new_text.splitlines(True), "before", "after", n=2)
        )
    project.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
