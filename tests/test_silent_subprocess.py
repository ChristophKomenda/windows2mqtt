"""Regression tests for invisible Windows subprocesses."""
from unittest.mock import patch
import subprocess

from windows2mqtt import providers


def test_powershell_uses_no_window():
    with patch.object(
        subprocess, "CREATE_NO_WINDOW",
        0x08000000, create=True
    ):
        with patch.object(subprocess, "run") as run:
            run.return_value.stdout = "{}"

            assert providers.powershell(
                "Get-Date"
            ) == {}

            assert run.call_args.kwargs[
                "creationflags"
            ] == 0x08000000


def test_nvidia_uses_no_window():
    with patch.object(
        subprocess, "CREATE_NO_WINDOW",
        0x08000000, create=True
    ):
        with patch.object(
            providers.shutil, "which",
            return_value="nvidia-smi"
        ):
            with patch.object(subprocess, "run") as run:
                run.return_value.stdout = ""

                assert list(providers.nvidia()) == []

                assert run.call_args.kwargs[
                    "creationflags"
                ] == 0x08000000
