#!/bin/sh
# Database tests: a throwaway PostgreSQL on a random local port, seeded from the data files, then removed.
#   sh tests/db_tests.sh [test modules...]      (default: tests.test_datastore)
set -eu
cd "$(dirname "$0")/.."
PY=${PYTHON:-.venv/bin/python}
# macOS without Homebrew's libomp: XGBoost can use the copy scikit-learn ships (set here, as sh drops DYLD_*)
OMP="$PWD/.venv/lib/python3.12/site-packages/sklearn/.dylibs"
[ ! -d "$OMP" ] || export DYLD_LIBRARY_PATH="$OMP"
IMAGE=$(sed -n 's/^ *image: *\(postgres:.*\)$/\1/p' compose.yaml)
export PGPASSWORD="test-$$" APP_DB_PASSWORD="app-$$"
ID=$(docker run -d -e POSTGRES_PASSWORD="$PGPASSWORD" -e POSTGRES_USER=carevolve_owner \
     -e POSTGRES_DB=carevolve -p 127.0.0.1::5432 "$IMAGE")
trap 'docker rm -f "$ID" >/dev/null' EXIT
export PGHOST=127.0.0.1 PGDATABASE=carevolve PGUSER=carevolve_owner
export PGPORT=$(docker port "$ID" 5432/tcp | head -1 | sed 's/.*://')
# wait for the real server (the image's first start listens on a socket only)
n=0
until docker exec "$ID" pg_isready -q -h 127.0.0.1 -U carevolve_owner -d carevolve 2>/dev/null; do
    n=$((n + 1))
    if [ "$n" -ge 60 ]; then echo "PostgreSQL did not start:" >&2; docker logs "$ID" >&2 || true; exit 1; fi
    sleep 1
done
$PY -m carevolve.data.seed
$PY -m carevolve.data.seed                       # a second run must change nothing
export PGUSER=carevolve_app PGPASSWORD="$APP_DB_PASSWORD" CAREVOLVE_TEST_DB=1
[ $# -gt 0 ] || set -- tests.test_datastore
$PY -m unittest "$@"
