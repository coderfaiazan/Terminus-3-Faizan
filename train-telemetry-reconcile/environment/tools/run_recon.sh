#!/bin/bash
set -eu
DIR="$(cd "$(dirname "$0")" && pwd)"
export PYTHONPATH="${PYTHONPATH:-$(dirname "$DIR")}"
exec python3 "$DIR/cli.py" "$@"
