"""One design through the pipeline, as Python: the stages of duct/quick_v2.sh as functions (`prepare`, `post`), plus a batch solver for many designs in one GPU container.

usage (from the repo root, with the HOST's python3, not scripts/py: the solver step needs podman, which the scripts/py container does not have; every stage still runs through scripts/py):
  python3 -I duct/pipeline.py prepare <name> ... [options]   geometry stages, base grids, fluid domain, duct-volume guard
  python3 -I duct/pipeline.py post <name> ...  [options]     metrics, score, manifest and clean-up of a finished solver run
  python3 -I duct/pipeline.py run <name> [options]           prepare, the solver (mise run gpu:run / cpu:run) and post, like quick_v2.sh
options: --artifact-root DIR  --scenario flat|cone  --phys-t S  --fan-model 1|2  --platform cpu|gpu  --cores 0,1  --threads 2  --nu 3e-4
         --dx MM (finer grids, with --stage-mem MB  --solver-mem 4000m  --solver-time S)

quick_v2.sh stays as the reference and still does what this does not yet: cropped windows (CROP), mount heights (SLOT_MM) and a non-default
cone. Those options are refused here rather than half done. The solver batch (`start_solver_batch`) is for overnight comparisons: it runs the solves of
many prepared runs one after another in one detached container, so a watcher can post-process them when it ends (the 2-hour limit of a tool call does not apply).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, replace
from pathlib import Path
from types import ModuleType
from typing import IO

ROOT = Path(__file__).resolve().parent.parent
PY = os.environ.get(
    "PIPELINE_PY", str(ROOT / "scripts" / "py")
)  # the interpreter launcher; replaced by a stub in the tests
STOCK_DESIGN = "stock_owner7_s0"


def base_stl() -> str:
    """where the cached base of the fan mount is (built by the `base` stage, `sim/mount_base.py`); the host python can compute the name without numpy"""
    sys.path.insert(0, str(ROOT / "sim"))
    import mount_base

    return str(mount_base.path())


DUCT_VOLUME_TOLERANCE = 0.02  # the fluid domain must hold the duct's volume within 2 % (the guard against a duct lost in the STL round trip)
FLUID_TIME_S = 900
POST_TIME_S = 600
WORKSPACE = Path(os.environ.get("PY_MOUNT", "/home/claude/workspace"))
PODMAN = (
    shutil.which("podman") or "podman"
)  # resolved once: a bare executable name in a command list is flagged by ruff


def launch(
    command: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    sink: IO[bytes] | None = None,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    """subprocess.run for the repo's own launchers and podman; the exit code is the caller's to read. `sink` takes stdout and stderr together."""
    return subprocess.run(  # noqa: S603 - argument lists built from fixed words and repo paths
        command,
        cwd=cwd,
        env=env,
        stdout=sink,
        stderr=subprocess.STDOUT if sink else None,
        capture_output=capture,
        text=True,
        check=False,
    )


class StageFailedError(Exception):
    """A stage returned an error; the message is the line quick_v2.sh would have logged."""


@dataclass(frozen=True)
class Options:
    scenario: str = "cone"
    phys_t: float = 0.036
    fan_model: int = 2
    platform: str = "cpu"
    precision: str = "double"
    cores: str = "0,1"
    threads: int = 2
    nu: str = "3e-4"
    dx: str = "0.5"
    cone_tag: str = "cone12"
    lattice_u: str = "0.06"
    bed_drop: str = "12"
    cone_slope: str = "45"
    cone_top_r: str = "2.5"
    stage_mem_mb: int = (
        3000  # memory of the stage containers (grid builds, fluid domain, post-processing); a finer grid needs more
    )
    solver_mem: str = "2500m"
    solver_time: int = 3600

    @property
    def time_scale(self) -> float:
        """how much longer than at 0.5 mm the stages of a finer grid take (cells grow with 1 / dx cubed)"""
        return max(1.0, (0.5 / float(self.dx)) ** 3)

    def environment(self) -> dict[str, str]:
        """The variables the stage scripts and duct/geom/paths.py read."""
        return {
            "SCENARIO": self.scenario,
            "PHYS_T": str(self.phys_t),
            "FAN_MODEL": str(self.fan_model),
            "SOLVER_PLATFORM": self.platform,
            "SOLVER_PRECISION": self.precision,
            "GPU": "1" if self.platform == "gpu" else "",
            "DX": self.dx,
            "CONE_TAG": self.cone_tag,
        }


def apply_environment(options: Options, artifact_root: str | None) -> None:
    """Set the process environment before duct/geom/paths.py is imported: it reads the artifact root, fan model and platform once."""
    if artifact_root:
        os.environ["ARTIFACT_ROOT"] = os.path.abspath(artifact_root)
    for key, value in options.environment().items():
        if value:
            os.environ[key] = value
        else:
            os.environ.pop(key, None)
    os.environ.setdefault("MPLCONFIGDIR", os.path.join(os.environ.get("TMPDIR", tempfile.gettempdir()), "mpl"))


def _paths() -> ModuleType:
    """duct/geom/paths.py, imported late (after apply_environment)."""
    sys.path.insert(0, str(ROOT / "duct"))
    from geom import paths

    return paths


@dataclass(frozen=True)
class Run:
    """Everything one design's run needs: its design directory, run directory and base grid."""

    name: str
    options: Options
    design_dir: Path
    run_dir: Path
    base: Path

    @property
    def summary(self) -> Path:
        return self.design_dir / f"summary_{self.options.scenario}.txt"

    @property
    def solver_dir(self) -> Path:
        return self.run_dir / "solver"

    def stage_limits(self) -> StageLimits:
        """The default limits of a stage of this run: its cores and threads."""
        return StageLimits(mem_mb=self.options.stage_mem_mb, cpus=self.options.cores, threads=self.options.threads)

    def single_thread(self) -> StageLimits:
        """Limits for the stages that run single-threaded (grid builds, post-processing)."""
        return replace(self.stage_limits(), threads=None)

    def log(self, line: str) -> None:
        print(line, flush=True)
        with open(self.summary, "a") as out:
            out.write(line + "\n")


