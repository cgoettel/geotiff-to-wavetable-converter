# Roadmap

Open work, by readiness. Each entry is an issue; closing one removes it here. Shipped work is in [CHANGELOG.md](CHANGELOG.md).

## Agent-ready

- [Type-check in CI against the real packages, not pre-commit's isolated mypy](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/44) (#44): run the locked mypy in the project environment.
- [Bring CONTRIBUTING up to date with uv and delete the Makefile](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/51) (#51)
- [Check for an end-of-life minimum Python during Renovate sessions](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/53) (#53)
- [Raise exceptions instead of exiting from library functions](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/55) (#55)
- [Publish a GitLab release for each version tag](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/54) (#54)
- [Add a script that renders the Bitwig validation set](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/48) (#48): one command per release.

## Me-present

- [Fill gaps at the size the wavetable needs, not the size of the source](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/43) (#43): faster coastal tiles; needs a listening check in Bitwig.

## Parked

- [Drop the Rust toolchain from CI now that lazrs ships Python 3.15 wheels](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/46) (#46): laspy 2.7.0 still pins `lazrs<0.9.0`, and 0.8.2 has no Python 3.15 wheel. Waits on [laspy#396 "Allow lazrs 0.9"](https://github.com/laspy/laspy/pull/396) and a laspy release.
- [Test every supported Python, 3.11 through 3.15, in CI](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/47) (#47): after #46, then the Python-versions badge.
