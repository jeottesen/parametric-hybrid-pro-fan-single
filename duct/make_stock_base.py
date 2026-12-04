"""Build the base of the stock Hybrid fan mount (the part behind the split plane, fan-local y > BASE_CUT_Y, in the assembly frame of the design stock_owner7_s0) from the fetched mount model: a thin wrapper of `sim/mount_base.py`, which caches it next to the fetched files.
usage (lbm venv): python -I duct/make_stock_base.py [out.stl]    -> the cached file, or a copy at out.stl"""

import os
import shutil
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
import mount_base

built = mount_base.ensure()
if len(sys.argv) > 1:
    shutil.copyfile(built, sys.argv[1])
print(built)
