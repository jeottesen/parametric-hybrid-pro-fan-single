# sim-trust (issue #29, R1): GPU (CUDA, sm_61) build of trust_kbc.cpp, a copy of the stock_fan case with KBC collision (see the top of trust_kbc.cpp).
# Same as openlb_case/stock_fan_gpu/Makefile except the example name. Build with mise run gpu:build trust_kbc_gpu (double by default), not directly.
EXAMPLE = trust_kbc
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
CUDA_CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
