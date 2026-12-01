"""PBE single-point energy of water with GPAW on a real-space grid.

Usage:
    python examples/gpaw/03_single_point_fd.py
"""

from ase.build import molecule

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/single_point_fd", label="water")
calc.handler_register("lowest-energy")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "real-space-grid", "spacing": 0.4},
    },
    module="single-point",
)
calc.run(molecule("H2O"))

print(f"PBE/FD(h = 0.4 Bohr) energy: {calc.instance.res.product['lowest-energy']:.8f} Ha")
