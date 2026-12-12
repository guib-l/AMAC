"""Tests of the AMAC installation check (roadmap Phase 1)."""

import pytest

from amac.asset import Software
from amac.verify import check
from amac.verify.__main__ import main
from amac.verify.registry import load_registry


def checks_of(report, scope):
    """Checks of one scope, in report order."""
    return [check for check in report.checks if check.scope == scope]


def test_empty_config_is_ready():
    report = check({"software": {}})
    assert not report.failed
    assert [item.name for item in checks_of(report, "core")] == [
        "python",
        "numpy",
        "ase",
        "pip",
        "amac",
        "h5py",
    ]


def test_missing_software_section():
    report = check({})
    assert report.failed
    assert checks_of(report, "core")[-1].name == "config"


def test_unknown_software():
    report = check({"software": {"nope": {}}})
    assert report.failed
    assert checks_of(report, "nope")[-1].scope == "nope"


@pytest.mark.parametrize("name", ["dftb+", "DFTB+", "molcas", "OpenMolcas"])
def test_alias_is_accepted(name):
    assert not check({"software": {name: {}}}).failed


def test_alias_is_resolved_for_module_software():
    report = check({"software": {"PySCF": {}}})
    checks = checks_of(report, "pyscf")
    assert not any(item.name == "software" for item in checks)
    assert any(item.name == "module" for item in checks)


def test_section_must_be_object():
    report = check({"software": {"pyscf": []}})
    assert report.failed
    assert "JSON object" in checks_of(report, "pyscf")[-1].message


def test_duplicate_section_is_only_a_warning():
    report = check({"software": {"dftb+": {}, "DFTB+": {}}})
    assert not report.failed
    checks = checks_of(report, "dftb+")
    assert any(item.name == "config" and item.status == "warn" for item in checks)


def test_cli_exit_code(tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"software": {}}')
    assert main([str(path)]) == 0
    path.write_text('{"software": {"nope": {}}}')
    assert main([str(path)]) == 1


def test_unconfigured_software_is_only_a_warning():
    report = check({"software": {"orca": {}}})
    assert not report.failed
    checks = checks_of(report, "orca")
    assert checks[-1].name == "executable"
    assert checks[-1].status == "warn"


def test_executable_is_ready(fake_executable):
    report = check({"software": {"dftb+": {"executable": str(fake_executable)}}})
    assert not report.failed
    assert checks_of(report, "dftb+")[-1].status == "ok"


def test_executable_must_exist(tmp_path):
    report = check({"software": {"dftb+": {"executable": str(tmp_path / "nope")}}})
    assert report.failed
    assert "not found" in checks_of(report, "dftb+")[-1].message


def test_executable_must_be_absolute():
    report = check({"software": {"dftb+": {"executable": "dftb+"}}})
    assert report.failed
    assert "must be absolute" in checks_of(report, "dftb+")[-1].message


def test_executable_must_be_executable(tmp_path):
    path = tmp_path / "not-executable"
    path.write_text("#!/bin/sh\nexit 0\n")
    report = check({"software": {"dftb+": {"executable": str(path)}}})
    assert report.failed
    assert "not executable" in checks_of(report, "dftb+")[-1].message


def test_env_values_must_be_strings():
    report = check({"software": {"dftb+": {"env": {"OMP_NUM_THREADS": 4}}}})
    assert not report.failed
    checks = checks_of(report, "dftb+")
    assert checks[-1].status == "warn"
    assert "not a string" in checks[-1].message


def test_env_is_ok_with_strings():
    report = check({"software": {"dftb+": {"env": {"A": "b"}}}})
    checks = checks_of(report, "dftb+")
    assert checks[-1].name == "env"
    assert checks[-1].status == "ok"


def test_registry_lists_every_supported_software():
    registry = load_registry()
    implemented = [entry for entry in registry if entry.name.upper() in Software._registry]
    assert len(implemented) == 6


def test_registry_matches_asset_classes():
    registry = {
        entry.name.upper(): entry
        for entry in load_registry()
        if entry.name.upper() in Software._registry
    }
    classes = {
        soft for soft in Software._registry.values() if soft.__module__.startswith("amac.asset.")
    }
    expected_modules = {"pyscf": "pyscf", "deMonNano": "deMonPy", "gpaw": "gpaw"}
    assert len(classes) == len(registry) == 6
    for soft in classes:
        entry = registry[soft.name.upper()]
        assert entry.name == soft.name
        assert entry.aliases == soft.alias
        assert entry.requires_executable == soft.requires_executable
        assert entry.module == expected_modules.get(soft.name)


def test_supported_software_absent_from_config_is_a_warning():
    report = check({"software": {}})
    assert not report.failed
    for entry in load_registry():
        checks = [item for item in checks_of(report, entry.name) if item.name == "software"]
        assert len(checks) == 1
        assert checks[0].status == "warn"
        assert checks[0].message == "not configured (no section in the configuration file)"


def test_configured_alias_is_checked_once():
    report = check({"software": {"DFTB+": {}}})
    checks = checks_of(report, "dftb+")
    assert [item.name for item in checks].count("executable") == 1
    assert not any(item.name == "software" for item in checks)


def test_unknown_name_is_still_a_failure():
    report = check({"software": {"nope": {}}})
    assert report.failed
    checks = checks_of(report, "nope")
    assert len(checks) == 1
    assert checks[0].name == "software"
    assert checks[0].status == "fail"
    assert checks[0].message == "unknown software"
