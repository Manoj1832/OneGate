import time
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field
from .config import router
from .auth import require_app
from . import cache, usage

app = FastAPI()

class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=8000)

@app.post("/chat")
async def chat(body: ChatIn, app_name: str = Depends(require_app)):
    key = cache.make_key(app_name, body.model_dump())
    if hit := cache.get(key):
        return {**hit, "cached": True}
    start = time.perf_counter()
    try:
        res = await router.acompletion(
            model="chat",
            messages=[{"role": "user", "content": body.message}],
            max_tokens=1000,
        )

    except Exception:
        raise HTTPException(502, "All providers failed")
    usage.log(app_name, res, int((time.perf_counter() - start) * 1000))
    out = {"answer": res.choices[0].message.content, "model": res.model}
    cache.put(key, out)
    return {**out, "cached": False}