# Open Brew 1.0.0-rc.1 · hybrid draft

**Candidate, not a released stable standard.** The original fixed-phase format and the flat draft both used the incompatible marker `1.0.0`. Do not select either by version alone; pass the exact pinned predecessor to an explicit importer. The schema here is the proposed new native contract. The previous flat schema is kept byte-exact in `open-brew-1-0-0.flat-draft.schema.json` for the migration tooling only.

- [Schema](open-brew-1-0-0.schema.json), [field reference](FIELDS.md).
- [Minimal pale ale](open-brew-1-0-0.example.min.json), [optional hop contact and first wort](open-brew-1-0-0.example.json), [multistage fermentation and dry hops](open-brew-1-0-0.staged-fermentation.json), [kettle-sour profile](open-brew-1-0-0.kettle-sour.example.json). Examples are synthetic format fixtures, not tested brewing instructions.

## Canonical representation

UTF-8 JSON with unique member names. Interpreted core numbers must be finite and in their safe interoperability range; core decimal values must round-trip without silent alteration. Opaque namespaced extension numbers are not interpreted by the core: the Python reader retains arbitrary integers and exact Decimals there, and dump_json preserves their exact numeric values. Non-JSON NaN/Infinity remain invalid. Keep original bytes separately where exact exponent spelling or whitespace matters. `recipeId` is a stable UUID, `revision` is a positive integer no greater than 2^53−1 and `openBrewVersion` is a wire-format version independent of Hub API releases. Metadata lives under `info`; optional localized name/description fields use the schema's supported BCP 47 subset. Goal values are not measured brew results. Keep only one original extract/gravity target, with an explicit unit. Actual volume and measurements belong in brew reports. Forking/publication and account IDs/rights are outside this portable recipe.

`process[]` is the one ordered process sequence. Mash has a single initial water/grist block followed by ordered rests and optional mash-out; the relative order of those sub-elements is normative. Lauter is optional; its restingTime, sparge and first-wort additions are distinct descriptions, not automatically a serial duration total. Repeated consecutive lauter blocks describe additional lautering/first-wort additions to the same material stream. Boil, heat, whirlpool, souring, fermentation and conditioning are explicit. Multiple direct fermentation blocks describe the same batch. A subsequent cold stage can change temperature, but hot processing after alcoholic fermentation is outside this core. Kettle souring is an explicitly distinguished phase between prior hot processing and a subsequent boil, not a fermentation block relabelled by a converter. An optional phase ID is unique within the recipe; it is not an array index or translated label.

Only a single initial mash is specified in this linear profile. Reused-wort mashes, decoction branches, splits/blends, multiple simultaneous flow paths and equipment programming need explicit future contracts. Do not silently flatten them. Extract recipes can use heat/boil with added fermentables and fresh water without a fictitious mash. A no-boil plan is valid when a real hot-side operation supplies the hot measurement point.

## Quantities and time

Physical quantities are `{"value":13.6,"unit":"L"}`; each field has a fixed dimension, not a free-form unit. Fresh water in mash, sparge, heat or boil means an addition of that many liters/milliliters at that operation, not total liquor at that moment. Sum only those actual additions once. The single intended batch volume remains `post_boil_hot`: after the last actual hot-side operation (final boil if present), before trub/cooling/transfer. It is not a fermenter volume and cannot be inferred merely from water additions.

Each ingredient belongs to its typed list, `grist` (initial mash), `fermentables` (later additions), `hops`, `cultures`, or `otherAdditions`. `firstWortHops` belongs to the first extracted wort, not the end of sparging. A firstWort marker can hold other additions or metadata; direct firstWortHops alone also declares that activity. Ingredient names are human labels, not globally unique keys. Alpha-acid content belongs only on hops and malt color only on fermentables. Hot-side culture additions are allowed in explicit souring, not accidentally counted as alcoholic fermentation.

A named timing anchor is either `{"afterStart":{"value":10,"unit":"min"}}` or `{"beforeEnd":{"value":10,"unit":"min"}}`, referring to its immediately enclosing timed phase/rest. Both are mutually exclusive. Omission means immediate start (zero min) **only** on explicitly untimed steps and culture additions; other timed additions require a timing. Untimed explicit timing must equal afterStart zero. Compare offsets using exact decimal-to-integer microseconds (s × 1,000,000; min × 60,000,000; h × 3,600,000,000; d × 86,400,000,000); result must be integral and within 0…2^53−1. No universal rounding tolerance. An event-bound phase can have no predictable elapsed end time. End conditions support pH (souring) or SG (fermentation), optional maximumDuration. No promised time-to-target is inferred.

Default simultaneous ordering within one local step is fermentables/grist, cultures, hops, other additions, then original list order. In a migrated mixed list, optional zero-based `order` is retained across all additions of that local step if needed to preserve source interleaving. If present on any, it must cover all once without gaps. Explicit chronological offsets take precedence in compiled events; equal offsets use this local tie-breaker. Untimed and event-bound operations are not assigned invented global absolute timestamps. Unknown hop-contact duration is absent. A cold hop's optional `contactDuration` is the timer from addition; it can cross Gärstufen and conditioning on the same stream. A fully timed declared process must cover that timer. `postBoilHopContact` measures contact from end of the last boil; it may overlap whirlpool and is never added blindly to its duration.

## Validation and conversion

Run the contract suite and CLI:

```sh
python3 -m pip install -r requirements-dev.txt
bash tools/schema-validation.sh
python3 tools/validate_open_brew.py v1.0.0/open-brew-1-0-0.example.min.json
```

The schema is closed; the reference validator applies domain rules and diagnostics with stable code/path/message. `compile_plan()` emits symbolic local events sorted by elapsed time where knowable. Valid native transport differs from device readiness, which additionally needs supported event conditions, equipment, physical transitions and a reviewed adapter. A namespaced extension marked `mustUnderstand: true` blocks execution if no implementation is known. Unknown optional extension data is carried unchanged semantically.

`tools/hybrid_conversion.py` translates the exact former flat draft to/from RC1. It is an import/export adapter, not a second editable canonical model. Its strict inverse raises `ConversionError.issues` when an RC-only field or phase has no exact representation. All old supported recipe data are mapped or produce explicit blocking diagnostics. Old absent and empty addition lists are equivalent; preserve the exact source file separately if byte equality matters. Never fabricate missing hop masses, volume checkpoints, or timing during import. The earlier original fixed-phase format requires a reviewed incomplete import if these values were never supplied.

All schema pins are immutable; avoid loading schemas from a mutable branch at runtime. No production, stable release, or external application interoperability claim follows from these examples. The legacy root README and API sketch describe earlier iterations, not this candidate.

The separate [RC2 mash-transition draft](rc.2/README.md) does not modify this RC1 contract.
