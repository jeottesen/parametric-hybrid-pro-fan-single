# GPU build of OpenLB for the GTX 1070 Ti (Pascal, sm_61), mixed mode: g++ 11 for the host code, nvcc 12.4 for the CUDA library, both from the `gpu` environment of pixi.lock (CUDA_HOME is that environment, set by the image). Float (Pascal has 1/32-rate double).
# The gpu target of tools/openlb/Containerfile (mise run gpu:image), so its objects never mix with the CPU (OMP, double) build.
CXX                 := g++
CC                  := gcc
CXXFLAGS            := -O3 -std=c++20 -I$(CUDA_HOME)/targets/x86_64-linux/include
PARALLEL_MODE       := NONE
PLATFORMS           := CPU_SISD GPU_CUDA
CUDA_CXX            := nvcc
CUDA_CXXFLAGS       := -O3 -std=c++20 -ccbin g++                 # setting this replaces rules.mk defaults, so -O3 -std=c++20 must be repeated
CUDA_LDFLAGS        := -L$(CUDA_HOME)/lib -L$(CUDA_HOME)/lib/stubs
CUDA_ARCH           := 61
# OLB_FP (an image build argument) sets the default floating point type and, through the case Makefile, the lattice precision: double by default, float for a float image.
# No comment after the value: make keeps the spaces before it.
FLOATING_POINT_TYPE := $(if $(OLB_FP),$(OLB_FP),double)
USE_EMBEDDED_DEPENDENCIES := ON
