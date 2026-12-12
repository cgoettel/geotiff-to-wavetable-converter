# Product decisions

Settled decisions about what this tool is for and how it's run. Before proposing to change one, read why it was made, and bring an argument it didn't already consider.

## Who it's for

The public surface is the `geotiff-to-wavetable` command, installed from PyPI. The people running it are musicians, most of them not developers, so the command is held to a kinder standard than the Python library. (What that standard requires is still being settled in [handover.md](handover.md), question 3.)

The library (everything in `__all__`) is incidental. Anyone using it as a library can read a changelog and pin a version.

## Where it's going

Any image is a sound source, not only elevation data. The main use beyond terrain is photos of surfaces and textures (walls, bark, brick, posters) taken on a phone and turned into WAVs for a hardware sampler such as the Dirtywave M8. A handheld wand scanner, which captures long strips of fine texture that pair with `-c`/`--columns`, is the likely upgrade if phone photos prove too coarse.

Features that serve that use come first: likely candidates are perspective correction, cropping, and contrast stretching before conversion.

## Releases

A release goes out only when the package changes. A change to anything outside `src/` (the examples, the docs, CI) waits for the next one, since PyPI users wouldn't get it anyway.

## Who maintains it

One person. There's no second maintainer, no on-call, and no plan for one. Anyone who wants to take development further should fork it. That's why the trade-offs below are acceptable:

- **CI runs only on a self-hosted runner** (shared GitLab runners are off). When that runner is down there's no CI and no release, and that's fine.
- **The PyPI project has a single owner.**

## The GitHub mirror

[github.com/cgoettel/geotiff-to-wavetable-converter](https://github.com/cgoettel/geotiff-to-wavetable-converter) exists so the project can be found. Development, issues, and merge requests all happen on GitLab, and nobody watches GitHub issues or pull requests.

## Validation by ear in Bitwig

Tests prove a `.wt` is structurally valid. Only listening proves it sounds good, and the listening happens in Bitwig Studio. [manual-validation.md](manual-validation.md) has the checklist and the standing set of validation tables.
