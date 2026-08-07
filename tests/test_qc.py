import numpy as np
import pytest
from skimage.draw import ellipse

from sem_pipeline.qc import centered_physical_mask_iou, symmetric_percent_difference


def ellipse_mask(shape, center, radii):
    mask = np.zeros(shape, dtype=bool)
    rows, columns = ellipse(*center, *radii, shape=shape)
    mask[rows, columns] = True
    return mask


def test_centered_iou_removes_translation_and_resamples():
    coarse = ellipse_mask((100, 100), (45, 45), (12, 24))
    fine = ellipse_mask((180, 180), (100, 115), (24, 48))
    assert centered_physical_mask_iou(coarse, 0.02, fine, 0.01) > 0.96


def test_centered_iou_retains_shape_difference():
    round_mask = ellipse_mask((160, 160), (80, 80), (30, 30))
    elongated = ellipse_mask((160, 160), (80, 80), (15, 60))
    assert centered_physical_mask_iou(round_mask, 0.01, elongated, 0.01) < 0.50


def test_symmetric_percent_difference():
    assert symmetric_percent_difference(1.0, 2.0) == pytest.approx(200.0 / 3.0)


def test_real_operating_calibrations_with_noninteger_resampling():
    primary = ellipse_mask((960, 1280), (480, 640), (180, 320))
    secondary = ellipse_mask((960, 1280), (420, 700), (136, 242))
    assert centered_physical_mask_iou(
        primary, 0.009433962264150943, secondary, 0.0125
    ) > 0.98
