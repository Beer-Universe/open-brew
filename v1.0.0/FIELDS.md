# Open Brew 1.0.0 field reference (draft)

[Schema](open-brew-1-0-0.schema.json) · [process and validation rules](README.md) · [complete example](open-brew-1-0-0.example.json).

The schema is authoritative for allowed fields in each object, required fields and numeric bounds. Optional values are omitted, not filled with zero. Quantities use `{"value": 13.6, "unit": "L"}`. `batch.at` explicitly identifies the single planned volume's process checkpoint: new recipes use `post_boil_hot`; existing/imported `into_fermenter` values remain valid and distinct. Recipe metadata lives at the root; process fields belong under `steps[]`, ingredient fields under `steps[].additions[]`, and estimated outcomes under `targets`.

| Field | Meaning | Unit (where applicable) |
| --- | --- | --- |
| `openBrewVersion` | Wire-format version; separate from the recipe revision. | — |
| `recipeId` | Stable recipe UUID. | — |
| `revision` | Positive revision number of this recipe. | — |
| `name` | Localized recipe title. | — |
| `summary` | Optional short localized recipe or sensory overview (maximum 1,000 characters per locale), distinct from the longer description. | — |
| `description` | Localized recipe or process-step text. Descriptive only. | — |
| `author` | Optional portable display attribution. | — |
| `displayName` | Author display name; not a contact or account identifier. | — |
| `createdAt` | Optional creation timestamp with offset. | — |
| `updatedAt` | Optional update timestamp with offset. | — |
| `batch` | One planned liquid volume at the documented process checkpoint. | — |
| `volume` | Liquid volume, not mass. | L, mL |
| `at` | Required: `post_boil_hot` = immediately after final boil, before trub separation, cooling or transfer; `into_fermenter` = historical/imported volume into the fermenter. Never relabel either basis without an independently established quantity. | — |
| `steps` | Ordered recipe process. Array order is significant. | — |
| `targets` | Optional planned outcome estimates, not actual batch measurements. | — |
| `extensions` | Namespaced JSON data outside the core contract. | — |
| `originalGravity` | Planned original gravity. | SG |
| `finalGravity` | Planned final specific gravity after fermentation; not measured. Apparent attenuation is derived, not stored. | SG |
| `originalExtract` | Planned original extract. | °P |
| `bitterness` | Planned bitterness. | IBU |
| `color` | Color of this material or target, as specified by the enclosing field. | EBC |
| `alcohol` | Planned alcohol by volume. | %vol |
| `carbonation` | Planned dissolved CO₂ concentration in finished beer, not the priming sugar dose. | g/L |
| `kind` | Discriminator identifying the process step or addition type. Optional `mash_out` phase describes the mixed mash at mash-out after rests; its temperature is required and hold duration is optional. | — |
| `label` | Short localized display label. | — |
| `water` | Volume of water added during this step, not total liquor. | L, mL |
| `temperature` | Target temperature for this phase (including the mixed mash at a rest and the optional sparge-water temperature; not pre-mixing strike-water temperature). | °C |
| `duration` | Elapsed duration; refer to the enclosing object for its start anchor. | s, min, h, d; hot contact: s, min, h |
| `additions` | Ingredients added during this step. | — |
| `quantity` | Physical amount of the ingredient; the unit determines its dimension. | kg/g/mg or L/mL, depending on addition kind |
| `timing` | Addition timing relative to the containing step. | — |
| `anchor` | Use step_start for elapsed time or step_end for time remaining. | — |
| `offset` | Non-negative offset relative to the specified step anchor. | s, min, h, d |
| `alphaAcid` | Alpha-acid mass percentage of a hop if known. | % |
| `harvestYear` | Optional integer calendar year of the hop harvest, not packaging or purchase. Omit when unknown. | year |
| `value` | Numeric amount in the indicated unit. | — |
| `unit` | Unit symbol; case-sensitive and dimension-specific. | — |
| `postBoilHopContact` | Planned hot-wort contact of hops already present at the end of the final boil; not a whirlpool duration or an IBU formula. | — |
| `endTemperature` | Optional wort temperature at the end of the stated contact interval. | °C |
| `maltColor` | Color of this fermentable malt in EBC, not the finished beer color. | EBC |

Examples: `description: {"en": "Cool before adding more hops."}` on a step; `maltColor: {"value": 5.5, "unit": "EBC"}` on a fermentable malt. `postBoilHopContact.duration: {"value": 12, "unit": "min"}` is measured from flameout, not added to a separate whirlpool duration.
