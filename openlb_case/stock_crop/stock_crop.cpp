/* CROPPED domain of the stock-mount case: the blower and its housing are not simulated. The cells of the actuator slab (the two layers just outside the blower's outlet face, as in stock_fan.cpp) are a fixed-velocity inlet carrying the time-averaged
 * velocity profile of a FULL-domain run of the same design (inlet_profile.txt, written by duct/crop_profile.py); the fluid STL ends in a wall one slab-thickness upstream of the slab (build_fluid_stl.py with env CROP). Everything else is as in stock_fan.cpp:
 * Smagorinsky LES, Bouzidi curved walls from fluid.stl, convective outflow on the four side faces. Files: fluid.stl (mm), geom_stl.txt, inlet.txt, inlet_profile.txt.
 * Adapted from OpenLB's turbulence/nozzle3d and laminar/aneurysm3d examples (GPL-2.0). */
#include <olb.h>
#include <fstream>
#include <unordered_map>
#include <cmath>

using namespace olb;
using namespace olb::names;

using MyCase = Case<NavierStokes, Lattice<float, descriptors::D3Q19<descriptors::FORCE>>>;

struct VoxelData {                                          // only the grid description is used (no voxel mask in this case)
  int nx = 0, ny = 0, nz = 0, kb = 0; double dx = 0, o[3] = {0, 0, 0}, u[3] = {0, 0, 0}; std::string dir;
  double R[9], t[3], inY = 0, thick = 0, x0 = 0, x1 = 0, z0 = 0, z1 = 0;
  void load(const std::string& d) {
    dir = d; std::ifstream f(d + "/geom_stl.txt"); f >> nx >> ny >> nz >> dx >> o[0] >> o[1] >> o[2] >> u[0] >> u[1] >> u[2] >> kb;
    std::ifstream g(d + "/inlet.txt"); for (int i = 0; i < 9; ++i) g >> R[i]; for (int i = 0; i < 3; ++i) g >> t[i]; g >> inY >> thick >> x0 >> x1 >> z0 >> z1;
    if (!f || !g) { std::cerr << "cannot read geometry from " << d << std::endl; std::exit(1); }
  }
} G;

/// the inlet: a slab just outside the fan's outlet face (oriented rectangle in the fan frame); env INLET_PAD (mm) extends it upstream, up to the wall that cuts the domain (nodes within a fraction of a cell of the cut wall would otherwise count as solid)
template <typename S>
class InletIndicator : public IndicatorF3D<S> {
public:
  InletIndicator() {
    this->_myMin = {S(G.o[0] - G.dx), S(G.o[1] - G.dx), S(G.o[2] - G.dx)};
    this->_myMax = {S(G.o[0] + (G.nx + 1) * G.dx), S(G.o[1] + (G.ny + 1) * G.dx), S(G.o[2] + (G.nz + 1) * G.dx)};
  }
  bool operator()(bool output[], const S input[]) override {
    double p[3] = {input[0] - G.t[0], input[1] - G.t[1], input[2] - G.t[2]}, l[3];                  // local = R^T (p - t); G.R is row-major R (fan -> world)
    for (int j = 0; j < 3; ++j) l[j] = G.R[0 + j] * p[0] + G.R[3 + j] * p[1] + G.R[6 + j] * p[2];
    const double th = G.thick * (std::getenv("FAN_LAYERS") ? std::atof(std::getenv("FAN_LAYERS")) : 2.0); const double pad = (std::getenv("INLET_PAD") ? std::atof(std::getenv("INLET_PAD")) : 0.0) * 1e-3; output[0] = (l[1] <= G.inY + pad + 1e-9) && (l[1] > G.inY - th - 1e-9) && (std::getenv("INLET_FULL") || (l[0] >= G.x0 && l[0] <= G.x1 && l[2] >= G.z0 && l[2] <= G.z1));
    return output[0];
  }
};

