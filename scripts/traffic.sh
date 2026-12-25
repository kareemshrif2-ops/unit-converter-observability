#!/usr/bin/env bash
# Send normal requests plus some client and server errors for about 2 minutes.
BASE_URL="${1:-http://localhost:8000}"
for i in $(seq 1 120); do
  curl -s -o /dev/null "$BASE_URL/convert?value=$i&from=km&to=mile"
  curl -s -o /dev/null "$BASE_URL/units"
  if (( i % 5 == 0 )); then curl -s -o /dev/null "$BASE_URL/convert?value=1&from=km&to=kg"; fi
  if (( i % 4 == 0 )); then curl -s -o /dev/null "$BASE_URL/simulate-error"; fi
  sleep 1
done
echo "Traffic finished"
