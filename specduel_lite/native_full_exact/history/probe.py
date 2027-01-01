from show import *
def hits(i,pat,fp=r'.*\.py$',n=8):
 print('---',i)
 for f,s in sorted(fs(group[i]).items(), key=lambda pair:len(pair[0])):
  if not re.search(fp,f):continue
  matches=[(j,l.strip()[:100]) for j,l in enumerate(s.splitlines(),1) if re.search(pat,l,re.I)]
  if matches:print(f,' '.join(f'{j} {l}' for j,l in matches[:n]));n-=len(matches)
  if n<=0:return
