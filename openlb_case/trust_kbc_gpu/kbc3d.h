/* sim-trust (issue #29, R1): the KBC3D collision wrapper of trust_kbc.cpp, in a header so that OpenLB's generated GPU file can see it.
 * In mixed CPU/GPU builds OpenLB writes build/olbcuda.cu with explicit instantiations of every GPU operator the case uses; that file includes only <olb.h>
 * (default.mixed.mk), so a type defined in the case's .cpp is "undefined" there (build log v1-draft-horses-simtrust-build-kbc.log). The Makefile adds this
 * header to the generated file's includes; trust_kbc.cpp includes it as well. */
#ifndef SIM_TRUST_KBC3D_H
#define SIM_TRUST_KBC3D_H
#include <olb.h>
#include <string>
#include <type_traits>

/// collision::KBC for D3Q19 lattices. OpenLB's dynamics::Tuple checks every collision against its concept with a D2Q9 PLACEHOLDER descriptor
/// (dynamics/interface.h, CollisionElement), and collision::KBC static_asserts D3Q19, so collision::KBC itself cannot enter a Tuple in OpenLB 1.9
/// (build log v1-draft-horses-simtrust-build.log). This wrapper hands the concept check BGK for any other lattice and KBC for D3Q19, the only lattice the case runs.
/// Global namespace on purpose: the generated instantiations name it unqualified.
struct KBC3D {
  using parameters = olb::collision::KBC::parameters;
  static std::string getName() { return "KBC3D"; }
  template <typename DESCRIPTOR, typename MOMENTA, typename EQUILIBRIUM>
  using type = std::conditional_t<DESCRIPTOR::d == 3 && DESCRIPTOR::q == 19,
                                  typename olb::collision::KBC::template type<DESCRIPTOR, MOMENTA, EQUILIBRIUM>,
                                  typename olb::collision::BGK::template type<DESCRIPTOR, MOMENTA, EQUILIBRIUM>>;
};
#endif
