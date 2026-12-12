"""Validation utility functions."""

import logging
import math

import rasterio

# Set up logger
logger = logging.getLogger(__name__)


def is_band_in_band(dataset: rasterio.io.DatasetReader, user_specified_band: int) -> None:
    """Error handling: check the number of bands in the raster file.

    Args:
        dataset: The DatasetReader object created with rasterio.open()
        user_specified_band: which band the user wanted (from the -b/--band CLI option)

    Raises:
        ValueError: if the band is below 1 or above the number of bands in the raster. The message is a plain
            sentence the command prints as is.
    """
    number_of_bands: int = dataset.count
    # Bands are 1-indexed. Without this, -b 0 was silently treated as "no band given"
    # and -b -1 surfaced as a rasterio IndexError.
    if user_specified_band < 1:
        logger.debug(f"Band {user_specified_band} requested; bands are numbered from 1.")
        raise ValueError(f"Bands are numbered from 1; got {user_specified_band}.")
    if user_specified_band > number_of_bands:
        # Pluralize "band" if number_of_bands XOR 1 is true.
        logger.debug(f"Band {user_specified_band} requested; the raster has {number_of_bands}.")
        raise ValueError(
            f"The user-specified band ({user_specified_band}) does not exist. "
            f"This raster file only contains {number_of_bands} band{'s'[: number_of_bands ^ 1]}."
        )


def validate_wave_size(wave_size: int) -> bool:
    """Validates that the given wave size is between 2-4096 and is a power of 2.

    Args:
        wave_size: The wave size we are validating

    Returns:
        True if the wave size is valid, False otherwise.
    """
    # Range check first: math.log2 raises on 0 and negative numbers.
    if 2 <= wave_size <= 4096 and math.log2(wave_size).is_integer():
        return True
    else:
        return False
