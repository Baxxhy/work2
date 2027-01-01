#!/usr/bin/env bash
# Run inside specduel_lite/oh_contrast_lite200 after inspection of both smoke batches.
set -euo pipefail
: "${RITE_DIR:?set the repository-relative repaired batch directory}"
test -s "../../$RITE_DIR/smoke/summary.csv"
python -B -m unittest test_rite test_protocol test_rite_integration
python -B rite_filter_check.py "../../$RITE_DIR/smoke"
python -B - <<'PY'
from rite_run import ROOT,lock,save,read,os
p=ROOT.parents[1]/os.environ['RITE_DIR']
audit=read(p/'smoke/audit.json')
assert len(audit)==20 and all(a['contract'] and not a['exception'] for a in audit.values())
assert any(a['decisions'] for k,a in audit.items() if k.startswith('C'))
assert any(w['counts']['allowed_witnesses']+w['counts']['forbidden_witnesses']
           for w in read(p/'filter_replay.json').values())
save(p/'freeze.json',lock(),True)
PY