/// the inlet velocity: nearest sample of the profile of the full run (positions in m, velocities in m/s), scaled by the start-up ramp
struct Profile {
  std::vector<double> p, u, pr; double dxc = 0.5, Q = 0, dP = 0, o[3] = {0, 0, 0}; std::size_t n = 0; std::unordered_map<long long, std::size_t> idx;
  void load(const std::string& d) {
    std::ifstream f(d + "/inlet_profile.txt"); if (!f) { std::cerr << "cannot read " << d << "/inlet_profile.txt" << std::endl; std::exit(1); }
    f >> Q >> dP >> n >> dxc >> o[0] >> o[1] >> o[2]; p.resize(3 * n); u.resize(3 * n); pr.resize(n);
    for (std::size_t i = 0; i < n; ++i) f >> p[3 * i] >> p[3 * i + 1] >> p[3 * i + 2] >> u[3 * i] >> u[3 * i + 1] >> u[3 * i + 2] >> pr[i];
    if (!f) { std::cerr << "inlet_profile.txt is incomplete" << std::endl; std::exit(1); }
    for (std::size_t i = 0; i < n; ++i) idx[key(cell(p[3 * i], 0), cell(p[3 * i + 1], 1), cell(p[3 * i + 2], 2))] = i;       // the samples sit on the full run's lattice
  }
  long long cell(double x, int a) const { return (long long)std::llround((x - o[a]) / (dxc * 1e-3)); }
  static long long key(long long i, long long j, long long k) { return (i * 4096 + j) * 4096 + k; }
  std::size_t nearest(const double* x) const {      // sample of the nearest lattice node; brute force only when that node is not in the file
    const long long ci = cell(x[0], 0), cj = cell(x[1], 1), ck = cell(x[2], 2);
    auto it = idx.find(key(ci, cj, ck)); if (it != idx.end()) return it->second;
    {   // the node is not on a sample lattice node (a finer grid than the profile's, or a node just outside the sampled layers): nearest of the 26 neighbouring lattice nodes
      std::size_t b = n; double bd2 = 1e30;
      for (int a = -1; a <= 1; ++a) for (int b2 = -1; b2 <= 1; ++b2) for (int c = -1; c <= 1; ++c) { auto jt = idx.find(key(ci + a, cj + b2, ck + c)); if (jt == idx.end()) continue; const std::size_t i = jt->second; const double dx = x[0] - p[3 * i], dy = x[1] - p[3 * i + 1], dz = x[2] - p[3 * i + 2], d = dx * dx + dy * dy + dz * dz; if (d < bd2) { bd2 = d; b = i; } }
      if (b < n) return b;
    }
    std::size_t best = 0; double bd = 1e30; for (std::size_t i = 0; i < n; ++i) { const double dx = x[0] - p[3 * i], dy = x[1] - p[3 * i + 1], dz = x[2] - p[3 * i + 2], d = dx * dx + dy * dy + dz * dz; if (d < bd) { bd = d; best = i; } } return best;
  }
} PROF;

template <typename S>
class ProfileF : public AnalyticalF<3, S, S> {
public:
  S scale = 1;
  ProfileF() : AnalyticalF<3, S, S>(3) {}
  bool operator()(S output[], const S input[]) override {
    const double xin[3] = {double(input[0]), double(input[1]), double(input[2])}; const std::size_t best = PROF.nearest(xin);
    for (int k = 0; k < 3; ++k) output[k] = S(scale * PROF.u[3 * best + k]);
    return true;
  }
};

/// the inlet pressure (Pa, gauge): nearest sample too, scaled by the ramp. Imposing the pressure of the full run as well as its velocity lets the pressure behind the inlet plane build up as it does in the full simulation (an inlet at fixed ambient density loses the flow sideways).
template <typename S>
class ProfileP : public AnalyticalF<3, S, S> {
public:
  S scale = 1;
  ProfileP() : AnalyticalF<3, S, S>(1) {}
  bool operator()(S output[], const S input[]) override {
    const double xin[3] = {double(input[0]), double(input[1]), double(input[2])}; const std::size_t best = PROF.nearest(xin);
    output[0] = S(scale * PROF.pr[best]);
    return true;
  }
};

