import hashlib,json,time

_store,TTL = {},300

def make_key(app_name, payload):
    raw = json.dumps([app_name, payload], sort_keys=True)
    return hashlib.sha256(raw.encode()).hexdigest()

def get(key):
    item = _store.get(key)
    if item and time.time() - item[0] < TTL:
        return item[1]

def put(key, value):
    _store[key] = (time.time(), value)