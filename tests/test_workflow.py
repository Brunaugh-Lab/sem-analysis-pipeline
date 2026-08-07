import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from PIL import Image
from skimage.transform import resize

from sem_pipeline.synthetic import render_sem_like, shape_mask
from sem_pipeline.workflow import analyze_aspect_ratio


def make_study(root: Path) -> tuple[Path, Path]:
    images = root / "images"
    images.mkdir()
    primary_mask = shape_mask("ellipse", size=256)
    secondary_mask = resize(
        primary_mask.astype(float), (193, 193), order=0,
        preserve_range=True, anti_aliasing=False) >= 0.5
    Image.fromarray(render_sem_like(primary_mask, seed=21)).save(images / "primary.png")
    Image.fromarray(render_sem_like(secondary_mask, seed=22)).save(images / "secondary.png")
    manifest = root / "manifest.csv"
    pd.DataFrame([
        {"image_path": "images/primary.png", "image_id": "primary",
         "physical_field_id": "field-1", "mount_id": "mount-1",
         "magnification": 10000, "um_per_px": 0.009433962264150943,
         "analysis_role": "primary"},
        {"image_path": "images/secondary.png", "image_id": "secondary",
         "physical_field_id": "field-1", "mount_id": "mount-1",
         "magnification": 7500, "um_per_px": 0.0125, "analysis_role": "secondary"},
    ]).to_csv(manifest, index=False)
    config = root / "analysis.toml"
    config.write_text(
        'profile = "aggregate_aspect_ratio_v1"\npaired_mask_iou_min = 0.85\n',
        encoding="utf-8",
    )
    return manifest, config


def test_end_to_end_writes_auditable_result(tmp_path):
    manifest, config = make_study(tmp_path)
    output = analyze_aspect_ratio(manifest, config, tmp_path / "result")
    fields = pd.read_csv(output / "field_results.csv")
    images = pd.read_csv(output / "image_results.csv")
    provenance = json.loads((output / "run_manifest.json").read_text())
    assert len(fields) == 1
    assert bool(fields.loc[0, "accepted"])
    assert fields.loc[0, "centered_physical_mask_iou"] >= 0.85
    assert len(images) == 2
    assert set(provenance["outputs"]) >= {"field_results.csv", "image_results.csv"}
    for item in provenance["inputs"]:
        source = tmp_path / next(
            row["image_path"] for row in pd.read_csv(manifest).to_dict("records")
            if row["image_id"] == item["image_id"]
        )
        assert item["sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()
    for relative, expected_hash in provenance["outputs"].items():
        assert hashlib.sha256((output / relative).read_bytes()).hexdigest() == expected_hash
    assert set(provenance["runtime_environment"]["dependencies"]) == {
        "numpy", "pandas", "Pillow", "scipy", "scikit-image"
    }
    assert len(provenance["software_source_sha256"]) == 64
    assert (output / "masks" / "primary.png").exists()


def test_output_is_never_overwritten(tmp_path):
    manifest, config = make_study(tmp_path)
    output = tmp_path / "result"
    output.mkdir()
    with pytest.raises(FileExistsError):
        analyze_aspect_ratio(manifest, config, output)


def test_manifest_rejects_path_traversal(tmp_path):
    manifest, config = make_study(tmp_path)
    table = pd.read_csv(manifest)
    table.loc[0, "image_path"] = "../private.png"
    table.to_csv(manifest, index=False)
    with pytest.raises(ValueError, match="must be relative"):
        analyze_aspect_ratio(manifest, config, tmp_path / "result")


def test_manifest_rejects_case_insensitive_image_id_collision(tmp_path):
    manifest, config = make_study(tmp_path)
    table = pd.read_csv(manifest)
    table.loc[0, "image_id"] = "Same"
    table.loc[1, "image_id"] = "same"
    table.to_csv(manifest, index=False)
    with pytest.raises(ValueError, match="without regard to letter case"):
        analyze_aspect_ratio(manifest, config, tmp_path / "result")


def test_manifest_rejects_symlink_escape(tmp_path):
    manifest, config = make_study(tmp_path)
    outside = tmp_path.parent / f"{tmp_path.name}-outside.png"
    Image.fromarray(render_sem_like(shape_mask("ellipse", size=256), seed=1)).save(outside)
    link = tmp_path / "images" / "outside-link.png"
    link.symlink_to(outside)
    table = pd.read_csv(manifest)
    table.loc[0, "image_path"] = "images/outside-link.png"
    table.to_csv(manifest, index=False)
    with pytest.raises(ValueError, match="resolve within"):
        analyze_aspect_ratio(manifest, config, tmp_path / "result")


def test_manifest_rejects_inconsistent_calibration(tmp_path):
    manifest, config = make_study(tmp_path)
    table = pd.read_csv(manifest)
    table.loc[1, "um_per_px"] = 0.02
    table.to_csv(manifest, index=False)
    with pytest.raises(ValueError, match="inconsistent magnification"):
        analyze_aspect_ratio(manifest, config, tmp_path / "result")


def test_workflow_rejects_disagreeing_pair(tmp_path):
    manifest, config = make_study(tmp_path)
    secondary = shape_mask("circle", size=193)
    Image.fromarray(render_sem_like(secondary, seed=22)).save(
        tmp_path / "images" / "secondary.png"
    )
    output = analyze_aspect_ratio(manifest, config, tmp_path / "result")
    field = pd.read_csv(output / "field_results.csv").iloc[0]
    assert not bool(field["accepted"])
    assert field["rejection_reason"] == "paired_mask_iou_below_threshold"
    assert field["centered_physical_mask_iou"] < 0.85


@pytest.mark.parametrize(
    ("filename", "reason_prefix"),
    [("primary.png", "primary_abstained:"), ("secondary.png", "secondary_abstained:")],
)
def test_workflow_records_single_image_abstention(tmp_path, filename, reason_prefix):
    manifest, config = make_study(tmp_path)
    image_path = tmp_path / "images" / filename
    with Image.open(image_path) as source:
        blank = Image.fromarray(np.full(source.size[::-1], 50, dtype=np.uint8))
    blank.save(image_path)
    output = analyze_aspect_ratio(manifest, config, tmp_path / "result")
    field = pd.read_csv(output / "field_results.csv").iloc[0]
    assert not bool(field["accepted"])
    assert str(field["rejection_reason"]).startswith(reason_prefix)


def test_usable_height_is_validated_applied_and_recorded(tmp_path):
    manifest, config = make_study(tmp_path)
    table = pd.read_csv(manifest)
    table["usable_height_px"] = [240, 180]
    table.to_csv(manifest, index=False)
    output = analyze_aspect_ratio(manifest, config, tmp_path / "result")
    images = pd.read_csv(output / "image_results.csv")
    assert images.set_index("image_id")["usable_height_px"].to_dict() == {
        "primary": 240, "secondary": 180
    }
    assert images.set_index("image_id")["source_height_px"].to_dict() == {
        "primary": 256, "secondary": 193
    }
