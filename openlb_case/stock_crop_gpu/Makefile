# GPU (CUDA, sm_61) build of the stock_crop case. stock_crop.cpp is a symlink to ../stock_crop/stock_crop.cpp; separate OpenLB tree so CPU and GPU objects never mix.
# Build with openlb_case/gpu/build.sh (inside the toolchain container), not directly.
EXAMPLE = stock_crop
OLB_ROOT ?= $(abspath ../../third_party/openlb-1.9.0-gpu)
include $(OLB_ROOT)/default.mk
