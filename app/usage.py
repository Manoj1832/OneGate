import sqlite3
from litellm import completion_cost

def log(app_name, res, ms):
    try:
        cost = completion_cost(completion_response=res)
    except Exception:
        cost = None # price unknown for this model
    with sqlite3.connect("usage.db") as db:
        db.execute("CREATE TABLE IF NOT EXISTS usage("
        "ts DEFAULT CURRENT_TIMESTAMP, app, model,"
        "tokens_in, tokens_out, cost, ms)")
        db.execute("INSERT INTO usage(app,model,tokens_in,tokens_out,cost,ms)"
        " VALUES(?,?,?,?,?,?)",
        (app_name, res.model, res.usage.prompt_tokens,
        res.usage.completion_tokens, cost, ms))