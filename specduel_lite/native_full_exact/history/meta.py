from snapshot import *
import pyarrow as pa
tt={}
for f in P('/root/Baxxhy/work2/benchmarks/SpecGuardBench/.bootstrap/huggingface/datasets/feature_bench').rglob('*.arrow'):
 for v in pa.ipc.open_stream(str(f)).read_all().to_pylist():
  if v['instance_id'] in images:tt[v['instance_id']]={k:v[k] for k in ['FAIL_TO_PASS','PASS_TO_PASS','base_commit']}
for i in tasks:
 a=tt[X[i]['instance_id']]; print(i,a['FAIL_TO_PASS'][:1],len(a['PASS_TO_PASS']))
(root/'meta.json').write_text(json.dumps(tt))
