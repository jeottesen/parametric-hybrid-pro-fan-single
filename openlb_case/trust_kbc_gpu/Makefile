# sim-trust (issue #29, R1): GPU (CUDA, sm_61) build of trust_kbc.cpp, a copy of the stock_fan case with KBC collision (see the top of trust_kbc.cpp).
# Same as openlb_case/stock_fan_gpu/Makefile except the example name. Build with mise run gpu:build trust_kbc_gpu (double by default), not directly.
EXAMPLE = trust_kbc
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
CUDA_CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
# the generated GPU instantiation file (build/olbcuda.cu) includes only <olb.h> by default; it must also see the KBC3D wrapper (kbc3d.h).
# Set after default.mk: default.mixed.mk assigns this variable, and the recipe reads it when it runs, so the last assignment wins.
OLB_MIXED_MODE_INCLUDE := \#include <olb.h>\n\#include "../kbc3d.h"\n
