# Open Brew 1.0.0-rc.1 fields (candidate)

| Scope | Field | Meaning |
|---|---|---|
| Root | openBrewVersion, recipeId, revision | RC wire marker, stable UUID, increasing safe integer recipe revision |
| info | name, summary, description | localized human content; no duplicate locale keys |
| info | author, createdAt, updatedAt | display attribution and offset timestamps; not account identifiers |
| info | style | optional name plus system/id/version for explicitly known style catalog provenance |
| info | source | optional human source string, not a derived identity |
| batch | volume, at | planned L/mL at the sole hot-out point post_boil_hot; actual fermenter quantity is separate |
| targets | originalGravity OR originalExtract | optional SG or °P, never two planned truths |
| targets | finalGravity, bitterness, color, alcohol, carbonation | planned SG, IBU, EBC, %vol, g/L; not measured and not a sugar dose |
| root | postBoilHopContact | planned duration after the final boil, optional endTemperature; overlaps possible with whirlpool |
| process[] | phase, id, label, description | explicit ordered typed phase; optional unique local id, optional localized metadata |
| mash | water, grist, hops, otherAdditions | initial measured fresh water and initial ingredient quantities |
| mash.rests[] | temperature, duration, fermentables, hops, otherAdditions, label, description | chronological mixed-mash target (°C), hold duration, optional typed additions |
| mash.mashOut | temperature, duration, label, description | optional mixed mash-out target and optional hold; omission is unknown |
| lauter | restingTime, sparge, firstWortHops, firstWort | distinct optional rest, sparging and first collected wort activity (see schema) |
| lauter.sparge | water, temperature, label, description, typed additions | fresh added water; temperature optional; not the collected wort volume |
| heat / boil | water | fresh water specifically added at block start, never accumulated liquor |
| heat | purpose, temperature, duration | explicit hot operation; optional explanatory purpose |
| boil | duration | timed boiling operation |
| whirlpool | temperature, duration | timed whirlpool at target temperature |
| souring | temperature, cultures, duration XOR endCondition, maximumDuration | pH bounded/end-conditioned souring; actual elapsed time may be unknown |
| fermentation | temperature, cultures, duration XOR endCondition, maximumDuration | alcoholic fermentation at temperature; optional SG condition, same material stream across repeated blocks |
| conditioning | temperature, duration | later conditioning of same stream |
| typed ingredients | name, quantity, timing, order | name; dimension-specific dose; anchor XOR; optional zero-based source interleaving |
| hop | alphaAcid, harvestYear, contactDuration | optional hop data; contactDuration is cold-side only |
| fermentable | maltColor | material EBC, not the finished beer color |
| extensions | namespaced keys | optional opaque JSON; unknown mustUnderstand=true blocks compiler readiness |

## Explicit predecessor mapping

| Former flat draft | RC1 |
|---|---|
| root name/summary/description/author/timestamps | info fields, exactly preserved |
| recipeId, revision, batch, targets, extensions, postBoilHopContact | same root fields |
| mash_in | mash (water and initial grist/typed additions, label/description) |
| subsequent mash_rest | mash.rests[] (values, timing, description) |
| mash_out | mash.mashOut |
| sparge | lauter.sparge, exact temperature/metadata |
| first_wort | lauter.firstWortHops; optional firstWort subobject for empty activity, nonhop additions and metadata |
| boil, whirlpool, fermentation, conditioning | direct phase blocks in original order |
| additions[].kind + name + quantity | corresponding typed ingredient list (no generic discriminator) |
| timing.anchor=step_start/step_end + offset | timing.afterStart/beforeEnd with exact same quantity |
| simultaneous mixed list order | retained as per-ingredient order when different from default |
| empty additions array | omitted equivalent: no additions |
| unsupported/invalid legacy alphaAcid on non-hop or hot culture | blocking diagnostic, no guessed reinterpretation |
| unresolved old shape, missing physical values, conflicting targets | blocking diagnostic; preserve original for explicit review |

The earlier original fixed-phase design's named blocks and terms informed RC1. Original source/style labels can be recorded only when supplied; author contact/address is not portable account metadata. Original efficiency, pH, water chemistry, equipment, treatment, starter and hop form need a separate scoped field review. No untyped original values are converted to different meanings or invented. RC-only features do not masquerade as flat-draft data on reverse translation.
