from pathlib import Path

import numpy as np
from ase import Atoms, units

import amac.asset.gpaw.handler  # noqa: F401
from amac.engine.handler import normalize_name
from amac.engine.software import Software
from amac.engine.timeout import time_limited

# Vacuum added around a molecule given without a cell (Angstrom); for another
# box, give the image a cell (e.g. atoms.center(vacuum=8.0)), which is kept.
DEFAULT_VACUUM = 6.0
# Hybrid functionals: self-consistent in plane waves only.
HYBRIDS = {
    "PBE0": {"name": "PBE0", "backend": "pw"},
    "HSE06": {"name": "HYB_GGA_XC_HSE06", "fraction": 0.25, "omega": 0.11, "backend": "pw"},
}
HARTREE = units.Hartree
FORCE_AU = units.Hartree / units.Bohr
STRESS_AU = units.Hartree / units.Bohr**3


def hartree_to_ev(value: float) -> float:
    """Hartree -> eV."""
    return value * units.Hartree


def bohr_to_angstrom(value: float) -> float:
    """Bohr -> Angstrom."""
    return value * units.Bohr


def kelvin_to_ev(value: float) -> float:
    """Electronic temperature (K) -> smearing width k_B T (eV)."""
    return value * units.kB


def is_periodic(image: Atoms) -> bool:
    """Return True if the image has a nonzero cell and a periodic direction."""
    return bool(image.cell.any()) and bool(image.pbc.any())


def add_setup_path(path: str | None) -> None:
    """Put the PAW dataset directory of the configuration first in GPAW's search path."""
    if path is None:
        return
    if not Path(path).is_absolute():
        raise ValueError(f"GPAW asset: setup_path must be an absolute path, got {path!r}")
    from gpaw import setup_paths

    if str(path) not in setup_paths:
        setup_paths.insert(0, str(path))


def check_parameters(params: dict, handlers: set[str], periodic: bool) -> None:
    """Refuse, before any calculation, what the GPAW asset cannot run."""
    calc = params.get("calc", {})
    if "mode" not in calc:
        raise ValueError(
            "GPAW asset: give representation numerical-orbitals, plane-waves or real-space-grid "
            "(GPAW has no gaussian basis)"
        )
    if "xc" not in calc:
        raise ValueError("GPAW asset: HF is not supported, use DFT")
    mode, options = next(iter(calc["mode"].items()))
    if mode == "pw" and "ecut" not in options:
        raise ValueError("GPAW asset: plane-waves needs a cutoff")
    if calc["xc"] in HYBRIDS and mode != "pw":
        raise ValueError("GPAW asset: hybrid functionals need representation plane-waves")
    system = params.get("system", {})
    if system.get("reference") == "restricted" and system.get("multiplicity", 1) > 1:
        raise ValueError("GPAW asset: a restricted reference needs multiplicity 1")
    if "stress" in handlers and mode != "pw":
        raise ValueError("GPAW asset: the stress is available with plane-waves only")
    run = params.get("run")
    if run == "band-structure" and not periodic:
        raise ValueError("GPAW asset: band-structure needs a periodic image")
    if run == "dos" and "kpts" in params.get("dos", {}) and not periodic:
        raise ValueError("GPAW asset: dos kpoints need a periodic image")


def check_grid(image: Atoms, grid, name: str = "kpoints") -> None:
    """A grid has three positive integers and 1 along each non-periodic direction."""
    if len(grid) != 3 or any(n < 1 for n in grid):
        raise ValueError(f"GPAW asset: {name} needs three positive integers, got {grid!r}")
    for axis, periodic in enumerate(image.pbc):
        if not periodic and grid[axis] != 1:
            raise ValueError(f"GPAW asset: {name} must be 1 along the non-periodic axis {axis}")


def prepare_atoms(image: Atoms, kpts: dict | None, vacuum: float) -> Atoms:
    """Return the atoms GPAW runs on, always periodic.

    A periodic image needs a k-point grid; a molecule refuses one, gets a cell
    (``vacuum`` Angstrom around it) when it has none, and is computed at Gamma.
    """
    atoms = image.copy()
    if is_periodic(image):
        if not kpts or "size" not in kpts:
            raise ValueError(
                "a periodic image requires a kpoints grid, e.g. [1, 1, 1] for the gamma point"
            )
        check_grid(image, kpts["size"])
    else:
        if kpts:
            raise ValueError("kpoints requires a periodic image (cell and periodic directions)")
        if not atoms.cell.any():
            atoms.center(vacuum=vacuum)
    atoms.pbc = True
    return atoms


