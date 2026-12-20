"""Tests for converter.py functions.

Verifies that height is correctly capped at 512 for wavetable format requirements.

Verifies that width is correctly calculated as the next power of 2, capped at 4096.

Verifies helper extraction behavior (_clean_nodata, _normalize_to_int16) and the
array_to_wavetable public API contract.
"""

import logging

import numpy as np
import numpy.typing as npt
import pytest

from geotiff_to_wavetable import converter
from geotiff_to_wavetable.converter import (
    MAX_FILL_CELLS,
    Fill,
    _clean_nodata,
    _normalize_to_int16,
    array_to_wavetable,
    calculate_height,
    calculate_width,
    interpolate_gaps,
    shift_bit_length,
)

LOGGER_NAME = "geotiff_to_wavetable.converter"


def test_calculate_height_less_than_512() -> None:
    assert calculate_height(100) == 100


def test_calculate_height_equal_to_512() -> None:
    assert calculate_height(512) == 512


def test_calculate_height_greater_than_512() -> None:
    assert calculate_height(1000) == 512


def test_calculate_width_less_than_4096() -> None:
    assert calculate_width(1000) == 1024


def test_calculate_width_equal_to_4096() -> None:
    assert calculate_width(4096) == 4096


def test_calculate_width_greater_than_4096() -> None:
    assert calculate_width(5000) == 4096


def test_shift_bit_length_below_power_of_2() -> None:
    assert shift_bit_length(2047) == 2048


def test_shift_bit_length_exact_power_of_2() -> None:
    assert shift_bit_length(2048) == 2048


def test_shift_bit_length_above_power_of_2() -> None:
    assert shift_bit_length(2049) == 4096


# --- _clean_nodata -----------------------------------------------------------


def test_clean_nodata_none_returns_array_unchanged() -> None:
    bands = np.array([[1.0, 2.0], [3.0, 4.0]])
    original = bands.copy()
    cleaned, valid_pct = _clean_nodata(bands, nodata_value=None)
    assert valid_pct == 100.0
    np.testing.assert_array_equal(cleaned, original)


def test_clean_nodata_all_nodata_raises() -> None:
    bands = np.full((4, 4), -9999.0)
    with pytest.raises(ValueError, match="only nodata"):
        _clean_nodata(bands, nodata_value=-9999.0)


def test_clean_nodata_partial_replaces_with_mean() -> None:
    bands = np.array(
        [
            [1.0, 2.0, -9999.0, -9999.0],
            [3.0, 4.0, -9999.0, -9999.0],
        ]
    )
    expected_mean = (1.0 + 2.0 + 3.0 + 4.0) / 4
    cleaned, valid_pct = _clean_nodata(bands, nodata_value=-9999.0, fill="mean")
    assert valid_pct == 50.0
    assert cleaned[0, 0] == 1.0
    assert cleaned[0, 2] == expected_mean
    assert cleaned[1, 3] == expected_mean


def test_clean_nodata_replaces_nan_alongside_sentinel() -> None:
    bands = np.array([[1.0, 2.0], [np.nan, 4.0]])
    cleaned, valid_pct = _clean_nodata(bands, nodata_value=-9999.0)
    assert not np.isnan(cleaned).any()
    assert valid_pct == 75.0


def test_clean_nodata_warns_between_10_and_50_percent(caplog: pytest.LogCaptureFixture) -> None:
    # 2 valid of 10 cells = 20% — below 50% but above 10%.
    bands = np.array(
        [
            [1.0, -9999.0, -9999.0, -9999.0, -9999.0],
            [2.0, -9999.0, -9999.0, -9999.0, -9999.0],
        ]
    )
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        _clean_nodata(bands, nodata_value=-9999.0)
    levels = {r.levelname for r in caplog.records if r.name == LOGGER_NAME}
    assert "WARNING" in levels
    assert "ERROR" not in levels


