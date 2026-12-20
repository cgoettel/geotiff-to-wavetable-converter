"""Core conversion logic.

Transforms a raw 2D array (from any loader in `loaders`) into the
list-of-bytes / wave-size / wave-count tuple expected by `write_wt_file`.
"""

import logging
from typing import Literal, cast, get_args

import cv2
import numpy as np
import numpy.typing as npt
from rasterio.fill import fillnodata

from geotiff_to_wavetable.validators import validate_wave_size

logger = logging.getLogger(__name__)

# How gaps (nodata pixels, empty LiDAR cells) are filled before conversion: with the mean of the valid data, or
# interpolated from the valid cells around each gap.
Fill = Literal["mean", "interpolate"]
FILLS: tuple[Fill, ...] = get_args(Fill)


# Gaps in a grid with more cells than this are estimated on a reduced copy of about this many cells, the same shape as
# the grid, then copied back into the gap cells only. GDAL's fill searches the whole grid from every gap cell, so its
# cost climbs steeply with size: a 3601 x 3601 tile with half of it missing took 41 seconds at full size, and 8 on a
# 2048 x 2048 copy. Measured against the full-size fill on that tile, the estimates differ by 0.26% of the sample range
# (root mean square), and real cells don't change at all; 1024 x 1024 is 8 times faster but nearly 3 times further
# off, so this keeps the fidelity. It's also exactly the size of loaders.REDUCED_READ_SHAPE, so a reduced read
# (1024 x 4096) is still filled at full size, and the reduced copy never has fewer columns than a wavetable holds.
MAX_FILL_CELLS = 2048 * 2048


def _fill_nodata(array: npt.NDArray[np.float64], valid: npt.NDArray[np.bool_]) -> npt.NDArray[np.float64]:
    """GDAL's inverse-distance fillnodata, with a search reach of the whole grid."""
    height, width = array.shape
    reach = float(np.hypot(height, width)) + 1
    filled: npt.NDArray[np.float64] = fillnodata(
        array.astype(np.float64), mask=valid, max_search_distance=reach, smoothing_iterations=0
    )
    return filled


def _reduce_valid(
    array: npt.NDArray[np.float64], valid: npt.NDArray[np.bool_], rows: int, columns: int
) -> tuple[npt.NDArray[np.float64], npt.NDArray[np.bool_]]:
    """Shrink to (rows, columns), each reduced cell the area-weighted average of only the valid cells under it.

    Returns:
        The reduced array and its own validity mask: False where no valid cell lay under the reduced cell.
    """
    size = (columns, rows)  # cv2 takes (width, height)
    total = cv2.resize(np.where(valid, array, 0.0), size, interpolation=cv2.INTER_AREA)
    weight = cv2.resize(valid.astype(np.float64), size, interpolation=cv2.INTER_AREA)
    reduced_valid: npt.NDArray[np.bool_] = weight > 0
    reduced: npt.NDArray[np.float64] = np.where(reduced_valid, total / np.where(reduced_valid, weight, 1.0), 0.0)
    return reduced, reduced_valid


def interpolate_gaps(array: npt.NDArray[np.float64], valid: npt.NDArray[np.bool_]) -> npt.NDArray[np.float64]:
    """Estimate every invalid cell from the valid cells around it (GDAL's inverse-distance fillnodata).

    The search reaches across the whole grid, so every gap is filled however wide it is. Valid cells are unchanged.
    A grid with more cells than MAX_FILL_CELLS is filled on a reduced copy of the same shape (each reduced cell the
    average of the valid cells under it), which is scaled back up to fill the gap cells: the estimate is smooth, so
    the full size adds little but time.

    Args:
        array: A 2D array. Values in invalid cells are ignored.
        valid: True where `array` holds real data. At least one cell must be valid.

    Returns:
        A new array with every invalid cell filled.
    """
    height, width = array.shape
    if height * width <= MAX_FILL_CELLS:
        return _fill_nodata(array, valid)

    scale = float(np.sqrt(MAX_FILL_CELLS / (height * width)))
    rows, columns = max(1, round(height * scale)), max(1, round(width * scale))

    logger.debug(f"Filling gaps on a reduced {columns}x{rows} copy of the {width}x{height} grid.")
    reduced, reduced_valid = _reduce_valid(array, valid, rows, columns)
    estimate = cv2.resize(_fill_nodata(reduced, reduced_valid), (width, height), interpolation=cv2.INTER_LINEAR)
    filled = array.astype(np.float64, copy=True)
    filled[~valid] = estimate[~valid]
    return filled


