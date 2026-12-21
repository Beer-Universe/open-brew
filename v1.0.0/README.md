# Open Brew recipe contract 1.0.0 · draft

Use UTF-8 JSON. The schema and the documented semantic rules are normative for this draft. Examples are synthetic fixtures, not published recipes or a claim that the resulting beer will match a style.

See the [field reference](FIELDS.md) for all fields and units.

## Identity and quantities

- `openBrewVersion` identifies the format, not a recipe revision. `recipeId` is a stable UUID and `revision` is a positive, increasing integer. The Hub may add its own ownership, privacy and ratings in a separate data model.
- `name`, optional `summary`, optional `description` and step labels map a constrained subset of BCP 47 tags to text (e.g. `en`, `de-DE`, `zh-Hant`). Broader tags are not yet part of the core. Optional timestamps use RFC 3339 with uppercase T/Z, a required offset and no leap seconds; author is an optional display name, not contact details.
- `summary` is an optional short recipe/sensory overview (maximum 1,000 characters per locale). It is distinct from the optional longer `description`; do not reinterpret or publish existing descriptions as summaries without an explicit decision.
- A quantity is `{"value": 13.6, "unit": "L"}`. Case and unit are explicit and checked per dimension. Fractional values are allowed. The required target batch volume is liquid **into the fermenter**, not boil volume or volume bottled. Optional statistics are planned targets, not measurements.
- `targets.finalGravity` is planned final specific gravity in SG, not measured final gravity. Apparent attenuation may be derived from original and final SG; it is not stored separately. `targets.carbonation` is planned dissolved CO₂ in g/L of finished beer, not priming-sugar mass, dosage, or carbonation pressure.
- The core does not automatically scale a recipe or adjust hop utilization or equipment losses. Such calculations need a separate model.

## Process

Steps are in process order: `mash_in`, `mash_rest`, `mash_out`, `sparge`, `first_wort`, `boil`, `whirlpool`, `fermentation`, then `conditioning`. Phases may be omitted and repeated consecutively; at least one fermentation stage, fermentable addition and culture addition are required. The core is limited to this linear process; decoction branches and equipment control are not represented. The `mash_in` step specifies the initial water volume and additions; pre-mixing strike-water temperature is not a recipe field. The first `mash_rest.temperature` remains a target for the mixed mash. Sparge water may specify its own temperature; omit when unknown. No default is implied. Strike-water temperature can be estimated for display or device export from initial water, the fermentable mass present at mash-in, the first rest target and the assumed or measured ingredient temperature. It depends on equipment and thermal losses; never present the estimate as a measurement or store it in the core. If the necessary inputs are absent, do not invent a temperature; signal this to the caller. Earlier draft documents containing `mash_in.waterTemperature` must explicitly migrate (remove the obsolete property and preserve provenance outside the current core if needed); do not confuse it with the first rest target.

The optional `mash_out` phase explicitly describes the target mixed-mash temperature reached after the rests, before lautering or sparging. Its `temperature` in °C is required if the phase is present. `duration` describes an optional hold at that temperature; omission means unspecified, not zero or an invented hold. This phase does not have ingredient additions.

Additions belong to a step and require an identity (type and name), a quantity and a timing. `step_start` means **after** the start by the offset; `step_end` means **before** the end by the offset. Offsets must not exceed the step duration. An untimed step accepts only `step_start` with zero offset. Hop additions may optionally specify `harvestYear` as an integer calendar year; a purchase or packaging date is not a substitute. Missing means unknown. Culture may be measured by mass or volume; no density is implied. First-wort hops go on the `first_wort` step, whirlpool hops on `whirlpool`, and dry hops on the appropriate fermentation step. An earlier 1.0 draft used different fields: detect it and request missing quantities instead of fabricating them.

### Step text, malt color and hot contact after the boil

- A step can have a localized `description` in addition to its short `label`. It must not be used in place of structured temperatures, durations or additions.
- A fermentable malt can specify `maltColor` in EBC. It is an ingredient property, not `targets.color`. A generic malt pH is not defined; an eventual field must specify the sample and measurement procedure.
- `postBoilHopContact` is optional and requires a boil. Its `duration` measures elapsed time from the end of the **last boil** to the end of planned hot contact for hops already in the wort. An optional `endTemperature` is the wort temperature at that endpoint. The interval can overlap a whirlpool and can exist with no new hop addition. Do not add it to whirlpool duration or infer extra IBUs from it alone. Explicit zero means no intended additional hot contact; absence means unspecified. This is a recipe target, not a sensor trace or a cooling command.

## Conversion contract (for adapters)

Adapters are not implemented here. A converter must report a structured diagnostic per omission or approximation, including `code`, severity, source JSON Pointer, target format and a human-readable explanation. A missing required value or an unsupported core step that changes how the beer is brewed blocks a ready-to-brew export; a display-only metadata omission can be informational. No forward-looking capability for BeerXML, BeerJSON, Brewfather or MySpeidel is inferred without roundtrip tests against those clients.

Namespaced extension keys such as `org.example.water` may hold extra JSON. A native reader should carry unknown extensions through unchanged when re-saving; do not treat them as executable instructions. Cross-format export must report when an extension cannot be preserved.

## Versioning

1.0.0 is still a draft, so history identifies changes between today’s revisions. Do not advertise a stable 1.0.0 release yet. Once the first stable version ships, incompatible structural or semantic changes require a major version; backward-compatible additions require a minor version; corrections that do not alter the accepted wire contract are patches. Tie published schemas to immutable tags and test supported migrations explicitly.
