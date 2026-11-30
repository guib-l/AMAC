"""Registry of the software AMAC can drive, shipped with the package."""

from __future__ import annotations

import json
from dataclasses import dataclass
from importlib.resources import files

REGISTRY_FILE = "software.json"
ENTRY_KEYS = ("name", "aliases", "requires_executable", "module", "extra")


@dataclass(frozen=True)
class SoftwareEntry:
    """One software listed in ``software.json``."""

    name: str
    aliases: tuple[str, ...]
    requires_executable: bool
    module: str | None
    extra: str | None


def load_registry() -> tuple[SoftwareEntry, ...]:
    """Read, validate and return the shipped software registry.

    Raises:
        ValueError: The shipped file is missing, malformed, or inconsistent.
    """
    try:
        text = files("amac.verify").joinpath(REGISTRY_FILE).read_text(encoding="utf-8")
        data = json.loads(text)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"cannot read {REGISTRY_FILE}: {error}") from error
    if not isinstance(data, dict):
        raise ValueError(f"{REGISTRY_FILE}: the top-level value must be a JSON object")
    if "software" not in data:
        raise ValueError(f"{REGISTRY_FILE}: missing 'software' list")
    items = data["software"]
    if not isinstance(items, list):
        raise ValueError(f"{REGISTRY_FILE}: 'software' must be a list")

    entries: list[SoftwareEntry] = []
    names: set[str] = set()
    for index, item in enumerate(items):
        where = f"{REGISTRY_FILE}: software[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be a JSON object")
        missing = [key for key in ENTRY_KEYS if key not in item]
        if missing:
            raise ValueError(f"{where} missing key(s) {missing}")
        unknown = [key for key in item if key not in ENTRY_KEYS]
        if unknown:
            raise ValueError(f"{where} has unknown key(s) {unknown}")

        name = item["name"]
        aliases = item["aliases"]
        requires_executable = item["requires_executable"]
        module = item["module"]
        extra = item["extra"]
        if not isinstance(name, str) or not name:
            raise ValueError(f"{where}: 'name' must be a non-empty string")
        if not isinstance(aliases, list) or not all(isinstance(alias, str) for alias in aliases):
            raise ValueError(f"{where}: 'aliases' must be a list of strings")
        if not isinstance(requires_executable, bool):
            raise ValueError(f"{where}: 'requires_executable' must be a boolean")
        if module is not None and not isinstance(module, str):
            raise ValueError(f"{where}: 'module' must be a string or null")
        if extra is not None and not isinstance(extra, str):
            raise ValueError(f"{where}: 'extra' must be a string or null")
        if name.upper() in names:
            raise ValueError(f"{where}: duplicate software name {name!r}")

        names.add(name.upper())
        entries.append(SoftwareEntry(name, tuple(aliases), requires_executable, module, extra))
    return tuple(entries)
