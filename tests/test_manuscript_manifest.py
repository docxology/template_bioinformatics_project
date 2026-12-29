"""Exercise the same manuscript CLI as CI against isolated copies of the note."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / ".github/checks/render_manuscript.py"
MANUSCRIPT = Path("docs/manuscript")
MANIFEST = Path("render/render_manifest.json")


def run(root: Path, *args: str, failure: str | None = None) -> None:
    result = subprocess.run(
        [sys.executable, str(CLI), "--root", ".", "--output-dir", "render", *args],
        cwd=root,
        # Exercise the built-in renderer and optional PDF skip on every platform.
        env={**os.environ, "PATH": str(root)},
        text=True,
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == (1 if failure else 0), result.stdout + result.stderr
    if failure:
        assert f"[FAIL] manuscript.render.{failure}:" in result.stdout


@pytest.fixture
def rendered(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / MANUSCRIPT, tmp_path / MANUSCRIPT)
    run(tmp_path, "--formats", "md")
    return tmp_path


@pytest.mark.parametrize(
    "filename,check",
    [
        ("config.yaml", "config"),
        ("references.bib", "bibliography"),
        ("00_abstract.md", "sources"),
    ],
)
def test_post_render_edits_require_a_new_render(rendered, filename, check):
    run(rendered, "--check")
    with (rendered / MANUSCRIPT / filename).open("a", encoding="utf-8") as f:
        f.write("\n# Edited after rendering\n")
    run(rendered, "--check", failure=check)
    run(rendered, "--formats", "md")
    run(rendered, "--check")


@pytest.mark.parametrize(
    "field",
    ["sources", "outputs", "config", "bibliography", "title", "version"],
)
def test_missing_manifest_fields_fail_closed(rendered, field):
    path = rendered / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    del manifest[field]
    path.write_text(json.dumps(manifest), encoding="utf-8")
    check = "metadata" if field in ("title", "version") else field
    run(rendered, "--check", failure=check)


@pytest.mark.parametrize(
    "field,value",
    [
        ("schema", "unknown"),
        ("formats", ["md", "html"]),
        ("skipped", ["pdf"]),
        ("renderers", {"md": "unknown"}),
    ],
)
def test_inconsistent_render_metadata_is_rejected(rendered, field, value):
    path = rendered / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest[field] = value
    path.write_text(json.dumps(manifest), encoding="utf-8")
    run(rendered, "--check", failure="manifest")


@pytest.mark.parametrize("field", ["sources", "outputs"])
@pytest.mark.parametrize("change", ["extra", "missing", "empty", "list", "bad_hash"])
def test_manifests_cannot_select_the_files_to_verify(rendered, field, change):
    run(rendered, "--formats", "md,html,pdf")
    run(rendered, "--check")
    path = rendered / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    files = manifest[field]
    name = "00_abstract.md" if field == "sources" else "manuscript.html"
    if change == "extra":
        # Even an extra key with a correct digest must fail.
        files["./" + name] = files[name]
    elif change == "missing":
        del files[name]
    elif change == "bad_hash":
        files[name] = "0" * 64
    else:
        manifest[field] = [] if change == "list" else {}
    path.write_text(json.dumps(manifest), encoding="utf-8")
    run(rendered, "--check", failure=field)


@pytest.mark.parametrize("payload", [b"[]", b"{", b"\xff"])
def test_invalid_manifest_is_a_check_failure(rendered, payload):
    (rendered / MANIFEST).write_bytes(payload)
    run(rendered, "--check", failure="manifest")


@pytest.mark.parametrize("content", [b"Wrong rendered content\n", b"\xff"])
def test_forged_output_hash_cannot_hide_changed_markdown(rendered, content):
    path = rendered / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    output = path.parent / "_combined_manuscript.md"
    output.write_bytes(content)
    run(rendered, "--check", failure="outputs")
    manifest["outputs"][output.name] = hashlib.sha256(output.read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    run(rendered, "--check", failure="outputs")


def test_section_order_cannot_be_hidden_by_updating_the_config_hash(rendered):
    config = rendered / MANUSCRIPT / "config.yaml"
    text = config.read_text(encoding="utf-8")
    first = "  - 00_abstract.md\n"
    second = "  - 01_layout.md\n"
    assert first + second in text
    config.write_text(text.replace(first + second, second + first), encoding="utf-8")
    path = rendered / MANIFEST
    manifest = json.loads(path.read_text(encoding="utf-8"))
    manifest["config"] = hashlib.sha256(config.read_bytes()).hexdigest()
    path.write_text(json.dumps(manifest), encoding="utf-8")
    run(rendered, "--check", failure="outputs")


def test_duplicate_digest_is_rejected_even_if_the_last_value_is_correct(rendered):
    path = rendered / MANIFEST
    original = path.read_text(encoding="utf-8")
    path.write_text('{"config": "stale",' + original[1:], encoding="utf-8")
    run(rendered, "--check", failure="manifest")