def test_clean_nodata_errors_below_10_percent(caplog: pytest.LogCaptureFixture) -> None:
    # 1 valid of 20 cells = 5%.
    bands = np.full((4, 5), -9999.0)
    bands[0, 0] = 1.0
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        _clean_nodata(bands, nodata_value=-9999.0)
    errors = [r for r in caplog.records if r.name == LOGGER_NAME and r.levelname == "ERROR"]
    assert errors, "expected an ERROR log entry for severely sparse data"
    assert any("may not sound like the source" in r.message for r in errors)


@pytest.mark.parametrize(
    ("fill", "consequence"),
    [("interpolate", "estimated from the cells around it"), ("mean", "may be mostly flat")],
)
def test_sparse_data_message_matches_the_fill(caplog: pytest.LogCaptureFixture, fill: Fill, consequence: str) -> None:
    """The sparse-data warning says what the chosen fill does with the gaps, not that the table will be silent."""
    bands = np.full((2, 5), -9999.0)
    bands[:, 0] = (1.0, 2.0)  # 20% valid
    with caplog.at_level(logging.DEBUG, logger=LOGGER_NAME):
        _clean_nodata(bands, nodata_value=-9999.0, fill=fill)
    warnings = [r.message for r in caplog.records if r.name == LOGGER_NAME and r.levelname == "WARNING"]
    assert any(consequence in message for message in warnings)
    assert not any("silent" in message for message in warnings)


# --- _normalize_to_int16 -----------------------------------------------------


def test_normalize_to_int16_spans_full_range() -> None:
    bands = np.array([[0.0, 1.0], [2.0, 3.0]])
    result = _normalize_to_int16(bands)
    assert result.dtype == np.int16
    assert result.min() == -32768
    assert result.max() == 32767


def test_normalize_to_int16_preserves_shape() -> None:
    bands = np.random.rand(64, 128).astype(np.float64)
    result = _normalize_to_int16(bands)
    assert result.shape == (64, 128)
    assert result.dtype == np.int16


def test_normalize_to_int16_flat_raises(caplog: pytest.LogCaptureFixture) -> None:
    """A flat array can't be rescaled (0/0) — refuse rather than emit a silent all-zero table."""
    bands = np.full((4, 8), 100.0)
    with caplog.at_level(logging.ERROR, logger=LOGGER_NAME), pytest.raises(ValueError, match="flat"):
        _normalize_to_int16(bands)
    assert any("flat" in record.getMessage() for record in caplog.records)


# --- array_to_wavetable (1.0.0 public API contract) --------------------------


def test_array_to_wavetable_structural_contract() -> None:
    """Given any 2D array, the output satisfies the .wt byte layout."""
    array = np.random.rand(100, 300).astype(np.float64)
    samples, wave_size, wave_count = array_to_wavetable(array)

    assert isinstance(samples, list)
    assert len(samples) == 1
    assert isinstance(samples[0], bytes)

    # wave_size must be a power of 2 in [2, 4096]
    assert wave_size & (wave_size - 1) == 0
    assert 2 <= wave_size <= 4096
    # wave_count must be in [1, 512]
    assert 1 <= wave_count <= 512
    # int16 serialization = 2 bytes per sample
    assert len(samples[0]) == 2 * wave_size * wave_count


def test_array_to_wavetable_caps_oversize_dimensions() -> None:
    array = np.random.rand(1000, 5000).astype(np.float64)
    _, wave_size, wave_count = array_to_wavetable(array)
    assert wave_size == 4096
    assert wave_count == 512


def test_array_to_wavetable_runs_cleaning_when_nodata_given() -> None:
    """Nodata values must not leak through into the wavetable byte layout."""
    # 50% nodata; mix of real values.
    row = [1.0, -9999.0, 2.0, -9999.0]
    array = np.array([row] * 10, dtype=np.float64)
    samples, wave_size, wave_count = array_to_wavetable(array, nodata=-9999.0)
    assert len(samples[0]) == 2 * wave_size * wave_count


@pytest.mark.parametrize("wave_size", [2, 64, 4096])
def test_array_to_wavetable_honors_requested_wave_size(wave_size: int) -> None:
    """An explicit wave size overrides the width-derived one, shrinking or growing the frames."""
    array = np.random.default_rng(0).random((8, 300))
    samples, size, count = array_to_wavetable(array, wave_size=wave_size)
    assert (size, count) == (wave_size, 8)
    assert len(samples[0]) == 2 * wave_size * 8


