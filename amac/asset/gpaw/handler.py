from amac.engine.handler import handler

__all__ = [
    "lowest_energy",
    "energy_resume",
    "forces",
    "stress",
    "final_geometry",
    "dipole",
    "magnetic_moment",
    "fermi_level",
    "homo_lumo",
    "eigenvalues",
    "occupations",
    "k_points",
    "band_structure",
    "dos",
]


@handler(software="gpaw", name="lowest_energy")
def lowest_energy(results):
    """Absolute total energy extrapolated to T=0 (Hartree), None if the SCF failed."""
    return (results["energy"] or {}).get("energy")


@handler(software="gpaw", name="energy_resume")
def energy_resume(results):
    """Absolute energy, free energy, reference and native relative energy (Hartree)."""
    return results["energy"]


@handler(software="gpaw", name="forces")
def forces(results):
    """Forces on the atoms (Hartree/Bohr)."""
    return results["forces"]


@handler(software="gpaw", name="stress")
def stress(results):
    """Stress tensor in Voigt order xx, yy, zz, yz, xz, xy (Hartree/Bohr^3), plane waves only."""
    return results["stress"]


@handler(software="gpaw", name="final_geometry")
def final_geometry(results):
    """Geometry actually computed (ase.Atoms): a molecule carries the cell it was put in."""
    return results["output_geometry"]


@handler(software="gpaw", name="dipole")
def dipole(results):
    """Dipole moment (e.Bohr), for a non-periodic input image only."""
    return results["dipole"]


@handler(software="gpaw", name="magnetic_moment")
def magnetic_moment(results):
    """Total and per-atom magnetic moments (Bohr magneton), spin-polarised runs only."""
    return results["magnetic_moment"]


@handler(software="gpaw", name="fermi_level")
def fermi_level(results):
    """Fermi level (Hartree); two values (up, down) with a fixed magnetic moment."""
    return results["fermi_level"]


@handler(software="gpaw", name="homo_lumo")
def homo_lumo(results):
    """HOMO and LUMO energies (Hartree)."""
    return results["homo_lumo"]


@handler(software="gpaw", name="eigenvalues")
def eigenvalues(results):
    """Kohn-Sham eigenvalues, shape (spin, k-point, band) (Hartree)."""
    return results["eigenvalues"]


@handler(software="gpaw", name="occupations")
def occupations(results):
    """Occupation numbers, shape (spin, k-point, band)."""
    return results["occupations"]


@handler(software="gpaw", name="k_points")
def k_points(results):
    """Irreducible k-points (fractional coordinates) and their weights."""
    return results["k_points"]


@handler(software="gpaw", name="band_structure")
def band_structure(results):
    """Band structure along the path: ``kpts``, ``x``, ``special_x``, ``labels``,
    ``energies`` (spin, k-point, band) and ``fermi_level`` (Hartree)."""
    return results["band_structure"]


@handler(software="gpaw", name="dos")
def dos(results):
    """Density of states: ``energies`` relative to the Fermi level (Hartree),
    ``dos`` per spin (states/Hartree) and absolute ``fermi_level`` (Hartree)."""
    return results["dos"]
