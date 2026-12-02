"""Tests for CLI and one-command execution."""

import json
from pathlib import Path
import subprocess
import sys

from grounded_or_not.cli import main

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_cli_default_runs_all_examples(capsys) -> None:
    exit_code = main([])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Example: supported" in captured.out
    assert "Example: unsupported" in captured.out
    assert "Example: partially_supported" in captured.out


def test_cli_json_output_single_example(capsys) -> None:
    exit_code = main(["--example", "partially_supported", "--json"])
    captured = capsys.readouterr()

    assert exit_code == 0
    data = json.loads(captured.out)
    assert "partially_supported" in data
    assert data["partially_supported"]["overall_status"] == "PARTIALLY_GROUNDED"
    assert len(data["partially_supported"]["claims"]) == 3


def test_cli_file_inputs(tmp_path: Path, capsys) -> None:
    ref_file = tmp_path / "ref.txt"
    ans_file = tmp_path / "ans.txt"
    ref_file.write_text("FastAPI is a modern Python web framework.", encoding="utf-8")
    ans_file.write_text("FastAPI is a modern Python web framework.", encoding="utf-8")

    exit_code = main(["--ref", str(ref_file), "--answer", str(ans_file)])
    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Overall: GROUNDED" in captured.out


def test_one_command_module_execution() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "grounded_or_not"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0
    assert "Example: supported" in proc.stdout
    assert "Example: unsupported" in proc.stdout
    assert "Example: partially_supported" in proc.stdout