def reject_unsupported(options: Options) -> None:
    if options.scenario not in ("cone", "flat"):
        raise ValueError(f"scenario must be cone or flat, not {options.scenario!r}")
    if os.environ.get("CROP") or os.environ.get("SLOT_MM", "0") not in ("", "0"):
        raise NotImplementedError("CROP and SLOT_MM are not supported here yet: use duct/quick_v2.sh")


@dataclass(frozen=True)
class StageLimits:
    """What one stage may use: memory, wall time, cores, and the thread count (None leaves the stage single-threaded by default)."""

    mem_mb: int = 2500
    time_s: int = 300
    cpus: str = "0,1"
    threads: int | None = None

    def environment(self) -> dict[str, str]:
        """The PY_* variables `scripts/py` reads."""
        limits = {"PY_MEM": f"{self.mem_mb}m", "PY_TIME": str(self.time_s), "PY_CPUS": self.cpus}
        if self.threads:
            limits["PY_THREADS"] = str(self.threads)
        return limits


def stage_command(
    args: list[str], limits: StageLimits, env: dict[str, str] | None = None
) -> tuple[list[str], dict[str, str]]:
    """The command line and environment of one stage: `scripts/py -I <args>` with its limits in PY_*; the caller's variables and `env` go along."""
    return [PY, "-I", *args], {**os.environ, **(env or {}), **limits.environment()}


def run_stage(
    run: Run,
    what: str,
    args: list[str],
    *,
    limits: StageLimits | None = None,
    env: dict[str, str] | None = None,
) -> Path:
    """Run one stage, its output in <design or run dir>/<what>.log; a failure is logged like quick_v2.sh does and raises StageFailedError."""
    command, environment = stage_command(args, limits or run.stage_limits(), env)
    log_path = run.design_dir / f"{what}.log"
    with open(log_path, "wb") as sink:
        result = launch(command, cwd=ROOT, env=environment, sink=sink)
    if result.returncode != 0:
        lines = log_path.read_text(errors="replace").strip().splitlines()
        message = f"FAILED at {what} (see {log_path}): {lines[-1] if lines else ''}"
        run.log(message)
        raise StageFailedError(message)
    return log_path


