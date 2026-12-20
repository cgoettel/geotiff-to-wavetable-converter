"""I/O utility functions."""

import logging
import wave
from pathlib import Path
from typing import TYPE_CHECKING

import laspy
import numpy as np
import numpy.typing as npt
import rasterio
import rasterio.plot

from geotiff_to_wavetable.validators import validate_wave_size

if TYPE_CHECKING:
    from matplotlib.figure import Figure

# Set up logger
logger = logging.getLogger(__name__)


def display_info(dataset: rasterio.io.DatasetReader) -> None:
    """Displays information about the provided raster file.

    This object has around 60 pieces of metadata. For more information, open a Python REPL and poke around.
    I've tried to include only the information that the user will need or might find most helpful or informational.
    If there is additional information that you think should be provided, please submit a PR or file an issue.

    Args:
        dataset: The DatasetReader object created with rasterio.open()

    Returns:
        None
    """
    bands: int = dataset.count
    width: int = dataset.width
    height: int = dataset.height
    # Color interpretation per band (e.g. "red, green, blue" for a photo, "gray" for most elevation data), so
    # users can see what -b 1/2/3 will pick.
    colors: str = ", ".join(interp.name for interp in dataset.colorinterp)
    info = "Bands: {} ({})\nWidth: {}\nHeight: {}"
    print(info.format(bands, colors, width, height))


def display_point_cloud_info(points: laspy.LasData) -> None:
    """Displays information about a LAS/LAZ point cloud: its size and how many points each class has.

    The class counts show what's in the file before converting. Only ground points (class 2) are used.

    Args:
        points: The LasData object created with laspy.read()

    Returns:
        None
    """
    header = points.header
    classes, counts = np.unique(np.asarray(points.classification), return_counts=True)
    print(f"Points: {header.point_count} (LAS {header.version}, point format {header.point_format.id})")
    for code, count in zip(classes.tolist(), counts.tolist(), strict=True):
        name = ASPRS_CLASSES.get(code, "other")
        print(f"Class {code} ({name}): {count}")


# The ASPRS classes USGS 3DEP point clouds commonly use (LAS 1.4 specification, table 17).
ASPRS_CLASSES = {
    0: "never classified",
    1: "unclassified",
    2: "ground",
    3: "low vegetation",
    4: "medium vegetation",
    5: "high vegetation",
    6: "building",
    7: "low noise",
    9: "water",
    17: "bridge deck",
    18: "high noise",
}


def visualize(dataset: rasterio.io.DatasetReader | npt.NDArray[np.float64]) -> None:
    """Plots the provided object.

    This is a helpful debugging step that allows you to provide a file and see it plotted.
    It's a good first step in checking your data — not just that it's valid, but that Python can read it.

    Args:
        dataset: The DatasetReader object created with rasterio.open(), or a 2D array (a rasterized point cloud)

    Returns:
        None
    """
    rasterio.plot.show(dataset)


def write_wt_file(output_file: str, samples: list[bytes], wave_size: int, wave_count: int) -> None:
    """Writes a `.wt` file to disk.

    From: https://github.com/surge-synthesizer/surge/blob/main/scripts/wt-tool/generated-wt.py#L8C1-L15C26

    `.wt` files are binary and in [this format](https://github.com/surge-synthesizer/surge/blob/main/resources/data/wavetables/WT%20fileformat.txt)

    Args:
        output_file: a string containing the location of the `.wt` file we're going to write
        samples: a list of bytes containing the frames from the WAV file
        wave_size: the size of each wave in the wavetable
        wave_count: the number of waves in the wavetable

    Raises:
        ValueError: if the wave size isn't a power of 2 between 2 and 4096. Checked before the file is opened, so a
            bad call leaves no empty `.wt` behind.
    """
    # The wave size must be between 2-4096 (as a power of 2)
    if not validate_wave_size(wave_size):
        logger.debug(f"Refusing to write {output_file}: invalid wave size {wave_size}.")
        raise ValueError(f"The data has a wave size of {wave_size},{wave_count}. Must be a power of 2 between 2-4096.")
    with open(output_file, "wb") as out_file:
        # Big endian. Everything following is little endian.
        out_file.write(b"vawt")
        out_file.write(wave_size.to_bytes(4, byteorder="little"))
        # The wave count must be between 1-512
        out_file.write(wave_count.to_bytes(2, byteorder="little"))
        # Flags (see https://github.com/surge-synthesizer/surge/blob/main/resources/data/wavetables/WT%20fileformat.txt)
        out_file.write(bytes([12, 0]))
        # The rest of the byte sequence is the wave data. There's room at the end for metadata, but we don't have any.
        # float32 format: size = 4 * wave_size * wave_count bytes
        # int16 format:   size = 2 * wave_size * wave_count bytes
        for data in samples:
            out_file.write(data)


