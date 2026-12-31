#!/usr/bin/env bash
# Usage: deploy/deploy.sh <git-sha>
# Snapshot, migrate, switch image, wait for readiness, roll back on failure.
# A migration that rebuilds a table or drops a column needs maintenance mode and a stopped api first.
set -euo pipefail
cd "$(dirname "$0")"

new=${1:?usage: deploy.sh <git-sha>}
previous=$(cat .deployed 2>/dev/null || true)
export IMAGE_TAG=$new
compose() { docker compose --env-file .env.compose -f compose.yml "$@"; }

compose build api
compose stop jobs

# Online copy of the live database, kept 7 days.
compose run --rm --no-deps api python - "$new" <<'PY'
import pathlib, sqlite3, sys, time

folder = pathlib.Path("/data/backups")
folder.mkdir(exist_ok=True)
source = pathlib.Path("/data/forbis.db")
if source.exists():
    target = folder / f"pre-{sys.argv[1]}.db"
    with sqlite3.connect(source) as live, sqlite3.connect(target) as copy:
        live.backup(copy)
        assert copy.execute("PRAGMA integrity_check").fetchone() == ("ok",)
for old in folder.glob("pre-*.db"):
    if time.time() - old.stat().st_mtime > 7 * 86400:
        old.unlink()
PY

compose run --rm --no-deps api alembic upgrade head
compose up -d api jobs caddy litestream

for _ in $(seq 30); do
  if compose exec -T api python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/readyz', timeout=3)" 2>/dev/null; then
    echo "$new" > .deployed
    echo "deployed $new"
    exit 0
  fi
  sleep 2
done

echo "readyz failed" >&2
if [[ -n $previous ]]; then
  echo "rolling back to $previous (schema changes must be additive; otherwise restore the snapshot)" >&2
  IMAGE_TAG=$previous compose up -d api jobs
fi
exit 1
