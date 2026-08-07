# Candidate validation record for `aggregate_aspect_ratio_v1`

The workflow was challenged against synthetic images whose hidden masks and
aspect ratios were known independently of segmentation.

- In a blinded 30-image single-acquisition challenge, 15 images were accepted.
  Every accepted mask had IoU greater than 0.912, and the maximum absolute
  aspect-ratio error was 1.63%.
- In a separate blinded 60-image paired challenge constrained to the observed
  image and shape envelope, 33 images were accepted. The minimum accepted-mask
  IoU was 0.957 and the maximum absolute aspect-ratio error was 2.69%.
- All eight complete accepted pairs in the paired challenge passed paired-mask
  QC. Their mean and maximum cross-magnification aspect-ratio differences were
  0.61% and 1.56%, respectively.

Synthetic truth validates numerical implementation against known outlines. It
does not constitute ground-truth validation of experimental SEM boundaries.

The paired challenge used 1280 x 960 images at exactly 0.0125 and
0.009433962264150943 micrometres per pixel. It covered one isolated, fully
visible, bright, star-convex aggregate per image, areas from 2.5 to 30 square
micrometres, aspect ratios from approximately 1.0 to 3.5, and bounded synthetic
illumination, texture, blur, and noise. It did not cover touching particles,
holes, satellites, occlusion, truncation, charging, annotations, saturation,
debris, uncertain calibration, rotation, drift, or geometric distortion.

The frozen challenge identifiers, hashes, and aggregate results are recorded in
`validation/paired_real_envelope/summary.json`. The 60-image challenge corpus,
private truth masks, generator, independent scorer, frozen predictions, and
score reports are deposited with the
[`v0.1.0-rc1` prerelease](https://github.com/Brunaugh-Lab/sem-analysis-pipeline/releases/tag/v0.1.0-rc1).
The complete frozen challenge ZIP has SHA-256
`7ea6207e8f622917202a7565d6a09ae8d6a42d27822b26636e0f3749073a3541`;
the prediction ZIP and single-image and paired score reports have SHA-256
`0ac1166024c34826f88b40d98ae7f24d27da5d4f74fe131fe2175643844c423e`,
`154e3552eff82db1720167f0d9686cc6f0949620e757ca18b5ba57e3b21a2758`,
and `21d6ed9869d14621aaef1fadb8f0dee09a0aa914fac03af0340ed76cc36ebf9e`,
respectively.

An independent public-only audit on macOS arm64 with Python 3.12.13 verified
the release target and archive hashes, passed 27 repository tests and four
challenge tests, regenerated all 60 public images and truth masks
byte-identically, reran the tagged package, and reproduced every reported
synthetic metric exactly. A separate Claude Code pass rescored an independently
regenerated set of accepted prediction masks and produced the released
single-image score report byte-for-byte.
After the frozen prediction and score artifacts were attached, a second fresh
public-only download audit verified every asset digest and prediction-mask hash
and regenerated both released score reports byte-for-byte. The synthetic
release-candidate evidence is therefore self-contained.
Nine private-manifest floating-point amplitudes differed by at most
`6.94e-18` when regenerated in the independent environment, so the regenerated
private commitment was not byte-identical even though all rendered images and
masks were. This is a portability limitation of the generator serialization,
not a difference in the validated image corpus. The release remains a candidate
until the stable-release claim boundary is approved.

The distributed tests directly enforce acceptance and accuracy for four clean
known outlines, image abstention, workflow-level paired-IoU rejection, both
single-image abstention paths, real operating calibrations, crop handling,
manifest invariants, exact hashes, environment capture, and an end-to-end paired
workflow.
