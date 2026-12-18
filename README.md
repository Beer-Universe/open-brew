# Open Brew

**Open Brew 1.0.0 is a working draft.** It is an open, portable JSON format for brewing recipes, not a released compatibility promise, a recipe platform API, a batch log, or a set of commands for brewing equipment.

- [1.0 recipe contract](v1.0.0/README.md)
- [Machine-readable schema](v1.0.0/open-brew-1-0-0.schema.json)
- Examples: [simple recipe](v1.0.0/open-brew-1-0-0.example.min.json), [first wort and whirlpool](v1.0.0/open-brew-1-0-0.example.json), [staged fermentation](v1.0.0/open-brew-1-0-0.staged-fermentation.json)
- The older OpenAPI document in `api/` is a historical platform proposal, not the current recipe schema. No live endpoint is implied.
- [Earlier 1.0 draft and glossary](https://github.com/Beer-Universe/open-brew/tree/b26df84a7edd4c4603cb81eb0d11e8423c81bf73) remain available as historical reference.

## Validate locally

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements-dev.txt
bash tools/schema-validation.sh
python3 tools/validate_open_brew.py path/to/recipe.json
```

The CLI reports errors with JSON Pointer paths. The original Beerware license remains unchanged.
