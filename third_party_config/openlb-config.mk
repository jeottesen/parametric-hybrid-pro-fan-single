CXX                 := g++
CC                  := gcc
CXXFLAGS            := -O3 -Wall -march=native -mtune=native -std=c++20
PARALLEL_MODE       := OMP
OMPFLAGS            := -fopenmp
PLATFORMS           := CPU_SISD CPU_SIMD
FLOATING_POINT_TYPE := double
USE_EMBEDDED_DEPENDENCIES := ON
