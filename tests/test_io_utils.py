"""Tests for the output writers in io_utils.py and the CLI's output-path rules."""

import wave
from pathlib import Path

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pytest

from geotiff_to_wavetable.cli import formats_argument, output_paths
from geotiff_to_wavetable.io_utils import (
    PREVIEW_LINES,
    preview_figure,
    read_wt_file,
    write_wav_file,
    write_wt_file,
)


def test_write_wav_file_round_trips_frames(tmp_path: Path) -> None:
    """Frames go into the WAV unchanged, in order, at the requested rate."""
    frames = np.arange(-8, 8, dtype="<i2")
    path = tmp_path / "table.wav"

    write_wav_file(
        str(path), [frames[:8].tobytes(), frames[8:].tobytes()], wave_size=4, wave_count=4, sample_rate=48000
    )

    with wave.open(str(path), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) == (1, 2, 48000, 16)
        np.testing.assert_array_equal(np.frombuffer(wav.readframes(16), dtype="<i2"), frames)


def test_write_wav_file_rejects_mismatched_dimensions(tmp_path: Path) -> None:
    """Frames that don't match wave_size x wave_count mean a bug upstream, so nothing is written."""
    path = tmp_path / "table.wav"
    with pytest.raises(ValueError, match="Expected 32 bytes"):
        write_wav_file(str(path), [np.zeros(8, dtype="<i2").tobytes()], wave_size=4, wave_count=4)
    assert not path.exists()


@pytest.mark.parametrize(
    ("value", "expected"),
    [("wt", ("wt",)), ("wav", ("wav",)), ("WAV, wt", ("wav", "wt")), ("wt,wt,wav", ("wt", "wav"))],
)
def test_formats_argument_normalizes(value: str, expected: tuple[str, ...]) -> None:
    assert formats_argument(value) == expected


@pytest.mark.parametrize(
    ("output_file", "formats", "expected"),
    [
        (None, ("wt",), {"wt": "maps/v1.2/dem.wt"}),
        (None, ("wt", "wav"), {"wt": "maps/v1.2/dem.wt", "wav": "maps/v1.2/dem.wav"}),
        ("out.bin", ("wav",), {"wav": "out.bin"}),  # one format: -o is taken literally
        ("out.wav", ("wt", "wav"), {"wt": "out.wt", "wav": "out.wav"}),
        ("out", ("wt", "wav"), {"wt": "out.wt", "wav": "out.wav"}),
    ],
)
def test_output_paths(output_file: str | None, formats: tuple[str, ...], expected: dict[str, str]) -> None:
    assert output_paths("maps/v1.2/dem.tif", output_file, formats) == expected


@pytest.mark.parametrize("wave_size", [0, 3, 8192])
def test_write_wt_file_rejects_invalid_wave_size_without_writing(tmp_path: Path, wave_size: int) -> None:
    """A library caller gets an exception, not a program exit, and no empty .wt is left behind."""
    output = tmp_path / "bad.wt"
    with pytest.raises(ValueError, match="power of 2"):
        write_wt_file(str(output), [b""], wave_size, 1)
    assert not output.exists()


# --- Reading and previewing .wt files ---------------------------------------------------------------------------


def test_read_wt_file_round_trips_what_write_wt_file_wrote(tmp_path: Path) -> None:
    frames = np.array([[-32768, 0, 16384, 32767], [1, 2, 3, 4], [-4, -3, -2, -1]], dtype="<i2")
    path = tmp_path / "t.wt"
    write_wt_file(str(path), [frames.tobytes()], wave_size=4, wave_count=3)

    table = read_wt_file(path)

    assert table.shape == (3, 4)
    np.testing.assert_array_equal(table, frames / 32768.0)


def test_read_wt_file_reads_float_tables_from_other_tools(tmp_path: Path) -> None:
    """Tables with the int16 flag clear hold 32-bit floats (Surge's format), already scaled to -1 to 1."""
    frames = np.array([[-1.0, -0.5, 0.5, 1.0], [0.0, 0.25, 0.0, -0.25]], dtype="<f4")
    path = tmp_path / "float.wt"
    path.write_bytes(b"vawt" + (4).to_bytes(4, "little") + (2).to_bytes(2, "little") + bytes([0, 0]) + frames.tobytes())

    np.testing.assert_array_equal(read_wt_file(path), frames.astype(np.float64))


def test_read_wt_file_scales_15_bit_tables_by_their_own_range(tmp_path: Path) -> None:
    """16-bit tables without the full-range flag (0x08) peak at 16384, so that's their full scale."""
    frames = np.array([[-16384, 0, 8192, 16384]], dtype="<i2")
    path = tmp_path / "half.wt"
    path.write_bytes(b"vawt" + (4).to_bytes(4, "little") + (1).to_bytes(2, "little") + bytes([4, 0]) + frames.tobytes())

    np.testing.assert_array_equal(read_wt_file(path), [[-1.0, 0.0, 0.5, 1.0]])


@pytest.mark.parametrize(
    ("raw", "message"),
    [
        (b"RIFF\x00\x00\x00\x00WAVE", "isn't a .wt wavetable"),
        (b"vawt" + (4).to_bytes(4, "little") + (2).to_bytes(2, "little") + bytes([12, 0]) + bytes(6), "cut short"),
    ],
)
def test_read_wt_file_rejects_other_and_truncated_files(tmp_path: Path, raw: bytes, message: str) -> None:
    path = tmp_path / "bad.wt"
    path.write_bytes(raw)
    with pytest.raises(ValueError, match=message):
        read_wt_file(path)


def test_preview_figure_draws_one_line_per_frame_up_to_the_limit() -> None:
    matplotlib.use("Agg")
    many = np.sin(np.linspace(0, 2 * np.pi, 64))[np.newaxis, :].repeat(300, axis=0)
    few = many[:5]

    many_lines = preview_figure(many, "many").axes[0].lines
    few_lines = preview_figure(few, "few").axes[0].lines

    # One line per drawn frame, plus the base plate.
    assert len(many_lines) == PREVIEW_LINES + 1
    assert len(few_lines) == 5 + 1
    plt.close("all")