def first_line(path: Path, needle: str) -> str:
    """The first line of a log that contains `needle` (quick_v2.sh printed these into the summary), or an empty string."""
    for line in path.read_text(errors="replace").splitlines():
        if needle in line:
            return line
    return ""


def fit_violations(fit_json: Path) -> list[str]:
    with open(fit_json) as handle:
        return list(json.load(handle)["violations"])


def check_fit(run: Run, fit_json: Path) -> None:
    """Stop on the fit verdicts quick_v2.sh stops on: tip clearance, a clash with another part, clearance to the heater block."""
    violations = fit_violations(fit_json)
    if "LOW" in violations:
        message = "STOPPED: duct lowest point is under the tip-clearance limit (duct/geom/limits.py)"
    elif any(v.startswith("CLASH") for v in violations):
        message = f"STOPPED: clash with another part ({' '.join(violations)})"
    elif "CLEARANCE" in violations:
        message = "STOPPED: clearance to the heater block is below the 3.0 mm limit"
    else:
        return
    run.log(message)
    raise StageFailedError(message)


def make_run(name: str, options: Options) -> Run:
    """The directories of a design's run (created); the base grid path depends on the scenario."""
    paths = _paths()
    design_dir = Path(paths.design_dir(name))
    run_dir = Path(paths.run_dir(name, options.scenario, options.phys_t, create=True))
    base_dir = Path(paths.BASE_DIR)
    stock = f"{STOCK_DESIGN}_{options.dx}_g0.3"
    base = base_dir / (f"{STOCK_DESIGN}_{options.cone_tag}_{options.dx}" if options.scenario == "cone" else stock)
    return Run(name, options, design_dir, run_dir, base)


def geometry_stages(run: Run) -> None:
    """check, mesh, boolean, fit and overhang: the first half of quick_v2.sh (reads duct/params/<name>.json)."""
    name, d = run.name, run.design_dir
    params = ROOT / "duct" / "params" / f"{name}.json"
    if '"builder": "base_v2"' not in params.read_text():
        raise NotImplementedError("only builder base_v2 designs: use duct/quick_stock.sh for the frozen designs")
    run.summary.write_text("")
    run_stage(run, "base", ["sim/mount_base.py", "ensure"])  # the fan mount's base, fetched and cut once, cached
    log = run_stage(run, "check", ["duct/check_v2.py", name])
    run.log(f"check: {first_line(log, name)[:260]}")
    cadquery_mesh = bool(os.environ.get("USE_CQ")) or '"smooth_loft": true' in params.read_text()
    run_stage(
        run,
        "mesh",
        ["duct/base_v2_cq.py", f"duct/params/{name}.json"] if cadquery_mesh else ["duct/mesh_build.py", name],
    )
    log = run_stage(run, "bool", ["duct/build_stock_like.py", name, "--dir", str(d)])
    run.log(
        "build: "
        + " ".join(
            line for line in log.read_text(errors="replace").splitlines() if "duct:" in line or "base+duct" in line
        )
    )
    log = run_stage(
        run,
        "fit",
        ["duct/check_duct.py", str(d / "duct.stl")],
        env={"FIT_JSON": str(d / "fit.json"), "DESIGN": STOCK_DESIGN, "BASE": base_stl()},
    )
    run.log(f"fit: {first_line(log, 'clearance')}")
    check_fit(run, d / "fit.json")
    log = run_stage(
        run,
        "overhang",
        [
            "duct/overhang_check.py",
            name,
            "--print",
            str(d / "print.stl"),
            "--air",
            str(d / "parts/air.stl"),
            "--json",
            str(d / "overhang.json"),
        ],
    )
    run.log("overhang: " + log.read_text(errors="replace").strip().splitlines()[-2][:260])


def build_inputs(run: Run) -> None:
    """The base grids (in the artifact root, rebuilt from data/ in seconds); a failure stops the run."""
    o = run.options
    stock = run.base.parent / f"{STOCK_DESIGN}_{o.dx}_g0.3"
    if not stock.with_suffix(".npz").exists():
        run_stage(run, "inputs", ["sim/build_scene.py", STOCK_DESIGN, o.dx, "0.3"], limits=run.single_thread())
    if o.scenario == "cone" and not run.base.with_suffix(".npz").exists():
        run_stage(
            run,
            "inputs",
            [
                "openlb_case/stock_stl/make_cone_base.py",
                STOCK_DESIGN,
                o.bed_drop,
                o.cone_slope,
                o.cone_top_r,
                o.cone_tag,
            ],
            limits=run.single_thread(),
        )


