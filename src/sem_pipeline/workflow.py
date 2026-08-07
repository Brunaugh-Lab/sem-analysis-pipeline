"""Manifest-driven aggregate-aspect-ratio analysis."""

from __future__ import annotations

import csv
import hashlib
import importlib.metadata
import io
import json
import platform
import re
import shutil
import sys
import uuid
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image
from scipy import ndimage as ndi

from . import __version__
from .config import AspectRatioV1Config, load_config
from .qc import centered_physical_mask_iou, symmetric_percent_difference
from .segmentation import projected_aspect_ratio, segment_external_silhouette

REQUIRED_COLUMNS = (
    "image_path", "image_id", "physical_field_id", "mount_id",
    "magnification", "um_per_px", "analysis_role",
)
ALLOWED_IMAGE_FORMATS = {"BMP", "PNG", "TIFF"}
MAX_IMAGE_PIXELS = 100_000_000
RUNTIME_DISTRIBUTIONS = ("numpy", "pandas", "Pillow", "scipy", "scikit-image")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_manifest(path: Path, config: AspectRatioV1Config) -> pd.DataFrame:
    table = pd.read_csv(path, dtype={"image_id": str, "physical_field_id": str,
                                    "mount_id": str, "analysis_role": str})
    missing = [column for column in REQUIRED_COLUMNS if column not in table.columns]
    if missing:
        raise ValueError(f"manifest missing columns: {', '.join(missing)}")
    if table.empty:
        raise ValueError("manifest must contain at least one paired physical field")
    if table["image_id"].astype(str).str.casefold().duplicated().any():
        raise ValueError("image_id values must be unique without regard to letter case")
    safe_id = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
    if not table["image_id"].map(lambda value: bool(safe_id.fullmatch(str(value)))).all():
        raise ValueError("image_id values may contain only letters, numbers, '.', '_', and '-'")
    table["um_per_px"] = pd.to_numeric(table["um_per_px"], errors="raise")
    table["magnification"] = pd.to_numeric(table["magnification"], errors="raise")
    if (~np.isfinite(table["um_per_px"]) | (table["um_per_px"] <= 0)).any():
        raise ValueError("um_per_px values must be positive and finite")
    if (~np.isfinite(table["magnification"]) | (table["magnification"] <= 0)).any():
        raise ValueError("magnification values must be positive and finite")
    if "usable_height_px" not in table:
        table["usable_height_px"] = pd.NA
    usable = pd.to_numeric(table["usable_height_px"], errors="coerce")
    invalid_usable = table["usable_height_px"].notna() & (
        usable.isna() | ~np.isfinite(usable) | (usable <= 0) | (usable % 1 != 0)
    )
    if invalid_usable.any():
        raise ValueError("usable_height_px must be a positive integer when provided")
    table["usable_height_px"] = usable.astype("Int64")
    roles = {config.primary_role, config.secondary_role}
    if not set(table["analysis_role"]).issubset(roles):
        raise ValueError("analysis_role contains a value outside the configured roles")
    for field_id, group in table.groupby("physical_field_id", sort=False):
        if len(group) != 2 or set(group["analysis_role"]) != roles:
            raise ValueError(f"physical field {field_id!r} must contain one image per role")
        if group["mount_id"].nunique() != 1:
            raise ValueError(f"physical field {field_id!r} spans multiple mounts")
        primary = group.loc[group["analysis_role"] == config.primary_role].iloc[0]
        secondary = group.loc[group["analysis_role"] == config.secondary_role].iloc[0]
        declared_ratio = float(secondary["um_per_px"] / primary["um_per_px"])
        expected_ratio = float(primary["magnification"] / secondary["magnification"])
        if abs(declared_ratio / expected_ratio - 1.0) > 0.02:
            raise ValueError(
                f"physical field {field_id!r} has inconsistent magnification and calibration ratios"
            )
    manifest_root = path.parent.resolve()
    resolved = []
    for declared in table["image_path"]:
        declared_path = Path(str(declared))
        if declared_path.is_absolute() or ".." in declared_path.parts:
            raise ValueError("image_path values must be relative and may not contain '..'")
        candidate = (path.parent / declared_path).resolve()
        if not candidate.is_relative_to(manifest_root):
            raise ValueError("image_path must resolve within the manifest directory")
        if not candidate.is_file():
            raise ValueError(f"declared image does not exist: {declared}")
        resolved.append(candidate)
    table["_resolved_path"] = resolved
    return table


