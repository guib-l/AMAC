# GPAW examples

GPAW runs in-process: no executable. The `gpaw` section of `config-amac.json`
is optional:

```json
{"software": {"gpaw": {"setup_path": "/abs/path/to/gpaw-setups", "vacuum": 6.0}}}
```

- `setup_path`: absolute directory of the PAW datasets and LCAO basis sets,
  searched first (AMAC never reads `GPAW_SETUP_PATH`).
- `vacuum`: vacuum (Å) put around a molecule given without a cell, 6 by default.

Python packages: `gpaw` (with its PAW datasets), `ase`.

| Script | Content |
|---|---|
| `01_single_point_lcao.py` | water, LCAO `dzp`, PBE, HOMO-LUMO and dipole |
| `02_single_point_pw.py` | water, plane waves (15 Ha), forces |
| `03_single_point_fd.py` | water, real-space grid (0.4 Bohr) |
| `04_open_shell.py` | triplet O2, magnetic moment |
| `05_bulk_pw.py` | bulk Si, 4x4x4 k-points, stress |
| `06_metal_smearing.py` | bulk Al, Marzari-Vanderbilt smearing at 1000 K |
| `07_band_structure.py` | Si band structure along GXWKL |
| `08_dos.py` | Al density of states, denser non-SCF k-grid |
| `09_slab.py` | Al(111) slab, `pbc = (T, T, F)`, 6x6x1 k-points |
| `10_hybrid_pw.py` | PBE0 in plane waves (fails without libxc) |

## What the asset does

- Methods: DFT only. `representation` must be `numerical-orbitals` (with
  `basis`), `plane-waves` (with `cutoff`) or `real-space-grid`; GPAW has no
  gaussian basis.
- Modules: `single-point`, `band-structure`, `dos`. Optimization, molecular
  dynamics, frequencies, transition states and excited states are not
  supported: GPAW only does them through ASE.
- Functionals: `lda`, `pbe`, `revpbe`, `rpbe`, `pbesol`, `pbe0`, `hse06`
  (hybrids in plane waves only). `pbesol`, `pbe0` and `hse06` need a GPAW
  compiled with libxc.
- Not supported: `scf-tol` (GPAW's criterion is per valence electron),
  `grid`, `dispersion`, `density-cutoff`, `level-shift`, `density-fitting`,
  `aux-basis`, `restricted-open`, `gaussian` smearing, solvation.
- Units: energies in Hartree (absolute: GPAW energy + reference energy of the
  atoms), forces in Hartree/Bohr, stress in Hartree/Bohr³, dipole in e·Bohr.
  DOS energies are relative to the Fermi level.

## Periodic boundaries

GPAW always runs with `pbc=True`:

- a periodic image needs `kpoints` (1 along a non-periodic axis of a slab);
- a molecule refuses `kpoints`, is put in a cell with `vacuum` Å around it
  when it has none, and is computed at Gamma without smearing.

Consequences: the box size is a convergence parameter (interaction with the
periodic images); a charged molecule gets a compensating background, so its
energy depends on the box; a polar slab has no dipole correction.
