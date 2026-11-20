# GPU (CUDA, sm_61) build of the stock_crop case. stock_crop.cpp is a symlink to ../stock_crop/stock_crop.cpp; separate OpenLB tree so CPU and GPU objects never mix.
# OpenLB lives in the image target gpu of tools/openlb (mise run gpu:image); compile with mise run gpu:build, not directly.
EXAMPLE = stock_crop
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
