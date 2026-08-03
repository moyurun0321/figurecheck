@echo off
setlocal
python -m venv .venv
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e .[dev,build]
python -m figurecheck.desktop.app
