# Setup and verification

Use Python 3.11 or newer. CI runs Python 3.12. Create a virtual environment
from the repository root and install the verification tools.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install 'PyYAML>=6.0.1' 'pytest>=8.0' 'ruff>=0.6'
```

The path-checking CLI needs only PyYAML. The [CI workflow](../.github/workflows/ci.yml)
uses pytest for repository tests and Ruff for linting. Run the
[verification commands](verification.md#repository-checks) to check the scripts,
tests, generated API reference and manuscript. The optional
[starter requirements](../requirements.txt) are for downstream work.

For normal use, review [the YAML settings](configuration.md) and run
`python scripts/01_process_data.py --config config/default.yaml` from the
repository root. The command writes a log and creates the configured processed
directory. The temporary check below avoids project data and logs.

## Smoke workflow

Run this from the repository root with PyYAML available. The fixture is an
invented table of meadow plot observations. The check verifies the bytes are
unchanged, successful logs append, the processed directory remains empty, a
missing raw directory causes exit code 1, and malformed, unresolvable,
raw-overlapping, or log/processed-overlapping configurations are rejected
before any log or output directory is created.

```bash
python - <<'PY'
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

repository = Path.cwd()
entrypoint = repository / "scripts/01_process_data.py"
config = repository / "config/default.yaml"
message = "Scaffold smoke complete; no data files were read or processed."

def write_config(path, *, logs="logs/", data_processed="data/processed/"):
    path.write_text(
        "import_path:\n"
        "  data_raw: data/raw/\n"
        f"  data_processed: {data_processed}\n"
        f"  logs: {logs}\n"
        "processing:\n"
        "  filtering_threshold: 1.0\n"
        "logging:\n"
        '  level: "INFO"\n'
        '  format: "%(message)s"\n'
    )

