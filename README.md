# Open Brew

Open Brew is an open, human-readable and machine-validatable recipe format for sharing and processing brewing plans independently of a specific recipe editor or brewing device.

## Current release: 1.0.0

**Open Brew 1.0.0** is the stable grouped recipe-format contract. Its wire marker is `1.0.0`; use the exact released contract, not the marker alone. Earlier incompatible drafts are not the release.

- [Canonical JSON Schema](v1.0.0/open-brew-1-0-0.schema.json)
- [Minimal pale ale](v1.0.0/open-brew-1-0-0.example.min.json) and [all format examples](v1.0.0/README.md)
- [Field reference](v1.0.0/FIELDS.md)
- [Rezept- und Prozessleitfaden (Deutsch)](v1.0.0/PROZESS.md)
- [Optional ingredient facts](v1.0.0/INGREDIENTS.md) and [water targets](v1.0.0/WATER.md)
- [Validation, historical imports and limits](v1.0.0/README.md)

Portable recipe identity, planned physical quantities and explicit units, localized human descriptions, chronological process blocks, and named timing anchors form the core. An independent brew report records the actual measurements. Validity is not device compatibility, a validated heat balance or guaranteed automation.

Earlier incompatible designs also used `1.0.0`. Their [original fixed-phase documentation](https://github.com/Beer-Universe/open-brew/blob/b26df84a7edd4c4603cb81eb0d11e8423c81bf73/README.md) is archival, as is the older API sketch in this repository. Do not treat either as the released native format or a deployed API specification. See the exact [historical schema pins and adapter policy](v1.0.0/README.md#historical-imports) before importing. This format release does not itself deploy a web service, migrate existing recipes or change the separately versioned Hub API.