def gpaw_arguments(params: dict, natoms: int, periodic: bool, txt: Path) -> dict:
    """Build the keyword arguments of ``GPAW(...)`` from the translated parameters."""
    from gpaw import PW

    calc = params.get("calc", {})
    system = params.get("system", {})
    kwargs = {"txt": str(txt), "xc": HYBRIDS.get(calc["xc"], calc["xc"])}

    mode, options = next(iter(calc["mode"].items()))
    kwargs["mode"] = PW(options["ecut"]) if mode == "pw" else mode
    if "h" in options:
        kwargs["h"] = options["h"]

    if "setups" in calc:
        family, options = next(iter(calc["setups"].items()))
        files = (options or {}).get("files")
        kwargs["setups"] = {"default": family, **files} if files else family

    for key in ("basis", "charge", "nbands", "maxiter"):
        if key in calc:
            kwargs[key] = calc[key]

    kpts = calc.get("kpts", {})
    if periodic:
        kwargs["kpts"] = {"size": tuple(kpts["size"])}
        if "gamma" in kpts:
            kwargs["kpts"]["gamma"] = kpts["gamma"]
    else:
        kwargs["kpts"] = (1, 1, 1)

    occupations = {}
    if "occupations" in calc:
        name, options = next(iter(calc["occupations"].items()))
        occupations = {"name": name, **(options or {})}
    if "width" in system and occupations.get("name") != "tetrahedron-method":
        occupations.setdefault("name", "fermi-dirac")
        occupations["width"] = system["width"]
    if not occupations and not periodic:
        # A molecule runs with pbc=True: avoid GPAW's 0.1 eV default smearing.
        occupations = {"name": "fermi-dirac", "width": 0.0}

    two_s = system.get("multiplicity", 1) - 1
    reference = system.get("reference")
    spinpol = reference == "unrestricted" or (reference is None and two_s > 0)
    if spinpol:
        kwargs["spinpol"] = True
    if two_s > 0:
        kwargs["magmoms"] = [two_s / natoms] * natoms
        occupations["fixmagmom"] = True
    if occupations:
        kwargs["occupations"] = occupations
    return kwargs


def ground_state(atoms: Atoms, handlers: set[str], periodic: bool) -> dict:
    """SCF energy and the observables of the ground state, in Hartree/Bohr."""
    calc = atoms.calc
    energy = atoms.get_potential_energy()
    # Forces and stress first, before any other query of the calculator.
    forces = atoms.get_forces() / FORCE_AU if "forces" in handlers else None
    stress = atoms.get_stress() / STRESS_AU if "stress" in handlers else None
    free = atoms.get_potential_energy(force_consistent=True)
    reference = calc.get_reference_energy()
    nspins = calc.get_number_of_spins()
    nkpts = len(calc.get_ibz_k_points())
    spins_kpts = [(s, k) for s in range(nspins) for k in range(nkpts)]
    shape = (nspins, nkpts, -1)
    results = {
        "energy": {
            "energy": (energy + reference) / HARTREE,
            "free_energy": (free + reference) / HARTREE,
            "reference_energy": reference / HARTREE,
            "relative_energy": energy / HARTREE,
        },
        "fermi_level": fermi_levels(calc),
        "homo_lumo": np.asarray(calc.get_homo_lumo()) / HARTREE,
        "eigenvalues": np.array(
            [calc.get_eigenvalues(kpt=k, spin=s) for s, k in spins_kpts]
        ).reshape(shape) / HARTREE,
        "occupations": np.array(
            [occupation_numbers(calc, k, s, nspins) for s, k in spins_kpts]
        ).reshape(shape),
        "k_points": {"kpts": calc.get_ibz_k_points(), "weights": calc.get_k_point_weights()},
    }
    if nspins == 2:
        results["magnetic_moment"] = {
            "total": float(calc.get_magnetic_moment()),
            "atoms": np.asarray(calc.get_magnetic_moments()),
        }
    if not periodic:
        results["dipole"] = np.asarray(calc.get_dipole_moment()) / units.Bohr
    results["forces"] = forces
    results["stress"] = stress
    return results


