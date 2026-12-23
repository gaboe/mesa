# rcmp.py DIR_BASE PREFIX_BASE DIR_NEW PREFIX_NEW : per-case comparison of random logs
import glob,os,re,sys
from collections import Counter
def load(d,p):
    r={}
    for f in glob.glob(f"{d}/{p}-*.log"):
        m=re.match(re.escape(p)+r"-(g\w+)-(\d+)-(\d+)-\d+\.log$",os.path.basename(f))
        if not m: continue
        for l in open(f,errors="replace"):
            w=l.rstrip("\n").split("\t")
            r[(m[1],m[2],m[3],w[0])]=(w[1].split(" ")[0],w[1],w[2] if len(w)>2 else "")
    return r
a=load(*sys.argv[1:3]); b=load(*sys.argv[3:5])
tot={}
for k in sorted(set(a)|set(b)):
    c=tot.setdefault(k[:2],Counter())
    x=a.get(k,("MISSING",))[0]; y=b.get(k,("MISSING",))[0]; c[f"{x}->{y}"]+=1
    if (x=="OK" and y!="OK") or y in ("CRASH","DIED","MISSING"): print("BAD" if x!="MISSING" else "CRASH-NOBASE",*k,"|",x,"->",*b.get(k,("MISSING",))[1:])
for k,c in sorted(tot.items()): print(*k,sum(c.values()),dict(c))
