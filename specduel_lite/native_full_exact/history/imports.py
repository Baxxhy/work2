from replay import *
import inspect,replay
imports={16:'from astropy.cosmology._src.funcs.comparison import cosmology_equal, _cosmology_not_equal, _parse_formats',74:'from mlflow.metrics.genai.genai_metric import make_genai_metric, make_genai_metric_from_prompt, _extract_score_and_justification, _format_args_string',94:'from mlflow.store.artifact.artifact_repo import _retry_with_new_creds',253:'from sklearn.datasets._arff_parser import load_arff_from_gzip_file, _post_process_frame',276:'from sphinx.cmd.make_mode import run_make_mode\nfrom sphinx.cmd.build import get_parser',284:'from sympy.polys.puiseux import puiseux_ring, PuiseuxPoly',288:'from sympy.testing.runtests_pytest import make_absolute_path, update_args_with_paths'}
def fixjob(g):
 scope=vars(replay).copy()
 s=inspect.getsource(runjob).replace('timeout 150','timeout 330').replace("f'{tag}.txt'","f'import{tag}.txt'")
 if g in [74,94]:
  s=s.replace("'/testbed',cid","'/root/my_repo',cid").replace('PYTHONPATH=/testbed:/testbed/src:/testbed/lib','PYTHONPATH=/root/my_repo').replace('cp -rp /root/my_repo/* /testbed/; git init -q','git init -q')
 scope['imports']=imports
 s=s.replace('  def test(tag,cmd):',"""  exe('printf "\\n%s\\n" '+shlex.quote(imports[g])+' >> '+shlex.quote(f2p(g)))
  def test(tag,cmd):""")
 exec(s,scope)
 cmd=f2p(g)+{74:" -k 'format_args_string or extract_score_and_justification or metric_details or metric_metadata or genai_metrics_callable or log_make_genai'",94:" -k retry"}.get(g,"")
 ids=[i for i in X if group[i]==g and i not in [16,17,18,94,95]]
 scope['runjob'](g,[('base'+str(g),ids,cmd)])
if __name__=='__main__':
 with cf.ThreadPoolExecutor(4) as pool:list(pool.map(fixjob,imports))
