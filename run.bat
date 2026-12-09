@echo off
REM Jalankan TransManado di Windows
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate
pip install -r requirements.txt
python scripts\build_ontology.py
python app.py
