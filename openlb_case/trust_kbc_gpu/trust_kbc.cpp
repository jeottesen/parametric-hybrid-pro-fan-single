/* SIM-TRUST COPY (v1-draft-horses/sim-trust, issue #29, run group R1): openlb_case/stock_fan/stock_fan.cpp with ONE change, the bulk collision.
 * The real case collides with Smagorinsky-BGK (Cs 0.1) and runs at 20x air viscosity because BGK is unstable near tau 0.5 at 0.5 mm.
 * This copy collides with KBC (entropic multi-relaxation, Karlin, Boesch and Chikatamarla 2014, OpenLB collision::KBC, D3Q19 only) plus Guo forcing
 * for the fan slab, so it can run at real air viscosity (--PHYS_CHAR_VISCOSITY 1.5e-5) and show whether the 20x-air ranking holds.
 * Everything else (geometry, Bouzidi walls, open faces, fan controller, dumps) is the real case unchanged; the original header follows.
 * Not the real sim: never used for v0 results; propose it at the review if it proves useful (rule 1). */
/* Stock Hybrid mount in OpenLB, fan isolated as an ACTUATOR SLAB: a thin slab of cells in the blower's outlet channel carries a body force chosen from the measured flow through it so the pressure rise follows the fan curve
 * dP(Q) = Pmax * (1 - (Q/Qmax)^EXP); air reaches it through the real intake (housing without impeller). Geometry: closed fluid-domain STL with Bouzidi curved walls (build_fluid_stl.py).
 * Geometry: fluid.stl (mm), geom_stl.txt, inlet.txt. Velocity inlet on the fan outlet face, convective outflow on the four side faces, bounce-back everywhere else.
 * Adapted from OpenLB's turbulence/nozzle3d and laminar/aneurysm3d examples (GPL-2.0). */
#include <olb.h>
#include <fstream>
#include <cmath>

using namespace olb;
using namespace olb::names;

// Lattice precision: double by default since 2026-11-14 (float scatters up to 15 % per sector between CPU and GPU, double agrees); float with -DFAN_LATTICE_T=float (OLB_LATTICE=float for cpu:build, gpu:build).
// This is set here, not by OpenLB's FLOATING_POINT_TYPE, which only changes the defaults of code outside the lattice.
#ifndef FAN_LATTICE_T
#define FAN_LATTICE_T double
#endif
using MyCase = Case<NavierStokes, Lattice<FAN_LATTICE_T, descriptors::D3Q19<descriptors::FORCE>>>;

/// sim-trust: collision::KBC for D3Q19 lattices. OpenLB's dynamics::Tuple checks every collision against its concept with a D2Q9 PLACEHOLDER descriptor
/// (dynamics/interface.h, CollisionElement), and collision::KBC static_asserts D3Q19, so collision::KBC itself cannot enter a Tuple in 1.9
/// (build log v1-draft-horses-simtrust-build.log). This wrapper hands the concept check BGK for any other lattice and KBC for D3Q19, the only lattice this case runs.
struct KBC3D {
  using parameters = collision::KBC::parameters;
  static std::string getName() { return "KBC3D"; }
  template <typename DESCRIPTOR, typename MOMENTA, typename EQUILIBRIUM>
  using type = std::conditional_t<DESCRIPTOR::d == 3 && DESCRIPTOR::q == 19,
                                  typename collision::KBC::template type<DESCRIPTOR, MOMENTA, EQUILIBRIUM>,
                                  typename collision::BGK::template type<DESCRIPTOR, MOMENTA, EQUILIBRIUM>>;
};
static_assert(MyCase::descriptor_t_of<NavierStokes>::d == 3 && MyCase::descriptor_t_of<NavierStokes>::q == 19, "the KBC copy runs D3Q19 only");

/// sim-trust: KBC collision with Guo forcing (the slab force), built like OpenLB's ForcedBGKdynamics with KBC3D in place of collision::BGK
template <typename T, typename DESCRIPTOR>
using KBCForcedTuple = dynamics::Tuple<T, DESCRIPTOR, momenta::BulkTuple, equilibria::SecondOrder, KBC3D, forcing::Guo<momenta::Forced>>;
using KBCForcedDynamics = KBCForcedTuple<MyCase::value_t, MyCase::descriptor_t_of<NavierStokes>>;

