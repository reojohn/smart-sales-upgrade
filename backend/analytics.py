"""Read-only reporting from one revision. Monetary aggregates use integer cents."""
from collections import defaultdict
from datetime import datetime, timezone
from . import ledger
from .storage import InputError
from .forecasting import forecast, MODELS, product_forecasts

def aggregate(rows, key):
    groups={}
    for t in rows:
        k=key(t)
        g=groups.setdefault(k, {"units":0,"revenue_cents":0,"transactions":0,
                                "profit_cents":None,"known_cost_revenue_cents":0,"unknown_cost_transactions":0})
        g["units"]+=t["quantity"]; g["revenue_cents"]+=t["revenue_cents"]; g["transactions"]+=1
        if t["profit_cents"] is None: g["unknown_cost_transactions"]+=1
        else:
            g["profit_cents"]=(g["profit_cents"] or 0)+t["profit_cents"]
            g["known_cost_revenue_cents"]+=t["revenue_cents"]
    return groups

def report_snapshot(state,start=None,end=None,horizon=1,scope="business"):
    if start: ledger.day(start)
    if end: ledger.day(end)
    if start and end and start>end: raise InputError("Start date must not follow end date.")
    if horizon not in (1,3,6): raise InputError("Horizon must be 1, 3, or 6.")
    if scope not in ("business","forecast","product"): raise InputError("Invalid reporting scope.")
    data=state["data"]
    result={"revision":state["revision"],"generated_at":datetime.now(timezone.utc).isoformat(),
            "start":start,"end":end,"scope":scope}
    if scope=="forecast":
        inputs,_,note=ledger.forecast_inputs(data)
        f=forecast(inputs,horizon)
        result.update(forecast={**f,"message":(f["message"]+" "+note).strip()},horizon=horizon,
                      model_requirements=MODELS)
        return result
    if scope=="product":
        products=ledger.product_inputs(data)
        result["product_forecasts"]=product_forecasts(products)
        return result
    s=ledger.summary(data,start,end)
    tx=s["transactions"]
    monthly=aggregate(tx,lambda t:t["date"][:7])
    cats=aggregate(tx,lambda t:t.get("category") or "Uncategorized")
    per_product=aggregate(tx,lambda t:t["product_id"])
    names={t["product_id"]:t["product"] for t in reversed(tx)}
    products=s["products"]
    active={p["id"]:p["product"] for p in products}
    rankings=[{"id":k,"name":active.get(k,names[k]),"archived":k not in active,**v} for k,v in per_product.items()]
    rankings.sort(key=lambda x:(-x["revenue_cents"],x["name"],x["id"]))
    inventory={"products":len(products),"units":sum(p["stock"] for p in products),
               "low_stock":sum(p["stock"]<=p["low_stock_threshold"] for p in products),
               "out_of_stock":sum(p["stock"]==0 for p in products),
               "known_cost_value_cents":sum(p["stock"]*p["unit_cost_cents"] for p in products if p["unit_cost_cents"] is not None),
               "unknown_cost_products":sum(p["unit_cost_cents"] is None for p in products)}
    comparisons=[]
    for m,g in sorted(monthly.items()):
        year,month=map(int,m.split("-"))
        prev=f"{year-1:04d}-12" if month==1 else f"{year:04d}-{month-1:02d}"
        prior=f"{year-1:04d}-{month:02d}"
        def change(other):
            base=monthly.get(other)
            if not base or not base["revenue_cents"]:return None
            return round((g["revenue_cents"]-base["revenue_cents"])*100/base["revenue_cents"],2)
        comparisons.append({"month":m,"revenue_cents":g["revenue_cents"],"mom_percent":change(prev),"yoy_percent":change(prior)})
    annual=aggregate(tx,lambda t:t["date"][:4])
    result.update(comparisons=comparisons,annual=[{"year":k,**v} for k,v in sorted(annual.items())],summary={k:v for k,v in s.items() if k not in ("products","transactions","movements")},
                  transaction_count=len(tx),monthly=[{"month":k,**v} for k,v in sorted(monthly.items())],
                  categories=[{"name":k,**v} for k,v in sorted(cats.items(),key=lambda x:(-x[1]["revenue_cents"],x[0]))],
                  rankings=rankings,inventory=inventory,products=products,transactions=tx,movements=s["movements"],
                  notes=["Date filters apply to recorded transactions and movements, not current inventory.",
                         "Legacy monthly revenue is excluded from transaction analytics to prevent double counting.",
                         "Profit and margin cover known-cost transactions only. Missing months are not zero sales.",
                         "Month-over-month and year-over-year comparisons use recorded revenue in matching observed periods only; selected date ranges can include partial months. Missing comparison periods are N/A. Inventory turnover requires reliable opening/closing inventory and cost coverage."])
    return result