def occupation_numbers(calc, kpt: int, spin: int, nspins: int) -> np.ndarray:
    """Occupation of each band of one k-point and spin (0 to 2, or 0 to 1 per spin).

    GPAW 26.11 ``get_occupation_numbers()`` multiplies its internal array by
    the k-point weight in place, which corrupts the forces and the stress
    computed afterwards; ``raw=True`` returns the bare fractions untouched.
    """
    raw = calc.get_occupation_numbers(kpt=kpt, spin=spin, raw=True)
    return np.array(raw) * (2 / nspins)


def fermi_levels(calc) -> float | np.ndarray:
    """Fermi level (Hartree); two levels (up, down) with a fixed magnetic moment."""
    try:
        return float(calc.get_fermi_level()) / HARTREE
    except ValueError:
        return np.asarray(calc.get_fermi_levels()) / HARTREE


def band_structure(atoms: Atoms, settings: dict, nbands: int | None, txt: Path) -> dict:
    """Non-self-consistent bands along a special-point path (Hartree)."""
    path = atoms.cell.bandpath(settings["path"], npoints=settings.get("npoints"))
    extra = {} if nbands is None else {"nbands": nbands}
    calc = atoms.calc.fixed_density(
        kpts=path, symmetry="off", convergence={"bands": "all"}, txt=str(txt), **extra
    )
    bands = calc.band_structure()
    x, special_x, labels = path.get_linear_kpoint_axis()
    return {
        "kpts": path.kpts,
        "x": x,
        "special_x": special_x,
        "labels": labels,
        "energies": bands.energies / HARTREE,
        "fermi_level": float(bands.reference) / HARTREE,
    }


def density_of_states(atoms: Atoms, settings: dict, txt: Path) -> dict:
    """Density of states per spin, energies relative to the Fermi level (Hartree)."""
    calc = atoms.calc
    if "kpts" in settings:
        check_grid(atoms, settings["kpts"], "dos kpoints")
        calc = calc.fixed_density(kpts={"size": tuple(settings["kpts"])}, symmetry="off", txt=str(txt))
    dos = calc.dos(shift_fermi_level=True)
    energies = dos.get_energies(npoints=settings.get("npoints", 100))
    width = settings.get("width", 0.1)
    values = [dos.raw_dos(energies, spin=s, width=width) for s in range(calc.get_number_of_spins())]
    return {
        "energies": np.asarray(energies) / HARTREE,
        "dos": np.array(values) * HARTREE,
        "fermi_level": fermi_levels(calc),
    }


class software_gpaw(Software):
    name = "gpaw"
    alias = ("GPAW", "Gpaw")
    requires_executable = False
    execute_library = True
    transforms = {
        "hartree_to_ev": hartree_to_ev,
        "bohr_to_angstrom": bohr_to_angstrom,
        "kelvin_to_ev": kelvin_to_ev,
    }

    output_file = "gpaw.txt"

    @time_limited
    def calculate(self, instance):
        from gpaw import GPAW, KohnShamConvergenceError

        add_setup_path(self.options.get("setup_path"))
        workdir = Path(instance.ctx.workdir)
        workdir.mkdir(parents=True, exist_ok=True)
        params = self.parameters
        image = instance.props.image
        handlers = {normalize_name(name) for name in instance.props.handler}
        periodic = is_periodic(image)

        check_parameters(params, handlers, periodic)
        atoms = prepare_atoms(image, params.get("calc", {}).get("kpts"), DEFAULT_VACUUM)
        atoms.calc = GPAW(**gpaw_arguments(params, len(atoms), periodic, workdir / self.output_file))

        results = {
            "errors": [],
            "energy": None,
            "forces": None,
            "stress": None,
            "dipole": None,
            "magnetic_moment": None,
            "fermi_level": None,
            "homo_lumo": None,
            "eigenvalues": None,
            "occupations": None,
            "k_points": None,
            "band_structure": None,
            "dos": None,
            "input_geometry": image.copy(),
            "output_geometry": atoms.copy(),
        }
        try:
            results.update(ground_state(atoms, handlers, periodic))
            run = params.get("run")
            if run == "band-structure":
                nbands = params.get("calc", {}).get("nbands")
                results["band_structure"] = band_structure(
                    atoms, params["bands"], nbands, workdir / "gpaw-bands.txt"
                )
            elif run == "dos":
                results["dos"] = density_of_states(atoms, params.get("dos", {}), workdir / "gpaw-dos.txt")
        except KohnShamConvergenceError as error:
            message = str(error) or "Kohn-Sham equations not converged within maxiter iterations"
            results["errors"].append(f"GPAW: {message}")
        return results
