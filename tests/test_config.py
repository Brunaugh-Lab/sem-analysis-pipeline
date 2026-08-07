from pathlib import Path

import pytest

from sem_pipeline.config import load_config


def write(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


def test_validated_profile_loads(tmp_path):
    config = load_config(write(
        tmp_path / "analysis.toml",
        'profile = "aggregate_aspect_ratio_v1"\npaired_mask_iou_min = 0.85\n',
    ))
    assert config.profile == "aggregate_aspect_ratio_v1"
    assert config.background_scales_um == (0.5, 1.0, 2.0, 4.0, 6.0)


def test_profile_rejects_unvalidated_override(tmp_path):
    path = write(
        tmp_path / "analysis.toml",
        'profile = "aggregate_aspect_ratio_v1"\npaired_mask_iou_min = 0.75\n',
    )
    with pytest.raises(ValueError, match="requires paired_mask_iou_min"):
        load_config(path)


def test_profile_rejects_unknown_setting(tmp_path):
    path = write(
        tmp_path / "analysis.toml",
        'profile = "aggregate_aspect_ratio_v1"\nmagic_threshold = 4\n',
    )
    with pytest.raises(ValueError, match="unknown configuration keys"):
        load_config(path)
