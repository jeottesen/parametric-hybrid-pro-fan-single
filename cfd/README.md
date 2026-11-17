# CFD toolset: FreeCAD + CfdOF + OpenFOAM, the same files on every machine

Second solver for the jet (issue #21): a steady RANS model (k-omega SST) next to the lattice-Boltzmann runs, to check what the jet does after the mouth (does it bend, does it attach to the nozzle). Everything is pinned in `pins.env`.

| step | command | what |
| --- | --- | --- |
| once | `mise run cfd:setup` | pulls the FreeCAD image (headless `FreeCADCmd`, FreeCAD 1.1) and the OpenFOAM image of https://github.com/kktse/cfdof-openfoam-docker (OpenFOAM v2512, cfMesh, gmsh), and fetches the CfdOF addon at the pinned commit |
| case | `mise run cfd:case [out] [--cell-mm 0.8] [--cores 1]` | `build_case.py` in FreeCAD: the fl05 duct (STEP), the V6 hot end turned 270 degrees and the bed cone, the fluid domain around them, the CfdOF analysis (boundaries, k-omega SST, air), written as `jet.FCStd` plus the OpenFOAM `meshCase` and `case` folders |
| solve | `mise run cfd:run [out] [--memory 20g] [--cpus 0,1,2,3]` | cfMesh and simpleFoam in the OpenFOAM image, no network |

- **Open the case in FreeCAD:** `out/jet.FCStd` opens in FreeCAD 1.x with the CfdOF workbench (install it from the Addon Manager, or use `cfd/.freecad/Mod/CfdOF`). The analysis tree has the same boundaries, mesh and solver objects the script made; change them there and write the case from the GUI, then run it with `cfd:run`, or run the OpenFOAM image by hand: `Allmesh` in `meshCase`, `Allrun` in `case`.
- **Without podman:** `CONTAINER=docker mise run cfd:case`.
- **Resolution:** `--cell-mm 0.8` makes about 260,000 to 400,000 cells and solves in 4 to 5 minutes on 4 cores (6 GB). A finer mesh needs more memory: pass `--memory` on a bigger machine. `--cores N` (cfd:case) decomposes the solve over N MPI ranks, which should match the cores given to cfd:run with `--cpus`; the default 1 runs simpleFoam serially, which is the long part of a fine mesh.
- **No GPU:** neither CfdOF nor the image has GPU support; OpenFOAM's standard solvers run on the CPU.
- **Domain:** the box x -42 to 30, y -22 to 46, z -12.3 to 30 mm (nozzle frame, tip at the origin, the bed 12 mm under it). The duct's entry end is closed by a slab and the passage's opening in it is the inlet (0.40 L/s, the duct flow of the LBM runs); the other box faces are open boundaries (total pressure 0), the bed and every solid surface are walls.
- **Why the stub:** CfdOF writes `Allmesh` and `Allrun` with the path of the OpenFOAM install it knows. `foam-stub/etc/bashrc` stands in for it (in the FreeCAD image it sets the version; in the OpenFOAM image it loads the image's own environment), and `cfd:run` points the scripts at it.
- **Headless CfdOF:** `headless.py` replaces `FreeCADGui` by a no-op module; CfdOF's object model and case writer then run in `FreeCADCmd`.

- **Windows:** run the tasks from Git Bash (or WSL) with podman or docker (`CONTAINER=docker`). The repo and output folders are mounted at fixed paths inside the containers (`/repo`, `/out`, `/work`), and `cfd/hostpath.sh` turns the host path into the `C:/Users/...` form the container command wants, so no Windows path reaches a container or a case file. `.gitattributes` keeps the shell scripts on LF line endings. Podman and Docker on Windows run the containers in a WSL2 VM: raise its memory in `%UserProfile%\.wslconfig` (`[wsl2]` `memory=22GB`, then `wsl --shutdown`) before `--memory 20g`, and note that `--cpus` numbers the VM's logical processors, which on a 6-core/12-thread CPU are normally paired per core (0 and 1 share a core), so `--cpus 0,2,4,6,8,10` is one thread per core.
