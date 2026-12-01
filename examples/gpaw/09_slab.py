"""Al(111) slab, 3 layers, periodic in x and y only, with GPAW.

GPAW runs with periodic boundaries everywhere: the vacuum along z separates
the slab from its images (no dipole correction).

Usage:
    python examples/gpaw/09_slab.py
"""

from ase.build import fcc111

from amac.amac import AMAC

slab = fcc111("Al", size=(1, 1, 3), vacuum=6.0)  # pbc = (True, True, False)

calc = AMAC(software="gpaw", workdir=".run/gpaw/slab", label="al111")
calc.handler_register("lowest-energy", "fermi-level")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 10.0},
        "kpoints": [6, 6, 1],
        "smearing": "fermi",
        "filling": 1000.0,
    },
    module="single-point",
)
calc.run(slab)

product = calc.instance.res.product
print(f"Al(111) slab energy: {product['lowest-energy']:.8f} Ha")
print(f"Fermi level:         {product['fermi-level']:.6f} Ha")
