# GPU build of OpenLB for the GTX 1070 Ti (Pascal, sm_61), mixed mode: g++-12 for the host code, nvcc for the CUDA library. Float (Pascal has 1/32-rate double).
# Lives in its own tree (third_party/openlb-1.9.0-gpu) so its objects never mix with the CPU (OMP, double) build. Built inside openlb_case/gpu/Containerfile.
CXX                 := g++-12
CC                  := gcc-12
CXXFLAGS            := -O3 -std=c++20
PARALLEL_MODE       := NONE
PLATFORMS           := CPU_SISD GPU_CUDA
CUDA_CXX            := nvcc
CUDA_CXXFLAGS       := -ccbin g++-12
CUDA_LDFLAGS        := -L/usr/local/cuda/lib64 -L/usr/local/cuda/lib64/stubs -lcuda -lcudart
CUDA_ARCH           := 61
FLOATING_POINT_TYPE := float
USE_EMBEDDED_DEPENDENCIES := ON
