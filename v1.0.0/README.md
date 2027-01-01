# Open Brew 1.0.0

[Back to the project](../README.md) · [Rezept- und Prozessleitfaden (Deutsch)](PROZESS.md) · [Released version](https://github.com/Beer-Universe/open-brew/releases/tag/v1.0.0)

This is the technical specification for the **stable Open Brew 1.0.0 recipe format**. The project overview explains the shape at a glance; the following sections define exactly what the fields mean, how to validate them and where conversion or device execution needs extra information.

Start with the [JSON Schema](open-brew-1-0-0.schema.json) and the [field reference](FIELDS.md). If you are new to the format, the [minimal pale ale](open-brew-1-0-0.example.min.json) shows an entire recipe without optional catalogue data. The [German brewing guide](PROZESS.md) walks through the same recipe in plain language. Optional data have separate guides: [ingredient facts (German)](INGREDIENTS.md) and [water chemistry targets](WATER.md).

The wire marker is `1.0.0` without a suffix; the released schema, reference validation and documentation define the canonical contract. Earlier incompatible fixed-phase and flat drafts also used `1.0.0`, so version alone is not a format discriminator. Require the exact grouped schema with `info` and `process[]`; reject mixed or unidentifiable documents, and use only a selected, exact historical importer. See [Historical imports](#historical-imports). Historical deployments remain pinned to their exact commits; publishing this format does not migrate or replace a deployed service.

## Examples

Each linked file is a complete JSON document. Choose the example closest to what you brew or what your integration needs to represent:

| Brewing scenario | Example |
|---|---|
| Simple mash, boil and fermentation | [Minimal pale ale](open-brew-1-0-0.example.min.json) |
| First wort and optional post-boil hop contact | [Expanded pale ale](open-brew-1-0-0.example.json) |
| Multiple fermentation stages and dry hopping | [Staged fermentation](open-brew-1-0-0.staged-fermentation.json) |
| Kettle souring | [Kettle-sour profile](open-brew-1-0-0.kettle-sour.example.json) |
| Mash transitions and decoction | [Single decoction](open-brew-1-0-0.decoction-single.example.json) · [Double decoction](open-brew-1-0-0.decoction-double.example.json) · [Infusion and thin decoction mash-out](open-brew-1-0-0.decoction-mash-out.example.json) |
| Ramps, expected mash temperatures and bottle conditioning | [Temperature and packaging](open-brew-1-0-0.mash-temperature-packaging.example.json) |
| Extract and partial mash | [Extract with spice](open-brew-1-0-0.extract.example.json) · [Partial mash, later extract and sugar additions](open-brew-1-0-0.partial-mash.example.json) |
| Optional brewing facts | [Ingredient facts](open-brew-1-0-0.ingredient-facts.example.json) · [Water targets](open-brew-water-target-example.json) |

These are synthetic format fixtures, not tested brewing instructions. They illustrate the data contract, not device compatibility or other applications' support for the format.

## Canonical representation

UTF-8 JSON with unique member names. Interpreted core numbers must be finite and in their safe interoperability range; core decimal values must round-trip without silent alteration. Opaque namespaced extension numbers are not interpreted by the core: the Python reader retains arbitrary integers and exact Decimals there, and dump_json preserves their exact numeric values. Non-JSON NaN/Infinity remain invalid. Keep original bytes separately where exact exponent spelling or whitespace matters. `recipeId` is a stable UUID, `revision` is a positive integer no greater than 2^53−1 and `openBrewVersion` is a wire-format version independent of Hub API releases. Metadata lives under `info`; optional localized name/description fields use the schema's supported BCP 47 subset. Goal values are not measured brew results. Keep only one original extract/gravity target, with an explicit unit. Actual volume and measurements belong in brew reports. Forking/publication and account IDs/rights are outside this portable recipe.

`process[]` is the one ordered process sequence. Mash has a single initial water/grist block followed by ordered rests and optional mash-out; the relative order of those sub-elements is normative. Lauter is optional; its restingTime, sparge and first-wort additions are distinct descriptions, not automatically a serial duration total. Repeated consecutive lauter blocks describe additional lautering/first-wort additions to the same material stream. Boil, heat, whirlpool, souring, fermentation, conditioning and an optional packaging checkpoint are explicit. Multiple direct fermentation blocks describe the same batch. A subsequent cold stage can change temperature, but hot processing after alcoholic fermentation is outside this core. Kettle souring is an explicitly distinguished phase between prior hot processing and a subsequent boil, not a fermentation block relabelled by a converter. An optional phase ID is unique within the recipe; it is not an array index or translated label.

Only a single initial mash is specified in this linear profile. Optional local transitions support decoction and infusion without introducing a general material-flow graph. Reused-wort mashes, splits/blends, independently prepared cereal mash, multiple simultaneous material paths and equipment programming need explicit future contracts. Do not silently flatten them. Extract recipes can use heat/boil with added fermentables and fresh water without a fictitious mash. A no-boil plan is valid when a real hot-side operation supplies the hot measurement point.

## Quantities and time

Physical quantities are `{"value":13.6,"unit":"L"}`; each field has a fixed dimension, not a free-form unit. Fresh water in mash, infusion transitions, sparge, heat or boil means an addition of that many liters/milliliters at that operation, not total liquor at that moment. Sum only those actual additions once. The single intended batch volume remains `post_boil_hot`: immediately after the final actual boil when present, before trub separation, cooling or transfer. Subsequent hot-side stages or fresh-water additions do not move that measurement checkpoint. Only for a no-boil recipe does it refer to hot cast-out after the last hot-side operation. It is not a fermenter volume and cannot be inferred merely from water additions.

Optional [water chemistry targets](WATER.md) describe recipe-wide prepared brewing water before contact with grist or wort. They are concentrations, not input amounts, treatment steps, source-water measurements or derived ratios. See the [recipe example](open-brew-water-target-example.json).

### Mash transitions

A rest or `mashOut` can optionally declare `transition`, describing how the main mash reaches its enclosing target `temperature`; the enclosing `duration` is the subsequent hold. An omitted transition means method unspecified, not direct heating inferred.

| Method | Required details | Optional details |
|---|---|---|
| `decoction` | `portion`: volume drawn from the existing mash; `boilDuration`: hold after it starts boiling | `consistency`: `thick` or `thin`; `rests`: ordered temperature/time holds of the drawn portion before boiling |
| `infusion` | `water`: volume of fresh liquor added to the existing mash | `waterTemperature`: temperature of that liquor when added |
| `directHeat` | No extra parameters; explicitly heat the main mash without a draw or an explicitly declared fresh liquor addition | — |

A decoction means draw → optional separate holds → boil → return to the same mash. Return is implicit, not a second addition or a top-level wort-boil phase. Zero boil hold means reach the boil and return without holding; boiling itself is not skipped. `portion` is the planned volume drawn, before evaporation, **not additional water** or the returned volume. Optional consistency describes grain-rich or wort-rich draw; thin means mostly wort from that same mash, not fresh water. A thin draw may be used for mash-out after conversion. No consistency is assumed if the property is omitted. There is no separate `water` field on a decoction; counted fresh water includes an infusion's `water` once. The existing hot cast-out point and post-boil hop contact do not use the decoction boil.

Optional `rampDuration` on a rest or mash-out is the declared elapsed transition into that target hold, not the hold itself. Zero denotes explicitly no ramp time; absence is unknown. This may overlap heating/boiling of the decoction or infusion preparation; do not sum it again with those times. Optional `endTemperature` is the planned or expected temperature at the end of the actual hold (e.g. passive cooling from 65 °C to 63 °C), not a measurement, a new target rest or the existing `postBoilHopContact.endTemperature`. For mash-out it requires a declared `duration` so the end of a hold is defined. The default does not infer a linear ramp, direction, or actual thermal performance. Both fields are independent; neither makes a previously simple rest require an explicit transition method. [BeerXML 1.0 mash step](https://www.beerxml.com/beerxml.htm) defines `STEP_TIME`, `RAMP_TIME` and `END_TEMP` separately. A BeerXML temperature step with an additional water infusion needs explicit source interpretation, not a guessed `directHeat` conversion.

The main mash may rest while the portion is heated. Do not sum those durations into a guaranteed total schedule. A target hold begins once the portion has returned. A draw at mash-in before the first documented hold is allowed if mash material is already present; the validator checks for possible mash material from initial grist or fermentables at an earlier hold. Explicitly classified sugar and extract alone do not satisfy that check; unknown/legacy classification and potentially mashable adjuncts are not guessed to be non-mashable. A new addition during the subsequent hold cannot supply its preceding draw. It checks declared durations with exact microsecond rules and emits symbolic `mashTransition` events with separate target and portion fields. Equipment readiness requires an adapter for such transitions. No heat-up times, thermal feasibility, evaporation, top-ups or partial discard are inferred. Multiple decoctions are represented by repeating the same optional transition on successive destinations.

Brewing references: [Montana State University, Mash Master](https://www.montana.edu/barleybreeding/learning-center/brewer-resources/mashing.html) and [Braukaiser, Maibock](https://www.braukaiser.com/wiki/index.php/Maibock) (thick draw before a rest, thin draw for mash-out). [BeerXML](https://beerxml.com/beerxml.htm) and [BeerJSON](https://www.beerjson.org/mash_step.json.html) distinguish mash methods and main-mash temperature/hold. BeerXML has optional `DECOCTION_AMT`; BeerJSON's documented `amount` is infusion water, not decoction volume. Neither base mapping specifies a separate decoction boil hold and ordered portion holds. Reject or label explicitly lossy target exports and never invent missing amounts or holds on import.

### Packaging and conditioning

An optional untimed `{"phase":"packaging"}` is an explicit single checkpoint after alcoholic fermentation, with optional `container` (`bottle`, `keg`, `cask`, `can`) and `temperature` (planned filling temperature). No field is required beyond its phase discriminator. A conditioning block can appear before or after this checkpoint; only the latter states the beer is already packaged. This is a plan for one finished material stream, not actual filled quantities, an inventory, a pressure/filling program or a generic splitting model. Additions of cultures/other additives at filling use existing typed start-defaulted lists, with only zero-offset timing. New additions or bulk fermentation after packaging are outside this bounded profile. A declared dry-hop contact initiated before packaging must end by that checkpoint if its preceding durations are known; no assumed hop transfer into the package.

Optional `carbonation` in the packaging block records the associated method, **not** the dissolved CO₂ target, which remains exclusively in `targets.carbonation` (g/L). `method` is one of:

- `priming`: natural package-related carbonation, optionally `temperature` (carbonation temperature) and `agent` with `name` and optional known total `quantity` (mass or volume, e.g. sugar or Speise). The quantity is a planned package-stage dose, never part of the pre-boil yield. If known, account for it once in the recipe ingredient plan, not as a duplicate generic addition. If unknown omit it; method and agent alone are valid intent, not an instruction that has a known dose.
- `forced`: external CO₂, optionally carbonation temperature; no priming agent.
- `none`: no additional packaging-related carbonation planned, not a claim of zero dissolved CO₂ or a restriction on earlier carbonation.

Leaving out the entire `carbonation` object means unspecified. The carbonation temperature is not the filling temperature or the temperature of subsequent conditioning. The method is associated intent, not a promise of the exact relative gas-transfer or enzymatic timing; pressurised active fermentation, staged transfers between package types, pressure settings and actual CO₂ remain outside this bounded profile. Never calculate priming grams or pressure from the target without the necessary measurements/equipment. The reference compiler marks packaging as requiring a supported operator/profile. The [BeerXML recipe table](https://www.beerxml.com/beerxml.htm) distinguishes `CARBONATION`, `FORCED_CARBONATION`, `PRIMING_SUGAR_NAME` and `AGE` after bottling; `CARBONATION_TEMP` is ambiguous between bottling and forced carbonation unless method/context is verified. Don't infer a package from a CO₂ target alone or copy its priming equivalence/factor into a dose.

Each ingredient belongs to its typed list, `grist` (initial mash), `fermentables` (later additions), `hops`, `cultures`, or `otherAdditions`. `firstWortHops` belongs to the first extracted wort, not the end of sparging. A firstWort marker can hold other additions or metadata; direct firstWortHops alone also declares that activity. Ingredient names are human labels, not globally unique keys. All typed additions may optionally name a manufacturer and provide an exact, namespaced `productRef`; neither replaces the human name. Fermentables may carry `material`, a basis-qualified `extractYield` and appropriate malt/grain `diastaticPower`; hops may carry `form`; cultures may carry `form`, independently identified `strainRef` and a planned total `viableCellCount`. A viable cell count supplements, never replaces, the mass/volume dose. Alpha-acid content belongs only on hops and malt color only on fermentables. Numeric facts remain recipe-local and are never inferred from product names, manufacturer defaults or quantity units. [Units, validation and conversion limits](INGREDIENTS.md). Hot-side culture additions are allowed in explicit souring, not accidentally counted as alcoholic fermentation.

A named timing anchor is either `{"afterStart":{"value":10,"unit":"min"}}` or `{"beforeEnd":{"value":10,"unit":"min"}}`, referring to its immediately enclosing timed phase/rest. Both are mutually exclusive. Omission means immediate start (zero min) **only** on explicitly untimed steps and start-defaulted culture or cold-side fermentable additions; other timed additions require a timing. Untimed explicit timing must equal afterStart zero. Compare offsets using exact decimal-to-integer microseconds (s × 1,000,000; min × 60,000,000; h × 3,600,000,000; d × 86,400,000,000); result must be integral and within 0…2^53−1. No universal rounding tolerance. An event-bound phase can have no predictable elapsed end time. End conditions support pH (souring) or SG (fermentation), optional maximumDuration. No promised time-to-target is inferred.

Default simultaneous ordering within one local step is fermentables/grist, cultures, hops, other additions, then original list order. In a migrated mixed list, optional zero-based `order` is retained across all additions of that local step if needed to preserve source interleaving. If present on any, it must cover all once without gaps. Explicit chronological offsets take precedence in compiled events; equal offsets use this local tie-breaker. Untimed and event-bound operations are not assigned invented global absolute timestamps. Unknown hop-contact duration is absent. A cold hop's optional `contactDuration` is the timer from addition; it can cross Gärstufen and conditioning on the same stream. A fully timed declared process must cover that timer; packaging is its upper boundary if that checkpoint is present. `postBoilHopContact` measures contact from end of the last boil; it may overlap whirlpool and is never added blindly to its duration.

## Validation and conversion

Run the contract suite and CLI:

```sh
python3 -m pip install -r requirements-dev.txt
bash tools/schema-validation.sh
python3 tools/validate_open_brew.py v1.0.0/open-brew-1-0-0.example.min.json
```

The schema is closed; the reference validator defaults strictly to the current schema, not automatic legacy detection. It applies domain rules and diagnostics with stable code/path/message. `compile_plan()` emits symbolic local events sorted by elapsed time where knowable. Valid native transport differs from device readiness, which additionally needs supported event conditions, equipment, physical transitions and a reviewed adapter. Explicit mash transitions, temperature ramps/end-of-hold temperatures and packaging generate execution blockers until a suitable profile is available. A namespaced extension marked `mustUnderstand: true` blocks execution if no implementation is known. Unknown optional extension data is carried unchanged semantically.

### Historical imports

Neither the historical format marker nor a resemblance to the current grouped format is permission to convert. The current native schema requires exactly `info` and `process[]` along with the other required fields; it rejects the old root metadata / `steps` shape and mixed shapes. The reference validator rejects historical markers by default. Importers must be selected by known source format and validate the exact source pin; ambiguous or incomplete imports fail closed. There is no generic fallback that changes field meanings or drops details.

| Source | Explicit adapter |
|---|---|
| Canonical grouped release `1.0.0` | Validate natively with `SCHEMA`; no automatic conversion |
| Grouped historical `1.0.0-rc.1` | `rc1_to_current` with historical RC1 pin |
| Grouped historical `1.0.0-rc.2` | `rc2_to_current` with historical RC2 pin |
| Historical flat `1.0.0` with `steps[]` | `flat_to_current` with pinned flat schema; validation + explicit mapping |
| Earlier fixed-phase `1.0.0` | No automatic complete adapter; retain the original and review missing fields |

The reference [adapters](../tools/hybrid_conversion.py) retain exact source schema bytes under [historical fixtures](../tools/fixtures/historical/). The RC1↔current and RC2↔current adapters change the version only after source and destination validation; the downcast rejects unsupported mash transitions or other details. `rc_to_draft` refuses to flatten unsupported phases, fields or transitions (including packaging and ramp/end-of-hold details) to the earlier flat draft. `draft_to_rc` remains an explicit historical flat-to-RC1 reference function. These are adapters, not additional canonical stores. Empty legacy addition lists equal absence. Preserve original bytes separately where exact spelling is needed. Never fabricate missing hop masses, volume checkpoints or timing.

All deployment pins must be immutable exact commits/schema blobs; never load a moving branch into the deployed runtime. The previous [RC1 schema at its pinned commit](https://github.com/Beer-Universe/open-brew/blob/8e9f1f7e2152c035eb130ebdd02b1774b5fd63e5/v1.0.0/open-brew-1-0-0.schema.json) remains intact. No external application interoperability or production deployment claim follows from these examples.

### Further BeerXML recipe fields and scope

Extract and partial-mash recipes require no redundant recipe-method enum: the [extract fixture](open-brew-1-0-0.extract.example.json) starts at an actual boil with fresh water and extract; the [partial-mash fixture](open-brew-1-0-0.partial-mash.example.json) uses grist in mash, later extract at boil and sugar in fermentation. These examples also retain generic spice additions in their actual process steps. Ingredient role, process ordering and known quantities are authoritative; do not infer missing phase, dose or contact time from older type labels.

Keep the one planned hot cast-out volume as native batch checkpoint; BeerXML fermenter/cold/preboil quantities and efficiency/thermal equipment settings belong in explicitly identified planning/adapter profiles, not the same value under another name. Actual OG/FG/DATE and other measured results belong to a separate brew report, and estimates are not identical to targets. Inventory, catalogues, style ranges, collections, generic split/merge and equipment programming are separate contracts. A native valid example here is not a full BeerXML converter or external-tool proof.