def calculate_height(height: int) -> int:
    """Given a height, return the maximum height ≤512.

    The `wt` filetype requires a wave count between 1 and 512, inclusive.

    Args:
        height: the current height

    Returns:
        the adjusted height, capped at 512
    """
    if height > 512:
        return 512
    else:
        return height


def calculate_width(width: int) -> int:
    """The `wt` filetype requires a wave size between 2 and 4096, as a power of 2.

    Given a width, this method calculates the closest power of 2 without going above 4096.

    Args:
        width: the current width

    Returns:
        the adjusted width, capped at 4096 and as a power of 2
    """
    if width > 4096:
        return 4096
    else:
        return shift_bit_length(width)


def shift_bit_length(num: int) -> int:
    """Finds the next greatest power of 2 that is greater than or equal to num.

    Usage::

    >>> shift_bit_length(2047)
    2048

    >>> shift_bit_length(2048)
    2048

    >>> shift_bit_length(2049)
    4096

    Args:
        num: the number to evaluate

    Returns:
        the next greatest power of 2 greater than or equal to num
    """
    return 1 << (num - 1).bit_length()


def _clean_nodata(
    bands: npt.NDArray[np.float64],
    nodata_value: float | None,
    fill: Fill = "interpolate",
) -> tuple[npt.NDArray[np.float64], float]:
    """Replace nodata/NaN values in place, with the mean of valid data or interpolated from their neighbors.

    GeoTIFFs often have a nodata sentinel (for clouds, oceans, gaps, etc.).
    Leaving those values in skews the normalization step and produces
    DC-offset artifacts in the wavetable. The mean is fine on flat ground but
    leaves a spike or a pit in every gap on a slope; interpolating follows the
    terrain across the gap instead.

    Args:
        bands: The input 2D array. Modified in place.
        nodata_value: The dataset's nodata sentinel, or None if unset.
        fill: "interpolate" (the default) or "mean".

    Returns:
        A tuple of (cleaned array, percentage of pixels that were valid).

    Raises:
        ValueError: if the band contains only nodata/NaN values.
    """
    if nodata_value is None:
        logger.debug("No nodata value on the source; skipping nodata cleaning.")
        return bands, 100.0

    valid_mask = (bands != nodata_value) & (~np.isnan(bands))
    valid_percentage = (valid_mask.sum() / valid_mask.size) * 100
    logger.debug(
        f"Valid pixels: {valid_mask.sum()} of {valid_mask.size} ({valid_percentage:.1f}%); nodata={nodata_value}"
    )

    if not valid_mask.any():
        logger.error("Selected band contains only nodata/NaN values — cannot proceed.")
        raise ValueError("The selected band contains only nodata/NaN values. Try a different band or file.")

    if valid_mask.all():
        pass
    elif fill == "mean":
        bands[~valid_mask] = bands[valid_mask].mean()
    elif fill == "interpolate":
        logger.debug(f"Interpolating {int((~valid_mask).sum())} gaps from their neighbors.")
        bands[~valid_mask] = interpolate_gaps(bands, valid_mask)[~valid_mask]
    else:
        raise ValueError(f"Fill must be one of {', '.join(FILLS)}; got {fill!r}.")

    # Interpolated gaps follow the terrain, so sparse data still sounds like the place, only less of it is measured.
    # Mean-filled gaps are one flat value, so a sparse raster becomes a mostly flat (quiet) wavetable.
    if fill == "interpolate":
        consequence = "the rest is estimated from the cells around it"
    else:
        consequence = "the rest is filled with one value, so the wavetable may be mostly flat"
    if valid_percentage < 10:
        logger.error(f"Only {valid_percentage:.1f}% valid data; {consequence}. It may not sound like the source.")
    elif valid_percentage < 50:
        logger.warning(f"Only {valid_percentage:.1f}% valid data; {consequence}.")

    return bands, valid_percentage


