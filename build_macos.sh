#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install -e ".[build]"
python -m PyInstaller \
  --noconfirm \
  --clean \
  --onedir \
  --windowed \
  --name FigureCheck \
  --paths src \
  --add-data "src/figurecheck/ml/models:figurecheck/ml/models" \
  src/figurecheck/desktop/app.py

echo "Built macOS app at dist/FigureCheck.app"
