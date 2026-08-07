# SEM Analysis Pipeline

`sem-analysis-pipeline` is a framework for calibrated, auditable analysis of
scanning electron micrographs. The repository has a deliberately generic name
so independently validated capabilities can be added over time.

## Current release-candidate capability

The unreleased 0.1 candidate provides one frozen workflow: **paired-acquisition external-
aggregate aspect ratio**. It segments one external two-dimensional aggregate
silhouette per image, automatically abstains when image evidence is inadequate,
and requires agreement between two images of the same physical field.

The endpoint is the major-to-minor axis ratio of the second-moment equivalent
ellipse. It is not an isolated-crystal measurement and does not estimate
three-dimensional sphericity.

No human-drawn or human-corrected boundary is used by this workflow.

## Install

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

## Run

Prepare an explicit image manifest and validated profile declaration, then run:

```bash
sem analyze aspect-ratio examples/image_manifest.csv \
  --config examples/analysis.toml \
  --output results/example
```

The command refuses to overwrite an existing result directory. It writes:

- `image_results.csv`: every image, automatic disposition, diagnostics, and
  image-level aspect ratio;
- `field_results.csv`: paired-field disposition and accepted primary endpoint;
- `summary.json`: descriptive statistics across accepted physical fields;
- `masks/`: exact binary silhouettes, including empty masks for abstentions;
- `overlays/`: source images with the selected outline;
- `foreground_scores/`: the operational pixel-intensity maps used by the
  segmentation procedure; and
- `run_manifest.json`: resolved profile, claim boundary, and SHA-256 hashes of
  declared inputs and generated outputs.

See [the manifest contract](docs/manifest.md), [scientific scope](docs/scientific_scope.md),
[validation record](docs/validation.md), [capability roadmap](docs/roadmap.md),
and [release-quality gates](docs/release_quality.md).

## Capability maturity

| Capability | Status |
|---|---|
| Paired-field external-aggregate aspect ratio | Release candidate; synthetic challenge completed |
| Additional size, shape, roughness, texture, or particle-level endpoints | Not implemented |

The full blinded challenge corpus and scorer are attached to the
[`v0.1.0-rc1` prerelease](https://github.com/Brunaugh-Lab/sem-analysis-pipeline/releases/tag/v0.1.0-rc1).
The capability remains a release candidate pending independent reproduction
from that archive and approval of a stable release. Future capabilities must
have an explicit endpoint, sampling unit, abstention
policy, known-truth validation, example data, and tests before being described
as validated. A generic repository name does not imply that every conceivable
SEM measurement is currently supported.

## Development checks

```bash
pytest
ruff check .
python -m build
python -m twine check dist/*
python scripts/check_public_release_boundary.py
```

## License

MIT. See [LICENSE](LICENSE).
