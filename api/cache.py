# api/cache.py
import redis
import json

# Connect to Redis
r = redis.Redis(host="localhost", port=6379, decode_responses=True)

def get_cached(text: str):
    cached = r.get(text)
    if cached:
        return json.loads(cached)
    return None

def set_cache(text: str, result: dict, ttl: int = 3600):
    r.setex(text, ttl, json.dumps(result))