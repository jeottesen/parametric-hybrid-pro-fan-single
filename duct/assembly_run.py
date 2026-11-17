"""One fixed assembly (a mount with its own duct, not a parametric spec) through the same fluid-domain build, solver and post-processing as `duct/pipeline.py`.

usage (host python3, like pipeline.py: the solver needs podman):
  python3 -I duct/assembly_run.py <design> [pipeline options]      design: a key of sim/designs.py DESIGNS, e.g. stock_owner7_s0, bbdual_owner7_s0

It reuses the stages of `duct/pipeline.py` (same options, limits, solver launcher and checks). What differs from a parametric duct: there is no duct mesh
to fuse (the fluid-domain build keeps the assembly's own shroud, `DUCT_STL` unset), no spec (so `post_v2.py` cannot measure the flow through the passage
and cannot run the mass-balance check: only the fan flow and the ring flux are reported), and the results live in <artifact root>/assemblies/<design>/<run>/
because they have no design id. The metrics are tagged with the design name in place of a design id.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # -I drops the script directory from the path
import pipeline as pl  # noqa: E402 - needs the path entry above

RUN_NAME = "cone12_f2_{platform}_t{phys_t:03d}"


def assembly_run(design: str, options: pl.Options) -> pl.Run:
    """The directories of the assembly's run (created); the base grid is the design's own cone base."""
    root = Path(pl._paths().OUT) / "assemblies" / design  # noqa: SLF001 - the artifact root is read from the same module as the pipeline
    run_name = RUN_NAME.format(platform=options.platform, phys_t=round(options.phys_t * 1000))
    run_dir = root / run_name
    run_dir.mkdir(parents=True, exist_ok=True)
    base_dir = Path(pl._paths().BASE_DIR)  # noqa: SLF001
    base = base_dir / f"{design}_{options.cone_tag}_{options.dx}"
    run = pl.Run(design, options, root, run_dir, base)
    run.summary.write_text("")
    return run


def build_inputs(run: pl.Run) -> None:
    """The flat base grid and the cone base of the assembly (the pipeline only builds them for the stock mount)."""
    o = run.options
    flat = run.base.parent / f"{run.name}_{o.dx}_g0.3"
    if not flat.with_suffix(".npz").exists():
        pl.run_stage(run, "inputs", ["sim/build_scene.py", run.name, o.dx, "0.3"], limits=run.single_thread())
    if not run.base.with_suffix(".npz").exists():
        cone = ["openlb_case/stock_stl/make_cone_base.py", run.name, o.bed_drop, o.cone_slope, o.cone_top_r, o.cone_tag]
        pl.run_stage(run, "inputs", cone, limits=run.single_thread())


def fluid_stage(run: pl.Run) -> None:
    """The fluid domain: all solids of the assembly, the housing of the owner's blower, no replacement duct."""
    o = run.options
    limits = pl.replace(run.stage_limits(), time_s=int(pl.FLUID_TIME_S * o.time_scale))
    log = pl.run_stage(
        run,
        "fluid",
        ["openlb_case/stock_stl/build_fluid_stl.py", str(run.run_dir / "fluid"), "housing", run.name],
        limits=limits,
        env={"SCENARIO": o.scenario, "DX": o.dx},
    )
    shutil.copy(log, run.run_dir / "fluid.log")
    run.log("fluid domain built for " + run.name)


def post(run: pl.Run) -> None:
    """Grid, stray-solid guard and v2 metrics of a finished solver run (no duct mesh, air mesh or spec)."""
    o, r, solver = run.options, run.run_dir, run.solver_dir
    out_base = r / "res"
    limits = pl.replace(run.single_thread(), time_s=pl.POST_TIME_S)
    postprocess = ["openlb_case/stock/postprocess.py", str(solver), str(run.base), str(out_base)]
    pl.run_stage(run, "post", postprocess, limits=limits, env={"SOLID_FROM_VTK": "1"})
    pl.run_stage(run, "stray_solid", ["duct/check_stray_solid.py", str(r / "res_res.npz")], limits=limits)
    metrics = [
        "sim/post_v2.py", str(out_base), "--fan", str(solver / "fan_state.txt"), "--design-id", run.name,
        "--design", run.name, "--nu", o.nu, "--fan-model", str(o.fan_model), "--platform", o.platform,
        "--precision", o.precision, "--shift", "0,0,0",
    ]  # fmt: skip
    log = pl.run_stage(run, "post3", metrics, limits=limits)
    shutil.copy(log, r / "post3.log")
    run.log("metrics: " + log.read_text(errors="replace").splitlines()[0][:300])
    for line in log.read_text(errors="replace").splitlines():
        if "INVALID RESULT" in line:
            run.log(line)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("design")
    parser.add_argument("--phys-t", type=float, default=0.06)
    parser.add_argument("--platform", default="gpu", choices=["cpu", "gpu"])
    parser.add_argument("--cores", default="0,1")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--solver-time", type=int, default=2400)
    parser.add_argument("--stage", default="all", choices=["prepare", "solve", "post", "all"])
    args = parser.parse_args(argv)
    options = pl.Options(
        phys_t=args.phys_t,
        platform=args.platform,
        cores=args.cores,
        threads=args.threads,
        solver_time=args.solver_time,
    )
    pl.apply_environment(options, None)
    run = assembly_run(args.design, options)
    try:
        if args.stage in ("prepare", "all"):
            build_inputs(run)
            fluid_stage(run)
        if args.stage in ("solve", "all"):
            pl.solve_one(run)
        if args.stage in ("post", "all"):
            post(run)
    except pl.StageFailedError:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
