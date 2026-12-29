# AGENTS.md — `template_bioinformatics_project`

## Scope and architecture

This public repository is an independently authored organizational scaffold,
not a scientific pipeline or one of the canonical `docxology/template` SDK
exemplars. Its `pyproject.toml` declares project metadata and test tooling.
It ships a CLI, repository tests and a manuscript validation script. The
full render uses an external engine. Its version is independent of the Template SDK. Do not replace this scaffold with
an exemplar. See [setup and verification](docs/development.md) for the executable smoke check.

## Source map

- `scripts/01_process_data.py`: YAML loading, directory checks, and logging;
  `process_data` is a stub. It does not scan, read, transform, or write data.
- `config/default.yaml`: paths resolve against the process working directory,
  not the YAML file's directory. Logging settings are active;
  `filtering_threshold` is logged only. `threads`, `normalize`, `results`, and
  `import_path.config` are reserved settings, not implemented behavior.
- `data/raw/`: immutable inputs; the script requires an existing directory.
- `data/processed/`: output directory created by the stub, without data files.
- `logs/`: append-mode run logging; `results/` and `notebooks/` are placeholders.
- `docs/manuscript/`: contains the technical note and external render inputs.
- `requirements.txt`: optional downstream analysis/workflow starter stack;
  only PyYAML is required for the shipped script. No Snakefile ships here.

## Change and verification contract

- Preserve all raw inputs and local/ignored data, logs, and results. Never
  infer cleanup permission from a clean Git status or placeholder directories.
- Keep paths configurable. Use temporary working directories and harmless
  fixtures for validation, as shown in the [smoke workflow](docs/development.md#smoke-workflow).
- Smoke success proves CLI/config/path/logging plumbing only, not biological
  processing, statistical validity, SDK integration, or full-stack support.
- Use the temporary smoke workflow for directory and logging checks. Run
  the existing CI tests and lint checks described in [verification](docs/verification.md).
- These are public repository files, not a local-only `projects/ongoing/`
  checkout. Do not use historical external-drive paths as policy dependencies.
- Confirm the upstream and current writer before making changes in a native Git
  worktree. Run the checks there before authorized publication. Never force-push.
