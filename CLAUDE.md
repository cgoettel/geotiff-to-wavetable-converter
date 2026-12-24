# geotiff-to-wavetable-converter

A command that turns elevation data (GeoTIFFs, LAS/LAZ point clouds, NASA planetary maps) into `.wt` wavetables for synthesizers. Published to PyPI as `geotiff-to-wavetable`.

## Where things are

- `src/geotiff_to_wavetable/`: `cli.py` (the command, and where errors become plain sentences), `loaders.py` (reading rasters and point clouds), `converter.py` (gap filling, resizing, normalizing), `io_utils.py` (writing `.wt` and `.wav`), `validators.py`.
- `tests/`: unit tests per module, plus `test_integration.py`, which drives the whole command against synthetic inputs.
- `docs/product-decisions.md`: who it's for, versioning, releases, maintenance. Settled; read it before proposing anything that touches them.
- `docs/manual-validation.md`: the Bitwig validation set, rendered and listened to after every release.
- `docs/places.md`: the runbook for wavetables of a real place (sources, `scripts/crop-place`, crop advice), and the sources of Colby's personal set.
- `CONTRIBUTING.md`: setup, CI, releasing, and the accounts-and-secrets inventory.
- Open work: `ROADMAP.md`. Shipped work: `CHANGELOG.md`.

## Conventions

- **The command is the public API** (1.0.0 and up): errors are one plain sentence, never a traceback; the changelog is written for musicians. A library-only change never forces a major version.
- **Release only when `src/` changes.** Docs, examples, and CI wait for the next release.
- **After each release, render the Bitwig validation set** from the released package (`docs/manual-validation.md`). Wait until PyPI's simple index serves the new version first, or every table fails.
- **Type-check `tests/` too:** `uv run --extra test mypy src/ tests/`, the same scope as the commit hook.
- **Keep the multi-level logging** (debug, info, warning, error) through refactors: reorganize it, don't delete it. It's the diagnostic net for bug reports from PyPI users.
- **Links out of the README are absolute** (`https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/blob/main/...`), because PyPI renders the README and resolves relative links against pypi.org.
- **No Learn-by-Doing (`TODO(human)`) handoffs** in this repository, even when the Learning output style is on: write the code.
