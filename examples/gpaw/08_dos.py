"""Density of states of bulk aluminium with GPAW (denser non-SCF k-grid).

Usage:
    python examples/gpaw/08_dos.py
"""

from ase.build import bulk

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/dos", label="al")
calc.handler_register("lowest-energy", "dos")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 10.0},
        "kpoints": [6, 6, 6],
        "smearing": "fermi",
        "filling": 1000.0,
    },
    module="dos",
    module_args={"kpoints": [10, 10, 10], "width": 0.005, "npoints": 200},
)
calc.run(bulk("Al", "fcc", a=4.05))

dos = calc.instance.res.product["dos"]
index = abs(dos["energies"]).argmin()
print(f"{len(dos['energies'])} energy points, Fermi level {dos['fermi_level']:.6f} Ha")
print(f"DOS at the Fermi level: {dos['dos'][0][index]:.3f} states/Ha")
