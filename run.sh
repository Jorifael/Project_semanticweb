#!/usr/bin/env bash
# Jalankan TransManado di Linux/macOS
set -e
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/build_ontology.py
python app.py
