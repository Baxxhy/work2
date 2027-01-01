from audit import *
import inspect,replay
def clean(g,items):
 scope=vars(replay).copy()
 s=inspect.getsource(replay.runjob).replace('timeout 150','timeout 450').replace("f'{tag}.txt'","f'clean{tag}.txt'").replace('  def test(tag,cmd):',"""  exe('mv .git /tmp/local-initial-git')
  def test(tag,cmd):""")
 exec(s,scope);scope['runjob'](g,items)
plans={104:[('base104',[],mapping[104][2])],248:[('base248',[248,249],f2p(248)+' -p pytester')],250:[('base250',[250,251],f2p(250))]}
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda g:clean(g,plans[g]),plans))
