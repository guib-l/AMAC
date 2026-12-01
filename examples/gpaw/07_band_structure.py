"""Band structure of bulk silicon along G-X-W-K-L with GPAW.

Usage:
    python examples/gpaw/07_band_structure.py
"""

from ase.build import bulk

from amac.amac import AMAC

calc = AMAC(software="gpaw", workdir=".run/gpaw/band_structure", label="si")
calc.handler_register("lowest-energy", "band-structure")
calc.parameters_register(
    method="dft",
    method_args={
        "functional": "pbe",
        "representation": {"value": "plane-waves", "cutoff": 12.0},
        "kpoints": [4, 4, 4],
        "bands": 8,
    },
    module="band-structure",
    module_args={"path": "GXWKL", "npoints": 40},
)
calc.run(bulk("Si", "diamond", a=5.43))

bands = calc.instance.res.product["band-structure"]
energies = (bands["energies"] - bands["fermi_level"]) * 27.211386
print(f"Path {''.join(bands['labels'])}, {len(bands['kpts'])} k-points, shape {energies.shape}")
valence = energies[..., :4].max()
conduction = energies[..., 4:].min()
print(f"Indirect gap along the path: {conduction - valence:.3f} eV")
