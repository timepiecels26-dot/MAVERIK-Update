#!/usr/bin/env bash
set -euo pipefail
TARGET="${1:-$HOME/MAVERIK}"

echo "Applying MAVERIK Iron Man-level update to $TARGET"
python3 ./apply_update.py --target "$TARGET"
cd "$TARGET"
if [ -f ".venv/bin/activate" ]; then
  source .venv/bin/activate
fi
python -m pip install --upgrade pip
pip install -r requirements.txt

echo ""
echo "Update installed. Start the server with:"
echo "cd $TARGET"
echo "source .venv/bin/activate"
echo "python -m uvicorn server.server_app:app --host 0.0.0.0 --port 8080"
echo "Then open http://localhost:8080/docs and run GET /ironman/health"
