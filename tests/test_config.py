"""Validate the template default configuration and CLI contract."""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_default_config_has_required_sections() -> None:
    cfg = yaml.safe_load((ROOT / "config" / "default.yaml").read_text(encoding="utf-8"))
    assert isinstance(cfg, dict)
    for key in ("import_path", "logging", "processing"):
        assert key in cfg, key


def test_cli_help_documents_config_option() -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "01_process_data.py"), "--help"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "--config" in result.stdout


def test_version_metadata_is_consistent() -> None:
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    citation = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert re.search(rf'(?m)^version:\s*"?{re.escape(version)}"?\s*$', citation)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert f"## [{version}]" in changelog
