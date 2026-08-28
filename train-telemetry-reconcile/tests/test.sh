#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier
chown root:root /logs/verifier
chmod 700 /logs/verifier
# Seal answer-key material from the dropped-privilege agent process (pytest stays root).
chmod 700 /tests

if [ "$PWD" = "/" ]; then
    echo "Error: No working directory set. Please set a WORKDIR in your Dockerfile before running this script."
    echo 0 > /logs/verifier/reward.txt
    chmod 755 /logs/verifier
    chmod 644 /logs/verifier/reward.txt
    exit 0
fi

# pytest and pytest-json-ctrf are pre-installed in tests/Dockerfile.
python -m pytest --ctrf /logs/verifier/ctrf.json /tests/test_outputs.py -rA
rc=$?

if [ "$rc" -eq 0 ]; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi

chmod 755 /logs/verifier
chmod 644 /logs/verifier/reward.txt
if [ -f /logs/verifier/ctrf.json ]; then
  chmod 644 /logs/verifier/ctrf.json
fi
