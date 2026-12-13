# Product decisions

Settled decisions about what this tool is for and how it's run. Before proposing to change one, read why it was made, and bring an argument it didn't already consider.

## Who it's for

The public surface is the `geotiff-to-wavetable` command, installed from PyPI. The people running it are musicians, most of them not developers, so the command is held to a kinder standard than the Python library:

- **No tracebacks, ever.** Every failure the user can fix prints one plain sentence that says what to do next. Anything unexpected says to run again with `--debug` (which shows the traceback) and where to report it.
- **Installation needs no Python knowledge.** The README starts from opening a terminal; uv fetches Python itself.
- **Semantic versioning covers the command first:** its flags, their defaults, and the names of the files it writes. A change to the library alone never forces a major version.
- **Changelog entries are written for musicians,** leading with what you'll hear or type differently.

The library (everything in `__all__`) is incidental. Anyone using it as a library can read a changelog and pin a version.

## Where it's going

Any image is a sound source, not only elevation data. The main use beyond terrain is photos of surfaces and textures (walls, bark, brick, posters) taken on a phone and turned into WAVs for a hardware sampler such as the Dirtywave M8. A handheld wand scanner, which captures long strips of fine texture that pair with `-c`/`--columns`, is the likely upgrade if phone photos prove too coarse.

Features that serve that use come first: likely candidates are perspective correction, cropping, and contrast stretching before conversion.

## Versions

Since 1.0.0 (December 2026), the command is the public API in the semantic-versioning sense: removing or renaming a flag, changing a default, or changing how output files are named is a major version. 1.0.0 doesn't mean "finished"; under semantic versioning it means the public API is declared, where 0.x allowed anything to change at any time.

## Supported Python versions

The package claims only what CI tests: every Python version in `requires-python` and the classifiers gets its own test job, not just the oldest and newest (Colby, December 2026: "we need to test what we say it works on"). The oldest version is dropped when Python itself stops supporting it; `scripts/check-python-eol` says when, and Renovate sessions run it.

## Releases

A release goes out only when the package changes. A change to anything outside `src/` (the examples, the docs, CI) waits for the next one, since PyPI users wouldn't get it anyway.

## Who maintains it

One person. There's no second maintainer, no on-call, and no plan for one. Anyone who wants to take development further should fork it. That's why the trade-offs below are acceptable:

- **CI runs only on a self-hosted runner** (shared GitLab runners are off). When that runner is down there's no CI and no release, and that's fine.
- **The PyPI project has a single owner.**
- **Renovate's token can publish a release.** Renovate runs with a GitLab personal access token on Colby's own account, with `write_repository`, so it could push a version tag, and the tag pipeline publishes to PyPI with no other secret (trusted publishing). Protecting version tags doesn't stop it, since the token is the owner. Running Renovate as a separate bot user would; the risk is accepted instead, because the token lives sops-encrypted in the home cluster (decided in #35, December 2026).

## The GitHub mirror

[github.com/cgoettel/geotiff-to-wavetable-converter](https://github.com/cgoettel/geotiff-to-wavetable-converter) exists so the project can be found. Development, issues, and merge requests all happen on GitLab, and nobody watches GitHub issues or pull requests.

## Validation by ear in Bitwig

Tests prove a `.wt` is structurally valid. Only listening proves it sounds good, and the listening happens in Bitwig Studio. [manual-validation.md](manual-validation.md) has the checklist and the standing set of validation tables.