def _read_image(path: Path, usable_height) -> tuple[np.ndarray, str, int]:
    source_bytes = path.read_bytes()
    source_sha256 = hashlib.sha256(source_bytes).hexdigest()
    with Image.open(io.BytesIO(source_bytes)) as source:
        if source.format not in ALLOWED_IMAGE_FORMATS:
            raise ValueError(
                f"unsupported image format {source.format!r}; use BMP, PNG, or TIFF"
            )
        if source.width * source.height > MAX_IMAGE_PIXELS:
            raise ValueError(f"image exceeds the {MAX_IMAGE_PIXELS}-pixel safety limit")
        source_height = source.height
        image = np.asarray(source.convert("L"))
    if pd.notna(usable_height):
        height = int(usable_height)
        if height <= 0 or height > image.shape[0]:
            raise ValueError("usable_height_px must lie within the image")
        image = image[:height]
    return image, source_sha256, source_height


def _source_tree_sha256() -> str:
    package_root = Path(__file__).resolve().parent
    digest = hashlib.sha256()
    for path in sorted(package_root.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _runtime_environment() -> dict:
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "dependencies": {
            name: importlib.metadata.version(name) for name in RUNTIME_DISTRIBUTIONS
        },
    }


def _save_artifacts(image: np.ndarray, mask: np.ndarray, score: np.ndarray,
                    image_id: str, root: Path) -> tuple[str, str, str]:
    mask_rel = Path("masks") / f"{image_id}.png"
    overlay_rel = Path("overlays") / f"{image_id}.png"
    score_rel = Path("foreground_scores") / f"{image_id}.png"
    Image.fromarray(mask.astype(np.uint8) * 255).save(root / mask_rel)
    score_u8 = np.clip(np.rint(score * 255), 0, 255).astype(np.uint8)
    Image.fromarray(score_u8).save(root / score_rel)
    rgb = np.repeat(image[:, :, None], 3, axis=2)
    boundary = ndi.binary_dilation(mask) ^ ndi.binary_erosion(mask)
    rgb[boundary] = np.asarray([0, 255, 80], dtype=np.uint8)
    Image.fromarray(rgb).save(root / overlay_rel)
    return str(mask_rel), str(overlay_rel), str(score_rel)


def _summary(field_results: pd.DataFrame) -> dict:
    accepted = field_results.loc[field_results["accepted"], "primary_aspect_ratio"].astype(float)
    result = {
        "physical_fields_screened": len(field_results),
        "accepted_physical_fields": len(accepted),
        "mounts_screened": int(field_results["mount_id"].nunique()),
        "mounts_with_accepted_fields": int(
            field_results.loc[field_results["accepted"], "mount_id"].nunique()
        ),
        "field_retention_percent": float(100 * len(accepted) / len(field_results)),
        "endpoint": "two-dimensional external aggregate projected aspect ratio",
        "primary_value": "major/minor axes of second-moment equivalent ellipse",
    }
    if len(accepted):
        result.update(
            mean=float(accepted.mean()),
            sample_sd=float(accepted.std(ddof=1)) if len(accepted) > 1 else None,
            median=float(accepted.median()),
            q1=float(accepted.quantile(0.25)),
            q3=float(accepted.quantile(0.75)),
            minimum=float(accepted.min()),
            maximum=float(accepted.max()),
        )
    return result


