"""Bulk aluminium (fcc) with GPAW: Marzari-Vanderbilt smearing at 1000 K.

Usage:
    python examples/gpaw/06_metal_smearing.py
"""

from ase.build import bulk

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/metal_smearing", label="al")
calc.handler_register("lowest-energy", "energy-resume", "fermi-level")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 10.0},
        "kpoints": [6, 6, 6],
        "smearing": "marzari-vanderbilt",
        "filling": 1000.0,
    },
    module="single-point",
)
calc.run(bulk("Al", "fcc", a=4.05))

product = calc.instance.res.product
print(f"Al energy (T=0):  {product['lowest-energy']:.8f} Ha")
print(f"Al free energy:   {product['energy-resume']['free_energy']:.8f} Ha")
print(f"Fermi level:      {product['fermi-level']:.6f} Ha")
