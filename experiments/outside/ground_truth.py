"""Runs one answer on all inputs of HumanEval+ and compares with the official answer. Reads JSON, writes the failing inputs.

claim-check is not involved. Same comparison as evalplus: equal, or close for decimals."""
import json,sys,resource,copy,math,io,contextlib,ast
resource.setrlimit(resource.RLIMIT_CPU,(12,12)); resource.setrlimit(resource.RLIMIT_AS,(3<<30,3<<30))
sys.setrecursionlimit(5000)
sys.set_int_max_str_digits(0)
d=json.load(sys.stdin)
def fl(x): return isinstance(x,float) or (isinstance(x,(list,tuple)) and len(x)>0 and all(isinstance(i,float) for i in x))
def close(a,b,t):
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)): return len(a)==len(b) and all(close(x,y,t) for x,y in zip(a,b))
    try: return abs(a-b)<=t+1e-7*abs(b)
    except Exception: return False
def load(src):
    g={"__name__":"m"}
    with contextlib.redirect_stdout(io.StringIO()): exec(src,g)
    return g[d["ep"]]
import signal
def H(*a): raise TimeoutError()
signal.signal(signal.SIGALRM,H)
def run(f,i,t):
    signal.setitimer(signal.ITIMER_REAL,t)
    try:
        with contextlib.redirect_stdout(io.StringIO()): return ("v",f(*copy.deepcopy(i)))
    except BaseException as e: return ("e",type(e).__name__)
    finally: signal.setitimer(signal.ITIMER_REAL,0)
real=sys.stdout
ref=load(d["ref"]); exp={k:[run(ref,i,4) for i in d[k]] for k in("base","plus")}
def ok(o,e,atol):
    if e[0]!="v": return True
    if o[0]!="v": return False
    a,b=o[1],e[1]
    try:
        if bool(a==b): return True
    except Exception: pass
    t=atol or (1e-6 if fl(b) else 0)
    return bool(t and close(a,b,t))
out=[]
try: f=load(d["cand"])
except BaseException as e: f=None
res={}
for k in("base","plus"):
    bad=[]
    if f is None: res[k]="noload"; continue
    for n,(i,e) in enumerate(zip(d[k],exp[k])):
        if not ok(run(f,i,1.5),e,d["atol"]):
            bad.append(n)
            if len(bad)>=3: break
    res[k]=bad
real.write(json.dumps(res))
