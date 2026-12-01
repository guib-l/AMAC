"""PBE single-point energy of water with GPAW in LCAO mode (dzp basis).

The molecule is put in a periodic cell with 6 Å of vacuum and computed at Gamma.

Usage:
    python examples/gpaw/01_single_point_lcao.py
"""

from ase.build import molecule

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/single_point_lcao", label="water")
calc.handler_register("lowest-energy", "energy-resume", "homo-lumo", "dipole")
calc.parameters_register(
    method="dft",
    method_args={"functional": "pbe", "representation": "numerical-orbitals", "basis": "dzp"},
    module="single-point",
)
calc.run(molecule("H2O"))

product = calc.instance.res.product
homo, lumo = product["homo-lumo"]
print(f"PBE/dzp energy:        {product['lowest-energy']:.8f} Ha")
print(f"GPAW relative energy:  {product['energy-resume']['relative_energy']:.8f} Ha")
print(f"HOMO-LUMO gap:         {(lumo - homo) * 27.211386:.3f} eV")
print(f"Dipole (e.Bohr):       {product['dipole']}")
