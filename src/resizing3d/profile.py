"""Measure the outline of a round product.

A round object looks the same from every side, so its width at each height
describes the whole shape. All functions take a silhouette mask: a 2D boolean
array where True marks a pixel of the product.
"""

from dataclasses import dataclass

import numpy as np

SAMPLES = 160
# A hole of up to this many pixels inside one row is treated as noise.
_NOISE_GAP_PX = 3


@dataclass(frozen=True)
class Profile:
    """Outline of a round object, in pixels, sampled from top to bottom."""

    radii_px: np.ndarray
    axis_px: float
    height_px: int


def measure_profile(mask: np.ndarray, samples: int = SAMPLES) -> Profile:
    """Return the radius at `samples` evenly spaced heights and the vertical axis."""
    top, bottom = _vertical_limits(mask)
    height = bottom - top + 1
    radii = np.zeros(samples)
    centres = []
    for i in range(samples):
        y = top + int(i / (samples - 1) * (height - 1) + 0.5)
        columns = np.flatnonzero(mask[y])
        if columns.size == 0:
            continue
        left, right = columns[0], columns[-1]
        radii[i] = (right - left + 1) / 2
        centres.append((left + right + 1) / 2)
    return Profile(radii_px=radii, axis_px=float(np.median(centres)), height_px=height)


def largest_piece(mask: np.ndarray) -> np.ndarray:
    """Keep only the biggest connected piece of a mask and drop loose fragments.

    Each row is measured from its first to its last pixel, so a sliver of
    background left beside the product would stretch the outline. Pixels touch
    when they are neighbours, diagonals included, so a thin join does not split
    the product in two.
    """
    height, width = mask.shape
    pending = mask.copy()  # pixels not yet assigned to a piece
    best: list[tuple[int, int]] = []
    for y, x in zip(*np.nonzero(mask), strict=True):
        if not pending[y, x]:
            continue
        # Flood fill: start at one pixel and walk to every neighbour that is on.
        piece = [(y, x)]
        pending[y, x] = False
        stack = [(y, x)]
        while stack:
            cy, cx = stack.pop()
            for ny in range(max(cy - 1, 0), min(cy + 2, height)):
                for nx in range(max(cx - 1, 0), min(cx + 2, width)):
                    if pending[ny, nx]:
                        pending[ny, nx] = False
                        piece.append((ny, nx))
                        stack.append((ny, nx))
        if len(piece) > len(best):
            best = piece
    result = np.zeros_like(mask)
    for y, x in best:
        result[y, x] = True
    return result


def smooth(radii: np.ndarray, passes: int = 8) -> np.ndarray:
    """Remove the jitter of the outline without moving the two ends."""
    result = np.array(radii, dtype=float)
    for _ in range(passes):
        # The right side is computed in full before it is assigned.
        result[1:-1] = (result[:-2] + 2 * result[1:-1] + result[2:]) / 4
    return result


def is_round(mask: np.ndarray) -> bool:
    """Guess whether spinning the outline would describe the object.

    Every row must be a single piece centred on the same axis. Gaps (handles,
    legs) or asymmetry would be fused into one solid block.
    """
    top, bottom = _vertical_limits(mask)
    split_rows = 0
    centres = []
    for row in mask[top : bottom + 1]:
        columns = np.flatnonzero(row)
        if columns.size == 0:
            continue
        if np.any(np.diff(columns) > _NOISE_GAP_PX):
            split_rows += 1
        centres.append((columns[0] + columns[-1]) / 2)
    used = np.flatnonzero(mask.any(axis=0))
    margin = (used[-1] - used[0] + 1) * 0.05
    off_axis = np.sum(np.abs(np.array(centres) - np.median(centres)) > margin)
    return bool(split_rows < len(centres) * 0.05 and off_axis < len(centres) * 0.1)


def _vertical_limits(mask: np.ndarray) -> tuple[int, int]:
    rows = np.flatnonzero(mask.any(axis=1))
    if rows.size < 2:
        raise ValueError("The silhouette is empty")
    return int(rows[0]), int(rows[-1])
