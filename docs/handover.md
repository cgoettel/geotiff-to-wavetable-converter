# Handover

The record of #35 "Staff-engineer handover: knowledge transfer and 'what would you do differently?'": an agent playing a staff engineer who inherits the repository interviews the owner, writes the answers into the docs, and then proposes changes. The answers live in the docs they belong to. This file is the log, plus what's still open.

## Part (a): knowledge transfer

### Batch 1 (December 12, 2026)

Research covered the README, CONTRIBUTING, CHANGELOG, CI, `pyproject.toml`, the Makefile, `docs/`, the source, every closed issue, the runner and mirror setup in smart-home, past sessions, and the agent's private memory notes for this repository.

| #   | Question                                                                                                                                        | Answer                                                                                                                                                                      | Written into                                                         |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 1   | The Bitwig validation set, the McKenzie crop recipe, and the phone-texture direction lived only in agent memory. Move them into the repository? | Yes.                                                                                                                                                                        | `docs/manual-validation.md`, `docs/product-decisions.md`             |
| 2   | Release only when the package changes?                                                                                                          | Yes.                                                                                                                                                                        | `CONTRIBUTING.md`, `docs/product-decisions.md`                       |
| 3   | Who uses this: the command, the library, or both?                                                                                               | PyPI is the only public surface that matters. Library users can look after themselves, but a music tool's users are mostly not developers, so the command should be kinder. | `docs/product-decisions.md`; what "kinder" requires is still open    |
| 4   | What's the GitHub mirror for?                                                                                                                   | Visibility only.                                                                                                                                                            | `docs/product-decisions.md`                                          |
| 5   | A Python-versions badge, given CI tests only 3.11 and 3.15?                                                                                     | Testing only the ends of the range is a bad decision: test every supported version, and have Renovate track the oldest, dropping it when Python does.                       | Proposal for part (b)                                                |
| 6   | Is CI on a single self-hosted runner acceptable?                                                                                                | Yes. There's one maintainer; anyone else would fork.                                                                                                                        | `docs/product-decisions.md`                                          |
| 7   | Who else owns the PyPI project?                                                                                                                 | Nobody.                                                                                                                                                                     | `CONTRIBUTING.md`, `docs/product-decisions.md`                       |
| 8   | What would 1.0 mean?                                                                                                                            | Not "stable": that isn't what semantic versioning means.                                                                                                                    | Still open                                                           |
| 9   | Is the secrets inventory complete?                                                                                                              | Checked against GitLab, GitHub, and smart-home: see the table.                                                                                                              | `CONTRIBUTING.md` ("Accounts and secrets")                           |
| 10  | Is Surge XT part of validation?                                                                                                                 | No, only Bitwig. Surge was listed because its developers' code was the reference for the format.                                                                            | `docs/manual-validation.md` (Surge removed; the README credit stays) |

### Doc gaps

Found during research. The answers are known, so they're written down here rather than asked.

- **No `ROADMAP.md`.** The roadmap is a section of the README, against the fleet convention of a separate `ROADMAP.md`.
- **CONTRIBUTING's setup is dated.** It installs uv through pip, says "Python 3.x", and walks through activating a virtual environment by hand, where `uv sync --extra test` and `uv run` are all that's needed.
- **The Makefile disagrees with CI.** It runs bare `pytest`, `ruff`, and `mypy src/`, outside uv, and mypy skips `tests/`, which the commit hook checks.
- **Issue #36's text went stale within a month.** It described CI on Python 3.13 and classifiers for 3.10–3.14.

## Part (b): what I'd do differently

Not started. Candidates noted so far:

- **Test every supported Python** (3.11 through 3.15) with a `parallel: matrix:`, and have Renovate track the oldest supported version, dropping it at Python's end of life (answer 5). A Python-versions badge becomes honest once this lands.
- **Protect `GITHUB_DEPLOY_KEY`.** It's unprotected, so a job on any branch can read it; smart-home's mirror template says it should be protected.
