# GPU (CUDA, sm_61) build of the stock_fan case. stock_fan.cpp is a symlink to ../stock_fan/stock_fan.cpp; separate OpenLB tree so CPU and GPU objects never mix.
# OpenLB lives in the image target gpu of tools/openlb (mise run gpu:image); compile with mise run gpu:build, not directly.
EXAMPLE = stock_fan
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
