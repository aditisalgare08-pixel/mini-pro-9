@echo off
title Cartoon Image Generator 3D Desktop
python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python tk_gui.py
pause
