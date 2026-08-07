"""Validated analysis profiles and strict configuration loading."""

from __future__ import annotations

import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class AspectRatioV1Config:
    """Fixed parameters for the validated aggregate-aspect-ratio workflow."""

    profile: str = "aggregate_aspect_ratio_v1"
    primary_role: str = "primary"
    secondary_role: str = "secondary"
    paired_mask_iou_min: float = 0.85
    background_scales_um: tuple[float, ...] = (0.5, 1.0, 2.0, 4.0, 6.0)
    intensity_weights: tuple[float, ...] = (0.0, 0.30)
    low_threshold_ratio: float = 0.35
    closing_radius_um: float = 0.10
    min_area_um2: float = 0.20
    max_area_fraction: float = 0.60
    min_contrast: float = 0.10
    max_competing_seed_fraction: float = 0.65
    boundary_band_um: float = 0.05
    min_boundary_score_contrast: float = 0.19

    def as_dict(self) -> dict:
        return asdict(self)


def load_config(path: str | Path) -> AspectRatioV1Config:
    """Load and verify the declarative v1 profile without silent overrides."""
    with Path(path).open("rb") as handle:
        data = tomllib.load(handle)
    expected = AspectRatioV1Config()
    allowed = {"profile", "primary_role", "secondary_role", "paired_mask_iou_min"}
    unknown = set(data) - allowed
    if unknown:
        raise ValueError(f"unknown configuration keys: {', '.join(sorted(unknown))}")
    if data.get("profile") != expected.profile:
        raise ValueError(f"profile must be {expected.profile!r}")
    configured = AspectRatioV1Config(
        profile=data["profile"],
        primary_role=str(data.get("primary_role", expected.primary_role)),
        secondary_role=str(data.get("secondary_role", expected.secondary_role)),
        paired_mask_iou_min=float(data.get("paired_mask_iou_min", expected.paired_mask_iou_min)),
    )
    if configured.primary_role == configured.secondary_role:
        raise ValueError("primary_role and secondary_role must differ")
    if configured.paired_mask_iou_min != expected.paired_mask_iou_min:
        raise ValueError("aggregate_aspect_ratio_v1 requires paired_mask_iou_min = 0.85")
    return configured
