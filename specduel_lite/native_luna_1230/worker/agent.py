"""Only the rendered public prompt and the offline testbed enter the native loop."""
from pathlib import Path


PYTHON = '/opt/miniconda3/envs/testbed/bin/python'
HERE = Path(__file__).resolve().parent
ENV = {'PYTHONHASHSEED':'0', 'MPLBACKEND':'Agg', 'OMP_NUM_THREADS':'1',
       'OPENBLAS_NUM_THREADS':'1', 'PYTHONPATH':'/testbed',
       'PATH':str(Path(PYTHON).parent)+':/opt/miniconda3/bin:/usr/local/bin:/usr/bin:/bin'}
