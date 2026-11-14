# OpenLB case: stock Hybrid mount with the fan isolated as an actuator slab (pressure-flow curve)
EXAMPLE = stock_fan
# OpenLB lives in the image tools/openlb (mise run cpu:image); compile with mise run cpu:build, not directly
OLB_ROOT ?= /opt/openlb
include $(OLB_ROOT)/default.mk
# lattice precision of the case: double (the source default) unless OLB_LATTICE=float is set; see the top of stock_fan.cpp
ifdef OLB_LATTICE
CXXFLAGS += -DFAN_LATTICE_T=$(OLB_LATTICE)
endif
