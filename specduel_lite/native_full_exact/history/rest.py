from index import *
rank=read(root/'index.json')
for i in X:
 if i in focus or not int(sys.argv[1])<=i<=int(sys.argv[2]):continue
 x=X[i];top=rank[str(i)]['top'];print(i,x['proof']['trigger_condition'][:83],(top[0][1].split('/')[-1]+':'+str(top[0][2])+' '+top[0][3][:39]) if top else '-')
