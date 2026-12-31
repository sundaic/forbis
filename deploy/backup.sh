#!/usr/bin/env bash
# Daily (cron): consistent database snapshot plus uploads, encrypted with a public key whose
# private half is NOT on this server.  Usage: AGE_RECIPIENT=age1... deploy/backup.sh <out-dir>
set -euo pipefail
cd "$(dirname "$0")"

out=${1:?usage: backup.sh <out-dir>}
: "${AGE_RECIPIENT:?set AGE_RECIPIENT}"
command -v age >/dev/null || { echo "age is not installed" >&2; exit 1; }
mkdir -p "$out"
stamp=$(date +%Y%m%d-%H%M)
compose() { IMAGE_TAG=$(cat .deployed) docker compose --env-file .env.compose -f compose.yml "$@"; }

compose exec -T api python - <<'PY'
import sqlite3

with sqlite3.connect("/data/forbis.db") as live, sqlite3.connect("/data/snapshot.db") as copy:
    live.backup(copy)
    assert copy.execute("PRAGMA integrity_check").fetchone() == ("ok",)
PY
compose exec -T api tar -C /data -cf - snapshot.db media private | age -r "$AGE_RECIPIENT" > "$out/forbis-$stamp.tar.age"
compose exec -T api rm /data/snapshot.db
find "$out" -name 'forbis-*.tar.age' -mtime +30 -delete
echo "$out/forbis-$stamp.tar.age"
