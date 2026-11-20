"""The jet in the plane through the mouth centre, from a finished OpenFOAM case, next to the same plane of an LBM run (issue #21).

    scripts/py -I cfd/jet_slice.py <out folder of cfd:run> <design name> [<LBM scenario>]      e.g. cfd/out v2_fs_t35_fl05 cone12_f2_gpu_t060

Samples the speed on a grid in the plane x = the mouth centre's x (nozzle frame, mm), runs OpenFOAM's postProcess in the OpenFOAM image to read it, and prints the
height of the fastest air above the tip at a few y stations (the jet ridge) for the CFD and for the LBM run of the same design. Writes <out>/jet_slice.json."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "duct"), str(ROOT / "sim")]
import base_v2_cq as builder  # noqa: E402
import mouth_contact as contact  # noqa: E402

Y_MM = np.arange(-12.0, 26.0, 0.4)
Z_MM = np.arange(-4.0, 14.0, 0.4)
RIDGE_STATIONS_MM = (12, 8, 4, 0, -4)
SAMPLE_DICT = "sliceSample"


def write_sample_dict(case: Path, x_mm: float, scheme: str = "cellPoint") -> None:
    """system/sliceSample: the cloud of points of the plane, metres"""
    points = "\n".join(f"        ({x_mm / 1000:.6f} {y / 1000:.6f} {z / 1000:.6f})" for y in Y_MM for z in Z_MM)
    (case / "system" / SAMPLE_DICT).write_text(
        "FoamFile { version 2.0; format ascii; class dictionary; object sliceSample; }\n"
        f'type sets;\nlibs ("libsampling.so");\ninterpolationScheme {scheme};\nsetFormat raw;\nfields (U);\n'
        f"sets\n(\n    slice\n    {{\n        type cloud;\n        axis xyz;\n        points\n        (\n{points}\n        );\n    }}\n);\n"
    )


def run_postprocess(out: Path, memory: str = "2g") -> None:
    """postProcess -func sliceSample on the latest time, in the pinned OpenFOAM image (no network)"""
    pins = dict(line.split("=", 1) for line in (ROOT / "cfd" / "pins.env").read_text().splitlines() if "=" in line)
    image = pins["FOAM_IMAGE"].strip('"') + "@" + pins["FOAM_DIGEST"].strip('"')
    command = f"source /cfd-stub/etc/bashrc; postProcess -case /work/case -func {SAMPLE_DICT} -latestTime"
    subprocess.run(  # noqa: S603 - fixed argument list: podman, the pinned image, repo paths
        [shutil.which("podman") or "podman", "run", "--rm", "--network=none", f"--memory={memory}", "-v", f"{out}:/work", "-v",
         f"{ROOT / 'cfd' / 'foam-stub'}:/cfd-stub:ro", image, "bash", "-c", command],
        check=True, capture_output=True, text=True,
    )  # fmt: skip


def read_speed(out: Path) -> np.ndarray:
    """speed on the (y, z) grid, 0 where the plane is inside a solid (OpenFOAM leaves those points out)"""
    latest = max((p for p in (out / "case" / "postProcessing" / SAMPLE_DICT).iterdir()), key=lambda p: float(p.name))
    data = np.loadtxt(latest / "slice_U.xy")
    speed = np.zeros((len(Y_MM), len(Z_MM)))
    iy = np.rint((data[:, 1] * 1e3 - Y_MM[0]) / 0.4).astype(int)
    iz = np.rint((data[:, 2] * 1e3 - Z_MM[0]) / 0.4).astype(int)
    speed[iy, iz] = np.linalg.norm(data[:, 3:6], axis=1)
    return speed


def lbm_speed(design: str, scenario: str, x_mm: float) -> np.ndarray:
    """the same plane from the LBM run of the design"""
    gy, gz = np.meshgrid(Y_MM, Z_MM, indexing="ij")
    points = np.stack([np.full(gy.size, x_mm), gy.ravel(), gz.ravel()], axis=1) + builder.NOZ
    field = contact.speed_field(contact.default_sim(design, scenario))
    return np.linalg.norm(field(points), axis=1).reshape(gy.shape)


def ridge(speed: np.ndarray) -> dict[int, tuple[float, float]]:
    """(height above the tip, speed) of the fastest air at each station"""
    result = {}
    for station in RIDGE_STATIONS_MM:
        row = speed[int(np.argmin(abs(Y_MM - station)))]
        result[station] = (round(float(Z_MM[int(np.argmax(row))]), 2), round(float(row.max()), 2))
    return result


def main(out: Path, design: str, scenario: str) -> None:
    spec, _ = contact.load_design(design)
    x_mm = spec["exit"]["x_center"]
    write_sample_dict(
        out / "case", x_mm, os.environ.get("JET_SLICE_SCHEME", "cellPoint")
    )  # `cell` for a mesh too big for point interpolation
    run_postprocess(out, os.environ.get("JET_SLICE_MEMORY", "2g"))
    report = {"cfd": ridge(read_speed(out))}
    try:
        report["lbm"] = ridge(lbm_speed(design, scenario, x_mm))
    except (FileNotFoundError, KeyError) as error:  # no LBM run of this design in the artifact root
        report["lbm"] = f"unavailable: {error}"
    (out / "jet_slice.json").write_text(json.dumps(report, indent=1))
    for source, stations in report.items():
        print(
            source,
            stations
            if isinstance(stations, str)
            else "; ".join(f"y={y}: z {z} mm {v} m/s" for y, (z, v) in stations.items()),
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "cone12_f2_gpu_t060")
