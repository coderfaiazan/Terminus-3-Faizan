#!/bin/bash
set -euo pipefail

if [ "$#" -ne 2 ] || [ "$1" != "--shift" ] || [ "$2" != "all" ]; then
    echo "usage: /app/environment/tools/run_pad.sh --shift all" >&2
    exit 2
fi

export PAD_ROOT="${PAD_ROOT:-/app/environment}"
export PYTHONPATH="${PAD_ROOT}:${PYTHONPATH:-}"
python3 "${PAD_ROOT}/tools/cli.py" --shift all
