# Water chemistry targets (Open Brew 1.0.0)

[Format overview](README.md) · [Complete water-target example](open-brew-water-target-example.json) · [Field reference](FIELDS.md)

A recipe can optionally define **what water it calls for**, not how to make that water. Record it in `targets.water`. It applies to the prepared brewing water immediately before contact with grist or wort (`at: "before_grist_or_wort_contact"`), not to raw source water, mash, or finished beer.

One profile describes the recipe's brewing liquor as a whole; the same target applies to the principal and sparge water if both are called for. Do not average separate water profiles into a recipe target. Separate targets per addition or material stream are not modelled. If a distinct stage must be documented, don't invent a common profile; describe the distinction in recipe notes.

| Field | Target | Unit in JSON |
|---|---|---|
| `calcium` | Calcium (Ca²⁺) | `mg/L` |
| `magnesium` | Magnesium (Mg²⁺) | `mg/L` |
| `sodium` | Sodium (Na⁺) | `mg/L` |
| `chloride` | Chloride (Cl⁻), not chlorine | `mg/L` |
| `sulfate` | Sulfate (SO₄²⁻), not elemental sulfur | `mg/L` |
| `bicarbonate` | Bicarbonate (HCO₃⁻) | `mg/L` |
| `alkalinity` | Total alkalinity, expressed as calcium-carbonate equivalent | `mg/L as CaCO3` |

Every target is optional, but a water block must name at least one. Each target has a numeric `value` and an explicit `unit`. **Missing means no target specified; zero is an explicit target.** Do not add zeros to complete a profile. No automatic charge balance, rounding, bicarbonate↔alkalinity substitution or sulfate-to-chloride ratio is required by the contract. Bicarbonate and total alkalinity are different quantities, not independent sources of buffering to add together; total hardness is a different quantity again. The two targets may coexist when explicitly specified. A syntactically valid target is not a guarantee of chemical feasibility or of any sensory effect.

Schematic example (not a treatment recommendation):

```json
{
  "targets": {
    "water": {
      "at": "before_grist_or_wort_contact",
      "calcium": { "value": 55, "unit": "mg/L" },
      "sulfate": { "value": 70, "unit": "mg/L" },
      "chloride": { "value": 62, "unit": "mg/L" }
    }
  }
}
```

See the [complete recipe](open-brew-water-target-example.json). Ordinary recipes do not need to change.

## Boundaries for editors and other tools

- The editor's single Water section keeps main and sparge water and the derived total in Basic. Only the optional targets appear in its purple Advanced fields. Toggling Advanced does not delete targets, change volumes or modify the recipe. No water target is emitted merely because the controls were opened. Store water volumes only where they are already defined in `process[]`.
- Scale water quantities in the process if appropriate, not the target concentrations. Compiling a process plan does not create water-treatment actions.
- Mash pH, sparge pH and finished-beer pH are different checkpoints and are not part of this target. Do not treat raw water pH as mash pH or infer a pH target from alkalinity. Actual measurements belong in a brew report.
- A brewer may later save their own source-water profile in their account. A separate planning feature may compare equivalent quantities with the recipe target and suggest how to close the gap. Source-water records, account identifiers, treatment, salts/acids, boiling and dilution are not recipe fields in this version. That feature neither writes private data into the recipe nor modifies the original target.
- [Brewfather](https://docs.brewfather.app/profiles/water) distinguishes source and target; its [water calculator](https://docs.brewfather.app/recipes/water-calculator) documents mash and sparge pH separately. Consider only an explicitly identified target for an import. [BeerXML 1.0](https://www.beerxml.com/beerxml.htm) and [BeerJSON](https://www.beerjson.org/water.json.html) can describe water and additions, but an addition is not evidence that the specified composition was the recipe-wide target. Do not synthesize missing values, invent a volume, or assume ppm means mg/L independently of its basis. Warn or fail if the required semantics cannot be preserved. The reference down-converter rejects this target for predecessors that lack it.
- [USGS alkalinity methods](https://or.water.usgs.gov/alk/methods.html) distinguish alkalinity reporting and carbonate species.
