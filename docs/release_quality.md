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
For v0.1.0, these gates were completed before tagging. The validation archive
identified in `validation.md` is deposited with the stable release. Experimental
source images are intentionally outside the software release and are handled as
a separate research-data deposit.
