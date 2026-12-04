#!/bin/bash
set -eu
cd -- "$(dirname -- "$0")"
if /usr/sbin/lsof -nP -iTCP:8501 -sTCP:LISTEN >/dev/null 2>&1; then
  echo "A local app is already running on port 8501. Opening it in your browser."
  open 'http://127.0.0.1:8501/'
  exit 0
fi
if [ ! -x .venv/bin/python ]; then
  echo "Signal needs its Python environment. Follow Install and run in README.md first."
  read -r -p 'Press Return to close. '
  exit 1
fi
.venv/bin/python -m streamlit run app.py --server.address=127.0.0.1 --server.port=8501
