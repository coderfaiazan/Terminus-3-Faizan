#!/bin/bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ -f "$DIR/patch.py" ]; then
  python3 "$DIR/patch.py"
elif [ -f /oracle/patch.py ]; then
  python3 /oracle/patch.py
else
  python3 /solution/patch.py
fi
chmod +x /app/environment/tools/run_pad.sh
/app/environment/tools/run_pad.sh --shift all
