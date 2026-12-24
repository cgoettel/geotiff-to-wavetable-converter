# Wavetables of places

A runbook for turning a real place into wavetables: someone names a mountain, a coastline, or a neighborhood, and gets `.wt` files back. It's written for an agent working in this repository, but every step is a plain command.

## The steps

- **Find the place's bounds** in longitude and latitude (west, south, east, north). Start tight: a crop is one feature, a ridge or a canyon or a few blocks, not a whole region (see [What makes a good crop](#what-makes-a-good-crop)).

- **Pick a source** from the table below. The AWS terrain tiles cover everywhere; use something finer when the place is small or flat.

- **Crop it** with `scripts/crop-place`, which prints the grid size and the elevation range:

  ```bash
  scripts/crop-place -159.68 22.12 -159.55 22.23 "crops/Nā Pali.tif"
  ```

- **Convert and look at it** before anyone listens: `geotiff-to-wavetable "crops/Nā Pali.tif" -o "Nā Pali.wt" --preview`. One flat stretch or a single spike that takes the whole range shows up in the preview.

- **Put it in the Bitwig library** as `<Library>/<collection>/<group>/<name>.wt`. Bitwig shows only the innermost folder as the category and about 16 characters of a name, so the group is the folder (a state or province works well) and the name stays within 16 characters.

## Sources

