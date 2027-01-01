# Contributing to Open Brew

Brewers know the recipes; developers know the tools. We need both. You do not need to be a programmer to help improve the format.

## What you can contribute

- Tell us which brewing step, ingredient detail or measurement point is hard to express.
- Share a **synthetic or explicitly shareable** example and show where Open Brew works or falls short. Leave out personal data, credentials and recipes you do not have permission to publish.
- Suggest and test a mapping to another recipe format. Be explicit about unsupported fields, units and measurement points; never silently invent missing data.
- Improve an explanation, translation, validation error or test.

The [format overview](README.md) and [technical specification](v1.0.0/README.md) are good starting points. Questions and reports are welcome through [GitHub Issues](https://github.com/Beer-Universe/open-brew/issues), in English or German.

## Sending a change

1. Check the existing issues. For anything that changes field meaning, compatibility or the schema, discuss the proposal first.
2. Fork the repository, create a small branch and make the change. Explain the problem and why your proposed change solves it. For specification changes, include an example of a document that gains or changes meaning.
3. Run the existing validation suite from the repository root:

   ```sh
   python3 -m pip install -r requirements-dev.txt
   bash tools/schema-validation.sh
   ```

4. Open a pull request. Describe which files changed and what you checked. Explain any compatibility limitations rather than claiming that a mapping or device is supported when it has not been tested.

## Keeping the format reliable

Open Brew 1.0.0 is a published stable contract. A change to the normative schema or field semantics requires a deliberate release/version decision and compatibility evidence; do not silently reinterpret files that have already been released. Keep valid examples and the reference validator aligned. Older files are recognised by their exact source contract, not by guessing from the version string.

This repository defines a recipe **format**. Equipment execution, actual measurements, recipe accounts and web APIs have different responsibilities. A native valid recipe is not proof of device compatibility. Keep discussions focused on the data contract and its exchange semantics.

The [Beer-Ware License, Revision 42](LICENSE) applies to this project; retain the license notice. Thanks for helping make recipes easier to share.
