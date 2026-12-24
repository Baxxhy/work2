#!/usr/bin/env bash
set -euo pipefail
umask 077
r=$(cd "$(dirname "$0")" && pwd)
cd "$r/.."
state=${1:?gold or mutant}
subset=${2:-data/lite_set.tsv}
tag=${3:-triad-${state}-100}
case "$state" in gold|mutant) ;; *) exit 2;; esac
export PYTHONPATH="$r:$PWD/.bootstrap/FeatureBench:$PWD/SC-align:$PWD" HF_HOME="$PWD/.bootstrap/huggingface" PYTHONUNBUFFERED=1
export SPEC_INTERFACE_AUDIT="$r/$tag/audit" SPEC_INTERFACE_OUT="$r/$tag/output"
mkdir -p "$SPEC_INTERFACE_AUDIT"
exec .venv/bin/python "$r/run_triad.py" --spec-subset "$subset" --tag "$tag" --stage2-reference-state "$state" --max-agent-steps 80 --stages 1 2 3 4 5