struct VoxelData {                                          // only the grid description is used (no voxel mask in this case)
  int nx = 0, ny = 0, nz = 0, kb = 0; double dx = 0, o[3] = {0, 0, 0}, u[3] = {0, 0, 0}; std::string dir;
  double R[9], t[3], inY = 0, thick = 0, x0 = 0, x1 = 0, z0 = 0, z1 = 0;
  void load(const std::string& d) {
    dir = d; std::ifstream f(d + "/geom_stl.txt"); f >> nx >> ny >> nz >> dx >> o[0] >> o[1] >> o[2] >> u[0] >> u[1] >> u[2] >> kb;
    std::ifstream g(d + "/inlet.txt"); for (int i = 0; i < 9; ++i) g >> R[i]; for (int i = 0; i < 3; ++i) g >> t[i]; g >> inY >> thick >> x0 >> x1 >> z0 >> z1;
    if (!f || !g) { std::cerr << "cannot read geometry from " << d << std::endl; std::exit(1); }
  }
} G;

/// the inlet: a one-cell slab just outside the fan's outlet face (oriented rectangle in the fan frame)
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
    const double th = G.thick * (std::getenv("FAN_LAYERS") ? std::atof(std::getenv("FAN_LAYERS")) : 2.0); output[0] = (l[1] <= G.inY + 1e-9) && (l[1] > G.inY - th - 1e-9) && l[0] >= G.x0 && l[0] <= G.x1 && l[2] >= G.z0 && l[2] <= G.z1;
    return output[0];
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

/// how the STL reader decides inside/outside (DUMP_RAYMODE: 1 FastRayZ, 2 Robust (default), 3 FastRayX, 4 FastRayY, 5 DoubleRay), to test the reader on the stray blocks (#21)
static RayMode stlRayMode() { const char* e = std::getenv("DUMP_RAYMODE"); return e ? static_cast<RayMode>(std::atoi(e)) : RayMode::Robust; }

/// inside = at least two of three STL readers (Robust, FastRayZ, FastRayX) say inside. Each reader classifies whole octree leaves (up to 32 x 16 x 16 cells at 0.3 mm) from a few rays and,
/// for some leaves, gets them wrong, every mode in a different place (#21), so a majority of three modes outvotes the single leaf each one gets wrong.
struct MajorityStl : public IndicatorF3D<MyCase::value_t> {
  using T = MyCase::value_t;
  STLreader<T> robust, rayZ, rayX;
  MajorityStl(const std::string& file, T dx) : robust(file, dx, T(0.001), RayMode::Robust), rayZ(file, dx, T(0.001), RayMode::FastRayZ), rayX(file, dx, T(0.001), RayMode::FastRayX) { this->_myMin = robust.getMin(); this->_myMax = robust.getMax(); }
  bool operator()(bool output[1], const T input[3]) override { bool a = false, b = false, c = false; robust(&a, input); rayZ(&b, input); rayX(&c, input); output[0] = int(a) + int(b) + int(c) >= 2; return output[0]; }
};

void prepareGeometry(MyCase& myCase) {
  using T = MyCase::value_t;
  auto& geometry = myCase.getGeometry();
  geometry.rename(0, 2);                                                       // everything is wall ...
  if (std::getenv("DUMP_RAYMODE") && std::atoi(std::getenv("DUMP_RAYMODE")) == 0) { MajorityStl voted(G.dir + "/fluid.stl", T(G.dx)); geometry.rename(2, 1, voted); }
  else { STLreader<T> fluidI(G.dir + "/fluid.stl", T(G.dx), T(0.001), stlRayMode()); geometry.rename(2, 1, fluidI); }   // ... except the inside of the fluid STL (mm -> m)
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
  geometry.rename(2, 4, xmin); geometry.rename(2, 4, xmax); geometry.rename(2, 4, ymin); geometry.rename(2, 4, ymax);
  geometry.clean(); geometry.checkForErrors(); geometry.print();
}

