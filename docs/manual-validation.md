# Manual validation

`tests/test_integration.py` proves every output is a structurally valid `.wt` file: correct header, legal dimensions, full int16 range. It can't tell you whether a wavetable *sounds* good or whether a synthesizer will actually load it. Run this checklist before tagging a release, and after any change to the conversion pipeline (`loaders.py`, `converter.py`, `io_utils.py`).

## Rasters to convert

| Raster                                                                                                                             | Why it's on the list                                                                                             |
| ---------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif`                                                                      | Committed example; compare against `examples/lower-colorado.wt`                                                  |
| An SRTM 30m tile from [dwtkns.com/srtm30m](https://dwtkns.com/srtm30m/)                                                            | int16 source with a `-32768` nodata sentinel: exercises the float64 cast                                         |
| A tile clipped to a shape (nodata outside it), more than 2048 cells on a side                                                      | Large nodata share, filled on a reduced copy: the gap fill should take seconds and not produce a silent table    |
| A tile smaller than 512 rows or 4096 columns                                                                                       | Exercises upscaling instead of downscaling                                                                       |
| A real scan or phone photo (JPEG), with and without `-c`                                                                           | Brightness (luma) path; listen for 8-bit grit and for the orientation difference                                 |
| [Pluto's global elevation map](https://planetarymaps.usgs.gov/mosaic/Pluto_NewHorizons_Global_DEM_300m_Jul2017_16bit.tif) (619 MB) | Over the full-read limit: exercises the reduced read, and half of it is nodata. Should take seconds, not minutes |

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -o /tmp/lower-colorado.wt
cmp /tmp/lower-colorado.wt examples/lower-colorado.wt && echo "byte-identical to the committed example"
```

A byte difference from the committed example isn't automatically a regression, since pipeline changes are expected to shift it. It means you need to listen before you ship, then regenerate the example as the new baseline. (For scale: the float64 pipeline change moved 1.8% of samples by ±1 least significant bit, which is inaudible.)

## The Bitwig validation set

After every release, render a standing set of tables **from the released package itself** into `~/Documents/Bitwig Studio/Library/Validation/`, overwriting the previous set, and listen to them in Bitwig (Polymer → Wavetable → My Library). Each place is its own folder, which Bitwig's browser shows as a category (`Colorado River`, `Portland`, `McKenzie River`, `Beyond Earth`), so pick a category and click through.

Bitwig shows only about 16 characters of a table's name and labels everything at the top of the library "Unknown", which is why the place is the folder and the names stay short. Everything else in the library (personal tables) lives outside `Validation/`, which the script never touches; [docs/places.md](places.md) is the runbook for those. After rendering, the script installs the release as the `geotiff-to-wavetable` command on the PATH.

There are three places. Each gets every LiDAR surface (`Ground`, `Blended`, `Canopy`, `Clipped`, `Capped`) and a table from its matching elevation model (`Elevation model`):

| Folder           | Point cloud                                    | Elevation model                                               |
| ---------------- | ---------------------------------------------- | ------------------------------------------------------------- |
| `Colorado River` | `examples/lower-colorado-lcr-000002.laz`       | `examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif` |
| `Portland`       | `examples/portland-downtown.laz`               | `examples/portland-downtown.tif`                              |
| `McKenzie River` | Not committed; see [below](#the-mckenzie-crop) | Not committed; see [below](#the-mckenzie-crop)                |

Then add tables that exercise any non-default setting, named to sort beside their default: `Clipped 75%` (`--surface clipped --clip-percentile 75`) and `Capped 50%` (`--surface capped --cap-percentile 50`). When a release adds a new mode or input type, add a table that exercises it, in a folder named for the place and with a name of 16 characters or fewer. Since 1.1.0 that includes seven tables in `Beyond Earth` (Mars, Venus, Mercury, Pluto, the Moon, Earth at night, and the Sun in extreme ultraviolet), from the sources in the README's *Beyond Earth*; the script holds the list.

Render the whole set with one command, from the repository root:

```bash
scripts/render-validation-set 1.2.0               # the three places: 24 tables
scripts/render-validation-set 1.2.0 --with-nasa   # plus the 7 Beyond Earth tables (about 11 GB of maps, cached)
```

It waits until PyPI's package index serves the version (right after a release, PyPI can list it minutes before `uvx` can install it, and every table then fails with a resolver error), checks the installed package reports that version, recreates the McKenzie crop if it isn't cached (Docker runs PDAL), renders every table, and ends by listing each file it wrote with its time. Any table that fails is named at the end and the script exits non-zero; a version PyPI doesn't have fails before anything is written. Set `LIBRARY` to render somewhere else, and `CACHE` to keep the crop and the maps somewhere other than `~/.cache/geotiff-to-wavetable-validation`.

Last, it draws a contact sheet of every table it wrote, one row per place, with the release's own `--preview` drawing, and opens it. Scan it before listening: a flat stretch, one spike taking the whole range, or a table that changed shape since the last release stands out at a glance. It's `contact-sheet.png` in the cache, overwritten each run, so nothing lands in the Bitwig library.

### The McKenzie crop

A 250 m square of forested slope just south of Blue River, Oregon, centered on 44.1318, -122.3291, with 312 m of relief: 1,734,369 points (281,525 ground, 1,442,511 unclassified, 10,333 noise), about 11 MB. It's the forested-mountainside case that `clipped` and `capped` were built for (#32). It isn't in `examples/`, which already holds 21 MB of point clouds, so `scripts/render-validation-set` recreates it when it's missing, like this:

- **Point cloud:** run PDAL's `readers.ept` on `https://s3-us-west-2.amazonaws.com/usgs-lidar-public/OR_McKenzieRiver_1_2021/ept.json` with bounds `([-13617787.28,-13617438.96],[5485687.09,5486035.40])`. Write it with `writers.las` (`compression: laszip`, `minor_version: 4`, `a_srs: EPSG:3857`). The `docker.io/pdal/pdal` image runs it: `docker run --rm -v "$PWD":/data docker.io/pdal/pdal:latest pdal pipeline /data/pipeline.json`. It takes under a minute.
- **Elevation model:** transform the same bounds to EPSG:26910 and window `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/OR_McKenzieRiver_2021_B21/TIFF/USGS_1M_10_x55y489_OR_McKenzieRiver_2021_B21.tif` with rasterio. That gives 251 × 252 cells, 685–996 m.
- **Check:** the LiDAR ground matches the elevation model with a median difference of 0.27 m and a correlation of 0.99995.

## Listening

For each output:

- [ ] **Bitwig Studio** loads it without error (Polymer → Wavetable oscillator → My Library; see the README's *Importing into Bitwig*).
- [ ] Sweeping the wavetable position moves audibly through the table; it isn't one static timbre.
- [ ] No constant DC thump or silence at either end of the sweep (a sign gap filling or normalization went wrong).
- [ ] No harsh clicks at the frame boundaries beyond what the terrain itself implies.
- [ ] Compared against the previous release's output of the same raster: any difference is one you expected.