with tempfile.TemporaryDirectory(prefix="scaffold-smoke-") as temporary:
    workspace = Path(temporary)
    ready = workspace / "ready"
    missing = workspace / "missing"

    for case in (ready, missing):
        (case / "nested").mkdir(parents=True)
        shutil.copyfile(config, case / "nested/settings.yaml")

    raw = ready / "data/raw"
    raw.mkdir(parents=True)
    fixture = raw / "meadow_plots.tsv"
    original = b"plot_id\tnative_cover_percent\nmeadow-a\t12\nmeadow-b\t35\n"
    fixture.write_bytes(original)

    command = [sys.executable, str(entrypoint), "--config", "nested/settings.yaml"]
    subprocess.run(command, cwd=ready, check=True)
    subprocess.run(command, cwd=ready, check=True)

    assert fixture.read_bytes() == original
    assert list(raw.iterdir()) == [fixture]
    assert list((ready / "data/processed").iterdir()) == []
    assert (ready / "logs/01_process_data.log").read_text().count(message) == 2
    assert not (ready / "results").exists()

    failure = subprocess.run(command, cwd=missing, capture_output=True, text=True)
    assert failure.returncode == 1
    assert "Raw data directory does not exist" in failure.stdout
    assert not (missing / "data/raw").exists()
    assert not (missing / "data/processed").exists()
    assert "Raw data directory does not exist" in (
        missing / "logs/01_process_data.log"
    ).read_text()

    malformed = {
        "missing-logging": (
            "import_path:\n"
            "  data_raw: data/raw/\n"
            "  data_processed: data/processed/\n"
            "  logs: logs/\n"
            "processing:\n"
            "  filtering_threshold: 1.0\n"
        ),
        "empty": "",
        "list": "- data_raw\n",
        "bad-level": (
            "import_path:\n"
            "  data_raw: data/raw/\n"
            "  data_processed: data/processed/\n"
            "  logs: logs/\n"
            "processing:\n"
            "  filtering_threshold: 1.0\n"
            "logging:\n"
            '  level: "verbose"\n'
            '  format: "%(message)s"\n'
        ),
    }
    for name, text in malformed.items():
        case = workspace / f"malformed-{name}"
        case.mkdir()
        (case / "data/raw").mkdir(parents=True)
        (case / "settings.yaml").write_text(text)
        rejected = subprocess.run(
            [sys.executable, str(entrypoint), "--config", "settings.yaml"],
            cwd=case,
            capture_output=True,
            text=True,
        )
        assert rejected.returncode == 1, (name, rejected.returncode)
        assert "Configuration error" in rejected.stderr, (name, rejected.stderr)
        assert "Traceback" not in rejected.stderr, (name, rejected.stderr)
        assert list((case / "data/raw").iterdir()) == [], name
        assert not (case / "logs").exists(), name
        assert not (case / "data/processed").exists(), name

    for name, options, expected in (
        ("logs-equal-raw", {"logs": "data/raw/"}, "import_path.logs"),
        ("logs-nested-raw", {"logs": "data/raw/logs/"}, "import_path.logs"),
        (
            "processed-nested-raw",
            {"data_processed": "data/raw/derived/"},
            "import_path.data_processed",
        ),
    ):
        case = workspace / f"overlap-{name}"
        case.mkdir()
        raw_dir = case / "data/raw"
        raw_dir.mkdir(parents=True)
        fixture = raw_dir / "meadow_plots.tsv"
        fixture.write_bytes(original)
        write_config(case / "settings.yaml", **options)
        rejected = subprocess.run(
            [sys.executable, str(entrypoint), "--config", "settings.yaml"],
            cwd=case,
            capture_output=True,
            text=True,
        )
        assert rejected.returncode == 1, (name, rejected.returncode)
        assert "Configuration error" in rejected.stderr, (name, rejected.stderr)
        assert expected in rejected.stderr, (name, rejected.stderr)
        assert "import_path.data_raw" in rejected.stderr, (name, rejected.stderr)
        assert "Traceback" not in rejected.stderr, (name, rejected.stderr)
        assert list(raw_dir.iterdir()) == [fixture], name
        assert fixture.read_bytes() == original, name
        assert not (case / "logs").exists(), name
        assert not (case / "data/processed").exists(), name

    for name, options in (
        ("equal", {"logs": "data/processed/"}),
        ("logs-nested", {"logs": "data/processed/logs/"}),
        ("processed-nested", {"data_processed": "logs/processed/"}),
    ):
        case = workspace / f"log-output-overlap-{name}"
        case.mkdir()
        (case / "data/raw").mkdir(parents=True)
        write_config(case / "settings.yaml", **options)
        rejected = subprocess.run(
            [sys.executable, str(entrypoint), "--config", "settings.yaml"],
            cwd=case,
            capture_output=True,
            text=True,
        )
        assert rejected.returncode == 1, (name, rejected.returncode)
        assert "Configuration error" in rejected.stderr, (name, rejected.stderr)
        assert "import_path.logs" in rejected.stderr, (name, rejected.stderr)
        assert "import_path.data_processed" in rejected.stderr, (
            name,
            rejected.stderr,
        )
        assert "Traceback" not in rejected.stderr, (name, rejected.stderr)
        assert not (case / "logs").exists(), name
        assert not (case / "data/processed").exists(), name

    loop_case = workspace / "path-resolution-symlink-loop"
    loop_case.mkdir()
    (loop_case / "data/raw").mkdir(parents=True)
    (loop_case / "loop").symlink_to("loop")
    write_config(loop_case / "settings.yaml", data_processed="loop/")
    rejected = subprocess.run(
        [sys.executable, str(entrypoint), "--config", "settings.yaml"],
        cwd=loop_case,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1, rejected.returncode
    assert "Configuration error" in rejected.stderr, rejected.stderr
    assert "Traceback" not in rejected.stderr, rejected.stderr
    assert not (loop_case / "logs").exists()
    assert not (loop_case / "data/processed").exists()

    nul_case = workspace / "path-resolution-nul"
    nul_case.mkdir()
    (nul_case / "data/raw").mkdir(parents=True)
    (nul_case / "settings.yaml").write_text(
        "import_path:\n"
        "  data_raw: data/raw/\n"
        '  data_processed: "data/\\x00processed/"\n'
        "  logs: logs/\n"
        "processing:\n"
        "  filtering_threshold: 1.0\n"
        "logging:\n"
        '  level: "INFO"\n'
        '  format: "%(message)s"\n'
    )
    rejected = subprocess.run(
        [sys.executable, str(entrypoint), "--config", "settings.yaml"],
        cwd=nul_case,
        capture_output=True,
        text=True,
    )
    assert rejected.returncode == 1, rejected.returncode
    assert "Configuration error" in rejected.stderr, rejected.stderr
    assert "Traceback" not in rejected.stderr, rejected.stderr
    assert not (nul_case / "logs").exists()
    assert not (nul_case / "data/processed").exists()

    probe = workspace / "case-probe"
    probe.mkdir()
    (probe / "raw").mkdir()
    if (probe / "RAW").exists():
        case = workspace / "overlap-case-variant"
        case.mkdir()
        raw_dir = case / "data/raw"
        raw_dir.mkdir(parents=True)
        fixture = raw_dir / "meadow_plots.tsv"
        fixture.write_bytes(original)
        write_config(
            case / "settings.yaml",
            data_processed="DATA/RAW/derived/",
            logs="DATA/RAW/logs/",
        )
        rejected = subprocess.run(
            [sys.executable, str(entrypoint), "--config", "settings.yaml"],
            cwd=case,
            capture_output=True,
            text=True,
        )
        assert rejected.returncode == 1, (rejected.returncode, rejected.stderr)
        assert "Configuration error" in rejected.stderr, rejected.stderr
        assert "import_path.data_raw" in rejected.stderr, rejected.stderr
        assert "Traceback" not in rejected.stderr, rejected.stderr
        assert list(raw_dir.iterdir()) == [fixture]
        assert not (raw_dir / "derived").exists()
        assert not (raw_dir / "logs").exists()

print("PASS: raw fixture preserved, logs appended, invalid/overlapping configs rejected")
PY
```

This checks configuration, directory handling, path boundaries, and logging. The
CLI performs no scientific transformation during the smoke run.
