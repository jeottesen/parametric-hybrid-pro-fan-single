# sim-trust (issue #29, R2): GPU (CUDA, sm_61) build of trust_f32.cpp, a symlink to the UNCHANGED stock_fan.cpp, so the real case can be built in float next to the double binary.
# Same as openlb_case/stock_fan_gpu/Makefile except the example name. Build with OLB_LATTICE=float mise run gpu:build trust_f32_gpu, not directly.
EXAMPLE = trust_f32
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
CUDA_CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
