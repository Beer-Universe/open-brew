# Open Brew 1.0.0 · current draft

**Unreleased draft, not a stable version.** The wire marker is `1.0.0` without a suffix; the schema and documentation in this branch are the current proposed contract. The fact that earlier incompatible fixed-phase and flat drafts also used `1.0.0` is why version alone is not a format discriminator. Require the exact grouped schema with `info` and `process[]`; reject mixed or unidentifiable documents, and use only a selected, exact historical importer. See [Historical imports](#historical-imports). The earlier RC1 deployment remains pinned to its exact historical commit; this draft does not migrate or replace it.

- [Schema](open-brew-1-0-0.schema.json), [field reference](FIELDS.md), [menschenlesbarer Rezept- und Prozessleitfaden](PROZESS.md).
- [Minimal pale ale](open-brew-1-0-0.example.min.json), [optional hop contact and first wort](open-brew-1-0-0.example.json), [multistage fermentation and dry hops](open-brew-1-0-0.staged-fermentation.json), [kettle-sour profile](open-brew-1-0-0.kettle-sour.example.json), [simple decoction](open-brew-1-0-0.decoction-single.example.json), [double decoction](open-brew-1-0-0.decoction-double.example.json), [infusion and thin decoction mash-out](open-brew-1-0-0.decoction-mash-out.example.json). Examples are synthetic format fixtures, not tested brewing instructions.

## Canonical representation

UTF-8 JSON with unique member names. Interpreted core numbers must be finite and in their safe interoperability range; core decimal values must round-trip without silent alteration. Opaque namespaced extension numbers are not interpreted by the core: the Python reader retains arbitrary integers and exact Decimals there, and dump_json preserves their exact numeric values. Non-JSON NaN/Infinity remain invalid. Keep original bytes separately where exact exponent spelling or whitespace matters. `recipeId` is a stable UUID, `revision` is a positive integer no greater than 2^53−1 and `openBrewVersion` is a wire-format version independent of Hub API releases. Metadata lives under `info`; optional localized name/description fields use the schema's supported BCP 47 subset. Goal values are not measured brew results. Keep only one original extract/gravity target, with an explicit unit. Actual volume and measurements belong in brew reports. Forking/publication and account IDs/rights are outside this portable recipe.

`process[]` is the one ordered process sequence. Mash has a single initial water/grist block followed by ordered rests and optional mash-out; the relative order of those sub-elements is normative. Lauter is optional; its restingTime, sparge and first-wort additions are distinct descriptions, not automatically a serial duration total. Repeated consecutive lauter blocks describe additional lautering/first-wort additions to the same material stream. Boil, heat, whirlpool, souring, fermentation and conditioning are explicit. Multiple direct fermentation blocks describe the same batch. A subsequent cold stage can change temperature, but hot processing after alcoholic fermentation is outside this core. Kettle souring is an explicitly distinguished phase between prior hot processing and a subsequent boil, not a fermentation block relabelled by a converter. An optional phase ID is unique within the recipe; it is not an array index or translated label.

Only a single initial mash is specified in this linear profile. Optional local transitions support decoction and infusion without introducing a general material-flow graph. Reused-wort mashes, splits/blends, independently prepared cereal mash, multiple simultaneous material paths and equipment programming need explicit future contracts. Do not silently flatten them. Extract recipes can use heat/boil with added fermentables and fresh water without a fictitious mash. A no-boil plan is valid when a real hot-side operation supplies the hot measurement point.

## Quantities and time

Physical quantities are `{"value":13.6,"unit":"L"}`; each field has a fixed dimension, not a free-form unit. Fresh water in mash, infusion transitions, sparge, heat or boil means an addition of that many liters/milliliters at that operation, not total liquor at that moment. Sum only those actual additions once. The single intended batch volume remains `post_boil_hot`: after the last actual hot-side operation (final boil if present), before trub/cooling/transfer. It is not a fermenter volume and cannot be inferred merely from water additions.

### Mash transitions

A rest or `mashOut` can optionally declare `transition`, describing how the main mash reaches its enclosing target `temperature`; the enclosing `duration` is the subsequent hold. An omitted transition means method unspecified, not direct heating inferred.

| Method | Required details | Optional details |
|---|---|---|
| `decoction` | `portion`: volume drawn from the existing mash; `boilDuration`: hold after it starts boiling | `consistency`: `thick` or `thin`; `rests`: ordered temperature/time holds of the drawn portion before boiling |
| `infusion` | `water`: volume of fresh liquor added to the existing mash | `waterTemperature`: temperature of that liquor when added |

A decoction means draw → optional separate holds → boil → return to the same mash. Return is implicit, not a second addition or a top-level wort-boil phase. Zero boil hold means reach the boil and return without holding; boiling itself is not skipped. `portion` is the planned volume drawn, before evaporation, **not additional water** or the returned volume. Optional consistency describes grain-rich or wort-rich draw; thin means mostly wort from that same mash, not fresh water. A thin draw may be used for mash-out after conversion. No consistency is assumed if the property is omitted. There is no separate `water` field on a decoction; counted fresh water includes an infusion's `water` once. The existing hot cast-out point and post-boil hop contact do not use the decoction boil.

The main mash may rest while the portion is heated. Do not sum those durations into a guaranteed total schedule. A target hold begins once the portion has returned. A draw at mash-in before the first documented hold is allowed if mash material is already present; the validator checks for initial grist or fermentables at an earlier hold. It checks declared durations with exact microsecond rules and emits symbolic `mashTransition` events with separate target and portion fields. Equipment readiness requires an adapter for such transitions. No heat-up times, thermal feasibility, evaporation, top-ups or partial discard are inferred. Multiple decoctions are represented by repeating the same optional transition on successive destinations.

Brewing references: [Montana State University, Mash Master](https://www.montana.edu/barleybreeding/learning-center/brewer-resources/mashing.html) and [Braukaiser, Maibock](https://www.braukaiser.com/wiki/index.php/Maibock) (thick draw before a rest, thin draw for mash-out). [BeerXML](https://beerxml.com/beerxml.htm) and [BeerJSON](https://www.beerjson.org/mash_step.json.html) distinguish mash methods and main-mash temperature/hold. BeerXML has optional `DECOCTION_AMT`; BeerJSON's documented `amount` is infusion water, not decoction volume. Neither base mapping specifies a separate decoction boil hold and ordered portion holds. Reject or label explicitly lossy target exports and never invent missing amounts or holds on import.

Each ingredient belongs to its typed list, `grist` (initial mash), `fermentables` (later additions), `hops`, `cultures`, or `otherAdditions`. `firstWortHops` belongs to the first extracted wort, not the end of sparging. A firstWort marker can hold other additions or metadata; direct firstWortHops alone also declares that activity. Ingredient names are human labels, not globally unique keys. Alpha-acid content belongs only on hops and malt color only on fermentables. Hot-side culture additions are allowed in explicit souring, not accidentally counted as alcoholic fermentation.

A named timing anchor is either `{"afterStart":{"value":10,"unit":"min"}}` or `{"beforeEnd":{"value":10,"unit":"min"}}`, referring to its immediately enclosing timed phase/rest. Both are mutually exclusive. Omission means immediate start (zero min) **only** on explicitly untimed steps and start-defaulted culture or cold-side fermentable additions; other timed additions require a timing. Untimed explicit timing must equal afterStart zero. Compare offsets using exact decimal-to-integer microseconds (s × 1,000,000; min × 60,000,000; h × 3,600,000,000; d × 86,400,000,000); result must be integral and within 0…2^53−1. No universal rounding tolerance. An event-bound phase can have no predictable elapsed end time. End conditions support pH (souring) or SG (fermentation), optional maximumDuration. No promised time-to-target is inferred.

Default simultaneous ordering within one local step is fermentables/grist, cultures, hops, other additions, then original list order. In a migrated mixed list, optional zero-based `order` is retained across all additions of that local step if needed to preserve source interleaving. If present on any, it must cover all once without gaps. Explicit chronological offsets take precedence in compiled events; equal offsets use this local tie-breaker. Untimed and event-bound operations are not assigned invented global absolute timestamps. Unknown hop-contact duration is absent. A cold hop's optional `contactDuration` is the timer from addition; it can cross Gärstufen and conditioning on the same stream. A fully timed declared process must cover that timer. `postBoilHopContact` measures contact from end of the last boil; it may overlap whirlpool and is never added blindly to its duration.

## Validation and conversion

Run the contract suite and CLI:

```sh
python3 -m pip install -r requirements-dev.txt
bash tools/schema-validation.sh
python3 tools/validate_open_brew.py v1.0.0/open-brew-1-0-0.example.min.json
```

The schema is closed; the reference validator defaults strictly to the current schema, not automatic legacy detection. It applies domain rules and diagnostics with stable code/path/message. `compile_plan()` emits symbolic local events sorted by elapsed time where knowable. Valid native transport differs from device readiness, which additionally needs supported event conditions, equipment, physical transitions and a reviewed adapter. Explicit mash transitions generate an execution blocker until a suitable profile is available. A namespaced extension marked `mustUnderstand: true` blocks execution if no implementation is known. Unknown optional extension data is carried unchanged semantically.

### Historical imports

Neither the historical format marker nor a resemblance to the current grouped format is permission to convert. The current native schema requires exactly `info` and `process[]` along with the other required fields; it rejects the old root metadata / `steps` shape and mixed shapes. The reference validator rejects historical markers by default. Importers must be selected by known source format and validate the exact source pin; ambiguous or incomplete imports fail closed. There is no generic fallback that changes field meanings or drops details.

| Source | Explicit adapter |
|---|---|
| Current grouped draft `1.0.0` | Validate natively with `SCHEMA`; no automatic conversion |
| Grouped historical `1.0.0-rc.1` | `rc1_to_current` with historical RC1 pin |
| Grouped historical `1.0.0-rc.2` | `rc2_to_current` with historical RC2 pin |
| Historical flat `1.0.0` with `steps[]` | `flat_to_current` with pinned flat schema; validation + explicit mapping |
| Earlier fixed-phase `1.0.0` | No automatic complete adapter; retain the original and review missing fields |

The reference [adapters](../tools/hybrid_conversion.py) retain exact source schema bytes under [historical fixtures](../tools/fixtures/historical/). The RC1↔current and RC2↔current adapters change the version only after source and destination validation; the downcast rejects unsupported mash transitions or other details. `rc_to_draft` refuses to flatten unsupported phases, fields or transitions to the earlier flat draft. `draft_to_rc` remains an explicit historical flat-to-RC1 reference function. These are adapters, not additional canonical stores. Empty legacy addition lists equal absence. Preserve original bytes separately where exact spelling is needed. Never fabricate missing hop masses, volume checkpoints or timing.

All deployment pins must be immutable exact commits/schema blobs; never load the moving draft branch into the deployed runtime. The previous [RC1 schema at its pinned commit](https://github.com/Beer-Universe/open-brew/blob/8e9f1f7e2152c035eb130ebdd02b1774b5fd63e5/v1.0.0/open-brew-1-0-0.schema.json) remains intact. No stable release, external application interoperability or production deployment claim follows from these examples.

Optional [water chemistry targets](WATER.md) describe prepared brewing water; see the [recipe example](open-brew-water-target-example.json).
