#!/usr/bin/env bash
# Smoke test for both solutions (stretch goal). Base URL as the argument:
#   ./smoke.sh http://127.0.0.1:5320    # Flask
#   ./smoke.sh http://127.0.0.1:5321    # FastAPI
# Needs only curl and Python (course venv); jq is used if it is installed.
set -euo pipefail
BASE=${1:-http://127.0.0.1:5321}
PY=$(command -v python || command -v python3)

# json <expression>: reads JSON from stdin, prints data<expression> (e.g. '["id"]', 'len')
json() {
    if [ "$1" = len ]; then
        "$PY" -c 'import json, sys; print(len(json.load(sys.stdin)))'
    else
        "$PY" -c "import json, sys; v = json.load(sys.stdin)$1; print(json.dumps(v))"
    fi
}

fail() { echo "FAIL: $*"; exit 1; }

# Unique titles so the script still holds on a second run
RUN="$(date +%s)-$$"

# 1. Create two todos (-f: HTTP errors abort)
ID1=$(curl -sf -X POST "$BASE/todos" -H 'content-type: application/json' \
    -d "{\"title\": \"Buy milk $RUN\", \"priority\": 3}" | json '["id"]')
ID2=$(curl -sf -X POST "$BASE/todos" -H 'content-type: application/json' \
    -d "{\"title\": \"Meet at the café $RUN\", \"priority\": 2}" | json '["id"]')
echo "created: $ID1, $ID2"

# 2. Fetch the list and check the count
if command -v jq >/dev/null; then
    COUNT=$(curl -sf "$BASE/todos" | jq 'length')
else
    COUNT=$(curl -sf "$BASE/todos" | json len)
fi
[ "$COUNT" -ge 2 ] || fail "expected >= 2 todos, got $COUNT"

# Search filter, case-insensitive
Q_COUNT=$(curl -sf --get "$BASE/todos" --data-urlencode "q=BUY MILK $RUN" | json len)
[ "$Q_COUNT" -eq 1 ] || fail "q=BUY MILK… should return 1 match, got $Q_COUNT"

# Teaching moment, not an assertion: SQLite only folds ASCII
ACCENT=$(curl -sf --get "$BASE/todos" --data-urlencode "q=CAFÉ $RUN" | json len)
echo "q=CAFÉ finds $ACCENT todo(s) (SQLite: upper/lower case for ASCII only)"

# 3. Bulk done
UPDATED=$(curl -sf -X POST "$BASE/todos/bulk-done" -H 'content-type: application/json' \
    -d "{\"ids\": [$ID1, $ID2]}" | json '["updated"]')
[ "$UPDATED" -eq 2 ] || fail "expected updated=2, got $UPDATED"

# 4. Both are done
DONE1=$(curl -sf "$BASE/todos/$ID1" | json '["done"]')
DONE2=$(curl -sf "$BASE/todos/$ID2" | json '["done"]')
[ "$DONE1" = true ] && [ "$DONE2" = true ] || fail "expected done=true for $ID1 and $ID2"

# Unknown ID → 404
CODE=$(curl -s -o /dev/null -w '%{http_code}' "$BASE/todos/999999999")
[ "$CODE" = 404 ] || fail "GET /todos/999999999 should be 404, was $CODE"

echo "Smoke test OK ($BASE)"
