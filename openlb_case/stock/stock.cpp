/* Stock Hybrid mount in OpenLB: same voxel geometry, flow rate and domain as the numba solver runs, but with Smagorinsky LES at real air viscosity.
 * Geometry from geom.bin / geom.txt (export_voxels.py). Velocity inlet on the fan outlet face, convective outflow on the four side faces, bounce-back everywhere else.
 * Adapted from OpenLB's turbulence/nozzle3d and laminar/aneurysm3d examples (GPL-2.0). */
#include <olb.h>
#include <fstream>
#include <cmath>

using namespace olb;
using namespace olb::names;

using MyCase = Case<NavierStokes, Lattice<float, descriptors::D3Q19<>>>;

struct VoxelData {
  int nx = 0, ny = 0, nz = 0, kb = 0; double dx = 0, o[3] = {0, 0, 0}, u[3] = {0, 0, 0}; std::vector<unsigned char> v;
  void load(const std::string& dir) {
    std::ifstream t(dir + "/geom.txt"); t >> nx >> ny >> nz >> dx >> o[0] >> o[1] >> o[2] >> u[0] >> u[1] >> u[2] >> kb;
    v.resize((std::size_t)nx * ny * nz); std::ifstream b(dir + "/geom.bin", std::ios::binary); b.read(reinterpret_cast<char*>(v.data()), v.size());
    if (!t || !b) { std::cerr << "cannot read geometry from " << dir << std::endl; std::exit(1); }
  }
  unsigned char at(int ix, int iy, int iz) const { return (ix < 0 || iy < 0 || iz < 0 || ix >= nx || iy >= ny || iz >= nz) ? 1 : v[((std::size_t)ix * ny + iy) * nz + iz]; }
} G;
double NODE_OFFSET = 0.0;   // node i sits at origin + (i + NODE_OFFSET) * dx

/// mode 0: every cell that is not solid (fluid or inlet) and not on the outer layer, mode 1: inlet cells
template <typename S>
class VoxelIndicator : public IndicatorF3D<S> {
  int _mode;
public:
  explicit VoxelIndicator(int mode) : _mode(mode) {
    this->_myMin = {S(G.o[0] - G.dx), S(G.o[1] - G.dx), S(G.o[2] - G.dx)};
    this->_myMax = {S(G.o[0] + (G.nx + 1) * G.dx), S(G.o[1] + (G.ny + 1) * G.dx), S(G.o[2] + (G.nz + 1) * G.dx)};
  }
  bool operator()(bool output[], const S input[]) override {
    const int ix = (int)std::floor((input[0] - G.o[0]) / G.dx - NODE_OFFSET + 0.5), iy = (int)std::floor((input[1] - G.o[1]) / G.dx - NODE_OFFSET + 0.5), iz = (int)std::floor((input[2] - G.o[2]) / G.dx - NODE_OFFSET + 0.5);
    const unsigned char c = G.at(ix, iy, iz);
    if (_mode == 1) output[0] = (c == 2);
    else output[0] = (c != 1) && ix > 0 && iy > 0 && iz > 0 && ix < G.nx - 1 && iy < G.ny - 1 && iz < G.nz - 1;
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

void prepareGeometry(MyCase& myCase) {
  using T = MyCase::value_t;
  auto& geometry = myCase.getGeometry();
  geometry.rename(0, 2);                                      // everything is wall ...
  VoxelIndicator<T> fluidI(0); geometry.rename(2, 1, fluidI);  // ... except the fluid cells
  VoxelIndicator<T> inletI(1); geometry.rename(1, 3, inletI);  // velocity inlet cells (fan outlet face)
  // open (convective outflow) layers on the four side faces, above the bed, kept 2 cells away from the corners and the lid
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
  dynamics::set<SmagorinskyBGKdynamics>(lattice, bulk);
  lattice.setParameter<collision::LES::SMAGORINSKY>(params.get<parameters::SMAGORINSKY>());
  dynamics::set<BounceBack>(lattice, geometry, 2);
  dynamics::set<EquilibriumBoundarySecondOrder>(lattice, geometry, 3);   // inlet cells: equilibrium at fixed density 1 and the set velocity every step (same idea as the numba solver; independent of the surface orientation)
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
    AnalyticalConst3D<T, T> uF(T(G.u[0] * frac[0]), T(G.u[1] * frac[0]), T(G.u[2] * frac[0]));
    momenta::setVelocity(lattice, geometry.getMaterialIndicator(3), uF);
    lattice.setProcessingContext<Array<momenta::FixedVelocityMomentumGeneric::VELOCITY>>(ProcessingContext::Simulation);
  }
}

void getResults(MyCase& myCase, util::Timer<MyCase::value_t>& timer, std::size_t iT) {
  using T = MyCase::value_t; using DESCRIPTOR = MyCase::descriptor_t_of<NavierStokes>;
  auto& lattice = myCase.getLattice(NavierStokes{}); auto& params = myCase.getParameters(); const auto& converter = lattice.getUnitConverter();
  const std::size_t nT = converter.getLatticeTime(params.get<parameters::MAX_PHYS_T>()); const std::size_t stat = std::max<std::size_t>(1, nT / 20);
  if (iT % stat == 0) {
    timer.update(iT); timer.printStep(); lattice.getStatistics().print(iT, converter.getPhysTime(iT));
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
  timer.stop(); timer.printSummary();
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
  Mesh mesh = createMesh(params); MyCase myCase(params, mesh);
  prepareGeometry(myCase); prepareLattice(myCase); setInitialValues(myCase); simulate(myCase);
  return 0;
}
