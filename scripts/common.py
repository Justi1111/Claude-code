"""Shared helpers: cached polite HTTP, paths."""
import os, time, json, subprocess, hashlib
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW=os.environ.get('OWC_RAW','/tmp/claude-0/-home-user-Claude-code/b828cefb-9740-51cf-9b46-8643aa3bccaa/scratchpad/raw')
DATA=os.path.join(ROOT,'data')
_last=[0.0]
def get(url, key, json_accept=False, retries=3):
    """Return text of url, cached at RAW/key. Rate-limited to <=1 req/s. Returns None on failure (cached as .fail)."""
    p=os.path.join(RAW,key); os.makedirs(os.path.dirname(p),exist_ok=True)
    if os.path.exists(p): return open(p,encoding='utf-8').read()
    if os.path.exists(p+'.fail'): return None
    for i in range(retries):
        w=1.05-(time.time()-_last[0]); 
        if w>0: time.sleep(w)
        _last[0]=time.time()
        cmd=['curl','-s','-L','--max-time','60','-o','-','-w','\n%{http_code}']
        if json_accept: cmd+=['-H','Accept: application/json']
        r=subprocess.run(cmd+[url],capture_output=True)
        body,_,code=r.stdout.rpartition(b'\n'); code=code.decode().strip()
        if code=='200':
            open(p,'wb').write(body); return body.decode('utf-8')
        if code in('404','403','401','410'): break
        time.sleep(2*(i+1))
    open(p+'.fail','w').write(code if 'code' in dir() else 'err'); return None
def wd(rel):
    p=os.path.join(DATA,rel); os.makedirs(os.path.dirname(p),exist_ok=True); return p
