# Versioning and releases

`template_bioinformatics_project` uses calendar versioning (`YYYY.MM.DD[.N]`). The version
must agree in `pyproject.toml`, the package `__version__` when present,
`CITATION.cff`, and the newest numbered `CHANGELOG.md` heading.

The candidate version is `2026.12.29`.

Before release, run the [verification checks](../verification.md), update
derived docs, replace the planned marker with the actual release date and
add release notes under `docs/releases/`. Tag only with maintainer authorization. Never move or
delete tags or minted DOIs.
