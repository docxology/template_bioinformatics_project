# Getting started

A standalone directory and configuration scaffold for reproducible projects. The Python entrypoint loads YAML, checks input routing, creates an output directory, and appends a log. The shipped processing function is a stub.

## Run the local checks

```bash
python -m pytest -q
```

Inspect [../verification.md](../verification.md) for what each check proves and
[../repository-standard.md](../repository-standard.md) for the repository
contract.
