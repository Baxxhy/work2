from show import *
from replay import runjob,f2p
import difflib
def generate(i):
 g=group[i];f='tests/project/test_config.py' if i==219 else f2p(i);b=fs(g)[f];l=b.splitlines(True)
 if i==53:l[144]=l[144].replace('resolve_backend','resolve_gui_or_backend')
 if i==112:l[2148]=l[2148].replace('legend=False','legend=False, label="layer"')
 if i==164:l[136]=l[136].replace('dtype="int64"','dtype=ArrowDtype(pa.int64())')
 if i==167:
  l[112],l[113]=l[113],l[112]
  l[122:128]=l[123:128]+[l[122]]
 if i==168:l[102]=l[102].replace('[-100, 42, 123]','[42, -100, 123]')
 if i==219:l[361],l[362]=l[362],l[361]
 if i==265:
  for j in [27,29]:l[j]=l[j].replace('20.0','1.0')
 a=''.join(l);assert a!=b
 patch=''.join(difflib.unified_diff(b.splitlines(True),l,'a/'+f,'b/'+f))
 (root/f'adapted/{i}.patch').write_text(patch)
 return patch
def adapted(g,items):
 import inspect,replay
 scope=vars(replay).copy();scope['generate']=generate
 source=inspect.getsource(runjob).replace("f'{tag}.txt'","f'adapt{tag}.txt'").replace('timeout 150','timeout 360')
 source=source.replace('   test(tag,cmd)',"""   if g==53:test('warm',cmd)
   diff=generate(ids[0]).encode()
   exe('git apply -',diff)
   test(tag,cmd)""").replace("    finally:exe('git apply --whitespace=nowarn -R -',p)","    finally:exe('git apply --whitespace=nowarn -R -',p)\n   exe('git apply -R -',diff)")
 exec(source,scope);scope['runjob'](g,items)
cases={53:'load_entry_points_only_if_needed',112:'suppression_in_add_method',164:'struct_accessor_api_for_invalid',167:'struct_accessor_explode',168:'struct_accessor_explode',219:'test_matrix_simple_no_python',265:'prediction_error_display_raise_error'}
if __name__=='__main__':
 (root/'adapted').mkdir(exist_ok=True)
 groups={}
 for i,test in cases.items():
  patch=generate(i);print(i,patch[:48]);g=group[i];f='tests/project/test_config.py' if i==219 else f2p(i)
  groups.setdefault(g,[]).append(('base'+str(i),[i],f+' -k '+test))
 with cf.ThreadPoolExecutor(4) as pool:list(pool.map(lambda g:adapted(g,groups[g]),groups))