def analyze_aspect_ratio(manifest_path: str | Path, config_path: str | Path,
                         output_dir: str | Path) -> Path:
    """Run the validated workflow and atomically create a result directory."""
    manifest_path = Path(manifest_path).resolve()
    config_path = Path(config_path).resolve()
    destination = Path(output_dir).resolve()
    if destination.exists():
        raise FileExistsError("output directory already exists")
    manifest_sha256 = sha256_file(manifest_path)
    config_sha256 = sha256_file(config_path)
    software_source_sha256 = _source_tree_sha256()
    runtime_environment = _runtime_environment()
    config = load_config(config_path)
    manifest = _load_manifest(manifest_path, config)
    temporary = destination.parent / f".{destination.name}.tmp-{uuid.uuid4().hex}"
    temporary.mkdir(parents=True)
    for name in ("masks", "overlays", "foreground_scores"):
        (temporary / name).mkdir()
    try:
        image_rows = []
        masks = {}
        source_hashes = {}
        for row in manifest.to_dict("records"):
            image, source_sha256, source_height = _read_image(
                row["_resolved_path"], row["usable_height_px"]
            )
            mask, score, diagnostics = segment_external_silhouette(
                image, float(row["um_per_px"]), config)
            aspect_ratio = projected_aspect_ratio(mask) if mask.any() else None
            mask_path, overlay_path, score_path = _save_artifacts(
                image, mask, score, row["image_id"], temporary)
            masks[row["image_id"]] = mask
            source_hashes[row["image_id"]] = source_sha256
            image_rows.append({
                "image_id": row["image_id"],
                "physical_field_id": row["physical_field_id"],
                "mount_id": row["mount_id"],
                "magnification": float(row["magnification"]),
                "analysis_role": row["analysis_role"],
                "um_per_px": float(row["um_per_px"]),
                "source_sha256": source_sha256,
                "source_height_px": source_height,
                "usable_height_px": int(image.shape[0]),
                "single_image_accepted": not diagnostics["abstained"],
                "single_image_reason": diagnostics["abstention_reason"],
                "projected_aspect_ratio": aspect_ratio,
                "mask_path": mask_path,
                "overlay_path": overlay_path,
                "foreground_score_path": score_path,
                **diagnostics,
            })
        image_results = pd.DataFrame(image_rows)
        field_rows = []
        for field_id, pair in image_results.groupby("physical_field_id", sort=False):
            primary = pair.loc[pair["analysis_role"] == config.primary_role].iloc[0]
            secondary = pair.loc[pair["analysis_role"] == config.secondary_role].iloc[0]
            reasons = []
            paired_iou = None
            difference = None
            if not bool(primary["single_image_accepted"]):
                reasons.append(f"primary_abstained:{primary['single_image_reason']}")
            if not bool(secondary["single_image_accepted"]):
                reasons.append(f"secondary_abstained:{secondary['single_image_reason']}")
            if not reasons:
                paired_iou = centered_physical_mask_iou(
                    masks[primary["image_id"]], float(primary["um_per_px"]),
                    masks[secondary["image_id"]], float(secondary["um_per_px"]),
                )
                difference = symmetric_percent_difference(
                    float(primary["projected_aspect_ratio"]),
                    float(secondary["projected_aspect_ratio"]),
                )
                if paired_iou < config.paired_mask_iou_min:
                    reasons.append("paired_mask_iou_below_threshold")
            accepted = not reasons
            field_rows.append({
                "physical_field_id": field_id,
                "mount_id": primary["mount_id"],
                "primary_image_id": primary["image_id"],
                "secondary_image_id": secondary["image_id"],
                "accepted": accepted,
                "rejection_reason": ";".join(reasons),
                "primary_aspect_ratio": (
                    float(primary["projected_aspect_ratio"]) if accepted else None),
                "secondary_aspect_ratio": (
                    float(secondary["projected_aspect_ratio"]) if accepted else None),
                "paired_geometric_mean_aspect_ratio": (
                    float(np.sqrt(primary["projected_aspect_ratio"]
                                  * secondary["projected_aspect_ratio"])) if accepted else None),
                "aspect_ratio_symmetric_percent_difference": difference,
                "centered_physical_mask_iou": paired_iou,
            })
        field_results = pd.DataFrame(field_rows)
        image_results.to_csv(temporary / "image_results.csv", index=False, quoting=csv.QUOTE_MINIMAL)
        field_results.to_csv(temporary / "field_results.csv", index=False, quoting=csv.QUOTE_MINIMAL)
        with (temporary / "summary.json").open("w", encoding="utf-8") as handle:
            json.dump(_summary(field_results), handle, indent=2, sort_keys=True)
            handle.write("\n")
        outputs = {}
        for path in sorted(temporary.rglob("*")):
            if path.is_file():
                outputs[str(path.relative_to(temporary))] = sha256_file(path)
        provenance = {
            "software": "sem-analysis-pipeline",
            "version": __version__,
            "software_source_sha256": software_source_sha256,
            "runtime_environment": runtime_environment,
            "profile": config.as_dict(),
            "manifest_sha256": manifest_sha256,
            "config_sha256": config_sha256,
            "inputs": [
                {"image_id": row["image_id"], "declared_path": row["image_path"],
                 "sha256": source_hashes[row["image_id"]]}
                for row in manifest.to_dict("records")
            ],
            "outputs": outputs,
            "claim_boundary": (
                "2D external aggregate outline; not isolated-crystal morphology "
                "or three-dimensional sphericity"
            ),
        }
        if (
            sha256_file(manifest_path) != manifest_sha256
            or sha256_file(config_path) != config_sha256
            or _source_tree_sha256() != software_source_sha256
        ):
            raise RuntimeError("manifest, configuration, or software source changed during analysis")
        with (temporary / "run_manifest.json").open("w", encoding="utf-8") as handle:
            json.dump(provenance, handle, indent=2, sort_keys=True)
            handle.write("\n")
        temporary.replace(destination)
    except Exception:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    return destination
