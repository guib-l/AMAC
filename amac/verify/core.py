"""Core checks: Python version, mandatory dependencies, configuration."""

from __future__ import annotations

import importlib
import platform
import sys

from amac.verify.hpc import check_hpc, check_software_hpc
from amac.verify.registry import SoftwareEntry, load_registry
from amac.verify.report import Report
from amac.verify.software import check_software, install_hint

PYTHON_MIN = (3, 12)
DEPENDENCIES = ("numpy", "ase", "pip", "amac", "h5py")


def check_core(report: Report, config: dict) -> None:
    """Run the checks that do not depend on a particular software."""
    check_python(report)
    dependencies_ok = check_dependencies(report)
    check_schema(report, config, dependencies_ok)
    check_hpc(report, config)


def check_python(report: Report) -> None:
    """Check the Python version."""
    ok = sys.version_info >= PYTHON_MIN
    report.add("core", "python", "ok" if ok else "fail", platform.python_version())


def check_dependencies(report: Report) -> bool:
    """Import the mandatory dependencies and report their version.

    Returns:
        True when every dependency is importable.
    """
    ok = True
    for name in DEPENDENCIES:
        try:
            module = importlib.import_module(name)
        except ImportError as error:
            report.add("core", name, "fail", f"not importable ({error}) → {install_hint(name)}")
            ok = False
        else:
            report.add("core", name, "ok", getattr(module, "__version__", "unknown version"))
    return ok


def check_schema(report: Report, config: dict, dependencies_ok: bool) -> None:
    """Check the structure of the configuration (roadmap 1.2).

    Unknown keys are ignored: only the keys AMAC actually reads matter.
    """
    if "software" not in config:
        report.add("core", "config", "fail", "missing 'software' section")
        return
    sections = config["software"]
    if not isinstance(sections, dict):
        report.add("core", "config", "fail", "'software' must be a JSON object")
        return
    if not dependencies_ok:
        report.add("core", "config", "skip", "software names not checked (missing dependency)")
        return
    check_sections(report, sections, config)


def check_sections(report: Report, sections: dict, config: dict) -> None:
    """Check every registered software against its ``software.<name>`` section."""
    # Importing amac.asset registers every asset; it needs numpy and ase.
    from amac.asset import Software

    consumed: set[str] = set()
    for entry in load_registry():
        keys = [key for key in sections if _matches_entry(entry, key)]
        consumed.update(keys)
        if not keys:
            report.add(
                entry.name,
                "software",
                "fail",
                "not configured (no section in the configuration file)",
            )
            continue
        key = keys[0]
        for _ in keys[1:]:
            report.add(entry.name, "config", "warn", f"duplicate section {key!r}")
        section = sections[key]
        if not isinstance(section, dict):
            report.add(entry.name, "config", "fail", "section must be a JSON object")
            continue
        soft = Software._registry.get(entry.name.upper())
        if soft is None:
            report.add(
                entry.name,
                "software",
                "fail",
                "listed in software.json but not registered by amac.asset",
            )
            continue

        check_software(report, soft, section)
        check_software_hpc(report, soft, config, section)

    for key in sections:
        if key not in consumed:
            report.add(key, "software", "fail", "unknown software")


def _matches_entry(entry: SoftwareEntry, key: str) -> bool:
    """True if the section ``key`` names the software or one of its aliases."""
    upper = key.upper()
    return upper == entry.name.upper() or any(upper == alias.upper() for alias in entry.aliases)
