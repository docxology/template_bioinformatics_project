# Scaffold technical note

The note documents the shipped directory and logging workflow. Read the
[abstract](00_abstract.md), [layout](01_layout.md),
[verification](02_verification.md), [limits](03_limits.md), and
[references](99_references.md) in order.

[Configuration](config.yaml), [preamble](preamble.md),
[bibliography](references.bib), and [figure metadata](figure_registry.json)
are the inputs to the [external render recipe](../rendering.md). The note
describes the software scaffold and its temporary smoke fixture.

## Figure assets

The layout diagram referenced by `01_layout.md` is committed at
`docs/manuscript/figures/architecture-overview.png` and registered in
`figure_registry.json`; regenerate it from the scaffold layout contract when
the layout changes.