def volume_after(log: Path, marker: str) -> int:
    """The duct volume (mm3) a log reports on the line with `marker`, or 0."""
    match = re.search(r"volume (\d+)", first_line(log, marker))
    return int(match.group(1)) if match else 0


def fluid_stage(run: Run) -> None:
    """The fluid domain and the guard that the duct is in it (the duct was silently lost from the CFD geometry three times)."""
    o, d, r = run.options, run.design_dir, run.run_dir
    log = run_stage(
        run,
        "fluid",
        ["openlb_case/stock_stl/build_fluid_stl.py", str(r / "fluid"), "housing", STOCK_DESIGN],
        limits=replace(run.stage_limits(), time_s=int(FLUID_TIME_S * o.time_scale)),
        env={"SCENARIO": o.scenario, "DUCT_STL": str(d / "print.stl")},
    )
    shutil.copy(log, r / "fluid.log")
    in_fluid = volume_after(log, "param_duct")
    fused = volume_after(d / "bool.log", "base+duct")
    if not (fused > 0 and (1 - DUCT_VOLUME_TOLERANCE) * fused < in_fluid < (1 + DUCT_VOLUME_TOLERANCE) * fused):
        message = f"FAILED at fluid: the duct lost volume in the fluid-domain build (param_duct {in_fluid} mm3 vs fused {fused} mm3)"
        run.log(message)
        raise StageFailedError(message)
    run.log(f"fluid domain built, duct volume in it matches ({in_fluid} vs {fused} mm3)")


def fix_exit_distance(name: str, options: Options) -> None:
    """a spec with exit.place gets its exit.y solved and written before anything is filed under its design id (the id includes y); a spec with exit.y is left alone"""
    command, environment = stage_command(["duct/place_exit.py", name], StageLimits(cpus=options.cores))
    result = launch(command, cwd=ROOT, env=environment, capture=True)
    if result.returncode != 0:
        raise StageFailedError(f"FAILED at place: {result.stdout.strip()[-200:]}{result.stderr.strip()[-200:]}")


def prepare(name: str, options: Options) -> Run:
    """Everything before the solver for one design; returns the run (raises StageFailedError with the reason)."""
    reject_unsupported(options)
    fix_exit_distance(name, options)
    run = make_run(name, options)
    geometry_stages(run)
    build_inputs(run)
    fluid_stage(run)
    return run


def solver_environment(options: Options) -> dict[str, str]:
    """The variables the solver case reads (the same values quick_v2.sh passes)."""
    return {
        "FAN_QMAX_LS": "1.65",
        "FAN_PMAX_PA": "82",
        "FAN_EXP": "2",
        "LATTICE_U": options.lattice_u,
        "FAN_MODEL": str(options.fan_model),
    }


def solver_args(run: Run) -> list[str]:
    return [
        "--GEOM_DIR",
        str(run.run_dir / "fluid"),
        "--MAX_PHYS_T",
        str(run.options.phys_t),
        "--PHYS_CHAR_VISCOSITY",
        run.options.nu,
    ]


def solve_one(run: Run) -> None:
    """The solver for one run through the mise tasks (gpu:run or cpu:run), as quick_v2.sh does."""
    o = run.options
    if not shutil.which("podman"):
        message = "FAILED at sim: no podman here (the solver runs in containers): run the driver with the host's python3, not through scripts/py"
        run.log(message)
        raise StageFailedError(message)
    for previous in run.run_dir.glob(
        "res.metrics_v2*.json"
    ):  # a failed re-run must not leave the old metrics where the score reads them
        previous.rename(previous.with_name("prev." + previous.name))
    shutil.rmtree(run.solver_dir, ignore_errors=True)
    (run.solver_dir / "tmp").mkdir(parents=True)
    if o.platform == "gpu":
        task, case = "mise-tasks/gpu/run", "stock_fan_gpu"
    else:
        task, case = "mise-tasks/cpu/run", "stock_fan"
        shutil.copy(ROOT / "openlb_case/stock_fan/stock_fan", run.solver_dir)
    env = {
        **os.environ,
        **solver_environment(o),
        "MEM": o.solver_mem,
        "TIME": str(o.solver_time),
        "CPUS": o.cores,
        "THREADS": str(o.threads),
    }
    result = launch([str(ROOT / task), case, str(run.solver_dir), "--", *solver_args(run)], cwd=ROOT, env=env)
    if result.returncode != 0:
        status = run.solver_dir / "status.txt"
        message = f"FAILED at sim: {status.read_text().strip() if status.exists() else 'see ' + str(run.solver_dir / 'run.log')}"
        run.log(message)
        raise StageFailedError(message)