Mesh<MyCase::value_t, MyCase::d> createMesh(MyCase::ParametersD& params) {
  using T = MyCase::value_t;
  Vector<T, 3> extent{T((G.nx - 1) * G.dx), T((G.ny - 1) * G.dx), T((G.nz - 1) * G.dx)}; Vector<T, 3> origin{T(G.o[0]), T(G.o[1]), T(G.o[2])};
  IndicatorCuboid3D<T> cuboid(extent, origin);
  Mesh<T, MyCase::d> mesh(cuboid, params.get<parameters::PHYS_DELTA_X>(), singleton::mpi().getSize());
  mesh.setOverlap(params.get<parameters::OVERLAP>());
  return mesh;
}

void prepareGeometry(MyCase& myCase) {
  using T = MyCase::value_t;
  auto& geometry = myCase.getGeometry();
  geometry.rename(0, 2);                                                       // everything is wall ...
  STLreader<T> fluidI(G.dir + "/fluid.stl", T(G.dx), T(0.001), RayMode::Robust); // ... except the inside of the fluid STL (mm -> m)
  geometry.rename(2, 1, fluidI);
  InletIndicator<T> inletI; geometry.rename(1, 3, inletI);                      // velocity inlet cells (fan outlet face)
  {   // wall layer of one cell all around the box (like the voxel case), the open faces are cut out of it below
    const T dx = G.dx, big = 1.0, x0 = G.o[0], y0 = G.o[1], z0 = G.o[2], lx = (G.nx - 1) * dx, ly = (G.ny - 1) * dx, lz = (G.nz - 1) * dx;
    IndicatorCuboid3D<T> a({T(dx), T(ly + 2 * big), T(lz + 2 * big)}, {T(x0 - 0.5 * dx), T(y0 - big), T(z0 - big)});          geometry.rename(1, 2, a);
    IndicatorCuboid3D<T> b({T(dx), T(ly + 2 * big), T(lz + 2 * big)}, {T(x0 + lx - 0.5 * dx), T(y0 - big), T(z0 - big)});     geometry.rename(1, 2, b);
    IndicatorCuboid3D<T> c({T(lx + 2 * big), T(dx), T(lz + 2 * big)}, {T(x0 - big), T(y0 - 0.5 * dx), T(z0 - big)});          geometry.rename(1, 2, c);
    IndicatorCuboid3D<T> d({T(lx + 2 * big), T(dx), T(lz + 2 * big)}, {T(x0 - big), T(y0 + ly - 0.5 * dx), T(z0 - big)});     geometry.rename(1, 2, d);
    IndicatorCuboid3D<T> e({T(lx + 2 * big), T(ly + 2 * big), T(dx)}, {T(x0 - big), T(y0 - big), T(z0 - 0.5 * dx)});          geometry.rename(1, 2, e);
    IndicatorCuboid3D<T> f({T(lx + 2 * big), T(ly + 2 * big), T(dx)}, {T(x0 - big), T(y0 - big), T(z0 + lz - 0.5 * dx)});     geometry.rename(1, 2, f);
  }
  // open layers on the four side faces, above the bed, kept 2 cells away from the corners and the lid
  const T dx = G.dx, x0 = G.o[0], y0 = G.o[1], z0 = G.o[2], lx = (G.nx - 1) * dx, ly = (G.ny - 1) * dx; const T zlo = z0 + (G.kb + 1) * dx - 0.5 * dx, zhi = z0 + (G.nz - 3) * dx + 0.5 * dx, h = zhi - zlo;
  IndicatorCuboid3D<T> xmin({T(dx), T(ly - 4 * dx), h}, {T(x0 - 0.5 * dx), T(y0 + 2 * dx - 0.5 * dx), zlo});
  IndicatorCuboid3D<T> xmax({T(dx), T(ly - 4 * dx), h}, {T(x0 + lx - 0.5 * dx), T(y0 + 2 * dx - 0.5 * dx), zlo});
  IndicatorCuboid3D<T> ymin({T(lx - 4 * dx), T(dx), h}, {T(x0 + 2 * dx - 0.5 * dx), T(y0 - 0.5 * dx), zlo});
  IndicatorCuboid3D<T> ymax({T(lx - 4 * dx), T(dx), h}, {T(x0 + 2 * dx - 0.5 * dx), T(y0 + ly - 0.5 * dx), zlo});
  geometry.rename(2, 4, xmin); geometry.rename(2, 4, xmax); geometry.rename(2, 4, ymin); if (!std::getenv("CLOSE_YMAX")) geometry.rename(2, 4, ymax);      // CLOSE_YMAX: the back face of a cropped window stays a wall (in the full domain the mount and the housing enclose that side; an open face a few mm behind the inlet lets the air escape)
  geometry.clean(false, std::vector<int>{1, 3, 4}); geometry.checkForErrors(); geometry.print();       // inlet and outflow cells count as bulk: with the default {1} clean() deletes every inlet cell that has no fluid neighbour (the inner layers of the inlet block next to the cut wall)
}

