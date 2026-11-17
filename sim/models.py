"""Third-party printed parts of the printhead, fetched on demand instead of kept in this repository.

    python3 -I sim/models.py fetch [name ...]      download (and check) the parts into the cache; no name: all of them
    python3 -I sim/models.py status                what is in the cache

The STEP files come from the manual rebuild repository named in `data/models.lock.json`, at the commit pinned there, and are checked against the SHA-256 recorded there. They are
cached next to the results (`<artifact root>/models/<commit>/`), shared by every worktree like the compiled solver binaries. In the source each part has its bounding box on the
origin; `placed_mesh` / `placed_step` put it in the assembly frame of the simulations (rotate about z, then translate, both from the lock), which reproduces the files the
project used to track to within 0.003 mm (the 99th percentile of the distance between the surfaces).

`ensure(name)` fetches on a miss, so a build that needs a part that is not cached downloads it first and carries on; a download that fails, or a file whose checksum does not match,
raises `ModelError` with what to do. Fetching needs the network, so it runs with the host's python3 (the `scripts/py` container has none): the pipeline driver, which runs on the host,
calls `ensure` before it starts its container steps. The parts are licensed CC BY-SA 3.0 by their source (see the lock file); nothing derived from them is committed."""

import hashlib
import json
import os
import shutil
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOCK_PATH = ROOT / "data" / "models.lock.json"
RAW_URL = "https://raw.githubusercontent.com/{repo}/{commit}/{folder}{path}"
TIMEOUT_S = 60
TESSELLATION_TOLERANCE_MM = 0.02
TESSELLATION_ANGLE_RAD = 0.1


class ModelError(RuntimeError):
    """a model file could not be fetched or does not match its checksum"""


def lock() -> dict:
    """the pinned source, and per part: file, checksum and placement"""
    return json.loads(LOCK_PATH.read_text())


def cache_dir() -> Path:
    """the cache folder of the pinned commit, inside the artifact root (shared by every worktree)"""
    sys.path.insert(0, str(ROOT / "duct"))
    from geom import paths

    folder = Path(paths.artifact_root()) / "models" / lock()["commit"]
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _repo_slug(source: str) -> str:
    return source.removeprefix("https://github.com/").removesuffix("/")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def step_path(name: str) -> Path:
    """where the cached source STEP of part `name` is (it may not exist yet)"""
    entry = lock()["files"][name]
    return cache_dir() / Path(entry["path"]).name


def fetch(name: str) -> Path:
    """download part `name` into the cache and check its SHA-256; returns the file"""
    data = lock()
    entry = data["files"][name]
    url = RAW_URL.format(
        repo=_repo_slug(data["source"]), commit=data["commit"], folder=data["folder"], path=entry["path"]
    )
    if not url.startswith("https://"):
        raise ModelError(f"the lock must name an https source, got {url}")
    target = step_path(name)
    try:
        request = urllib.request.urlopen(url, timeout=TIMEOUT_S)  # noqa: S310 - https only, checked above
        with request as response, tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as handle:
            shutil.copyfileobj(response, handle)
            temporary = Path(handle.name)
    except OSError as error:
        raise ModelError(
            f"could not download {url}: {error}. The build needs the part '{name}' of {data['source']}; "
            f"fetch it once with `python3 -I sim/models.py fetch {name}` (`mise run models:fetch`) where the network allows, "
            f"or copy the file to {target}."
        ) from error
    found = _sha256(temporary)
    if found != entry["sha256"]:
        temporary.unlink()
        raise ModelError(
            f"{url} has SHA-256 {found}, the lock expects {entry['sha256']}: the pinned commit changed or the download is damaged"
        )
    os.replace(temporary, target)
    return target


def ensure(name: str) -> Path:
    """the cached STEP of part `name`, fetched first if it is missing or does not match its checksum"""
    target = step_path(name)
    if target.exists() and _sha256(target) == lock()["files"][name]["sha256"]:
        return target
    return fetch(name)


def ensure_all() -> None:
    """every part of the lock is cached and checked (what the pipeline driver calls before it starts its container steps)"""
    for name in lock()["files"]:
        ensure(name)


def placed_step(name: str):
    """the part as a CadQuery shape in the assembly frame of the simulations"""
    import cadquery as cq

    entry = lock()["files"][name]
    shape = cq.importers.importStep(str(ensure(name))).val()
    shape = shape.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), entry["rotate_z_deg"])
    return shape.translate(cq.Vector(*entry["translate"]))


def placed_mesh(name: str):
    """the part as a triangle mesh in the assembly frame, cached next to its STEP"""
    import trimesh

    cached = step_path(name).with_suffix(".assembly.stl")
    if cached.exists() and cached.stat().st_mtime >= step_path(name).stat().st_mtime:
        return trimesh.load(cached)
    vertices, triangles = placed_step(name).tessellate(TESSELLATION_TOLERANCE_MM, TESSELLATION_ANGLE_RAD)
    mesh = trimesh.Trimesh([(v.x, v.y, v.z) for v in vertices], triangles, process=True)
    mesh.export(cached)
    return mesh


def status() -> dict[str, bool]:
    """for every part of the lock: is a checked copy in the cache"""
    return {
        name: step_path(name).exists() and _sha256(step_path(name)) == entry["sha256"]
        for name, entry in lock()["files"].items()
    }


def main(argv: list[str]) -> int:
    command = argv[0] if argv else "status"
    if command == "status":
        for name, present in status().items():
            print(f"{name:22s} {'cached' if present else 'not cached'}")
        return 0
    if command == "fetch":
        for name in argv[1:] or list(lock()["files"]):
            print(f"{name}: {ensure(name)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
