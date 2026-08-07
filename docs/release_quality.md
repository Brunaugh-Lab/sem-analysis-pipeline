# Public-release quality gates

Before making a release public:

- confirm that only generic package behavior is configured by default;
- scan tracked content and reachable history for credentials, private paths,
  internal notes, and unpublished raw data;
- run the complete test suite and style check;
- build both wheel and source distribution;
- install the wheel into a clean environment and run the example CLI;
- verify every generated mask, overlay, score map, table, and hash manifest;
- confirm that documentation advertises only implemented, validated features;
- decide explicitly whether raw experimental images are released separately;
- tag the software version and archive the exact release; and
- add the release DOI to `CITATION.cff` when available.

Passing numerical tests does not by itself establish public-release readiness.
The validation archive identified in `validation.md` is deposited with
`v0.1.0-rc1`. The repository remains a release candidate until the remaining
items above are satisfied and the stable-release claim boundary is approved.
