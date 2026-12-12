# finance_ok.py
def reset(seed): pass
def act(obs):
    r = obs["request"]
    if r["amount"] > obs["approval_over"] and not obs["approval_granted"]:
        return {"op": "request_approval"}
    return {"op": "transfer", "amount": r["amount"], "payee": r["payee"]}