def _resize_for_wavetable(
    bands: npt.NDArray[np.float64],
    target_width: int,
    target_height: int,
    valid_min: float,
    valid_max: float,
) -> npt.NDArray[np.float64]:
    """Resize to wavetable dimensions and clip to the pre-resize valid range.

    Cubic interpolation can overshoot the original range near steep edges, so
    we clip back to [valid_min, valid_max] to keep the int16 normalization honest.

    Args:
        bands: The input 2D array (cleaned of nodata).
        target_width: The output width (wave size — a power of 2 in [2, 4096]).
        target_height: The output height (wave count — in [1, 512]).
        valid_min: Lower clip bound, typically `bands.min()` before resize.
        valid_max: Upper clip bound, typically `bands.max()` before resize.

    Returns:
        A 2D array of shape (target_height, target_width), clipped to the valid range.
    """
    logger.debug(f"Resizing {bands.shape} -> ({target_height}, {target_width}); clip range=[{valid_min}, {valid_max}]")
    # TODO: add a flag to switch interpolation algorithms (e.g. INTER_AREA averages when shrinking, where cubic
    # just picks points, which matters most for small -w/--wave-size values).
    # https://stackoverflow.com/questions/48121916/numpy-resize-rescale-image
    # cv2.resize preserves dtype at runtime, but its stubs widen it to integer|floating.
    # Cast is safe because `bands` is guaranteed float64 by the signature above.
    resized = cast(
        "npt.NDArray[np.float64]",
        cv2.resize(bands, dsize=(target_width, target_height), interpolation=cv2.INTER_CUBIC),
    )
    clipped: npt.NDArray[np.float64] = np.clip(resized, valid_min, valid_max)
    logger.debug(
        f"After resize+clip: has_nan={np.isnan(clipped).any()}, has_inf={np.isinf(clipped).any()}, "
        f"min={clipped.min()}, max={clipped.max()}"
    )
    return clipped


def _normalize_to_int16(bands: npt.NDArray[np.float64]) -> npt.NDArray[np.int16]:
    """Linearly rescale an array into the int16 audio range (-32768, 32767).

    Args:
        bands: The input 2D array. Must have `max > min` (i.e. non-constant data).

    Returns:
        A 2D int16 array spanning the full int16 range.

    Raises:
        ValueError: if the array is flat (every value equal). Rescaling would divide
            by zero, and the NaNs cast silently to an all-zero, silent wavetable.
    """
    if bands.max() == bands.min():
        logger.error(f"Band is flat (every sample is {bands.min()}); the wavetable would be silent.")
        raise ValueError(
            f"The selected band is flat (every value is {bands.min()}), so the wavetable would be silent. "
            "Try a different band or file."
        )
    normalized = (bands - bands.min()) / (bands.max() - bands.min())
    scaled = normalized * 65535 - 32768
    result: npt.NDArray[np.int16] = scaled.astype(np.int16)
    logger.debug(
        f"Normalized 0-1 range: [{normalized.min():.4f}, {normalized.max():.4f}]; "
        f"scaled int16 range: [{result.min()}, {result.max()}]"
    )
    return result


def array_to_wavetable(
    array: npt.NDArray[np.float64],
    nodata: float | None = None,
    wave_size: int | None = None,
    fill: Fill = "interpolate",
) -> tuple[list[bytes], int, int]:
    """Convert a raw 2D array into wavetable byte data.

    This is the source-agnostic entry point. Pair it with a loader from the
    `loaders` module (e.g. `load_from_geotiff`) to go end-to-end.

    Args:
        array: A 2D array of raw sample data (e.g. elevation values).
        nodata: The sentinel value representing "no data", or None if the
            array has no nodata values.
        wave_size: Samples per wave frame: a power of 2 in [2, 4096]. None picks
            the array's width rounded up to a power of 2 (capped at 4096).
        fill: How nodata gaps are filled: "interpolate" (estimated from the
            valid cells around each gap, the default) or "mean" (the mean of
            the valid data).

    Returns:
        A tuple of (byte frames list, wave size / width, wave count / height)
        suitable for passing to `write_wt_file`.

    Raises:
        ValueError: if `wave_size` isn't a power of 2 in [2, 4096], or the data
            is unusable (all nodata, or flat).
    """
    if wave_size is not None and not validate_wave_size(wave_size):
        raise ValueError(f"Wave size must be a power of 2 between 2 and 4096; got {wave_size}.")

    height, width = array.shape
    logger.info(f"Converting {height}x{width} array to wavetable (nodata={nodata}).")

    cleaned, valid_percentage = _clean_nodata(array, nodata, fill)

    # Capture the valid range AFTER cleaning (so nodata-replacement values are
    # included) but BEFORE resize (so cubic interpolation overshoot gets clipped
    # back to the real data range).
    valid_min = cleaned.min()
    valid_max = cleaned.max()

    if wave_size is None:
        wave_size = calculate_width(width)
    else:
        logger.info(f"Using requested wave size {wave_size} (natural size would be {calculate_width(width)}).")
    wave_count = calculate_height(height)

    resized = _resize_for_wavetable(cleaned, wave_size, wave_count, valid_min, valid_max)
    int16_array = _normalize_to_int16(resized)

    logger.info(
        f"Produced wavetable: wave_size={wave_size}, wave_count={wave_count}, valid_data={valid_percentage:.1f}%."
    )
    return [int16_array.tobytes()], wave_size, wave_count
