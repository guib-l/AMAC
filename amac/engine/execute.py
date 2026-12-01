"""Execution backends: run a prepared command locally."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import TYPE_CHECKING

from amac.utils.exception import ExecuteFailed

if TYPE_CHECKING:
    from amac.engine.profile import ExecProcess


def _tail(path: Path, lines: int = 20) -> str:
    """Return the last ``lines`` lines of ``path`` (empty if missing)."""
    if not path.is_file():
        return ""
    return "\n".join(path.read_text(errors="replace").splitlines()[-lines:])


class Execute:
    """Run one prepared command (see :class:`~amac.engine.profile.ExecProcess`)."""

    @classmethod
    def select_profile(cls, *, library: bool = False) -> Execute:
        """Build the backend of a software.

        Args:
            library: True for a software driven by a Python library, which has
                no command line to launch.

        Returns:
            The backend to use: library or local.
        """
        return ExecuteLIB() if library else ExecuteIO()

    def run(self, process: ExecProcess) -> subprocess.CompletedProcess:
        """Run ``process`` and return the finished process."""
        raise NotImplementedError


class ExecuteIO(Execute):
    """Run the command as a local subprocess (historical behaviour)."""

    def run(self, process: ExecProcess) -> subprocess.CompletedProcess:
        """Run the command and return the finished process.

        Raises:
            ExecuteFailed: The program cannot start, times out or exits with
                a non-zero code.
        """
        if not process.workdir.is_dir():
            raise ExecuteFailed(f"{process.prefix}: working directory missing: {process.workdir}")

        try:
            with (
                open(process.output_path, "w") as out,
                open(process.error_path, "w") as err,
            ):
                result = subprocess.run(
                    process.command,
                    cwd=process.workdir,
                    env={**os.environ, **process.env},
                    stdout=out,
                    stderr=err,
                    timeout=process.timeout,
                    check=False,
                )
        except subprocess.TimeoutExpired as error:
            raise ExecuteFailed(
                f"{process.prefix}: exceeded {process.timeout} s in {process.workdir}"
            ) from error
        except OSError as error:
            raise ExecuteFailed(f"{process.prefix}: cannot execute {process.command[0]}") from error

        if result.returncode != 0:
            raise ExecuteFailed(
                f"{process.prefix}: return code {result.returncode} in "
                f"{process.workdir} (see {process.output_path})\n"
                f"{_tail(process.error_path) or _tail(process.output_path)}"
            )
        return result


class ExecuteLIB(Execute):
    """Software run through its Python library: there is no command to launch."""

    def run(self, process: ExecProcess) -> subprocess.CompletedProcess:
        """Refuse: a library software has no command to launch.

        Raises:
            ExecuteFailed: Always.
        """
        raise ExecuteFailed(
            f"{process.prefix}: runs through a Python library, there is no command to launch"
        )
