# Open Brew 1.0.0-rc.2 · draft mash transitions

**Draft only.** This does not change RC1 or deploy to Open Brew Hub. The [RC1 contract](../README.md) applies unless amended here. The [standalone schema](open-brew-1-0-0-rc-2.schema.json) is pinned to the exact marker `1.0.0-rc.2`, which is independent of the Hub API version.

## Design

A mash can declare a `transition` on any rest or on `mashOut`. The enclosing `temperature` is the target of the reunited or infused main mash. Its `duration` is the hold at that target, beginning after the transition. A missing transition means the method is not specified; it does not assert direct heat or add water. The initial `mash.water` is still strike water.

| Method | Required details | Optional details |
|---|---|---|
| `decoction` | `portion`: volume drawn from the existing mash; `boilDuration`: hold after it starts boiling | `consistency`: `thick` or `thin`; `rests`: ordered temperature/time holds of the drawn portion before boiling |
| `infusion` | `water`: volume of fresh brewing liquor added to the existing mash | `waterTemperature`: temperature of that liquor when added |

A decoction means draw → optional separate holds → boil → return to the same mash. The return is implicit in this method, not a second addition or a top-level wort-boil phase. Zero boil hold means reach the boil and return without a hold; it does not mean skip boiling. The required `portion` is measured on the draw side, before boil-off. `consistency` is an optional practical note, not a number, default or requirement. Thick means grain-rich; thin means mostly wort from that same mash, not fresh water. A thin draw may be used for mash-out after conversion. There is no separate `water` field on a decoction. Converters and water-balance consumers must count initial mash water and infusion water once, never add the decoction draw to fresh water. Heat-up times, boil temperatures and evaporation are not inferred. The main mash may rest while the portion is being heated; do not sum both durations into a guaranteed total schedule. The order constraint is that the portion has returned before the target main-mash hold begins. A draw at mash-in before the first documented hold is allowed if mash material is already present.

One, two or three decoctions are represented by placing this same local operation on the respective destinations. This keeps `process[]` and the normal mash blocks unchanged rather than flattening portion holds into real main-mash rests or treating them as a second recipe. General branch/merge, separately prepared cereal mash, decoction top-ups or partial discard, split batch and blending are not part of this draft.

## Fixtures and validation

- [Single decoction](decoction-single.example.json): optional portion rests and no mandatory consistency.
- [Double decoction](decoction-double.example.json): independent, ordered draws.
- [Infusion + decoction mash-out](decoction-mash-out.example.json): added water and returned thin mash are distinct.

These are synthetic contract examples, not tested brewing instructions or heat-balance calculations. The reference validator requires known pre-existing mash material (an initial grist or fermentables at an earlier hold) for a decoction. It checks declared durations using the shared exact microsecond rules and emits symbolic `mashTransition` events with separate target and portion fields. The execution plan flags those transitions until an equipment adapter implements them. A valid document does not establish the adequacy of the amount drawn or guarantee the target temperature. The existing `post_boil_hot` checkpoint and post-boil hop contact do not use the decoction boil.

```sh
bash tools/schema-validation.sh
python3 tools/validate_open_brew.py v1.0.0/rc.2/decoction-mash-out.example.json
```

## Compatibility

Existing RC1 recipe files, schema and successful validation remain unchanged. Version markers are not interchangeable. The reference adapter `rc1_to_rc2` changes the marker only after validating both versions; it does not infer a mash method. The inverse `rc2_to_rc1` and export to the pinned flat draft reject any explicit transition with its path: do not flatten into an ordinary rest and silently lose the procedure. No browser display, calculator, importer, device adapter, Hub migration or rollout is supplied by this schema change.

[BeerXML](https://beerxml.com/beerxml.htm) and [BeerJSON](https://www.beerjson.org/mash_step.json.html) distinguish mash step methods and the main-mash target/hold. BeerXML has optional `DECOCTION_AMT`; the documented BeerJSON `amount` is infusion water, not a decoction volume. Neither base mapping specifies a separate decoction boil hold and ordered portion holds. Where a target cannot retain the procedure, reject or label an explicitly lossy export; when importing, do not invent a draw amount or boil duration. Keep the original with an incomplete import until the needed facts are available.

Brewing references: [Montana State University, Mash Master](https://www.montana.edu/barleybreeding/learning-center/brewer-resources/mashing.html) for the side-loop principle and [Braukaiser, Maibock](https://www.braukaiser.com/wiki/index.php/Maibock) for first-hand documentation of a thick draw before a rest and a thin draw for mash-out.
