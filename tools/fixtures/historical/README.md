# Exact historical import/validation pins

These schemas are byte-exact historical fixtures for explicit translation and regression, not alternative current schemas.

| File | Source commit | Git blob SHA |
|---|---|---|
| flat-draft.schema.json | 8e9f1f7e2152c035eb130ebdd02b1774b5fd63e5 (original flat schema preserved there) | 1c60a49849c7c3e3f0028b66c364aef6f734f674 |
| rc1.schema.json | 8e9f1f7e2152c035eb130ebdd02b1774b5fd63e5 | caff813f844b2c9457624f9430e2dead21a9e4f8 |
| rc2.schema.json | abe724f728e48c0cf7f640f14c91d2b59a9cddda | cb0e80e9a8045cc3a24bf931ee4686095821e324 |

Historical flat and current grouped shapes may both use the same `1.0.0` marker. Use the explicitly selected historical adapter with its matching pin. No implicit conversion, no marker-only detection and no lossy field removal.
