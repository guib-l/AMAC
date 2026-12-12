"""Tests of the execution backends."""

from __future__ import annotations

import pytest

from amac.engine.execute import Execute, ExecuteIO, ExecuteLIB
from amac.engine.profile import ExecProcess
from amac.utils.exception import ExecuteFailed


def fake_script(tmp_path, name, body):
    """Write an absolute executable shell script and return its path."""
    path = tmp_path / "bin" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("#!/bin/sh\n" + body + "\n")
    path.chmod(0o755)
    return path


def test_select_profile_is_local():
    assert isinstance(Execute.select_profile(), ExecuteIO)


def test_select_profile_for_library_software():
    assert isinstance(Execute.select_profile(library=True), ExecuteLIB)


def test_library_backend_refuses_to_launch(tmp_path):
    process = ExecProcess(fake_script(tmp_path, "program", "exit 0"), workdir=tmp_path)
    with pytest.raises(ExecuteFailed, match="Python library"):
        ExecuteLIB().run(process)


def test_local_backend_still_runs(tmp_path):
    program = fake_script(tmp_path, "program", 'echo "hi" > out.log\nexit 0')
    process = ExecProcess(program, workdir=tmp_path, output="out.log")
    assert process.execute().returncode == 0
    assert (tmp_path / "out.log").read_text() == "hi\n"
