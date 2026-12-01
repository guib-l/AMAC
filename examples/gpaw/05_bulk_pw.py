"""Bulk silicon (diamond) with GPAW: plane waves, 4x4x4 k-points, stress.

Usage:
    python examples/gpaw/05_bulk_pw.py
"""

from ase.build import bulk

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/bulk_pw", label="si")
calc.handler_register("lowest-energy", "stress", "k-points")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 12.0},
        "kpoints": [4, 4, 4],
    },
    module="single-point",
)
calc.run(bulk("Si", "diamond", a=5.43))

product = calc.instance.res.product
print(f"Si energy:       {product['lowest-energy']:.8f} Ha")
print(f"Stress (Ha/Bohr^3, Voigt): {product['stress']}")
print(f"Irreducible k-points: {len(product['k-points']['kpts'])}")
