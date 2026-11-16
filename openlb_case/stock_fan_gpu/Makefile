# GPU (CUDA, sm_61) build of the stock_fan case. stock_fan.cpp is a symlink to ../stock_fan/stock_fan.cpp; separate OpenLB tree so CPU and GPU objects never mix.
# OpenLB lives in the image target gpu of tools/openlb (mise run gpu:image); compile with mise run gpu:build, not directly.
EXAMPLE = stock_fan
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
# lattice precision of the case: OLB_LATTICE if set, else the image's OLB_FP (float, or double in the precision-test image); see the top of stock_fan.cpp
CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
CUDA_CXXFLAGS += -DFAN_LATTICE_T=$(if $(OLB_LATTICE),$(OLB_LATTICE),$(if $(OLB_FP),$(OLB_FP),double))
