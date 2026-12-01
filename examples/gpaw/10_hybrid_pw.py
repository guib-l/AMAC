"""PBE0 single-point energy of water with GPAW in plane waves.

Hybrid functionals need plane waves. This build of GPAW has no libxc, so PBE0
is expected to fail with "GPAW not compiled with LibXC".

Usage:
    python examples/gpaw/10_hybrid_pw.py
"""

from ase.build import molecule

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/hybrid_pw", label="water")
calc.handler_register("lowest-energy")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe0",
        "representation": {"value": "plane-waves", "cutoff": 15.0},
    },
    module="single-point",
)
calc.run(molecule("H2O"))

print(f"PBE0/PW(15 Ha) energy: {calc.instance.res.product['lowest-energy']:.8f} Ha")
