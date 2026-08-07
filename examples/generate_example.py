"""Regenerate the seeded, known-outline public example images."""

from pathlib import Path

from PIL import Image
from skimage.transform import resize

from sem_pipeline.synthetic import render_sem_like, shape_mask

root = Path(__file__).resolve().parent / "images"
root.mkdir(exist_ok=True)
primary_mask = shape_mask("ellipse", size=256)
secondary_mask = resize(
    primary_mask.astype(float), (193, 193), order=0,
    preserve_range=True, anti_aliasing=False) >= 0.5
Image.fromarray(render_sem_like(primary_mask, seed=21)).save(
    root / "example_field_primary.png")
Image.fromarray(render_sem_like(secondary_mask, seed=22)).save(
    root / "example_field_secondary.png")
print(f"Wrote deterministic example images to {root}")
