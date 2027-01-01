# Open Brew 1.0.0 field reference

[Format overview](README.md) · [Minimal recipe example](open-brew-1-0-0.example.min.json) · [Rezeptleitfaden (Deutsch)](PROZESS.md)

Use this table when reading or writing a recipe. The first rows describe the whole document; the following rows describe the phase blocks and their ingredients. The `process[]` order is significant. Each quantity is a value plus its unit; planned targets and actual brew measurements are different things. For required fields, allowed values and exact structural rules, use the [JSON Schema](open-brew-1-0-0.schema.json) and [reference validator](../tools/validate_open_brew.py).

| Scope | Field | Meaning |
|---|---|---|
| Root | openBrewVersion, recipeId, revision | exact wire marker `1.0.0`, stable UUID, increasing safe integer recipe revision |
| info | name, summary, description | localized human content; no duplicate locale keys |
| info | author, createdAt, updatedAt | display attribution and offset timestamps; not account identifiers |
| info | style | optional name plus system/id/version for explicitly known style catalog provenance |
| info | source | optional human source string, not a derived identity |
| batch | volume, at | planned L/mL immediately after final actual boil (no-boil: after final hot-side operation); later operations do not move the checkpoint; actual fermenter quantity is separate |
| targets | originalGravity OR originalExtract | optional SG or °P, never two planned truths |
| targets | finalGravity, bitterness, color, alcohol, carbonation | planned SG, IBU, EBC, %vol, g/L; not measured and not a sugar dose |
| targets.water | at, calcium, magnesium, sodium, chloride, sulfate, bicarbonate, alkalinity | optional recipe-wide [prepared-water target](WATER.md) before contact with grist or wort; concentrations, not treatment or measured values |
| root | postBoilHopContact | planned duration after the final boil, optional endTemperature; overlaps possible with whirlpool |
| process[] | phase, id, label, description | explicit ordered typed phase; optional unique local id, optional localized metadata |
| mash | water, grist, hops, otherAdditions | planned initial fresh water and ingredient quantities |
| mash.rests[] | temperature, duration, fermentables, hops, otherAdditions, label, description, transition, rampDuration, endTemperature | chronological mixed-mash target (°C), hold duration, optional typed additions and local transition; ramp and expected hold-end temperature separate |
| mash.mashOut | temperature, duration, label, description, transition, rampDuration, endTemperature | optional mash-out, optional hold and ramp; endTemperature only with a hold |
| mash.rests[].transition / mash.mashOut.transition | method, portion, boilDuration, consistency, rests OR method, water, waterTemperature OR method directHeat | tagged method; decoction operates on existing mash, returns it before main hold, never adds draw to water; infusion adds fresh water, optional input temperature; see README |
| decoction transition rests[] | temperature, duration | separate portion holds before boiling, not main-mash rests |
| lauter | restingTime, sparge, firstWortHops, firstWort | distinct optional rest, sparging and first collected wort activity (see schema) |
| lauter.sparge | water, temperature, label, description, typed additions | fresh added water; temperature optional; not the collected wort volume |
| heat / boil | water | fresh water specifically added at block start, never accumulated liquor |
| heat | purpose, temperature, duration | explicit hot operation; optional explanatory purpose |
| boil | duration | timed boiling operation |
| whirlpool | temperature, duration | timed whirlpool at target temperature |
| souring | temperature, cultures, duration XOR endCondition, maximumDuration | pH bounded/end-conditioned souring; actual elapsed time may be unknown |
| fermentation | temperature, cultures, duration XOR endCondition, maximumDuration | alcoholic fermentation at temperature; optional SG condition, same material stream across repeated blocks |
| conditioning | temperature, duration | later conditioning of same stream; after packaging it denotes packaged aging, no new additions in this profile |
| packaging | container, temperature, carbonation, cultures, otherAdditions | optional single checkpoint after fermentation; planned filling and zero-offset additions |
| packaging.carbonation | method, optional temperature, optional agent | priming, forced or no additional carbonation; method intent separate from target CO₂ |
| packaging.carbonation.agent | name, optional quantity | only priming; known total dose mass/volume at packaging, not calculated from CO₂ target |
| typed ingredients | name, quantity, timing, order | name; dimension-specific dose; anchor XOR; optional zero-based source interleaving |
| typed ingredients | manufacturer, productRef | optional display manufacturer and exact namespaced product identity (system + id), independent of human name |
| hop | alphaAcid, harvestYear, contactDuration, form | optional hop data; contactDuration is cold-side only; pellet/whole_cone/plug/extract form |
| fermentable | maltColor, material | material EBC, not finished beer color; optional malt/grain/adjunct/extract/sugar type |
| fermentable | extractYield | optional extract mass %, 0–100; mandatory explicit fine_grind_dry, dry_matter or as_supplied basis when present |
| fermentable | diastaticPower | nonnegative WK or Lintner; zero known; not applicable to explicitly extract/sugar/adjunct |
| culture | form, strainRef, viableCellCount, pitchTemperature | dry/liquid; independently identified namespaced strain; optional planned positive whole viable cell count (cells), not mass/volume or concentration; planned receiving wort/beer temperature at this individual culture addition (°C), not phase temperature |
| extensions | namespaced keys | optional opaque JSON; unknown mustUnderstand=true blocks compiler readiness |

## Explicit predecessor mapping

| Former flat draft | Canonical grouped format (via explicit RC1 mapping) |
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

The earlier original fixed-phase design's named blocks and terms informed this grouped format. Original source/style labels can be recorded only when supplied; author contact/address is not portable account metadata. Original efficiency, additional pH checkpoints, raw-water profiles, equipment, water treatment and starter procedures remain separate contract decisions. Recipe-wide prepared-water targets are covered by [WATER.md](WATER.md); their historical source semantics must be checked before migration. New optional ingredient facts are described with examples and source-format mappings in [INGREDIENTS.md](INGREDIENTS.md); historical downcasts reject any unrepresentable new fact. No untyped original values are converted to different meanings or invented. Grouped-format features, including explicit mash transitions, do not masquerade as flat-draft data on reverse translation. Older versions sharing `1.0.0` require a known source pin and separate adapter; never select by marker alone.