WAV_SAMPLE_RATE = 44100


def write_wav_file(
    output_file: str,
    samples: list[bytes],
    wave_size: int,
    wave_count: int,
    sample_rate: int = WAV_SAMPLE_RATE,
) -> None:
    """Writes the wavetable as a mono 16-bit PCM `.wav`, every frame back to back.

    Hardware samplers (Dirtywave M8, Akai MPC, OP-1, Polyend Tracker, ...) can't read `.wt` files but all play WAVs.
    Played through, the concatenated single-cycle frames become a scan across the wavetable: the terrain (or
    scan) evolving over time. The samples are byte-for-byte the `.wt` payload, so both formats hold the same sound.

    Args:
        output_file: where to write the `.wav` file
        samples: the int16 frame data, as returned by `array_to_wavetable`
        wave_size: samples per frame
        wave_count: number of frames
        sample_rate: playback rate in Hz. 44.1 kHz is what samplers expect; at that rate one frame of
            `wave_size` samples repeats at 44100 / wave_size Hz.

    Returns:
        None
    """
    frames = b"".join(samples)
    expected = 2 * wave_size * wave_count
    if len(frames) != expected:
        # A mismatch would mean the frames and the header describe different tables; refuse rather than write it.
        raise ValueError(
            f"Expected {expected} bytes for {wave_count} frames of {wave_size} samples; got {len(frames)}."
        )
    with wave.open(output_file, "wb") as out_file:
        out_file.setnchannels(1)
        out_file.setsampwidth(2)  # 16-bit
        out_file.setframerate(sample_rate)
        out_file.writeframes(frames)
    logger.info(
        f"Wrote {output_file}: {wave_count} frames x {wave_size} samples, "
        f"{wave_size * wave_count / sample_rate:.2f} s at {sample_rate} Hz."
    )


# .wt header flags (Surge's WT file format): 0x04 set means 16-bit integer samples, clear means 32-bit floats. With
# 16-bit samples, 0x08 set means they use the full range; clear, they peak at 2^14 (16384).
WT_INT16_FLAG = 0x04
WT_FULL_RANGE_FLAG = 0x08


