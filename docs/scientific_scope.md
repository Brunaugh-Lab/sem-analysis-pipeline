# Scientific scope and claim boundary

## Measurement unit

The sampling unit is one physical SEM field represented by a declared primary
and secondary acquisition. Images are not independent replicates when they show
the same physical field.

## Image-level measurement

The validated profile evaluates five physical background scales (0.5, 1, 2, 4,
and 6 micrometres) and two absolute-intensity weights (0 and 0.30). The selected
candidate maximizes robust foreground-versus-support contrast, with boundary
evidence as a secondary criterion. Prespecified gates cover field occupancy,
foreground contrast, competing central foreground, and the intensity step
across the proposed boundary. A failed image produces an explicit abstention.
The supported polarity is a brighter aggregate against a darker background.
Validation is currently restricted to the numerical operating envelope stated
in `validation.md`; images outside that envelope require new validation.

## Paired-field quality control

Both images must pass the image-level gates. Their masks are resampled to the
finer physical pixel grid, aligned by centroid, and compared without rotation or
non-rigid deformation. The field is accepted only when mask intersection-over-
union is at least 0.85. Filtering is never performed using agreement between the
two aspect-ratio values themselves.

## Endpoint

The primary value is the projected aspect ratio from the image declared
`primary`: major divided by minor axis of the second-moment equivalent ellipse.
The `secondary` image is a consistency check. This endpoint quantifies the
external two-dimensional aggregate outline. It does not establish internal
crystal boundaries, isolated-crystal shape, or three-dimensional sphericity.

Automatic abstention may change the distribution represented by accepted
fields. Report both the screened and accepted field counts. The generated mean,
standard deviation, and quartiles are unclustered field-level descriptive
statistics; they are not inferential estimates across independent mounts.
`summary.json` therefore reports both field and mount counts.
