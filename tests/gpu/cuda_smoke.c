/* GPU smoke test through the CUDA driver API only: no nvcc and no cuda.h needed, just libcuda (injected by CDI) and gcc.
   Checks: a device exists, its name and compute capability, a vector-add kernel (hand-written PTX, JIT-compiled by the driver) gives the right
   answer, and a large vector-add gives a rough device memory bandwidth (the figure that bounds a lattice-Boltzmann solver).
   Exit 0 = all checks passed. Build and run with tests/gpu/run_cuda_smoke.sh. */
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <time.h>

typedef int CUresult, CUdevice;
typedef struct CUctx_st *CUcontext;
typedef struct CUmod_st *CUmodule;
typedef struct CUfunc_st *CUfunction;
typedef unsigned long long CUdeviceptr;
CUresult cuInit(unsigned);
CUresult cuDeviceGet(CUdevice *, int);
CUresult cuDeviceGetCount(int *);
CUresult cuDeviceGetName(char *, int, CUdevice);
CUresult cuDeviceGetAttribute(int *, int, CUdevice);
CUresult cuDeviceTotalMem_v2(size_t *, CUdevice);
CUresult cuCtxCreate_v2(CUcontext *, unsigned, CUdevice);
CUresult cuCtxSynchronize(void);
CUresult cuModuleLoadData(CUmodule *, const void *);
CUresult cuModuleGetFunction(CUfunction *, CUmodule, const char *);
CUresult cuMemAlloc_v2(CUdeviceptr *, size_t);
CUresult cuMemFree_v2(CUdeviceptr);
CUresult cuMemcpyHtoD_v2(CUdeviceptr, const void *, size_t);
CUresult cuMemcpyDtoH_v2(void *, CUdeviceptr, size_t);
CUresult cuLaunchKernel(CUfunction, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, unsigned, void *, void **, void **);

#define CK(x) do { CUresult r_ = (x); if (r_) { printf("FAIL %s -> CUDA error %d\n", #x, r_); return 1; } } while (0)
#define ATTR_MAJOR 75
#define ATTR_MINOR 76
#define ATTR_SM_COUNT 16

static const char *PTX =
    ".version 7.0\n.target sm_61\n.address_size 64\n"
    ".visible .entry vadd(.param .u64 pa, .param .u64 pb, .param .u64 pc, .param .u32 pn)\n{\n"
    " .reg .pred p; .reg .b32 r<6>; .reg .b64 rd<10>; .reg .f32 f<4>;\n"
    " ld.param.u64 rd1, [pa]; ld.param.u64 rd2, [pb]; ld.param.u64 rd3, [pc]; ld.param.u32 r1, [pn];\n"
    " mov.u32 r2, %ctaid.x; mov.u32 r3, %ntid.x; mov.u32 r4, %tid.x; mad.lo.s32 r5, r2, r3, r4;\n"
    " setp.ge.s32 p, r5, r1; @p bra DONE;\n"
    " cvt.s64.s32 rd4, r5; shl.b64 rd4, rd4, 2;\n"
    " add.s64 rd5, rd1, rd4; add.s64 rd6, rd2, rd4; add.s64 rd7, rd3, rd4;\n"
    " ld.global.f32 f1, [rd5]; ld.global.f32 f2, [rd6]; add.f32 f3, f1, f2; st.global.f32 [rd7], f3;\n"
    "DONE: ret;\n}\n";

static double now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec + 1e-9 * t.tv_nsec; }

static int run(CUfunction f, CUdeviceptr a, CUdeviceptr b, CUdeviceptr c, int n) {
    void *args[] = {&a, &b, &c, &n};
    unsigned blocks = (unsigned)((n + 255) / 256);
    CK(cuLaunchKernel(f, blocks, 1, 1, 256, 1, 1, 0, NULL, args, NULL));
    return 0;
}

int main(void) {
    int count = 0, major = 0, minor = 0, sms = 0; char name[128]; size_t mem = 0; CUdevice dev; CUcontext ctx; CUmodule mod; CUfunction f;
    CK(cuInit(0));
    CK(cuDeviceGetCount(&count));
    if (count < 1) { printf("FAIL no CUDA device visible\n"); return 1; }
    CK(cuDeviceGet(&dev, 0));
    CK(cuDeviceGetName(name, sizeof name, dev));
    CK(cuDeviceGetAttribute(&major, ATTR_MAJOR, dev)); CK(cuDeviceGetAttribute(&minor, ATTR_MINOR, dev)); CK(cuDeviceGetAttribute(&sms, ATTR_SM_COUNT, dev));
    CK(cuDeviceTotalMem_v2(&mem, dev));
    printf("device 0: %s, compute capability %d.%d, %d SMs, %.0f MiB\n", name, major, minor, sms, mem / 1048576.0);
    if (major != 6 || minor != 1) printf("WARN expected compute capability 6.1 (GTX 1070 Ti), got %d.%d\n", major, minor);
    CK(cuCtxCreate_v2(&ctx, 0, dev));
    CK(cuModuleLoadData(&mod, PTX));
    CK(cuModuleGetFunction(&f, mod, "vadd"));

    /* correctness: 1M elements, a[i] = i, b[i] = 2i + 1, expect c[i] = 3i + 1 exactly (all values below 2^24) */
    int n = 1 << 20; size_t bytes = (size_t)n * sizeof(float);
    float *ha = malloc(bytes), *hb = malloc(bytes), *hc = malloc(bytes); CUdeviceptr da, db, dc;
    for (int i = 0; i < n; i++) { ha[i] = (float)i; hb[i] = 2.0f * i + 1.0f; hc[i] = -1.0f; }
    CK(cuMemAlloc_v2(&da, bytes)); CK(cuMemAlloc_v2(&db, bytes)); CK(cuMemAlloc_v2(&dc, bytes));
    CK(cuMemcpyHtoD_v2(da, ha, bytes)); CK(cuMemcpyHtoD_v2(db, hb, bytes)); CK(cuMemcpyHtoD_v2(dc, hc, bytes));
    if (run(f, da, db, dc, n)) return 1;
    CK(cuCtxSynchronize()); CK(cuMemcpyDtoH_v2(hc, dc, bytes));
    int bad = 0; for (int i = 0; i < n; i++) if (hc[i] != 3.0f * i + 1.0f) bad++;
    printf("vector add, %d elements: %d wrong\n", n, bad);
    if (bad) { printf("FAIL kernel result is wrong\n"); return 1; }
    cuMemFree_v2(da); cuMemFree_v2(db); cuMemFree_v2(dc); free(ha); free(hb); free(hc);

    /* bandwidth: 32M elements (3 arrays x 128 MiB), 3 x 4 bytes moved per element; best of 20 timed launches */
    n = 1 << 25; bytes = (size_t)n * sizeof(float);
    CK(cuMemAlloc_v2(&da, bytes)); CK(cuMemAlloc_v2(&db, bytes)); CK(cuMemAlloc_v2(&dc, bytes));
    if (run(f, da, db, dc, n)) return 1;
    CK(cuCtxSynchronize());
    double best = 1e9;
    for (int k = 0; k < 20; k++) { double t0 = now(); if (run(f, da, db, dc, n)) return 1; CK(cuCtxSynchronize()); double t = now() - t0; if (t < best) best = t; }
    double gbs = 3.0 * bytes / best / 1e9;
    printf("memory bandwidth (vector add, best of 20): %.1f GB/s (GTX 1070 Ti peak is about 256 GB/s)\n", gbs);
    if (gbs < 50) { printf("FAIL bandwidth far below expected\n"); return 1; }
    printf("PASS\n");
    return 0;
}
