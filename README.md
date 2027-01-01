# Open Brew

**Good recipes deserve a life beyond a single app.**

Open Brew is an open JSON format for beer recipes. It puts the ingredients, quantities and brewing steps of a recipe into one file that a brewer can read and a program can validate.

Keep that file with your brewing notes, share it with a friend, track changes in Git or build your own recipe editor. Your choice of software or brewing equipment should not dictate how you keep your recipes.

**Stable release:** [Open Brew 1.0.0](https://github.com/Beer-Universe/open-brew/releases/tag/v1.0.0) · [Beer-Ware License, Revision 42](LICENSE) · [Brauprozess auf Deutsch](v1.0.0/PROZESS.md)

## How it works

- **One recipe, one identity.** A stable `recipeId` identifies the recipe; `revision` identifies its version. The format version is separate.
- **In brewing order.** `process[]` follows the brew from the first hot-side operation through fermentation, optional conditioning and packaging. Each addition sits where it belongs, rather than in a generic shopping list.
- **Quantities have meaning.** A value always comes with its unit and, where needed, a timing or measurement point. No ingredient database or vendor catalogue is required.

## A small example

Here is the complete [minimal pale ale example](v1.0.0/open-brew-1-0-0.example.min.json), written more compactly:

```json
{
  "openBrewVersion": "1.0.0",
  "recipeId": "00000000-0000-4000-8000-000000000001",
  "revision": 1,
  "info": { "name": { "de": "Einfaches Pale Ale", "en": "Simple pale ale" } },
  "batch": { "volume": { "value": 20, "unit": "L" }, "at": "post_boil_hot" },
  "process": [
    {
      "phase": "mash",
      "water": { "value": 26, "unit": "L" },
      "grist": [{ "name": "Pale malt", "quantity": { "value": 4, "unit": "kg" } }],
      "rests": [{
        "temperature": { "value": 65, "unit": "°C" },
        "duration": { "value": 60, "unit": "min" }
      }]
    },
    {
      "phase": "boil", "duration": { "value": 60, "unit": "min" },
      "hops": [{
        "name": "Cascade", "quantity": { "value": 25, "unit": "g" },
        "timing": { "beforeEnd": { "value": 10, "unit": "min" } }
      }]
    },
    {
      "phase": "fermentation",
      "temperature": { "value": 19, "unit": "°C" },
      "duration": { "value": 10, "unit": "d" },
      "cultures": [{ "name": "Dry ale yeast", "quantity": { "value": 11.5, "unit": "g" } }]
    }
  ]
}
```

In plain language: the plan calls for a 20 L **hot cast-out** (immediately after the boil, before cooling or transfer; not 20 L in the fermenter), a 60-minute mash at 65 °C, Cascade hops ten minutes before the boil ends, and fermentation at 19 °C for ten days. The brewing quantities and times are planned, not measurements. This is a synthetic format example, not a tested brewing recipe.

## Start here

| If you want to … | Open |
| --- | --- |
| Understand the fields | [Field reference](v1.0.0/FIELDS.md) |
| Understand the brewing process (German) | [Rezept- und Prozessleitfaden](v1.0.0/PROZESS.md) |
| Build a reader or writer | [Canonical JSON Schema](v1.0.0/open-brew-1-0-0.schema.json) and [technical specification](v1.0.0/README.md) |
| See more brewing methods | [12 complete examples](v1.0.0/README.md#examples) |
| Record optional ingredient and water facts | [Ingredients](v1.0.0/INGREDIENTS.md) · [Water targets](v1.0.0/WATER.md) |

### Validate a file

From the repository root, with Python 3 and the development dependencies installed:

```sh
python3 -m pip install -r requirements-dev.txt
python3 tools/validate_open_brew.py v1.0.0/open-brew-1-0-0.example.min.json
```

The reference validator checks both the schema and brewing-related constraints. A valid file is a portable recipe plan, not a measurement report, an equipment control program or a guarantee of a successful brew. Actual measurements belong in a separate brew report.

**Importing older recipes?** Earlier, incompatible drafts also carried the marker `1.0.0`. Use the exact released grouped contract (`info` and `process[]`), not the version number alone. See the [historical import policy](v1.0.0/README.md#historical-imports). The [fixed-phase documentation](https://github.com/Beer-Universe/open-brew/blob/b26df84a7edd4c4603cb81eb0d11e8423c81bf73/README.md) and [old API sketch](api/openapi-definition.yml) are archival. This is a format release, not a web service release.

## Brew together, build together

Missing a brewing step, have a format mapping to share, or found a confusing field? [Open an issue](https://github.com/Beer-Universe/open-brew/issues), fork this repository or send a pull request. Read [Contributing](CONTRIBUTING.md) for a few guidelines that keep recipes portable and existing files readable.

Open Brew is published under the [Beer-Ware License](LICENSE). Use it, adapt it, share it, and keep the license notice. If you ever meet René and think it was worth it, a beer is welcome. No obligation.

Cheers! 🍻