void prepareLattice(MyCase& myCase) {
  using T = MyCase::value_t;
  auto& params = myCase.getParameters(); auto& geometry = myCase.getGeometry(); auto& lattice = myCase.getLattice(NavierStokes{});
  const T dxm = params.get<parameters::PHYS_DELTA_X>(), uChar = params.get<parameters::PHYS_CHAR_VELOCITY>(), dt = T(std::getenv("LATTICE_U") ? std::atof(std::getenv("LATTICE_U")) : 0.03) * dxm / uChar;   // the characteristic speed (3 m/s) in lattice units; smaller = smaller time step = more stable (env LATTICE_U)
  lattice.setUnitConverter(dxm, dt, T(0.02), uChar, params.get<parameters::PHYS_CHAR_VISCOSITY>(), params.get<parameters::PHYS_CHAR_DENSITY>());
  lattice.getUnitConverter().print();
  auto bulk = geometry.getMaterialIndicator({1, 4});
  dynamics::set<SmagorinskyForcedBGKdynamics>(lattice, bulk);
  dynamics::set<EquilibriumBoundarySecondOrder>(lattice, geometry, 3);                                      // inlet cells: equilibrium at the profile density (pressure) and velocity every step
  lattice.setParameter<collision::LES::SMAGORINSKY>(params.get<parameters::SMAGORINSKY>());
  if (std::getenv("NO_BOUZIDI")) dynamics::set<BounceBack>(lattice, geometry, 2);         // plain bounce-back for comparison
  else { STLreader<T> bz(G.dir + "/fluid.stl", lattice.getUnitConverter().getPhysDeltaX(), T(0.001), RayMode::Robust); setBouzidiBoundary(lattice, geometry, 2, bz, std::vector<int>{1, 3, 4}); }   // curved walls from the STL
  boundary::set<boundary::InterpolatedPressure>(lattice, geometry, 4);
  lattice.setParameter<descriptors::OMEGA>(lattice.getUnitConverter().getLatticeRelaxationFrequency());
  {
    auto& communicator = lattice.getCommunicator(stage::PostCollide()); communicator.clearRequestedCells(); communicator.requestOverlap(1, geometry.getMaterialIndicator({1, 2, 3, 4})); communicator.exchangeRequests();
  }
}

void setInitialValues(MyCase& myCase) {
  auto& lattice = myCase.getLattice(NavierStokes{}); lattice.initialize(); myCase.getGeometry().updateStatistics();
}

void setTemporalValues(MyCase& myCase, std::size_t iT) {
  using T = MyCase::value_t;
  auto& params = myCase.getParameters(); auto& geometry = myCase.getGeometry(); auto& lattice = myCase.getLattice(NavierStokes{}); auto& converter = lattice.getUnitConverter();
  const std::size_t iTramp = converter.getLatticeTime(params.get<parameters::MAX_PHYS_T>() * 0.25); const std::size_t upd = 30;
  if (iT % upd == 0 && iT <= iTramp) {
    PolynomialStartScale<T, std::size_t> scale(iTramp, T(1)); T frac[1] = {}; std::size_t it1[1] = {iT}; scale(frac, it1);
    ProfileF<T> uF; uF.scale = frac[0]; ProfileP<T> pF; pF.scale = frac[0];
    momenta::setPressureAndVelocity(lattice, geometry.getMaterialIndicator(3), pF, uF);
    lattice.setProcessingContext<Array<momenta::FixedVelocityMomentumGeneric::VELOCITY>>(ProcessingContext::Simulation);
    lattice.setProcessingContext<Array<momenta::FixedDensity::RHO>>(ProcessingContext::Simulation);
  }
}