void prepareLattice(MyCase& myCase) {
  using T = MyCase::value_t;
  auto& params = myCase.getParameters(); auto& geometry = myCase.getGeometry(); auto& lattice = myCase.getLattice(NavierStokes{});
  const T dxm = params.get<parameters::PHYS_DELTA_X>(), uChar = params.get<parameters::PHYS_CHAR_VELOCITY>(), dt = T(std::getenv("LATTICE_U") ? std::atof(std::getenv("LATTICE_U")) : 0.03) * dxm / uChar;   // the characteristic speed (3 m/s) in lattice units; smaller = smaller time step = more stable (env LATTICE_U)
  lattice.setUnitConverter(dxm, dt, T(0.02), uChar, params.get<parameters::PHYS_CHAR_VISCOSITY>(), params.get<parameters::PHYS_CHAR_DENSITY>());
  lattice.getUnitConverter().print();
  auto bulk = geometry.getMaterialIndicator({1, 3, 4});
  // sim-trust: KBC with Guo forcing instead of Smagorinsky-BGK; KBC needs no turbulence model (its entropic stabiliser acts as one), so SMAGORINSKY is unused here
  dynamics::set<KBCForcedDynamics>(lattice, bulk);
  if (std::getenv("NO_BOUZIDI")) dynamics::set<BounceBack>(lattice, geometry, 2);         // plain bounce-back for comparison
  else { STLreader<T> bz(G.dir + "/fluid.stl", lattice.getUnitConverter().getPhysDeltaX(), T(0.001), stlRayMode()); setBouzidiBoundary(lattice, geometry, 2, bz, std::vector<int>{1, 3, 4}); }   // curved walls from the STL
  boundary::set<boundary::InterpolatedPressure>(lattice, geometry, 4);
  lattice.setParameter<descriptors::OMEGA>(lattice.getUnitConverter().getLatticeRelaxationFrequency());
  {
    auto& communicator = lattice.getCommunicator(stage::PostCollide()); communicator.clearRequestedCells(); communicator.requestOverlap(1, geometry.getMaterialIndicator({1, 2, 3, 4})); communicator.exchangeRequests();
  }
}

void setInitialValues(MyCase& myCase) {
  auto& lattice = myCase.getLattice(NavierStokes{}); lattice.initialize(); myCase.getGeometry().updateStatistics();
}

struct FanState { double Q = 0, dP = 0, dPcmd = 0, uMean = 0; } FAN;
static double envd(const char* n, double d) { return std::getenv(n) ? std::atof(std::getenv(n)) : d; }

/// the fan: every 30 steps measure the flow through the slab and set the body force from the fan curve (relaxed)
void setTemporalValues(MyCase& myCase, std::size_t iT) {
  using T = MyCase::value_t; using DESCRIPTOR = MyCase::descriptor_t_of<NavierStokes>;
  auto& params = myCase.getParameters(); auto& geometry = myCase.getGeometry(); auto& lattice = myCase.getLattice(NavierStokes{}); auto& converter = lattice.getUnitConverter();
  if (iT % 30 != 0) return;
  const double Qmax = envd("FAN_QMAX_LS", 1.65) * 1e-3, Pmax = envd("FAN_PMAX_PA", 82.0), EXPN = envd("FAN_EXP", 2.0), layers = envd("FAN_LAYERS", 2.0), alpha = 0.2;
  const std::size_t iTramp = converter.getLatticeTime(params.get<parameters::MAX_PHYS_T>() * 0.25);
  // flow through the slab: mean normal speed x slab volume / thickness
  const double n[3] = {-G.R[1], -G.R[4], -G.R[7]};                       // flow direction = R (0,-1,0)
  lattice.setProcessingContext(ProcessingContext::Evaluation);
  SuperLatticePhysVelocity3D<T, DESCRIPTOR> vel(lattice, converter);
  SuperAverage3D<T> avg(vel, geometry, 3); T out[3] = {0, 0, 0}; int in[1] = {0}; avg(out, in);
  const double un = out[0] * n[0] + out[1] * n[1] + out[2] * n[2]; const double th = G.thick * envd("FAN_LAYERS", 2.0);
  const double N = (double)geometry.getStatistics().getNvoxel(3); FAN.uMean = un; FAN.Q = un * (N * G.dx * G.dx * G.dx) / th;
  const double r = std::pow(std::max(0.0, std::min(1.0, FAN.Q / Qmax)), EXPN); const double target = Pmax * (1.0 - r) * (iT < iTramp ? (double)iT / iTramp : 1.0);
  FAN.dPcmd = (iT == 0) ? target : (1 - alpha) * FAN.dPcmd + alpha * target;
  const double dt = converter.getPhysDeltaT(), a_lat = FAN.dPcmd / (1.2 * th) * dt * dt / G.dx;       // acceleration (m/s^2) -> lattice
  Vector<T, 3> f{T(a_lat * n[0]), T(a_lat * n[1]), T(a_lat * n[2])};
  fields::set<descriptors::FORCE>(lattice, geometry.getMaterialIndicator(3), f);
  lattice.setProcessingContext<Array<descriptors::FORCE>>(ProcessingContext::Simulation);
}

