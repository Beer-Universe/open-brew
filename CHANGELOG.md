# Changelog

## 1.0.0 — 2026-12-30

First stable Open Brew grouped recipe-format specification, following the documented review and historical draft series.

- Canonical JSON Schema and semantic reference validation of one ordered `process[]`.
- Stable recipe UUID/revision, typed quantities and explicit units, planned goals and hot cast-out checkpoint.
- Optional ingredient facts, water chemistry targets, mash transitions (decoction/infusion/direct heat), fermentation, conditioning, packaging and culture-specific pitching temperature.
- Twelve synthetic examples, field reference, German process guide, historical pinned adapter rules and known limitations.
- Earlier incompatible drafts sharing `1.0.0` remain historical; use explicit validated source import. The fixed-phase and flat drafts are not this normative format.
- This release changes only the candidate's release labels and documentation, not the accepted wire contract or reference validation behavior. The old AWS S3 deployment workflow is retired. A format release is not a service deployment.
- Beer-Ware License, Revision 42.

Future changes to the normative schema or semantics must be versioned and accompanied by compatibility and adapter evidence.
