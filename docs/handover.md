# Handover

The record of #35 "Staff-engineer handover: knowledge transfer and 'what would you do differently?'": an agent playing a staff engineer who inherits the repository interviews the owner, writes the answers into the docs, and then proposes changes. The answers live in the docs they belong to. This file is the log, plus what's still open.

## Part (a): knowledge transfer

### Batch 1 (December 12, 2026)

Research covered the README, CONTRIBUTING, CHANGELOG, CI, `pyproject.toml`, the Makefile, `docs/`, the source, every closed issue, the runner and mirror setup in smart-home, past sessions, and the agent's private memory notes for this repository.

| #   | Question                                                                                                                                        | Answer                                                                                                                                                                                                                                                                                                                                                                              | Written into                                                         |
| --- | ----------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| 1   | The Bitwig validation set, the McKenzie crop recipe, and the phone-texture direction lived only in agent memory. Move them into the repository? | Yes.                                                                                                                                                                                                                                                                                                                                                                                | `docs/manual-validation.md`, `docs/product-decisions.md`             |
| 2   | Release only when the package changes?                                                                                                          | Yes.                                                                                                                                                                                                                                                                                                                                                                                | `CONTRIBUTING.md`, `docs/product-decisions.md`                       |
| 3   | Who uses this: the command, the library, or both?                                                                                               | PyPI is the only public surface that matters. Library users can look after themselves, but a music tool's users are mostly not developers, so the command should be kinder. Follow-up: all four parts of the proposed standard (no tracebacks, installation without Python knowledge, versioning that covers the command first, changelog written for musicians), shipped in 1.0.0. | `docs/product-decisions.md`, `README.md`                             |
| 4   | What's the GitHub mirror for?                                                                                                                   | Visibility only.                                                                                                                                                                                                                                                                                                                                                                    | `docs/product-decisions.md`                                          |
| 5   | A Python-versions badge, given CI tests only 3.11 and 3.15?                                                                                     | Testing only the ends of the range is a bad decision: test every supported version, and have Renovate track the oldest, dropping it when Python does.                                                                                                                                                                                                                               | Proposal for part (b)                                                |
| 6   | Is CI on a single self-hosted runner acceptable?                                                                                                | Yes. There's one maintainer; anyone else would fork.                                                                                                                                                                                                                                                                                                                                | `docs/product-decisions.md`                                          |
| 7   | Who else owns the PyPI project?                                                                                                                 | Nobody.                                                                                                                                                                                                                                                                                                                                                                             | `CONTRIBUTING.md`, `docs/product-decisions.md`                       |
| 8   | What would 1.0 mean?                                                                                                                            | Not "stable": that isn't what semantic versioning means. Follow-up: semantic versioning does make 0.x "anything may change" and 1.0.0 "the public API is declared", so release 1.0.0 now, with the command as the public API. Released December 12, 2026.                                                                                                                           | `docs/product-decisions.md`                                          |
| 9   | Is the secrets inventory complete?                                                                                                              | Checked against GitLab, GitHub, and smart-home: see the table.                                                                                                                                                                                                                                                                                                                      | `CONTRIBUTING.md` ("Accounts and secrets")                           |
| 10  | Is Surge XT part of validation?                                                                                                                 | No, only Bitwig. Surge was listed because its developers' code was the reference for the format.                                                                                                                                                                                                                                                                                    | `docs/manual-validation.md` (Surge removed; the README credit stays) |
| 11  | Close the "Explore additional file format support" milestone?                                                                                   | Look at NASA's sources first. Planetary elevation maps, night lights, and the Sun turned out to be "seriously cool": call out each one in the README. No new format was needed (rasterio's wheels already read NetCDF and HDF5), but the giant maps needed a reduced read. Shipped in 1.1.0; milestone closed.                                                                      | `README.md` (*Beyond Earth*), `docs/manual-validation.md`            |

### Doc gaps

Found during research. The answers are known, so they're written down here rather than asked.

- **No `ROADMAP.md`.** The roadmap is a section of the README, against the fleet convention of a separate `ROADMAP.md`.
- **CONTRIBUTING's setup is dated.** It installs uv through pip, says "Python 3.x", and walks through activating a virtual environment by hand, where `uv sync --extra test` and `uv run` are all that's needed.
- **The Makefile disagrees with CI.** It runs bare `pytest`, `ruff`, and `mypy src/`, outside uv, and mypy skips `tests/`, which the commit hook checks.
- **Issue #36's text went stale within a month.** It described CI on Python 3.13 and classifiers for 3.10–3.14.