def post(name: str, options: Options) -> Run:
    """Metrics, score and manifest of a finished solver run, then the scratch is deleted (the grid res_res.npz stays)."""
    reject_unsupported(options)
    run = make_run(name, options)
    o, d, r, solver = options, run.design_dir, run.run_dir, run.solver_dir
    out_base = r / "res"
    post_limits = replace(run.single_thread(), time_s=int(POST_TIME_S * o.time_scale))
    run_stage(
        run, "post", ["openlb_case/stock/postprocess.py", str(solver), str(run.base), str(out_base)], limits=post_limits,
        env={"SOLID_FROM_VTK": "1"},
    )  # fmt: skip
    run_stage(
        run, "stray_solid", ["duct/check_stray_solid.py", str(r / "res_res.npz")], limits=post_limits
    )  # STRAY_SOLID: a defective run stops here
    shift = "0,0.00000,0.00000"
    log = run_stage(
        run, "post3",
        ["sim/post_v2.py", str(out_base), "--fan", str(solver / "fan_state.txt"), "--design-id", d.name, "--duct-mesh", str(d / "duct_mesh.npz"),
         "--air-mesh", str(d / "parts/air_mesh.npz"), "--spec", str(d / "spec.json"), "--nu", o.nu, "--fan-model", str(o.fan_model),
         "--platform", o.platform, "--precision", o.precision, "--shift", shift],
        limits=post_limits,
    )  # fmt: skip
    shutil.copy(log, r / "post3.log")
    shutil.copy(d / "post.log", r / "post.log")
    for line in log.read_text(errors="replace").splitlines():
        if "INVALID RESULT" in line:
            run.log(line)
    run.log("metrics: " + log.read_text(errors="replace").splitlines()[0][:300])
    for script in ("duct/score_v2.py", "duct/manifest.py"):
        run.log(launch([PY, "-I", script, name, o.scenario], cwd=ROOT, capture=True).stdout.strip())
    launch([PY, "-I", "duct/geom/paths.py", "run-json", name, o.scenario], cwd=ROOT, capture=True)
    if (r / "res.metrics_v2.json").exists() and not os.environ.get("KEEP_SCRATCH"):
        for scratch in (r / "fluid", solver / "tmp", solver / "stock_fan", solver / "libolbcuda.so"):
            shutil.rmtree(scratch, ignore_errors=True) if scratch.is_dir() else scratch.unlink(missing_ok=True)
    return run


@dataclass(frozen=True)
class SolveEntry:
    """One solve of a batch: where it runs, its fluid domain and the folder with the binary (stock_fan and libolbcuda.so) to use."""

    solver_dir: Path
    fluid_dir: Path
    binary_dir: Path
    phys_t: float
    nu: str = "3e-4"


def solver_loop_script(entries: list[SolveEntry], options: Options, time_limit_s: int = 3600) -> str:
    """The bash that runs inside the GPU container: each entry's solver in turn, its output in run.log and its exit code in status.txt."""
    lines = ["set -u"]
    lines += [f"export {key}={value}" for key, value in solver_environment(options).items()]
    for entry in entries:
        lines += [
            f"cd '{entry.solver_dir}' || continue",
            f"cp '{entry.binary_dir}/stock_fan' '{entry.binary_dir}/libolbcuda.so' .",
            "mkdir -p tmp",
            f"timeout {time_limit_s} ./stock_fan --GEOM_DIR '{entry.fluid_dir}' --MAX_PHYS_T {entry.phys_t} --PHYS_CHAR_VISCOSITY {entry.nu} > run.log 2>&1",
            'echo "exit=$?" > status.txt',
        ]
    return "\n".join(lines) + "\n"