def read_wt_file(path: str | Path) -> npt.NDArray[np.float64]:
    """Read a `.wt` wavetable, from this tool or any other that writes the format.

    Args:
        path: the `.wt` file

    Returns:
        A 2D array of shape (wave count, wave size), one row per frame, scaled to -1 to 1.

    Raises:
        ValueError: if the file isn't a `.wt` wavetable or is cut short.
    """
    raw = Path(path).read_bytes()
    if len(raw) < 12 or raw[:4] != b"vawt":
        raise ValueError(f"{path} isn't a .wt wavetable (it doesn't start with the format's signature).")
    wave_size = int.from_bytes(raw[4:8], "little")
    wave_count = int.from_bytes(raw[8:10], "little")
    flags = int.from_bytes(raw[10:12], "little")
    dtype: np.dtype[np.int16] | np.dtype[np.float32]
    if flags & WT_INT16_FLAG:
        dtype, scale = np.dtype("<i2"), 32768.0 if flags & WT_FULL_RANGE_FLAG else 16384.0
    else:
        dtype, scale = np.dtype("<f4"), 1.0
    expected = wave_size * wave_count
    samples = np.frombuffer(raw, dtype=dtype, count=min(expected, (len(raw) - 12) // dtype.itemsize), offset=12)
    if wave_size == 0 or wave_count == 0 or samples.size < expected:
        raise ValueError(f"{path} is cut short: its header promises {wave_count} frames of {wave_size} samples.")
    logger.debug(f"Read {path}: {wave_count} frames x {wave_size} samples, {dtype.name}, flags={flags:#x}.")
    table: npt.NDArray[np.float64] = samples.reshape(wave_count, wave_size).astype(np.float64) / scale
    return table


# How the preview looks: like Bitwig's wavetable browser (and the Unknown Pleasures cover), one white line per frame
# on near-black, each further frame shifted up and to the right, nearer frames hiding the ones behind.
PREVIEW_BACKGROUND = "#161616"
PREVIEW_LINES = 48  # frames drawn; more turns the picture into a solid mass
PREVIEW_POINTS = 512  # samples drawn per frame


def preview_figure(table: npt.NDArray[np.float64], title: str) -> "Figure":
    """Draw a wavetable as stacked frames in an oblique 3D view.

    Args:
        table: one row per frame, scaled to -1 to 1 (as `read_wt_file` returns).
        title: shown above the drawing and as the window's title.

    Returns:
        The matplotlib figure, not yet shown.
    """
    import matplotlib.pyplot as plt  # Imported here: only previews need it, and it's slow to load.

    count, size = table.shape
    frames = np.linspace(0, count - 1, min(PREVIEW_LINES, count)).round().astype(int)
    x = np.linspace(0, 0.9, min(size, PREVIEW_POINTS))
    columns = np.linspace(0, size - 1, x.size).round().astype(int)
    figure, axes = plt.subplots(figsize=(6, 4.5), facecolor=PREVIEW_BACKGROUND)
    axes.set_facecolor(PREVIEW_BACKGROUND)
    # Back frames first, each filled with the background so it hides what's behind it (the painter's algorithm).
    for depth, frame in reversed(list(enumerate(frames))):
        t = depth / max(len(frames) - 1, 1)
        dx, dy = 0.55 * t, 0.9 * t
        y = table[frame, columns] * 0.35 + dy
        axes.fill_between(x + dx, dy - 0.4, y, color=PREVIEW_BACKGROUND, lw=0, zorder=-2 * depth)
        axes.plot(x + dx, y, color="white", lw=0.7, alpha=0.35 + 0.65 * (1 - t), zorder=-2 * depth + 1)
    axes.plot([0, 0.9, 1.45, 0.55, 0], [-0.4, -0.4, 0.5, 0.5, -0.4], color="#555", lw=0.8, zorder=-1000)
    axes.set_xlim(-0.05, 1.5)
    axes.set_ylim(-0.5, 1.35)
    axes.axis("off")
    axes.set_title(f"{title}\n{count} frames of {size} samples", color="white", fontsize=12)
    figure.tight_layout()
    manager = figure.canvas.manager
    if manager is not None:
        manager.set_window_title(title)
    logger.debug(f"Drew a preview of {title}: {len(frames)} of {count} frames, {x.size} of {size} samples each.")
    return figure


def show_previews(tables: list[tuple[str, npt.NDArray[np.float64]]]) -> None:
    """Open one window per wavetable and wait until they're closed. Nothing is written to disk.

    Args:
        tables: (title, table) pairs, each table one row per frame, scaled to -1 to 1.
    """
    import matplotlib.pyplot as plt

    for title, table in tables:
        preview_figure(table, title)
    logger.info(f"Showing {len(tables)} preview window(s); close them to finish.")
    plt.show()