| Source                                                                                                       | Resolution | Covers                         | How                                                                                                                                                                          |
| ------------------------------------------------------------------------------------------------------------ | ---------- | ------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [AWS terrain tiles](https://registry.opendata.aws/terrain-tiles/)                                            | About 30 m | The whole world, with seafloor | `scripts/crop-place` with no `--source`. One-degree tiles, downloaded and cached as needed.                                                                                  |
| [Canada's HRDEM](https://open.canada.ca/data/en/dataset/957782bf-847c-4644-a757-e383c0057995) (CanElevation) | 1 m        | Much of southern Canada        | `--source` a project's `-dtm.tif` (bare ground) or `-dsm.tif` (rooftops and trees). Find projects in the catalog, below.                                                     |
| [USGS 3DEP 1 m elevation models](https://www.usgs.gov/3d-elevation-program)                                  | 1 m        | Most of the United States      | `--source` a tile from `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/1m/Projects/`, found through [The National Map](https://apps.nationalmap.gov/downloader/). |
| [USGS LiDAR point clouds](https://registry.opendata.aws/usgs-lidar/) (Entwine Point Tiles)                   | Points     | Most of the United States      | PDAL, below. Gives every LiDAR surface (`--surface all`): ground, buildings, and trees.                                                                                      |

No source needs an account.

**Canada's catalog** is a [STAC](https://stacspec.org/) search; list the projects covering the bounds and pick the newest:

```bash
curl -s "https://datacube.services.geo.ca/stac/api/search?collections=hrdem-lidar&bbox=-73.62,45.49,-73.56,45.535" \
    | jq -r '.features[] | "\(.properties.datetime)  \(.assets.dsm.href)"'
```

**USGS LiDAR** is organized by project. List them with `curl -s "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/?delimiter=/&list-type=2&prefix=AZ_"` (any state's prefix), then check a project's `ept.json` covers the place: its `boundsConforming` is in EPSG:3857 (web Mercator) meters. Cut a square out with PDAL, the way `scripts/render-validation-set` cuts the McKenzie crop ([docs/manual-validation.md](manual-validation.md#the-mckenzie-crop)):

```json
{"pipeline": [
  {"type": "readers.ept", "filename": "https://s3-us-west-2.amazonaws.com/usgs-lidar-public/AZ_MaricopaPinal_1_2020/ept.json",
   "bounds": "([-12476260.31,-12475780.91],[3954734.23,3955213.63])"},
  {"type": "writers.las", "filename": "/data/place.laz", "compression": "laszip", "minor_version": 4, "a_srs": "EPSG:3857"}
]}
```

Run it with `docker run --rm -v "$PWD":/data docker.io/pdal/pdal:latest pdal pipeline /data/pipeline.json`. Web Mercator stretches distances by 1 / cos(latitude), so a square _s_ meters on the ground is _s_ / cos(latitude) web Mercator meters on a side: the bounds above are 400 m of downtown Phoenix at latitude 33.45. Keep it to a few hundred meters; 400 m of a city is about 3.5 million points and 20 MB.

## What makes a good crop

- **The sea takes the range.** The terrain tiles include the seafloor, and a few kilometers of ocean depth leaves an island's land nearly silent. Crop tight to the island, and if the corners still reach deep water, add `--floor -200` (or wherever the shelf ends) so everything deeper sits at the floor.
- **Real coastal SRTM and 3DEP tiles store the ocean as 0 m**, not as missing data, so a coastline crop from those has a flat sea at sea level.
- **30 m is too coarse for a city or a small hill.** A neighborhood at 30 m is a smooth slope. At 1 m, a surface model (`-dsm`) shows the street grid, the rooftops, and the trees.
- **Wide is fine for mountains.** A whole range at 30 m makes a big, busy table; one ridge makes a calmer one. Both are worth keeping.

## The personal set

Colby's own places, kept in `~/Documents/Bitwig Studio/Library/Personal/` beside the validation set and never touched by `scripts/render-validation-set` (#56). Rendered with 1.4.0. To rebuild one, crop it with the bounds and options below, then convert it into its folder.

| Folder    | Table              | West, south, east, north           | Source and options                                                                                                                   |
| --------- | ------------------ | ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ |
| `Hawaiʻi` | `Nā Pali`          | −159.68, 22.12, −159.55, 22.23     | Terrain tiles                                                                                                                        |
| `Hawaiʻi` | `Waimea Canyon`    | −159.70, 22.00, −159.62, 22.15     | Terrain tiles                                                                                                                        |
| `Hawaiʻi` | `Hanalei`          | −159.53, 22.13, −159.45, 22.23     | Terrain tiles                                                                                                                        |
| `Hawaiʻi` | `Waiʻaleʻale`      | −159.55, 22.03, −159.45, 22.12     | Terrain tiles                                                                                                                        |
| `Hawaiʻi` | `Niʻihau`          | −160.27, 21.75, −160.03, 22.05     | Terrain tiles                                                                                                                        |
| `Hawaiʻi` | `Niʻihau shelf`    | −160.27, 21.75, −160.03, 22.05     | Terrain tiles, `--floor -200`                                                                                                        |
| `Hawaiʻi` | `Lehua`            | −160.125, 21.995, −160.075, 22.035 | Terrain tiles                                                                                                                        |
| `Arizona` | `San Tan`          | −111.72, 33.08, −111.52, 33.22     | Terrain tiles                                                                                                                        |
| `Arizona` | `Superstition`     | −111.50, 33.38, −111.36, 33.50     | Terrain tiles (the mountain front)                                                                                                   |
| `Arizona` | `Superstitions`    | −111.50, 33.35, −111.10, 33.60     | Terrain tiles (the wilderness)                                                                                                       |
| `Arizona` | `Phoenix ground`…  | 400 m square at 33.4484, −112.0740 | USGS LiDAR `AZ_MaricopaPinal_1_2020`, the PDAL recipe above; `--surface all`, renamed `Phoenix ground`, `Phoenix blended`, and so on |
| `Québec`  | `Mont Royal`       | −73.605, 45.495, −73.575, 45.515   | HRDEM `QC-600023_52_CMM_2023-1m-dtm.tif`                                                                                             |
| `Québec`  | `Mont Royal trees` | −73.605, 45.495, −73.575, 45.515   | HRDEM `QC-600023_52_CMM_2023-1m-dsm.tif`                                                                                             |
| `Québec`  | `Mile End`         | −73.607, 45.519, −73.588, 45.530   | HRDEM `QC-600023_52_CMM_2023-1m-dsm.tif`                                                                                             |
| `Québec`  | `Plateau`          | −73.590, 45.517, −73.570, 45.532   | HRDEM `QC-600023_52_CMM_2023-1m-dsm.tif`                                                                                             |

The HRDEM files are at `https://canelevation-dem.s3.ca-central-1.amazonaws.com/hrdem-lidar/` followed by the file name.
