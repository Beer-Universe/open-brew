#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m unittest discover -s tools -p 'test_open_brew*.py' -v
python3 tools/validate_open_brew.py v1.0.0/*example*.json v1.0.0/*staged-fermentation.json
python3 tools/validate_open_brew.py v1.0.0/rc.2/*example.json
