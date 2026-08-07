"""Paired-acquisition outline-consistency metrics."""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi


def _validate_mask(mask: np.ndarray, name: str) -> np.ndarray:
    array = np.asarray(mask, dtype=bool)
    if array.ndim != 2:
        raise ValueError(f"{name} must be a two-dimensional mask")
    if not array.any():
        raise ValueError(f"{name} must contain foreground pixels")
    return array


def _centered_on_canvas(mask: np.ndarray, scale: float,
                        canvas_shape: tuple[int, int]) -> np.ndarray:
    resized = ndi.zoom(mask.astype(np.uint8), scale, order=0) > 0
    rows, columns = np.nonzero(resized)
    cropped = resized[rows.min():rows.max() + 1, columns.min():columns.max() + 1]
    if cropped.shape[0] > canvas_shape[0] or cropped.shape[1] > canvas_shape[1]:
        raise ValueError("resampled mask exceeds comparison canvas")
    canvas = np.zeros(canvas_shape, dtype=bool)
    row = (canvas_shape[0] - cropped.shape[0]) // 2
    column = (canvas_shape[1] - cropped.shape[1]) // 2
    canvas[row:row + cropped.shape[0], column:column + cropped.shape[1]] = cropped
    center = ndi.center_of_mass(canvas)
    target = ((canvas_shape[0] - 1) / 2.0, (canvas_shape[1] - 1) / 2.0)
    shift = (target[0] - center[0], target[1] - center[1])
    return ndi.shift(canvas.astype(np.uint8), shift, order=0, mode="constant") > 0


def centered_physical_mask_iou(mask_a: np.ndarray, um_per_px_a: float,
                               mask_b: np.ndarray, um_per_px_b: float) -> float:
    """Return IoU after physical resampling and centroid alignment.

    Translation is removed, while rotation and non-rigid differences are
    retained. This supports outline consistency; it is not registered accuracy.
    """
    first = _validate_mask(mask_a, "mask_a")
    second = _validate_mask(mask_b, "mask_b")
    for value, name in ((um_per_px_a, "um_per_px_a"), (um_per_px_b, "um_per_px_b")):
        if not np.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be positive and finite")
    target = min(float(um_per_px_a), float(um_per_px_b))
    scale_a = float(um_per_px_a) / target
    scale_b = float(um_per_px_b) / target
    shape_a = np.ceil(np.asarray(first.shape) * scale_a).astype(int)
    shape_b = np.ceil(np.asarray(second.shape) * scale_b).astype(int)
    canvas_shape = tuple(np.maximum(shape_a, shape_b) + 16)
    aligned_a = _centered_on_canvas(first, scale_a, canvas_shape)
    aligned_b = _centered_on_canvas(second, scale_b, canvas_shape)
    union = np.count_nonzero(aligned_a | aligned_b)
    return float(np.count_nonzero(aligned_a & aligned_b) / union)


def symmetric_percent_difference(value_a: float, value_b: float) -> float:
    """Return the absolute difference relative to the two-value mean."""
    values = np.asarray([value_a, value_b], dtype=float)
    if not np.isfinite(values).all() or np.any(values <= 0):
        raise ValueError("values must be positive and finite")
    return float(200.0 * abs(values[0] - values[1]) / values.sum())
