"""Known-outline synthetic images for implementation validation."""

from __future__ import annotations

import numpy as np
from scipy import ndimage as ndi
from skimage import draw, transform


def shape_mask(kind: str, size: int = 384, supersample: int = 8) -> np.ndarray:
    """Rasterize a centered analytic silhouette independently at high resolution."""
    n = size * supersample
    yy, xx = np.mgrid[:n, :n]
    x = (xx - n / 2) / n
    y = (yy - n / 2) / n
    if kind == "circle":
        high = x * x + y * y <= 0.24 ** 2
    elif kind == "ellipse":
        high = (x / 0.31) ** 2 + (y / 0.17) ** 2 <= 1
    elif kind in {"hexagon", "star"}:
        vertices = 6 if kind == "hexagon" else 10
        angles = np.linspace(-np.pi / 2, 3 * np.pi / 2, vertices, endpoint=False)
        radii = np.full(vertices, 0.27)
        if kind == "star":
            radii[1::2] = 0.14
        px = n / 2 + n * radii * np.cos(angles)
        py = n / 2 + n * radii * np.sin(angles)
        rows, columns = draw.polygon(py, px, shape=(n, n))
        high = np.zeros((n, n), dtype=bool)
        high[rows, columns] = True
    else:
        raise ValueError(f"unknown synthetic shape: {kind}")
    coverage = transform.resize(
        high.astype(float), (size, size), order=1, anti_aliasing=True,
        preserve_range=True)
    return coverage >= 0.5


def render_sem_like(mask: np.ndarray, seed: int = 0,
                    gradient_strength: float = 35.0,
                    shadow_strength: float = 55.0,
                    internal_relief_strength: float = 0.0,
                    background_relief_strength: float = 0.0,
                    edge_falloff_strength: float = 0.0,
                    blur_sigma_px: float = 1.3,
                    noise_sigma: float = 5.0) -> np.ndarray:
    """Render a shaded and textured 8-bit image from a known silhouette."""
    rng = np.random.default_rng(seed)
    height, width = mask.shape
    yy, xx = np.mgrid[:height, :width]
    gradient = gradient_strength * (xx / max(width - 1, 1) - 0.5)
    texture = ndi.gaussian_filter(rng.normal(size=mask.shape), 5.0) * 12
    coarse = ndi.gaussian_filter(rng.normal(size=mask.shape), 24.0)
    coarse /= max(float(np.std(coarse)), 1e-9)
    image = 45.0 + gradient + texture + background_relief_strength * coarse
    object_texture = ndi.gaussian_filter(rng.normal(size=mask.shape), 2.0) * 18
    phase = rng.uniform(0, 2 * np.pi)
    ridge_axis = (0.72 * xx + 0.38 * yy) / max(min(height, width), 1)
    relief = internal_relief_strength * (
        0.65 * np.sin(12 * np.pi * ridge_axis + phase)
        + 0.35 * np.sin(27 * np.pi * ridge_axis - 0.4 * phase))
    shadow = shadow_strength * np.clip(0.5 - (xx / max(width - 1, 1) - 0.5), 0, 1)
    distance = ndi.distance_transform_edt(mask)
    falloff = edge_falloff_strength * np.exp(-distance / max(2.0, 0.035 * min(mask.shape)))
    foreground = 165.0 - shadow + 0.35 * gradient + object_texture + relief - falloff
    image = np.where(mask, foreground, image)
    image = ndi.gaussian_filter(image, blur_sigma_px)
    image += rng.normal(0, noise_sigma, size=mask.shape)
    return np.clip(np.rint(image), 0, 255).astype(np.uint8)


def mask_iou(a: np.ndarray, b: np.ndarray) -> float:
    union = np.count_nonzero(a | b)
    return float(np.count_nonzero(a & b) / union) if union else float("nan")
