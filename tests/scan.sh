#!/bin/sh
# Security scans. A new high or critical flaw, code finding or secret fails. Needs Docker, and the images built (docker compose build).
#   sh tests/scan.sh
# Accepted findings: flaws with no fixed release (--ignore-unfixed: they fail again once a fix exists) and the
# placeholder and test passwords listed by fingerprint in .betterleaksignore.
# No scanner gets the Docker socket, and none sees .env: they read a copy of the files git would commit.
# The semgrep rule packs are downloaded on each run, so a rule change can fail a run with no code change.
set -eu
cd "$(dirname "$0")/.."

TRIVY=ghcr.io/aquasecurity/trivy:0.77.0@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36
SEMGREP=semgrep/semgrep:1.190.0@sha256:7addb2e70ff1a67e571b3b5ace219c6148b3cb0ba533008a6e1cf5d6ef164402
LEAKS=ghcr.io/betterleaks/betterleaks:v2.0.3@sha256:71cbc4c4a4e5778ee99f178c0ddd1cfd5c7df2619c95b159fe3514e0dab27cf3

T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/src" "$T/locks/all" "$T/locks/app" "$T/images" "$T/cache"
git ls-files -co --exclude-standard -z -- carevolve app db Dockerfile compose.yaml | xargs -0 tar -cf - | tar -xf - -C "$T/src"
cp requirements.lock "$T/locks/all/requirements.txt"          # trivy knows these files by this name
cp requirements-app.lock "$T/locks/app/requirements.txt"

# as the caller, not root: on Linux, root's files in $T could not be removed and the script would fail
trivy() { docker run --rm --user "$(id -u):$(id -g)" -e HOME=/scan/cache -v "$T:/scan" "$TRIVY" "$@" \
              --cache-dir /scan/cache --quiet --exit-code 1; }
GATE="--scanners vuln --severity HIGH,CRITICAL --ignore-unfixed"

echo "== Python packages";  trivy fs $GATE /scan/locks
for name in app seed; do
    echo "== image: $name"
    docker save "carevolve-$name" -o "$T/images/$name.tar"
    trivy image $GATE --input "/scan/images/$name.tar"
done
echo "== Dockerfile";  trivy config --severity HIGH,CRITICAL /scan/src
echo "== code";        docker run --rm -v "$T/src:/src:ro" -w /src "$SEMGREP" \
                           semgrep scan --error --quiet --metrics=off --config p/python --config p/javascript .
echo "== secrets";     docker run --rm --network none -v "$PWD:/src:ro" -w /src \
                           -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/src "$LEAKS" \
                           git /src --redact --ignore-file /src/.betterleaksignore
echo "no new findings"
