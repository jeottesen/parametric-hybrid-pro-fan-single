# sim-trust (issue #29, R2b): GPU (CUDA, sm_61) build of trust_f32dg.cpp, the stock_fan case with the STL read in double (see the top of trust_f32dg.cpp), built in float.
# Same as openlb_case/stock_fan_gpu/Makefile except the example name. Build with OLB_LATTICE=float mise run gpu:build trust_f32dg_gpu, not directly.
EXAMPLE = trust_f32dg
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
CUDA_CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
