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
private truth masks, generator, and independent scorer are deposited with the
[`v0.1.0-rc1` prerelease](https://github.com/Brunaugh-Lab/sem-analysis-pipeline/releases/tag/v0.1.0-rc1).
The complete frozen ZIP is 47 MB with
SHA-256 `7ea6207e8f622917202a7565d6a09ae8d6a42d27822b26636e0f3749073a3541`.
The release remains a candidate until that archive is independently reproduced
and the stable-release claim boundary is approved.

The distributed tests directly enforce acceptance and accuracy for four clean
known outlines, image abstention, workflow-level paired-IoU rejection, both
single-image abstention paths, real operating calibrations, crop handling,
manifest invariants, exact hashes, environment capture, and an end-to-end paired
workflow.
