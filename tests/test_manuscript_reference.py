from pathlib import Path

import pandas as pd
import pytest

from sem_pipeline.workflow import sha256_file

REFERENCE = (
    Path(__file__).parents[1]
    / "validation"
    / "manuscript_reference"
    / "accepted_physical_fields.csv"
)
EXCLUDED = REFERENCE.with_name("excluded_physical_fields.csv")


def test_manuscript_reference_hash_and_statistics():
    assert sha256_file(REFERENCE) == (
        "738d5fdd9f1a5ceab58859b73cead8a033909e4028c0358acb7e59e75e48bd2e"
    )
    table = pd.read_csv(REFERENCE)
    primary = table["primary_aspect_ratio_10000x"]
    assert len(primary) == 16
    assert primary.mean() == pytest.approx(1.7316758106630785)
    assert primary.std(ddof=1) == pytest.approx(0.6944940333208616)
    assert primary.median() == pytest.approx(1.5023655770306177)
    assert primary.quantile(0.25) == pytest.approx(1.3225129796753903)
    assert primary.quantile(0.75) == pytest.approx(1.7523969681609053)
    paired = table["aspect_ratio_symmetric_percent_difference"]
    assert paired.median() == pytest.approx(0.7228940867237417)
    assert paired.max() == pytest.approx(2.614219390741116)


def test_excluded_manuscript_fields_are_accounted_for():
    table = pd.read_csv(EXCLUDED)
    assert len(table) == 16
    assert table["physical_field_id"].nunique() == 16
    assert set(table["automatic_disposition"]) == {
        "paired_outline_iou_below_0.85",
        "both_single_images_abstained",
        "single_image_discordance",
    }
