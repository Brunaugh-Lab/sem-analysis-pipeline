"""Validated multiscale external-aggregate silhouette segmentation.

The foreground score is an operational image transform, not a probability.
The workflow returns either one external silhouette or an explicit abstention.
"""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from skimage import filters, measure, morphology

from .config import AspectRatioV1Config


def _robust_unit_interval(values: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    sample = values[mask] if mask is not None and np.any(mask) else values
    lo, hi = np.percentile(sample, [1, 99])
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return np.zeros_like(values, dtype=float)
    return np.clip((values - lo) / (hi - lo), 0.0, 1.0)


def _robust_background_plane(image: np.ndarray) -> np.ndarray:
    height, width = image.shape
    yy, xx = np.mgrid[-1:1:complex(height), -1:1:complex(width)]
    step = max(1, min(height, width) // 192)
    design = np.column_stack((
        np.ones_like(xx[::step, ::step]).ravel(),
        xx[::step, ::step].ravel(),
        yy[::step, ::step].ravel(),
    ))
    values = image[::step, ::step].ravel()
    coefficients = np.linalg.lstsq(design, values, rcond=None)[0]
    for _ in range(4):
        residual = values - design @ coefficients
        keep = residual <= np.percentile(residual, 65)
        coefficients = np.linalg.lstsq(design[keep], values[keep], rcond=None)[0]
    return coefficients[0] + coefficients[1] * xx + coefficients[2] * yy


def _scale_corrected_score(image: np.ndarray, um_per_px: float, scale_um: float,
                           plane_residual: np.ndarray) -> np.ndarray:
    sigma_px = max(1.0, scale_um / um_per_px)
    background = ndi.gaussian_filter(image, sigma=sigma_px, mode="reflect")
    local_residual = _robust_unit_interval(image - background)
    return _robust_unit_interval(0.25 * plane_residual + 0.75 * local_residual)


def _foreground_score(absolute: np.ndarray, corrected: np.ndarray,
                      intensity_weight: float) -> np.ndarray:
    return _robust_unit_interval(
        intensity_weight * absolute + (1.0 - intensity_weight) * corrected)


def _largest_seeded_component(mask: np.ndarray, score: np.ndarray,
                              high_threshold: float) -> tuple[np.ndarray, float]:
    labels = measure.label(mask)
    if labels.max() == 0:
        return np.zeros_like(mask, dtype=bool), 0.0
    high = score >= high_threshold
    yy, xx = np.mgrid[:mask.shape[0], :mask.shape[1]]
    cy, cx = (np.asarray(mask.shape) - 1) / 2
    sigma = 0.28 * min(mask.shape)
    central_weight = np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * sigma ** 2))
    rows = []
    for region in measure.regionprops(labels):
        component = labels == region.label
        support = float(np.sum(central_weight[component & high]))
        minr, minc, maxr, maxc = region.bbox
        if minr == 0 or minc == 0 or maxr == mask.shape[0] or maxc == mask.shape[1]:
            support *= 0.05
        rows.append((support, int(region.area), region.label))
    rows.sort(reverse=True)
    second_fraction = rows[1][1] / rows[0][1] if len(rows) > 1 and rows[0][1] else 0.0
    return labels == rows[0][2], float(second_fraction)


def _remove_small_components(mask: np.ndarray, min_area_px: int) -> np.ndarray:
    """Remove four-neighbor components below the frozen pixel-area threshold."""
    labels = measure.label(mask, connectivity=1)
    component_areas = np.bincount(labels.ravel())
    keep_component = component_areas >= min_area_px
    keep_component[0] = False
    return keep_component[labels]


def _candidate(score: np.ndarray, config: AspectRatioV1Config,
               um_per_px: float) -> tuple[np.ndarray, dict]:
    try:
        high = float(filters.threshold_otsu(score))
    except ValueError:
        high = 0.5
    low = min(
        max(config.low_threshold_ratio * high, float(np.percentile(score, 75))),
        0.99 * high,
    )
    radius_px = max(1, round(config.closing_radius_um / um_per_px))
    min_area_px = max(1, round(config.min_area_um2 / um_per_px ** 2))
    foreground = filters.apply_hysteresis_threshold(score, low, high)
    foreground = morphology.closing(foreground, morphology.disk(radius_px))
    foreground = ndi.binary_fill_holes(foreground)
    # Preserve the historical four-neighbor connectivity contract without
    # branching on scikit-image's changing public parameter names.
    foreground = _remove_small_components(foreground, min_area_px)
    selected, second_fraction = _largest_seeded_component(foreground, score, high)
    selected = ndi.binary_fill_holes(selected)

    yy, xx = np.mgrid[:score.shape[0], :score.shape[1]]
    cy, cx = (np.asarray(score.shape) - 1) / 2
    sigma = 0.28 * min(score.shape)
    central_weight = np.exp(-((yy - cy) ** 2 + (xx - cx) ** 2) / (2 * sigma ** 2))
    high_mask = score >= high
    weighted_high = float(np.sum(central_weight[high_mask]))
    competing = (
        float(np.sum(central_weight[high_mask & ~selected])) / weighted_high
        if weighted_high else 0.0
    )
    boundary_px = max(1, round(config.boundary_band_um / um_per_px))
    outside = ~selected
    inside_distance = ndi.distance_transform_edt(selected)
    outside_distance = ndi.distance_transform_edt(outside)
    inner = (inside_distance > 0) & (inside_distance <= boundary_px)
    outer = (outside_distance > 0) & (outside_distance <= boundary_px)
    boundary_contrast = (
        float(np.median(score[inner]) - np.median(score[outer]))
        if np.any(inner) and np.any(outer) else 0.0
    )
    return selected, {
        "high_threshold": high,
        "low_threshold": low,
        "second_component_area_fraction": second_fraction,
        "competing_seed_fraction": competing,
        "boundary_score_contrast": boundary_contrast,
        "area_fraction": float(np.mean(selected)),
    }


