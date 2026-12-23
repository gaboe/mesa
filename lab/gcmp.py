import sys,re
def load(p):
    d={}
    for l in open(p):
        w=l.split(); d[tuple(w[:8])]=(w[9]," ".join(w[10:]))
    return d
a,b=load(sys.argv[1]),load(sys.argv[2])
from collections import Counter
c=Counter()
for k in sorted(a):
    if k not in b: print("missing",k); continue
    c[(a[k][0],b[k][0])]+=1
    if (a[k][0]=="OK" and b[k][0]!="OK") or b[k][0].startswith("CRASH"): print(*k,a[k][0],"->",*b[k])
print(c)
