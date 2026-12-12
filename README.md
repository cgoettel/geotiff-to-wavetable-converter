# GeoTIFF to wavetable converter

[![Pipeline](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/badges/main/pipeline.svg)](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/pipelines?ref=main)
[![PyPI](https://img.shields.io/pypi/v/geotiff-to-wavetable)](https://pypi.org/project/geotiff-to-wavetable/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/blob/main/LICENSE)

This is a utility to convert GeoTIFF files to wavetable files (`.wt`) for use in synthesizers.

Despite the name, GeoTIFFs aren't the only way in: photos and scans (JPEG, PNG, WebP, and more) work too. Scan a poster, a wall, or a texture and play it. See [Images and scans](#images-and-scans). LiDAR point clouds (`.las`, `.laz`) work as well. See [LiDAR point clouds](#lidar-point-clouds). And Earth isn't the only world with a map: play Mars, Venus, Mercury, Pluto, the Moon, Earth's city lights at night, or today's Sun. See [Beyond Earth](#beyond-earth-planets-night-lights-and-the-sun).

I've never worked with GeoTIFF and my wavetable experience is limited. Huge shout-out to both [`okwt`](https://github.com/drzhnn/okwt/tree/main) and [`surge`](https://github.com/surge-synthesizer/surge/tree/main) for their helpful implementations.

If you'd like to help or if you've noticed some issues, please see the [CONTRIBUTING guide](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/blob/main/CONTRIBUTING.md) for information about how to go forward.

## Installation

You don't need to know Python, or have it installed. One tool, [uv](https://docs.astral.sh/uv/), fetches everything else for you.

1. **Open a terminal.** On a Mac, that's the Terminal app (in Applications → Utilities). On Windows, it's PowerShell (search for it in the Start menu).

2. **Install uv** by pasting this line and pressing Enter.

   On a Mac or Linux:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

   On Windows:

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

   Then close the terminal and open a new one, so it finds uv.

3. **Install the tool:**

   ```bash
   uv tool install geotiff-to-wavetable
   ```

   uv downloads a suitable Python (3.11 or newer) if you don't have one, and keeps it separate from everything else on your computer.

4. **Check that it worked:** `geotiff-to-wavetable -h` prints the list of options.

To upgrade later, run `uv tool upgrade geotiff-to-wavetable`. The [changelog](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/blob/main/CHANGELOG.md) says what changed in each version.

If you already use [pipx](https://pipx.pypa.io/), `pipx install geotiff-to-wavetable` works too. To try changes that haven't been released yet, install straight from the repository:

```bash
uv tool install --force git+https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter
```

## Usage

For these examples, we'll use the GeoTIFF of the lower Colorado River in [`examples/`](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/tree/main/examples) (in the repository, not the installed package). For more geospatial data, check out [the sources below](#finding-geospatial-data).

The tool automatically:

- Fills nodata values (like -999999) by estimating them from the surrounding terrain, or, with `--fill mean`, with the mean elevation
- Resizes your terrain to valid dimensions (width: power of 2 between 2–4096, height: max 512)
- Normalizes elevation values to audio range (-32768 to 32767 for int16 format)

### Basic conversion

Convert a GeoTIFF file to a wavetable:

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif
```

This creates `examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.wt` (in the same directory as your input file). The tool will automatically handle nodata values (like oceans or missing data) and resize your terrain to valid wavetable dimensions.

### Options

**Usage info:**

```bash
geotiff-to-wavetable -h
```

**Specify an output file:**

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -o output.wt
```

**Select a specific band** (if your GeoTIFF has multiple bands):

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -b 2
```

Most elevation data only has one band, so you won't need this option. Use `-i` to see how many bands your file has.

**Read columns instead of rows:**

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -c
```

By default, each row of the raster (top to bottom) becomes one wave frame. With `-c`/`--columns`, each column (left to right) does instead. It's the same data turned 90 degrees, and it makes a different instrument.

**Set the wave size** (samples per frame):

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -w 256
```

`-w`/`--wave-size` takes a power of 2 from 2 to 4096. By default it's the raster's width rounded up to a power of 2, capped at 4096. The number of frames still follows the raster's height, capped at 512. How to choose:

- **Sound:** fewer samples per frame means less detail in each waveform, which sounds crunchier and more lo-fi. At 8 or 16 samples the terrain is reduced to a handful of steps, and it sounds like it. Large sizes keep the fine texture of the land (or the scan).
- **File size:** the file is 2 bytes × wave size × frame count, so it scales directly with `-w`. A full 4096 × 512 table is about 4 MB, and `-w 256` on the same raster is about 256 KB.
- **Synthesizer support:** Surge reads anything from 2 to 4096. Some synthesizers resample every table to a fixed internal size (often 2048), so on those, very large sizes add file weight without adding detail.

**View file information** (bands and their colors, width, height):

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -i
```

**Visualize the data** before converting:

View the default band:

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -v
```

View a specific band:

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -b 2 -v
```

This opens a plot showing your elevation data. It's a helpful first step to make sure Python can read your file and that it contains the terrain you expect. If it doesn't look right, make sure to check how many bands there are (`-i`) and then view the other bands.

**See what it's doing:**

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif --verbose
```

By default the tool prints only warnings and errors. `--verbose` adds progress messages (what was read, how it was resized), and `--debug` adds detailed diagnostics. Everything goes to the terminal (stderr); nothing is written to a log file.

### Images and scans

Anything GDAL can read works as input: JPEG, PNG, WebP, BMP, GIF, and TIFF, georeferenced or not. A portable scanner and a city full of posters is a sample library.

```bash
geotiff-to-wavetable poster.jpg
```

How images are read:

- **Brightness by default.** Color images convert by their luma, the perceived brightness (Rec. 709: 0.2126 red + 0.7152 green + 0.0722 blue). Dark ink on light paper reads the way your eye sees it. Transparency (alpha) is ignored.
- **One color channel with `-b`.** On a color image, `-b 1`, `-b 2`, and `-b 3` pick red, green, and blue alone. The same poster can sound quite different through each one. `-i` lists which band is which color.
- **Indexed images** (most GIFs and some PNGs) are converted through their color table, so they convert by their actual colors.
- **Blank images are refused.** A scan with no variation at all, such as a white wall, would make a silent wavetable, so the tool exits with an error instead.

Scanning tips:

- **Resolution:** the output is at most 4096 samples wide and 512 frames tall, so 300 dpi is plenty for anything poster-sized.
- **Bit depth:** photos are usually 8-bit, which gives 256 brightness levels. That sounds a little stepped and gritty, which may be exactly what you want. For smoother tables, have the scanner save 16-bit TIFF.
- **Formats the tool can't read:** iPhone HEIC photos and PDFs from scanner apps need converting first, e.g. `magick scan.heic scan.png` ([ImageMagick](https://imagemagick.org/)).

### LiDAR point clouds

LAS and LAZ files, the raw laser returns behind most high-resolution elevation models, convert directly. `examples/` has the point cloud behind the example GeoTIFF:

```bash
geotiff-to-wavetable examples/lower-colorado-lcr-000002.laz
```

How point clouds are read:

- **Ground points by default.** Points classified as ground (class 2) are kept, and trees, buildings, and noise are dropped. On the example, this matches the GeoTIFF to within a centimeter.
- **`--surface` picks what to play.** Every surface except `ground` keeps all the points, minus noise (stray returns from birds, haze, and the sensor itself):
  - `ground` (the default): the bare earth.
  - `blended`: every point averaged, so trees, brush, and buildings rise softly out of the ground.
  - `canopy`: the top of each spot, so treetops and rooftops. Buildings come out as sharp-edged blocks, which play as square waves.
  - `clipped`: `canopy` with its tallest 10% cut flat, so a few big trees can't take the whole range. It caps elevation, so on a hill it flattens the hilltop too. `--clip-percentile` moves the cut: `75` flattens the top quarter, and `99` only shaves the very tallest.
  - `capped`: the ground's shape, with each tree or building's height above it limited to the 90th percentile of those heights. It keeps hilltops and still reins in the tallest trees and towers. Where a roof or crown hides the ground, the ground beneath is interpolated from the ground around it. `--cap-percentile` moves the cap: lower holds everything closer to the ground, and `100` keeps every height.
- **`--surface all` writes every surface at once,** each with a letter and name so they sort together: `river-a-ground.wt`, `river-b-blended.wt`, `river-c-canopy.wt`, `river-d-clipped.wt`, `river-e-capped.wt`. In Bitwig's Polymer, filter the wavetable browser on the name (`river`) and click through them. A surface that comes out flat is skipped with a warning.
- **Which sounds best depends on the place:**
  - On the Lower Colorado river, trees up to 30 m tall stand over a riverbed that varies by only 3.5 m. `ground` sounds best there, and `clipped` is a close second.
  - On a forested mountainside, `clipped` and `capped` shine.
  - In `examples/portland-downtown.laz`, a city built on nearly flat land, the buildings are the sound. `canopy` is the city as it looks, and `clipped` adds character.
- **Gridded by density.** Points are binned onto a square grid with cells three times the average point spacing (about 1.2 m on the example), and each cell takes one elevation from its points. Row 0 is north and column 0 is west, the same as a GeoTIFF.
- **Gaps are filled.** Cells with no point, mostly water (which returns little of the laser) and ground hidden under trees or roofs, are estimated from the cells around them, like nodata in a GeoTIFF, so they follow the terrain (and bridge a river smoothly). About 15% of the example is river. `--fill mean` fills them with the mean elevation instead, which leaves a spike or a pit in every gap on a slope.
- **`-i` lists the classes.** It prints the point count and how many points are in each class, for example `Class 2 (ground): 1098401`. `-v` shows the grid the wavetable will be made from. `-b` doesn't apply, since point clouds have no bands.

### Importing into Bitwig

Bitwig expects files to be in `~/Documents/Bitwig Studio/Library`, so copy your file into that directory and then you can source it from Bitwig's wavetable.

To validate that the file is available in Bitwig, copy the file to the Bitwig Library:

```bash
cp /path/to/your/file.wt ~/Documents/Bitwig\ Studio/Library
```

Then, in Bitwig:

- Create a new Instrument and add Polymer to it.
- Change your Oscillator to "Wavetable" and click on the wavetable.
- This will bring up the Wavetables selector. On the left, click "My Library" and you should see your wavetable there.

You can also drag your wavetable file into the wavetable part of the oscillator.

### Hardware samplers (M8, MPC, OP-1, etc.)

Hardware samplers like the Dirtywave M8, Akai MPC, Teenage Engineering OP-1, and Polyend Tracker can't read `.wt` files, but they all play WAVs. Ask for one with `-f wav`:

```bash
geotiff-to-wavetable examples/USGS_OPR_AZ_2021LowerColoradoTB_C23_LCR_000002.tif -f wav
```

Use `-f wt,wav` to get both from one run.

The WAV is mono, 16-bit, 44.1 kHz, with every wave frame laid end to end. It holds sample-for-sample the same data as the `.wt`. A wavetable synthesizer lets you choose which frame to play; a sampler plays straight through the WAV, so you hear the terrain (or the poster) evolving over time. Loop it and it keeps cycling.

- **Dirtywave M8:** load it into a Sampler instrument and set `PLAY` to `FWDLOOP`, or to `REPITCH`/`BPM` to lock it to the song.
- **Other samplers:** use a forward-looping playback mode. The file has no loop points in it; the sampler's own loop settings handle that.

**Pitch and length:** at 44.1 kHz, each frame of `N` samples repeats `44100 ÷ N` times a second, which sets the pitch you hear: 2048 samples gives about 21.5 Hz (a low rumble), 256 about 172 Hz, 128 about 345 Hz. So `-w` doubles as a tuning control. The file lasts `N × frames ÷ 44100` seconds: about 48 seconds at 4096 × 512, 3 seconds at 256 × 512. A sampler treats the whole file as one chromatic sample, so playing it higher speeds up the scan as well as raising the pitch.

## Finding geospatial data

Where to get elevation data, in the order to try them:

1. **Start here: [SRTM 30m tile browser](https://dwtkns.com/srtm30m/).** It's the fastest route to anywhere on Earth: click a 1° tile on a world map and download it. It covers nearly all land between 60° N and 56° S at 30 m resolution, including places the USGS downloader comes up empty for (Kauai and the rest of Hawaii download cleanly here). You need a free [NASA Earthdata login](https://urs.earthdata.nasa.gov/users/new) to download. SRTM tiles are int16 with a `-32768` nodata value, which the tool handles.
2. **Backup: [NASA ASTER GDEM](https://asterweb.jpl.nasa.gov/gdem.asp).** Also global and also 30 m, with wider coverage toward the poles (83° N to 83° S). Worth trying when SRTM has gaps, such as far-northern terrain or steep mountains.
3. **Deepest catalog: [OpenTopography](https://opentopography.org/).** High-resolution LiDAR, bathymetry, and more, for when 30 m isn't detailed enough. Requires a free account.
4. **United States, no account: [USGS National Map downloader](https://apps.nationalmap.gov/downloader/).** Filter by elevation products (DEM) in GeoTIFF format. 1-arc-second data is a good size. See the walkthrough below.

> 💡 **Pro tips**
>
> - Avoid: ocean/water data, cloud/atmospheric data, sparse measurements
> - Look for: elevation (DEM), bathymetry, land surface temperature
> - Interesting terrain: Iceland's volcanoes, the Grand Canyon, the Himalayas, the Hawaiian islands (via SRTM)

### An example of getting a GeoTIFF from USGS

1. Go to [their site](https://apps.nationalmap.gov/downloader/)
2. Zoom in on an area or search (upper right of the map). I have found that larger areas work better for finding results and then you can scroll through until you see something interesting.
3. On the left, you should be in the Datasets tab. Select "Elevation Source Data (3DEP) - Lidar, IfSAR". Within that, you can select File Formats "TIFF", or the LAS/LAZ format for the raw point clouds (see [LiDAR point clouds](#lidar-point-clouds)).
4. You might need to scroll up. Click the "🔍 Search Products" button. This will bring you to the Products tab.
5. You can now scroll through the available images. If nothing returns, try increasing your area. For example, I couldn't find anything for Kauai. I zoomed out and couldn't find anything for the Hawaiian Islands. So I zoomed out and got stuff for the Aleutian Islands ([copyright is commercial for Alaska](https://www.usgs.gov/faqs/are-usgs-topographic-maps-copyrighted) which is why we're using Arizona for our `examples/`).
6. Find something that looks interesting and click the "Download Link (TIF)" link (it might be "Download Link (ZIP)" and then you'll need to unzip and might have multiple TIFs to play around with).

## Beyond Earth: planets, night lights, and the Sun

Elevation maps of other worlds work exactly like the ones of Earth. Gustav Holst wrote [*The Planets*](https://en.wikipedia.org/wiki/The_Planets) from astrology a century ago. Today NASA's spacecraft have measured the actual ground of most of those worlds, and you can play it. Every file below is a free GeoTIFF or JPEG download with no account needed, so convert it with the same command as anything else:

```bash
geotiff-to-wavetable Mars_MGS_MOLA_DEM_mosaic_global_463m.tif -o mars.wt
```

The planetary maps cover the whole globe, so rows run pole to pole and each wave frame is a ring of latitude around the planet. The biggest maps are read at reduced resolution (still more detail than a wavetable can hold), so even the Moon's 8.5 GB map converts in about 8 seconds on a laptop.

The planets, in Holst's order (elevation maps from the [USGS Astrogeology Science Center](https://astrogeology.usgs.gov/search), made from NASA mission data):

- **[Mars](https://planetarymaps.usgs.gov/mosaic/Mars_MGS_MOLA_DEM_mosaic_global_463m.tif)** (Mars Global Surveyor's laser altimeter, 2.1 GB): smooth northern lowlands, cratered southern highlands a few kilometers higher, the Tharsis volcanoes, and the canyon of Valles Marineris. Big shapes, sharp contrast.
- **[Venus](https://planetarymaps.usgs.gov/mosaic/Venus_Magellan_Topography_Global_4641m_v02.tif)** (Magellan's radar, 67 MB): rolling lowlands with a few highland continents. The softest, slowest-changing table here, and the quickest download.
- **[Mercury](https://planetarymaps.usgs.gov/mosaic/Mercury_Messenger_USGS_DEM_Global_665m_v2.tif)** (MESSENGER, 531 MB): crater upon crater, crossed by cliffs hundreds of kilometers long.
- **Jupiter, Saturn, Uranus, and Neptune** have no solid surface to measure. Their cloud maps are images, though, which convert by brightness like any photo.

Two that Holst didn't write:

- **[Pluto](https://astrogeology.usgs.gov/search/map/pluto_new_horizons_lorri_mvic_global_dem_300m)** ([direct download](https://planetarymaps.usgs.gov/mosaic/Pluto_NewHorizons_Global_DEM_300m_Jul2017_16bit.tif), New Horizons, 619 MB): the smooth nitrogen-ice plain of Sputnik Planitia beside jagged mountains of water ice. Discovered after Holst finished, it got its own movement in 2000, Colin Matthews's *Pluto, the Renewer*. New Horizons only saw about half of it, and the tool estimates the rest from what was seen (it'll say so).
- **[The Moon](https://planetarymaps.usgs.gov/mosaic/Lunar_LRO_LOLA_Global_LDEM_118m_Mar2014.tif)** (the Lunar Reconnaissance Orbiter's laser altimeter, 8.5 GB): craters inside craters at every scale, a dense, noisy texture. A big download.

Not elevation, but just as playable:

- **[Earth at night](https://science.nasa.gov/earth/earth-observatory/earth-at-night/maps)** (NASA's Black Marble): city lights on a black planet. Rows are mostly flat dark ocean and countryside broken by bright clusters, so the waves come out spiky and pulse-like. The [grayscale 0.1° GeoTIFF](https://assets.science.nasa.gov/content/dam/science/esd/eo/images/imagerecords/144000/144897/BlackMarble_2016_01deg_gray_geo.tif) is under 1 MB; the same page has sharper versions.
- **The Sun, today** ([Solar Dynamics Observatory](https://sdo.gsfc.nasa.gov/data/)): new images many times a day. The [extreme-ultraviolet view](https://sdo.gsfc.nasa.gov/assets/img/latest/latest_4096_0193.jpg) shows loops of million-degree plasma, and the [magnetic map](https://sdo.gsfc.nasa.gov/assets/img/latest/latest_4096_HMIB.jpg) is gray speckled with black and white. Download the same link next week and the table is different.

## Roadmap

### Agent-ready

- [Make the README's links work on PyPI](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/42) (#42): absolute links to the license, contributing guide, and changelog.
- [Protect the GITHUB_DEPLOY_KEY CI variable and the version tags](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/49) (#49): in this and the other mirrored repositories.
- [Type-check in CI against the real packages, not pre-commit's isolated mypy](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/44) (#44): run the locked mypy in the project environment.
- [Commit .python-version so development uses Python 3.15](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/45) (#45)
- [Drop the Rust toolchain from CI now that lazrs ships Python 3.15 wheels](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/46) (#46)
- [Test every supported Python, 3.11 through 3.15, in CI](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/47) (#47): after #46, then the Python-versions badge.
- [Add a script that renders the Bitwig validation set](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/48) (#48): one command per release.
- [Add a CLAUDE.md and stop committing a personal output style](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/50) (#50)
- [Bring CONTRIBUTING up to date with uv and delete the Makefile](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/51) (#51)
- [Move the roadmap from the README to ROADMAP.md](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/52) (#52)
- [Check for an end-of-life minimum Python during Renovate sessions](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/53) (#53)
- [Publish a GitLab release for each version tag](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/54) (#54)
- [Raise exceptions instead of exiting from library functions](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/55) (#55)

### Me-present

- [Fill gaps at the size the wavetable needs, not the size of the source](https://gitlab.com/colby.goettel/geotiff-to-wavetable-converter/-/work_items/43) (#43): faster coastal tiles; needs a listening check in Bitwig.
