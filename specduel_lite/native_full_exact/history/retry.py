from audit import *
import inspect,replay
def retryjob(g,items):
 scope=vars(replay).copy()
 s=inspect.getsource(replay.runjob).replace('timeout 150','timeout 450').replace("f'{tag}.txt'","f'retry{tag}.txt'").replace('   test(tag,cmd)',"""   test(tag,cmd)
   if (root/'logs'/f'retry{tag}.txt').read_bytes().startswith(b'RC=124'):test(tag,cmd)""")
 exec(s,scope);scope['runjob'](g,items)
if __name__=='__main__':
 todo={}
 for i in X:
  a,b,cmd=mapping[i]
  if log(a)[0]==124 or log(b)[0]==124:
   todo.setdefault(group[i],{}).setdefault((a,cmd),[]).append(i)
 print(todo,flush=True)
 with cf.ThreadPoolExecutor(4) as pool:list(pool.map(lambda g:retryjob(g,[(a,ids,k) for (a,k),ids in todo[g].items()]),todo))
