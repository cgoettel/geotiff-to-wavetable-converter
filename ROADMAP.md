# Roadmap

Open work, by readiness. Each entry is an issue; closing one removes it here. Shipped work is in [CHANGELOG.md](CHANGELOG.md).

## Agent-ready

## Me-present

- [Personal wavetable set: places that matter, kept beside the validation set](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/56) (#56): Niʻihau with the seafloor, Kauaʻi, Mont Royal and Mile End, the San Tan and Superstition Mountains, downtown Phoenix LiDAR, Oro Valley, in `Personal/<place>/`.

## Parked

- [Drop the Rust toolchain from CI now that lazrs ships Python 3.15 wheels](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/46) (#46): laspy 2.7.0 still pins `lazrs<0.9.0`, and 0.8.2 has no Python 3.15 wheel. Waits on [laspy#396 "Allow lazrs 0.9"](https://github.com/laspy/laspy/pull/396) and a laspy release.
- [Test every supported Python, 3.11 through 3.15, in CI](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/47) (#47): 3.11 through 3.14 are tested; 3.15 runs in `test` with lazrs built from source. What's left waits on #46: fold 3.15 in with the others, then add the Python-versions badge.
