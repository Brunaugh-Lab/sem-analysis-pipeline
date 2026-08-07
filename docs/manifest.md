# Image manifest contract

The aspect-ratio workflow accepts an explicit CSV manifest. Directory discovery
and study-specific filename parsing are intentionally excluded from the
confirmatory v0.1 interface.

Required columns:

| Column | Meaning |
|---|---|
| `image_path` | Image path relative to the manifest |
| `image_id` | Unique, filesystem-safe identifier |
| `physical_field_id` | Identity of the physical field represented by the pair |
| `mount_id` | Independent sample mount identifier |
| `magnification` | Positive nominal magnification, recorded for provenance |
| `um_per_px` | Positive physical pixel calibration |
| `analysis_role` | Exactly one `primary` and one `secondary` image per field |

Optional column:

| Column | Meaning |
|---|---|
| `usable_height_px` | Image rows above an instrument databar; omitted means the full image |

Pair identity must come from acquisition metadata or an externally documented
mapping. The analysis does not infer physical identity from visual similarity.
Each field must occur exactly twice and must not span multiple mounts.

Paths must resolve inside the manifest directory; symlink escapes are refused.
BMP, PNG, and TIFF are accepted, with a 100-million-pixel safety limit. Image
identifiers must also be unique without regard to letter case so artifacts are
safe on macOS and Windows.

For each paired field, the ratio of pixel calibrations must agree within 2% with
the inverse ratio of nominal magnifications. This is a transcription guard, not
an independent calibration. The analyst remains responsible for supplying an
instrument-derived calibration and the correct integer databar crop.
