import numpy as np
import pytest

from sem_pipeline.segmentation import (
    _remove_small_components,
    projected_aspect_ratio,
    segment_external_silhouette,
)
from sem_pipeline.synthetic import mask_iou, render_sem_like, shape_mask


@pytest.mark.parametrize("kind", ["circle", "ellipse", "hexagon", "star"])
def test_known_outlines_are_accepted_and_accurate(kind):
    truth = shape_mask(kind, size=256)
    image = render_sem_like(
        truth, seed=13, background_relief_strength=16,
        internal_relief_strength=35, edge_falloff_strength=25,
    )
    predicted, score, diagnostics = segment_external_silhouette(image, 0.02)
    assert score.shape == truth.shape
    assert score.min() >= 0 and score.max() <= 1
    assert diagnostics["foreground_score_interpretation"].endswith("not_probability")
    assert not diagnostics["abstained"]
    assert mask_iou(predicted, truth) > 0.85
    predicted_ar = projected_aspect_ratio(predicted)
    truth_ar = projected_aspect_ratio(truth)
    assert abs(predicted_ar / truth_ar - 1) < 0.05


def test_blank_image_abstains():
    image = np.full((192, 192), 50, dtype=np.uint8)
    mask, _, diagnostics = segment_external_silhouette(image, 0.02)
    assert not mask.any()
    assert diagnostics["abstained"]


def test_frame_truncated_object_abstains():
    truth = np.roll(shape_mask("ellipse", size=192), 80, axis=1)
    image = render_sem_like(truth, seed=8)
    mask, _, diagnostics = segment_external_silhouette(image, 0.02)
    assert not mask.any()
    assert "frame_edge_contact" in diagnostics["abstention_reason"]


def test_aspect_ratio_matches_analytic_ellipse():
    mask = shape_mask("ellipse", size=512)
    assert projected_aspect_ratio(mask) == pytest.approx(0.31 / 0.17, rel=0.02)


def test_small_component_filter_uses_frozen_four_neighbor_connectivity():
    mask = np.zeros((4, 4), dtype=bool)
    mask[1, 1] = True
    mask[2, 2] = True
    assert not _remove_small_components(mask, min_area_px=2).any()