def segment_external_silhouette(image: np.ndarray, um_per_px: float,
                                config: AspectRatioV1Config | None = None
                                ) -> tuple[np.ndarray, np.ndarray, dict]:
    """Return a mask, selected score map, and diagnostics for one image."""
    if not np.isfinite(um_per_px) or um_per_px <= 0:
        raise ValueError("um_per_px must be positive and finite")
    base = config or AspectRatioV1Config()
    image_float = np.asarray(image, dtype=float)
    if image_float.ndim != 2:
        raise ValueError("image must be two-dimensional grayscale data")
    absolute = _robust_unit_interval(image_float)
    plane_residual = _robust_unit_interval(
        image_float - _robust_background_plane(image_float))
    best_candidate = None
    best_key = None
    candidate_count = 0
    for scale_um in base.background_scales_um:
        corrected = _scale_corrected_score(
            image_float, um_per_px, scale_um, plane_residual
        )
        for weight in base.intensity_weights:
            score = _foreground_score(absolute, corrected, weight)
            mask, diagnostics = _candidate(score, base, float(um_per_px))
            raw_contrast = (
                float(np.median(absolute[mask]) - np.median(absolute[~mask]))
                if mask.any() and (~mask).any() else 0.0
            )
            diagnostics.update(
                selected_background_scale_um=float(scale_um),
                selected_intensity_weight=float(weight),
                foreground_contrast=raw_contrast,
            )
            candidate_count += 1
            key = (
                diagnostics["foreground_contrast"],
                diagnostics["boundary_score_contrast"],
                -diagnostics["area_fraction"],
            )
            if best_key is None or key > best_key:
                best_candidate = (mask, score, diagnostics)
                best_key = key
    if best_candidate is None:  # pragma: no cover - the frozen profile is nonempty
        raise RuntimeError("analysis profile produced no segmentation candidates")
    mask, score, diagnostics = best_candidate
    reasons = []
    frame_edge_contact = bool(
        mask.any()
        and (mask[0].any() or mask[-1].any() or mask[:, 0].any() or mask[:, -1].any())
    )
    if not mask.any():
        reasons.append("no_connected_foreground")
    if frame_edge_contact:
        reasons.append("frame_edge_contact")
    if diagnostics["area_fraction"] > base.max_area_fraction:
        reasons.append("field_coverage_exceeds_limit")
    if diagnostics["foreground_contrast"] < base.min_contrast:
        reasons.append("insufficient_foreground_contrast")
    if diagnostics["competing_seed_fraction"] > base.max_competing_seed_fraction:
        reasons.append("competing_central_foreground")
    if diagnostics["boundary_score_contrast"] < base.min_boundary_score_contrast:
        reasons.append("insufficient_boundary_evidence")
    abstained = bool(reasons)
    if abstained:
        mask = np.zeros_like(mask, dtype=bool)
    diagnostics.update(
        profile=base.profile,
        candidate_count=candidate_count,
        frame_edge_contact=frame_edge_contact,
        abstained=abstained,
        abstention_reason=";".join(reasons),
        foreground_score_interpretation="operational_transform_not_probability",
    )
    return mask.astype(bool), score.astype(np.float32), diagnostics


def projected_aspect_ratio(mask: np.ndarray) -> float:
    """Return major/minor axes of the second-moment equivalent ellipse."""
    labels = measure.label(np.asarray(mask, dtype=bool))
    regions = measure.regionprops(labels)
    if len(regions) != 1 or regions[0].axis_minor_length <= 0:
        raise ValueError("mask must contain one measurable connected component")
    return float(regions[0].axis_major_length / regions[0].axis_minor_length)