@pytest.mark.parametrize("wave_size", [0, 1, 3, 100, 8192, -4])
def test_array_to_wavetable_rejects_invalid_wave_size(wave_size: int) -> None:
    array = np.random.default_rng(0).random((8, 300))
    with pytest.raises(ValueError, match="power of 2"):
        array_to_wavetable(array, wave_size=wave_size)


def test_clean_nodata_interpolate_follows_a_slope() -> None:
    """On a ramp, an interpolated gap lands between its neighbors; the mean would drop it to the ramp's middle."""
    ramp = np.tile(np.arange(0.0, 100.0, 10.0), (3, 1))  # 0, 10, ..., 90 left to right
    gapped = ramp.copy()
    gapped[1, 8] = -9999.0  # a gap where the ramp is 80

    cleaned, valid_pct = _clean_nodata(gapped, nodata_value=-9999.0, fill="interpolate")

    assert 70.0 < cleaned[1, 8] < 90.0
    np.testing.assert_array_equal(np.delete(cleaned.ravel(), 18), np.delete(ramp.ravel(), 18))  # valid cells kept
    assert valid_pct == pytest.approx(100 * 29 / 30)


def test_clean_nodata_interpolate_fills_nan_and_wide_gaps() -> None:
    """NaN gaps fill too, however far the nearest valid cell is (here, the far corner of the grid)."""
    bands = np.full((20, 20), np.nan)
    bands[0, 0] = 5.0

    cleaned, _ = _clean_nodata(bands, nodata_value=np.nan, fill="interpolate")

    np.testing.assert_array_equal(cleaned, np.full((20, 20), 5.0))


@pytest.fixture
def fill_shapes(monkeypatch: pytest.MonkeyPatch) -> list[tuple[int, ...]]:
    """Record the shape of every grid handed to GDAL's fill."""
    shapes: list[tuple[int, ...]] = []
    real_fill = converter._fill_nodata

    def recording_fill(array: npt.NDArray[np.float64], valid: npt.NDArray[np.bool_]) -> npt.NDArray[np.float64]:
        shapes.append(array.shape)
        return real_fill(array, valid)

    monkeypatch.setattr(converter, "_fill_nodata", recording_fill)
    return shapes


def test_interpolate_gaps_fills_a_big_grid_on_a_reduced_copy(fill_shapes: list[tuple[int, ...]]) -> None:
    """Over MAX_FILL_CELLS, GDAL fills a reduced copy of the same shape; gaps follow the terrain, real cells stay."""
    rows, columns = 4000, 2000  # 8 million cells: reduced by a factor of sqrt(2) on each side
    ramp = np.tile(np.arange(rows, dtype=np.float64)[:, None], (1, columns))  # rises 1 per row
    valid = np.ones(ramp.shape, dtype=bool)
    valid[1000:1100, :] = False  # a 100-row gap across the whole width
    gapped = np.where(valid, ramp, np.nan)

    filled = interpolate_gaps(gapped, valid)

    assert fill_shapes == [(2896, 1448)]
    assert 2896 * 1448 <= MAX_FILL_CELLS
    np.testing.assert_array_equal(filled[valid], ramp[valid])
    np.testing.assert_allclose(filled[~valid], ramp[~valid], atol=2.0)


def test_interpolate_gaps_fills_a_reduced_read_at_full_size(fill_shapes: list[tuple[int, ...]]) -> None:
    """A reduced read (1024 x 4096, as big as the wavetable can use) is at the cap, so it fills at full size."""
    array = np.zeros((1024, 4096))
    valid = np.ones(array.shape, dtype=bool)
    valid[500, 2000] = False

    interpolate_gaps(array, valid)

    assert fill_shapes == [(1024, 4096)]


def test_clean_nodata_rejects_an_unknown_fill() -> None:
    bands = np.array([[1.0, -9999.0]])
    with pytest.raises(ValueError, match="Fill must be one of mean, interpolate"):
        _clean_nodata(bands, nodata_value=-9999.0, fill="nearest")  # type: ignore[arg-type]
