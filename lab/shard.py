#!/usr/bin/env python3
# shard.py CHIP SAMPLES SEED FIRST LAST: random cases, restarted past a crash
import os,re,subprocess,sys,resource; resource.setrlimit(resource.RLIMIT_CORE,(0,0))
R=os.environ["LAB"]
chip,s,seed,a,b=sys.argv[1:6]; a=int(a); b=int(b)
env=dict(os.environ,ASAHI_SHIM_CHIP=chip,MESA_SHADER_CACHE_DISABLE="true",VK_DRIVER_FILES=os.environ["ICD"],
 VK_LOADER_LAYERS_DISABLE="~implicit~",LD_PRELOAD=os.environ["SHIM"],TMPDIR=f"{R}/t",AGX_MESA_DEBUG="refuse")
res={}; i=a
while i<b:
    try:
        p=subprocess.run([f"{R}/adv",s,seed,str(i),str(b)],env=env,capture_output=True,timeout=400); so,err,rc=p.stdout,p.stderr,p.returncode
    except subprocess.TimeoutExpired as e: so,err,rc=e.stdout or b"",e.stderr or b"","timeout"
    so=so.decode(errors="replace"); err=err.decode(errors="replace"); cur=None
    for l in so.splitlines():
        if l.startswith("BEGIN "): cur=l[6:]; res[cur]=["DIED",""]
        elif cur and l.split(" ")[0] in ("OK","REFUSED"): res[cur][0]=l
    c=None; why={}
    for l in err.splitlines():
        if l.startswith("CASE "): c=l[5:]; why[c]=[]
        elif c and re.search(r"refus|declin|legal placement|ssert|invalid|valid",l): why[c].append(l.strip()[:220])
    for c,v in why.items():
        if c in res and v: res[c][1]=" | ".join(dict.fromkeys(v))[:700]
    if rc==0: break
    if cur is None: print("no start",chip,rc,err[-300:]); break
    n=max(int(c.split()[0]) for c in res)
    res[cur][0]=f"CRASH rc={rc} "+(err.strip().splitlines()[-1][:200] if err.strip() else ""); i=n+1
with open(f"{R}/out/{os.environ['VARIANT']}-{chip}-{s}-{seed}-{a}.log","w") as o:
    for c,(r,y) in res.items(): o.write(f"{c}\t{r}\t{y}\n")
