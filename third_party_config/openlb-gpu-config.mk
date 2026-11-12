# GPU build of OpenLB for the GTX 1070 Ti (Pascal, sm_61), mixed mode: g++-11 for the host code (the compiler inside the CUDA image), nvcc for the CUDA library. Float (Pascal has 1/32-rate double).
# Lives in its own tree (third_party/openlb-1.9.0-gpu) so its objects never mix with the CPU (OMP, double) build. Built inside the CUDA image by openlb_case/gpu/build.sh.
CXX                 := g++-11
CC                  := gcc-11
CXXFLAGS            := -O3 -std=c++20 -I/usr/local/cuda/include
PARALLEL_MODE       := NONE
PLATFORMS           := CPU_SISD GPU_CUDA
CUDA_CXX            := nvcc
CUDA_CXXFLAGS       := -O3 -std=c++20 -ccbin g++-11                 # setting this replaces rules.mk defaults, so -O3 -std=c++20 must be repeated
CUDA_LDFLAGS        := -L/usr/local/cuda/lib64 -L/usr/local/cuda/lib64/stubs
CUDA_ARCH           := 61
FLOATING_POINT_TYPE := float
USE_EMBEDDED_DEPENDENCIES := ON
