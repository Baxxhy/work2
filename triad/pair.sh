#!/usr/bin/env bash
# One independent official pipeline per state. Runs detached under tmux.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
r=$PWD
export DOCKER_HOST=unix:///run/mutate-docker.sock
unset DOCKER_CONTEXT
exec 9> "$r/pair.lock"
flock -n 9
test ! -e gold.exit && test ! -e mutant.exit || exit 2
test ! -d triad-gold-100 && test ! -d triad-mutant-100 || exit 2
../.venv/bin/python -B preflight.py > verified_inputs.json
date -u +%FT%TZ > started.utc
function launch_condition() {
    local state=$1 rc=0
    bash launch.sh "$state" > "$state.log" 2>&1 || rc=$?
    printf '%s\n' "$rc" > "$state.exit"
    return "$rc"
}
launch_condition gold &
g=$!
launch_condition mutant &
m=$!
printf 'gold %d\nmutant %d\n' "$g" "$m" > workers
rc=0
wait "$g" || rc=1
wait "$m" || rc=1
date -u +%FT%TZ > ended.utc
exit "$rc"