## Part (b): what I'd do differently

Written December 12, 2026, after reading every settled decision in [product-decisions.md](product-decisions.md). None of these reopens one. Ranked by payoff over effort, highest first. Each says what changes and why, how big it is, how sure I am, and whether it applies to the sibling repositories too.

### Make the README's links work on PyPI

`README.md:5`, `:13`, and `:47` link to `LICENSE`, `CONTRIBUTING.md`, and `CHANGELOG.md` by relative path. PyPI stores the README as is (its JSON for 1.1.0 still holds `](CONTRIBUTING.md)`) and resolves those links against pypi.org, where they 404. PyPI is where the non-developer audience lands first, and the install steps send them to the changelog.

- **Change:** absolute GitLab URLs for every link out of the README.
- **Effort:** small. **Payoff:** high for the audience the product decisions name.
- **Confidence:** high. A PyPI-side relative-link base would change my mind; I know of none.
- **Recommendation:** file it. **Fleet-wide:** yes, for every repository published to PyPI.

### Fill gaps at the size the wavetable needs, not the size of the source

`converter.py:38` gives GDAL's gap filling a search reach of the whole grid, at full resolution. A 3601 × 3601 tile with half of it nodata takes 41 seconds to fill on this MacBook. 1.1.0's reduced read only starts above 8192 × 8192 (`loaders.py:53`), so smaller rasters with big gaps still pay it. The wavetable keeps at most 512 × 4096 samples, so filling 13 million cells to throw most of them away is waste.

*Correction, December 20, 2026:* this first said a coastal SRTM tile is that slow. It isn't: the 41 seconds came from a synthetic tile with its west half marked nodata. NASA's SRTM and the USGS's 3DEP both store the ocean as an elevation (0 m or below), so N36W122 has no gaps and converts in under half a second. The slow case is a raster clipped to a shape, or otherwise missing a large area. Shipped in 1.3.0 (#43).