def gpu_container_busy() -> str | None:
    """The name of a running container that has the GPU device, or None (one GPU job at a time)."""
    ids = launch([PODMAN, "ps", "-q"], capture=True).stdout.split()
    for container in ids:
        inspect = [
            PODMAN,
            "inspect",
            container,
            "--format",
            "{{range .HostConfig.Devices}}{{.PathOnHost}} {{end}}|{{.Name}}",
        ]
        info = launch(inspect, capture=True).stdout
        devices, _, name = info.partition("|")
        if "nvidia" in devices:
            return name.strip()
    return None


@dataclass(frozen=True)
class BatchJob:
    """The detached container of a solver batch: image, name, the script it runs, and its core and memory limits."""

    image: str
    job: str
    script_path: Path
    cpus: str = "2,3"
    memory: str = "2500m"


def start_solver_batch(entries: list[SolveEntry], options: Options, batch: BatchJob) -> None:
    """Start the batch solver as the detached container `batch.job` (wait for it with `podman wait <job>`)."""
    image, job, script_path, cpus, memory = batch.image, batch.job, batch.script_path, batch.cpus, batch.memory
    busy = gpu_container_busy()
    if busy:
        raise RuntimeError(f"another container is using the GPU: {busy}")
    script_path.write_text(solver_loop_script(entries, options))
    command = [
        PODMAN, "run", "-d", "--name", job, "--userns=keep-id", "--device", "nvidia.com/gpu=all", "--security-opt=label=disable", "--network=none",
        "--entrypoint=", f"--memory={memory}", f"--memory-swap={memory}", f"--cpuset-cpus={cpus}", "-v", f"{WORKSPACE}:{WORKSPACE}",
        "-w", str(script_path.parent), "-e", "LD_LIBRARY_PATH=.:/opt/env/.pixi/envs/gpu/lib", image, "bash", str(script_path),
    ]  # fmt: skip
    started = launch(command, capture=True)
    if started.returncode != 0:
        raise RuntimeError(f"podman run failed for {job}: {started.stderr.strip()}")


def parse_options(args: argparse.Namespace) -> Options:
    return Options(
        scenario=args.scenario,
        phys_t=args.phys_t,
        fan_model=args.fan_model,
        platform=args.platform,
        cores=args.cores,
        threads=args.threads,
        nu=args.nu,
        dx=args.dx,
        precision=args.precision,
        stage_mem_mb=args.stage_mem,
        solver_mem=args.solver_mem,
        solver_time=args.solver_time,
    )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("command", choices=["prepare", "post", "run"])
    parser.add_argument("names", nargs="+")
    parser.add_argument("--artifact-root")
    parser.add_argument("--scenario", default="cone")
    parser.add_argument("--phys-t", type=float, default=0.036)
    parser.add_argument("--fan-model", type=int, default=2)
    parser.add_argument("--platform", default="cpu", choices=["cpu", "gpu"])
    parser.add_argument("--cores", default="0,1")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--nu", default="3e-4")
    parser.add_argument(
        "--dx", default="0.5", help="grid spacing in mm (a finer one needs --stage-mem, --solver-mem and --solver-time)"
    )
    parser.add_argument(
        "--precision",
        default="double",
        choices=["double", "float"],
        help="solver precision (float halves the GPU memory: needed for 0.3 mm on 8 GB; the binary must be built to match)",
    )
    parser.add_argument("--stage-mem", type=int, default=3000, help="memory in MB of the stage containers")
    parser.add_argument("--solver-mem", default="2500m", help="host memory of the solver container")
    parser.add_argument("--solver-time", type=int, default=3600, help="seconds the solver may run per design")
    args = parser.parse_args(argv)
    options = parse_options(args)
    apply_environment(options, args.artifact_root)
    failures = 0
    for name in args.names:
        try:
            if args.command in ("prepare", "run"):
                run = prepare(name, options)
            if args.command == "run":
                solve_one(run)
            if args.command in ("post", "run"):
                post(name, options)
        except StageFailedError:
            failures += 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
