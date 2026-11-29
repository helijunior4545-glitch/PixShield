"""Bounded loopback-only HTTP benchmark against the disposable CI server."""
import json
import math
import time
from concurrent.futures import ThreadPoolExecutor
from urllib.request import Request, urlopen
from urllib.error import HTTPError

BASE="http://127.0.0.1:8000"
def request(path,token=None):
    start=time.perf_counter()
    headers={"Content-Type":"application/json","Authorization":"Bearer "+token} if token else {}
    req=Request(BASE+path,data=b'{"message":"Synthetic benchmark"}' if token else None,headers=headers)
    try:
        with urlopen(req,timeout=15) as response:
            status=response.status
            response.read()
    except HTTPError as exc:
        status=exc.code
        exc.close()
    return status,(time.perf_counter()-start)*1000

def batch(name,items,workers):
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results=list(pool.map(lambda args:request(*args),items))
    elapsed=time.perf_counter()-start
    durations=sorted(ms for _,ms in results)
    counts={str(code):sum(s==code for s,_ in results) for code in set(s for s,_ in results)}
    report={"scenario":name,"requests":len(items),"concurrency":workers,"status_counts":counts,"requests_per_second":round(len(items)/elapsed,2),"p50_ms":round(durations[math.ceil(len(items)*.5)-1],2),"p95_ms":round(durations[math.ceil(len(items)*.95)-1],2),"p99_ms":round(durations[math.ceil(len(items)*.99)-1],2),"max_ms":round(durations[-1],2)}
    print("LOAD_RESULT "+json.dumps(report),flush=True)
    return counts

if __name__=="__main__":
    import os
    os.environ.setdefault("DJANGO_SETTINGS_MODULE","pixshield.settings")
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    import django
    django.setup()
    from pixshield.models import Organization,IntegrationKey
    from pixshield.integration import digest
    import secrets
    org=Organization.objects.create(name="CI synthetic load")
    try:
        tokens=["ps_"+secrets.token_urlsafe(32) for _ in range(6)]
        for token in tokens:
            IntegrationKey.objects.create(organization=org,label="CI load",digest=digest(token))
        assert batch("readiness",[("/health/ready/",None)]*100,8)=={"200":100}
        assert batch("analysis",[("/api/v1/analyze/",token) for token in tokens for _ in range(40)],12)=={"200":240}
        assert batch("quota",[("/api/v1/analyze/",tokens[0])]*30,8)=={"200":20,"429":10}
    finally:
        org.delete()
