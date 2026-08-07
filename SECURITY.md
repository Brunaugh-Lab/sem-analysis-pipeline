# Security

Please report suspected vulnerabilities privately to the repository maintainers
before opening a public issue. Do not include credentials, restricted data, or
unredacted machine-local paths in a report.

The analysis writes only to a newly created output directory. Manifest image
paths must resolve inside the manifest directory, image identifiers are
restricted to filesystem-safe and case-insensitively unique values, and an
existing output directory is never overwritten. Only BMP, PNG, and TIFF input
is decoded, and images are limited to 100 million pixels.