- **Change:** when a raster has gaps, reduce it to the working size first (averaging only real data, as 1.1.0's reduced read does), then fill.
- **Effort:** medium: gappy inputs come out slightly different, so it needs a listening check against the current release.
- **Payoff:** high: the first-recommended source turns from "is it frozen?" into seconds.
- **Confidence:** medium-high. If the listening check heard a difference, I'd lower the reduced-read limit instead.
- **Recommendation:** file it. **Fleet-wide:** no.

### CI's type check is weaker than the local one

`.pre-commit-config.yaml:8–15` runs mypy in pre-commit's isolated environment, which holds only mypy and pytest. numpy, rasterio, and laspy aren't installed there, and `--ignore-missing-imports` turns them into `Any`, so array types go unchecked. CI runs only that hook (`.gitlab-ci.yml:63`). `uv run mypy src/ tests/` checks against the real packages but runs only when someone remembers to.

- **Change:** have the hook run the locked mypy in the project environment (a `language: system` hook that calls `uv run mypy src tests`), so local commits and CI check the same thing.
- **Effort:** small. **Payoff:** medium.
- **Confidence:** high: none of the cached mypy hook environments contains numpy.
- **Recommendation:** file it. **Fleet-wide:** likely. Every Python repository using `mirrors-mypy` with typed dependencies has the same gap; the fix belongs in the `python-dev` skill.

### Commit `.python-version`

`.gitignore:3` ignores `.python-version`, so nothing tells uv the project develops on 3.15. A fresh checkout here picked 3.13. The tests still pass, but development isn't happening on the version the docs say it is.

- **Change:** commit `.python-version` with `3.15`, and stop ignoring it.
- **Effort:** tiny. **Payoff:** medium.
- **Confidence:** high.
- **Recommendation:** file it, or bundle it with the Python matrix below. **Fleet-wide:** worth checking.

### Drop the Rust toolchain from CI

`.gitlab-ci.yml:42–44` installs cargo and gcc to build lazrs from source, "until https://pypi.org/project/lazrs/ has cp315 wheels." lazrs 0.9.0 now ships 12 of them.

- **Change:** delete those three lines and the matching comment on `test_oldest_python`'s cache (`:78`).
- **Effort:** tiny. **Payoff:** a faster, simpler test job.
- **Confidence:** high.
- **Recommendation:** file it. **Fleet-wide:** no.

### Test every supported Python (answer 5)

`.gitlab-ci.yml:70–75` tests 3.11, and `test` tests 3.15, but the classifiers promise 3.12 through 3.14 too.

- **Change:** one `parallel: matrix:` job over 3.11 through 3.15. Dropping the Rust toolchain (above) means, so the five legs can share the same setup.
- **Effort:** small. **Payoff:** medium. It also makes a Python-versions badge honest.
- **Confidence:** high.
- **Recommendation:** file it. **Fleet-wide:** yes, as a convention for published packages.

### A script for the Bitwig validation set

Each release ends with about 20 hand-typed commands (`docs/manual-validation.md`), plus recreating the McKenzie crop. In October you said a flag for exactly this "would be crazy helpful". Today the stale-index trap the doc warns about failed all 31 tables on the first try.

- **Change:** `scripts/render-validation-set VERSION` refreshes the package index, checks the version, crops McKenzie if it's missing, renders every table, and fails loudly on any miss.
- **Effort:** small-medium. **Payoff:** every release.
- **Confidence:** high.
- **Recommendation:** file it. **Fleet-wide:** no.

### Protect `GITHUB_DEPLOY_KEY`

The CI/CD variable is unprotected, so a job on any branch can read a key that can write to the GitHub mirror. smart-home's mirror template says it should be protected. Only `main` runs the mirror job, so protection costs nothing.

- **Effort:** tiny. **Payoff:** small but free.
- **Confidence:** high.
- **Recommendation:** file it. **Fleet-wide:** yes: check larid, recipes, bible, and knife-fish-completion too.

### Give agents a `CLAUDE.md`, and stop shipping a personal output style

Conventions an agent needs live only in one machine's private memory: run `mypy src/ tests/`, keep the multi-level logging, render the Bitwig set after each release, and no Learn-by-Doing handoffs in this repository. Meanwhile `.claude/settings.json`, which is committed to a public repository, sets `"outputStyle": "learning"` for everyone who clones it.

- **Change:**
  - Add a short `CLAUDE.md` holding those conventions, with pointers to the docs.
  - Move the output style to the gitignored `settings.local.json`.
- **Effort:** small. **Payoff:** medium: these conventions survive on every machine, for any agent.
- **Confidence:** high.
- **Recommendation:** file it. **Fleet-wide:** the pattern is.

### Tidy the developer docs

The doc gaps from part (a):

- `CONTRIBUTING.md:17` says "Python 3.x", and `:25` installs uv with pip. It also walks through activating a virtual environment by hand, which `uv run` makes unnecessary.

- The `Makefile` runs bare `pytest` and `mypy src/` (`:9`, `:19`), outside uv and skipping `tests/`.

- `pyproject.toml:87` configures a `src/tests/*` directory that doesn't exist.

- **Change:** delete the Makefile (`uv run` covers it), cut CONTRIBUTING's setup to `uv sync --extra test`, and drop the dead configuration.

- **Effort:** small. **Payoff:** small-medium.

- **Confidence:** high.

- **Recommendation:** file it. **Fleet-wide:** no.

### Move the roadmap to `ROADMAP.md`

`README.md:280` holds the roadmap, against the fleet convention. For a public tool there's an argument to keep it where users see it. But it's maintainer bookkeeping (it listed #36 until today), and users want the changelog instead.

- **Change:** create `ROADMAP.md` with the lanes, and have the README link to it.
- **Effort:** small. **Payoff:** small.
- **Confidence:** medium. That the README roadmap is something you want users to see would change my mind.
- **Recommendation:** file it. **Fleet-wide:** it's already the convention.

### Notice when the oldest Python reaches end of life

Answer 5 wants Renovate to track the oldest supported Python. Renovate bumps dependencies up, though; it doesn't notice that a floor has expired.

- **Change:** a monthly scheduled pipeline that asks [endoflife.date](https://endoflife.date/python) whether the oldest `requires-python` version is past end of life, and fails if so. You get the failure email, and the fix follows #39 "Raise the minimum Python to 3.11".
- **Effort:** small. **Payoff:** small: once a year.
- **Confidence:** medium. A Renovate feature that does this natively would replace it.
- **Recommendation:** backlog. **Fleet-wide:** yes, for every published package.

### Publish GitLab releases from tags

There are tags from `v0.2.0` through `v1.1.0` but no GitLab releases, so the project page shows no versions.

- **Change:** have `publish_to_pypi` create a release with the version's changelog section.
- **Effort:** small. **Payoff:** small.
- **Confidence:** high.
- **Recommendation:** backlog. **Fleet-wide:** maybe.

### Library functions shouldn't exit the program

`write_wt_file` (`io_utils.py:116`) and `is_band_in_band` (`validators.py:29`, `:32`) call `sys.exit`. Anyone using the library gets their program ended instead of an exception. Now that the command turns exceptions into plain messages (1.0.0), these can raise `ValueError` and the command still prints the same sentence.

- **Effort:** small. **Payoff:** small, since the library is incidental.
- **Confidence:** high. This one is partly taste.
- **Recommendation:** backlog. **Fleet-wide:** no.

### Verdicts (December 12, 2026)

Every proposal above was filed:

| Proposal                         | Issue                                                                                                                                                                                    |
| -------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| README links on PyPI             | #42 "Make the README's links work on PyPI" (fix: absolute links to `main` on GitLab)                                                                                                     |
| Fill gaps at the working size    | #43 "Fill gaps at the size the wavetable needs, not the size of the source" (Present: needs a listening check)                                                                           |
| CI's weaker type check           | #44 "Type-check in CI against the real packages, not pre-commit's isolated mypy"                                                                                                         |
| `.python-version`                | #45 "Commit .python-version so development uses Python 3.15"                                                                                                                             |
| Rust toolchain in CI             | #46 "Drop the Rust toolchain from CI now that lazrs ships Python 3.15 wheels"                                                                                                            |
| Test every supported Python      | #47 "Test every supported Python, 3.11 through 3.15, in CI"                                                                                                                              |
| Validation-set script            | #48 "Add a script that renders the Bitwig validation set"                                                                                                                                |
| `GITHUB_DEPLOY_KEY`              | #49 "Protect the GITHUB_DEPLOY_KEY CI variable"                                                                                                                                          |
| `CLAUDE.md` and the output style | #50 "Add a CLAUDE.md and stop committing a personal output style"                                                                                                                        |
| Developer docs                   | #51 "Bring CONTRIBUTING up to date with uv and delete the Makefile"                                                                                                                      |
| `ROADMAP.md`                     | #52 "Move the roadmap from the README to ROADMAP.md"                                                                                                                                     |
| End-of-life minimum Python       | #53 "Check for an end-of-life minimum Python during Renovate sessions" (changed: a script that `/renovate` sessions run, not a scheduled pipeline, since Renovate only runs in sessions) |
| GitLab releases                  | #54 "Publish a GitLab release for each version tag"                                                                                                                                      |
| Library functions exiting        | #55 "Raise exceptions instead of exiting from library functions"                                                                                                                         |

Protecting version tags, first dropped below as moot with one maintainer, was reconsidered: protected tags also can't be moved or deleted by a push, and they make tag pipelines protected. It's folded into #49, now "Protect the GITHUB_DEPLOY_KEY CI variable and the version tags". That review turned up Renovate's token being able to publish a release; the risk is accepted, recorded in [product-decisions.md](product-decisions.md). The other drops stand.

#35 closed on December 12, 2026: every question answered and written into the docs, and every proposal filed or dropped.

### Considered and dropped

- **Make matplotlib optional** (only `-v` uses it): an install extra is exactly the kind of thing a non-developer gets wrong. Drop.
- **Move the 21 MB of point-cloud examples to Git LFS:** the clone is fine as it is, and LFS adds a tool to install. Drop.
- **Protect version tags:** first dropped because there is one maintainer, then reconsidered and folded into #49 (see above).
- **A fallback to shared runners:** settled in product-decisions. Not reopening.
- **Coverage reporting:** the integration tests already drive every path end to end; a percentage wouldn't change a decision. Drop.
- **Rename `samples: list[bytes]`, which always holds one element:** taste. Drop.