void getResults(MyCase& myCase, util::Timer<MyCase::value_t>& timer, std::size_t iT) {
  using T = MyCase::value_t; using DESCRIPTOR = MyCase::descriptor_t_of<NavierStokes>;
  auto& lattice = myCase.getLattice(NavierStokes{}); auto& params = myCase.getParameters(); const auto& converter = lattice.getUnitConverter();
  const std::size_t nT = converter.getLatticeTime(params.get<parameters::MAX_PHYS_T>()); const std::size_t stat = std::max<std::size_t>(1, nT / 20);
  if (iT % stat == 0) {
    timer.update(iT); timer.printStep(); lattice.getStatistics().print(iT, converter.getPhysTime(iT));
    std::cout << "[FAN] t=" << converter.getPhysTime(iT) << " s  inlet profile Q=" << PROF.Q << " L/s (imposed, from the full run)" << std::endl;
    if (std::isnan(lattice.getStatistics().getAverageRho())) { std::cerr << "NaN - stopping" << std::endl; std::exit(2); }
  }
  // fields for the time average: six dumps in the last quarter of the run
  const std::size_t every = std::max<std::size_t>(1, nT / 24);
  if (iT >= nT * 3 / 4 && (iT - nT * 3 / 4) % every == 0) {
    lattice.setProcessingContext(ProcessingContext::Evaluation);
    SuperVTMwriter3D<T> vtm("stock"); SuperLatticePhysVelocity3D<T, DESCRIPTOR> velocity(lattice, converter); SuperLatticePhysPressure3D<T, DESCRIPTOR> pressure(lattice, converter);
    vtm.addFunctor(velocity); vtm.addFunctor(pressure); if (iT == nT * 3 / 4) vtm.createMasterFile(); vtm.write(iT);
  }
}

void simulate(MyCase& myCase) {
  using T = MyCase::value_t; auto& lattice = myCase.getLattice(NavierStokes{}); const auto& converter = lattice.getUnitConverter();
  const std::size_t nT = converter.getLatticeTime(myCase.getParameters().get<parameters::MAX_PHYS_T>());
  util::Timer<T> timer(nT, myCase.getGeometry().getStatistics().getNvoxel()); timer.start();
  for (std::size_t iT = 0; iT <= nT; ++iT) { setTemporalValues(myCase, iT); lattice.collideAndStream(); getResults(myCase, timer, iT); }
  timer.stop(); timer.printSummary(); { std::ofstream f("fan_state.txt"); f << PROF.Q << " " << PROF.dP << " " << 0.0 << "\n"; }                  // flow and pressure of the full run: the cropped run imposes them
}

int main(int argc, char* argv[]) {
  initialize(&argc, &argv);
  std::string dir = "."; for (int i = 1; i + 1 < argc; ++i) if (std::string(argv[i]) == "--GEOM_DIR") dir = argv[i + 1];
  G.load(dir); PROF.load(dir);
  MyCase::ParametersD params;
  {
    using namespace olb::parameters;
    params.set<PHYS_DELTA_X>(G.dx); params.set<OVERLAP>(1);
    params.set<PHYS_CHAR_VELOCITY>(3.0); params.set<PHYS_CHAR_VISCOSITY>(1.5e-5); params.set<PHYS_CHAR_DENSITY>(1.2); params.set<SMAGORINSKY>(0.1);
    params.set<MAX_PHYS_T>(0.1);
  }
  params.fromCLI(argc, argv);
  Mesh mesh = createMesh(params);
  if (const char* p = std::getenv("OLB_PLATFORM"); p && std::string(p) == "sisd")                    // OLB_PLATFORM=sisd: plain CPU code path in any build (platform cross-checks)
    for (int iC = 0; iC < mesh.getLoadBalancer().size(); ++iC) mesh.getLoadBalancer().setPlatform(iC, Platform::CPU_SISD);
  MyCase myCase(params, mesh);
  prepareGeometry(myCase); prepareLattice(myCase); setInitialValues(myCase); simulate(myCase);
  return 0;
}
