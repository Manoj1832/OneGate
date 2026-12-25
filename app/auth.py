import os,secrets,time
from collections import defaultdict,deque
from fastapi import Header,HTTPException

KEYS = dict(p.split(":",1) for p in os.environ["API_KEYS"].split(","))
HITS = defaultdict(deque)
LIMIT = 30 

def require_app(x_api_key : str = Header("")) -> str:
    for app_name, key in KEYS.items():
        if secrets.compare_digest(x_api_key.encode(), key.encode()):
            break
    else:
        raise HTTPException(401, "Invalid API Key")
    
    q, now = HITS[app_name], time.time()
    while q and now - q[0] > 60:
        q.popleft()
    q.append(now)
    if len(q) > LIMIT:
        raise HTTPException(429, "Rate limit exceeded")
    return app_name