# Manuscript reference output

`accepted_physical_fields.csv` is the derived accepted-field table used for the
initial manuscript application of `aggregate_aspect_ratio_v1`. Its SHA-256 is:

```text
738d5fdd9f1a5ceab58859b73cead8a033909e4028c0358acb7e59e75e48bd2e
```

The table supports independent reproduction of the reported descriptive
statistics and paired-acquisition agreement plot. It does not reproduce image
segmentation because the source SEM images and sidecars are not included in
this repository. A complete image-level reproduction requires a separately
released raw-data archive and manifest.

The 16 accepted fields came from 32 screened stage-matched physical fields.
`excluded_physical_fields.csv` records the other 16 identifiers and their
automatic dispositions. A complete image-level reproduction still requires the
source images, exact analysis manifest, and run manifest in a raw-data archive.

`reproduction.json` records a clean 64-image rerun through the public runner.
All 32 automatic dispositions, all 16 accepted primary and secondary aspect
ratios, and all 22 available paired-mask IoUs matched the prior manuscript
analysis exactly. It also pins the executing source digest, environment, and
four batch run-manifest hashes; the batch manifests themselves must accompany a
future controlled raw-data archive.
