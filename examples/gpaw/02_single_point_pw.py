"""PBE single-point energy and forces of water with GPAW in plane waves.

Usage:
    python examples/gpaw/02_single_point_pw.py
"""

from ase.build import molecule

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/single_point_pw", label="water")
calc.handler_register("lowest-energy", "forces")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 15.0},
        "pseudopotential": "paw",
    },
    module="single-point",
)
calc.run(molecule("H2O"))

product = calc.instance.res.product
print(f"PBE/PW(15 Ha) energy: {product['lowest-energy']:.8f} Ha")
print("Forces (Ha/Bohr):")
print(product["forces"])
