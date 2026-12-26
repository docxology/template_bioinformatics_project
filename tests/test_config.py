"""Validate the template default configuration contract."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]

def test_default_config_has_required_sections():
    cfg = yaml.safe_load((ROOT / "config" / "default.yaml").read_text())
    assert isinstance(cfg, dict)
    for key in ("import_path", "logging", "processing"):
        assert key in cfg, key