void getResults(MyCase& myCase, util::Timer<MyCase::value_t>& timer, std::size_t iT) {
  using T = MyCase::value_t; using DESCRIPTOR = MyCase::descriptor_t_of<NavierStokes>;
  auto& lattice = myCase.getLattice(NavierStokes{}); auto& params = myCase.getParameters(); const auto& converter = lattice.getUnitConverter();
  const std::size_t nT = converter.getLatticeTime(params.get<parameters::MAX_PHYS_T>()); const std::size_t stat = std::max<std::size_t>(1, nT / 20);
  if (iT % stat == 0) {
    timer.update(iT); timer.printStep(); lattice.getStatistics().print(iT, converter.getPhysTime(iT));
    std::cout << "[FAN] t=" << converter.getPhysTime(iT) << " s  Q=" << FAN.Q * 1e3 << " L/s  slab speed=" << FAN.uMean << " m/s  dP commanded=" << FAN.dPcmd << " Pa" << std::endl;
    if (std::isnan(lattice.getStatistics().getAverageRho())) { std::cerr << "NaN - stopping" << std::endl; std::exit(2); }
  }
  // fields for the time average: seven dumps in the last quarter of the run (DUMP_FROM = start as a fraction of the run, DUMP_DIV: one dump every nT / DUMP_DIV steps, DUMP_COMPRESS=1: zlib, off by default: it took about 4 of the 7 s per dump and saved only a quarter of the disk)
  const std::size_t every = std::max<std::size_t>(1, nT / (std::size_t)envd("DUMP_DIV", 24)), from = (std::size_t)(nT * envd("DUMP_FROM", 0.75));
  if (iT >= from && (iT - from) % every == 0) {
    lattice.setProcessingContext(ProcessingContext::Evaluation);
    SuperVTMwriter3D<T> vtm("stock", 1, true, envd("DUMP_COMPRESS", 0) != 0); SuperLatticePhysVelocity3D<T, DESCRIPTOR> velocity(lattice, converter); SuperLatticePhysPressure3D<T, DESCRIPTOR> pressure(lattice, converter);
    vtm.addFunctor(velocity); vtm.addFunctor(pressure); if (iT == from) vtm.createMasterFile(); vtm.write(iT);
  }
}

void simulate(MyCase& myCase) {
  using T = MyCase::value_t; auto& lattice = myCase.getLattice(NavierStokes{}); const auto& converter = lattice.getUnitConverter();
  const std::size_t nT = converter.getLatticeTime(myCase.getParameters().get<parameters::MAX_PHYS_T>());
  util::Timer<T> timer(nT, myCase.getGeometry().getStatistics().getNvoxel()); timer.start();
  for (std::size_t iT = 0; iT <= nT; ++iT) { setTemporalValues(myCase, iT); lattice.collideAndStream(); getResults(myCase, timer, iT); }
  timer.stop(); timer.printSummary(); { std::ofstream f("fan_state.txt"); f << FAN.Q * 1e3 << " " << FAN.dPcmd << " " << FAN.uMean << "\n"; }
}

int main(int argc, char* argv[]) {
  initialize(&argc, &argv);
  std::string dir = "."; for (int i = 1; i + 1 < argc; ++i) if (std::string(argv[i]) == "--GEOM_DIR") dir = argv[i + 1];
  G.load(dir);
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
  prepareGeometry(myCase);
  if (std::getenv("DUMP_GEOMETRY")) {   // DUMP_GEOMETRY=1: write the material numbers of the grid as VTK and stop (looks for cells the STL reader got wrong, #21)
    SuperVTMwriter3D<MyCase::value_t> vtm("geometry"); SuperGeometryF<MyCase::value_t, 3> materials(myCase.getGeometry());
    vtm.addFunctor(materials); vtm.write(0); return 0;
  }
  prepareLattice(myCase); setInitialValues(myCase); simulate(myCase);
  return 0;
}
