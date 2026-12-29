# Scaffold verification

Run the [temporary smoke workflow](development.md#smoke-workflow) with
PyYAML installed. It uses an invented fixture in a temporary directory.
Check that the CLI preserves the input, appends logs, leaves the processed
directory empty and rejects invalid or overlapping paths.

## Repository checks

From the project root, use Python 3.12 with PyYAML, pytest and Ruff to
reproduce the CI checks.

```sh
ruff check scripts tests
python -m pytest -q
python scripts/build_api_docs.py --check
render_dir="$(mktemp -d)"
python .github/checks/render_manuscript.py --root . --output-dir "$render_dir" --formats md
python .github/checks/render_manuscript.py --root . --output-dir "$render_dir" --check
```

The tests cover configuration keys, CLI help, version consistency and
required documentation. Compare the development version `2026.12.29`
in `pyproject.toml`, `CITATION.cff`, `docs/manuscript/config.yaml`
and the newest numbered changelog entry.

The Markdown check verifies the assembled note and its recorded digests.
For PDF, HTML and source provenance, use the [external render guide](rendering.md)
on a committed revision. Keep the report and record the exact source commit.
