"""Triplet O2 (multiplicity 3) with GPAW in LCAO mode.

Usage:
    python examples/gpaw/04_open_shell.py
"""

from ase.build import molecule

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/open_shell", label="o2")
calc.handler_register("lowest-energy", "magnetic-moment", "fermi-level")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": "numerical-orbitals",
        "basis": "dzp",
        "multiplicity": 3,
        "reference": "unrestricted",
    },
    module="single-point",
)
calc.run(molecule("O2"))

product = calc.instance.res.product
print(f"Triplet O2 energy:   {product['lowest-energy']:.8f} Ha")
print(f"Magnetic moment:     {product['magnetic-moment']['total']:.3f} muB")
print(f"Fermi levels (up, down): {product['fermi-level']} Ha")
