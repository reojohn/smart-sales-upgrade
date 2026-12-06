"""Phase 4: additive ledger and explicit historical-data coverage rules."""
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
import re
from .storage import InputError, StorageError, new_id

TX="transactions.json"
MOV="stock_movements.json"
PRODUCTS="product_data.json"
SALES="sales_data.json"
MAX=10**14

def today():
    return date.today().isoformat()

def day(value=None):
    if value is None:
        return today()
    try:
        if not isinstance(value,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",value):
            raise ValueError()
        parsed=date.fromisoformat(value)
        if parsed.year<1900 or parsed>date.today():
            raise ValueError()
        return value
    except ValueError:
        raise InputError("Use a valid date (YYYY-MM-DD), not in the future.") from None

def cents(value, label="price", positive=False):
    try:
        if isinstance(value,bool) or not isinstance(value,(str,int,float)):
            raise ValueError()
        n=Decimal(str(value))
        if not n.is_finite() or n<0 or n>Decimal(MAX)/100 or n*100!=(n*100).to_integral_value() or (positive and n==0):
            raise ValueError()
        return int(n*100)
    except (InvalidOperation,ValueError,OverflowError):
        raise InputError(f"Invalid {label}; use a nonnegative amount with at most two decimal places.") from None

def sku(row):
    return row.get("sku") or "SS-"+row["id"].upper()

def product_view(row):
    return {**row,"sku":sku(row),"category":row.get("category","Uncategorized"),
            "unit_cost_cents":row.get("unit_cost_cents"),"unit_price_cents":row.get("unit_price_cents"),
            "low_stock_threshold":row.get("low_stock_threshold",5)}

def movement(data,row,kind,before,after,when=None,tx_id=None):
    data.setdefault(MOV,[]).append({"id":new_id(),"product_id":row["id"],"product":row["product"],
        "kind":kind,"date":when or today(),"before":before,"after":after,"quantity":after-before,"transaction_id":tx_id})

def validate_additions(data):
    def whole(n, signed=False):
        return type(n) is int and (-MAX if signed else 0)<=n<=MAX
    skus=set()
    for row in data[PRODUCTS]:
        code=sku(row)
        if not isinstance(code,str) or not code.strip() or code.casefold() in skus:
            raise StorageError("Invalid or duplicate SKU")
        skus.add(code.casefold())
        if "category" in row and (not isinstance(row["category"],str) or not row["category"].strip()):
            raise StorageError("Invalid product category")
        for key in ("unit_cost_cents","unit_price_cents"):
            if row.get(key) is not None and not whole(row[key]):
                raise StorageError("Invalid product price")
        if "low_stock_threshold" in row and not whole(row["low_stock_threshold"]):
            raise StorageError("Invalid stock threshold")
    for key in (TX,MOV):
        rows=data.get(key,[])
        if not isinstance(rows,list):
            raise StorageError("Invalid ledger")
        ids=set()
        for r in rows:
            if not isinstance(r,dict) or any(not isinstance(r.get(k),str) or not r[k] for k in ("id","product_id","product","date")) or r["id"] in ids:
                raise StorageError("Invalid ledger record")
            ids.add(r["id"])
            try:
                if date.fromisoformat(r["date"]).isoformat()!=r["date"]:
                    raise ValueError()
            except ValueError:
                raise StorageError("Invalid ledger date") from None
            if key==TX:
                q,p,c,rev,profit=(r.get(k) for k in ("quantity","unit_price_cents","unit_cost_cents","revenue_cents","profit_cents"))
                if not whole(q) or q==0 or not whole(p) or p==0 or not whole(rev) or rev!=q*p or (c is not None and not whole(c)) or (c is None and profit is not None) or (c is not None and (not whole(profit,True) or profit!=rev-q*c)):
                    raise StorageError("Invalid transaction amounts")
            else:
                a,z,q=(r.get(k) for k in ("before","after","quantity"))
                if not whole(a) or not whole(z) or not whole(q,True) or q!=z-a or r.get("kind") not in ("opening","adjustment","sale","restock","archive"):
                    raise StorageError("Invalid stock movement")

def forecast_inputs(data, current=None):
    """Manual totals override matching ledger months; do not double-count.
    Recorded past-month totals may be incomplete. No synthetic zero months."""
    current=current or today()[:7]
    manual=data[SALES]
    dated=[r for r in manual if re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])",r["month"])]
    undated=[r for r in manual if r not in dated]
    totals=defaultdict(int)
    for t in data.get(TX,[]):
        if t["date"][:7]<current:
            totals[t["date"][:7]]+=t["revenue_cents"]
    occupied={r["month"] for r in dated}
    derived=[{"month":m,"sales":v/100,"source":"transactions"} for m,v in sorted(totals.items()) if m not in occupied]
    closed=[r for r in dated if r["month"]<current]
    if dated or derived:
        notes=[]
        if undated: notes.append(f"{len(undated)} undated/invalid legacy records excluded from dated forecasting; assign actual years in the manual table.")
        if len(closed)!=len(dated): notes.append("Current/future dated manual periods excluded from forecasting.")
        if derived: notes.append("Transaction-derived past months use recorded sales only; completeness is not guaranteed.")
        if set(totals)&occupied: notes.append("Manual monthly totals override transaction totals for overlapping months.")
        return sorted(closed+derived,key=lambda r:r["month"]),derived," ".join(notes)
    return manual,[],"Legacy undated history retained; transaction revenue from the current month is not a completed monthly total."

def product_inputs(data,current=None):
    current=current or today()[:7]
    totals=defaultdict(lambda: defaultdict(int))
    for t in data.get(TX,[]):
        if t["date"][:7]<current:
            totals[t["product_id"]][t["date"][:7]]+=t["quantity"]
    out=[]
    for raw in data[PRODUCTS]:
        row=product_view(raw)
        manual=row.get("demand_history",[])
        occupied={r["month"] for r in manual}
        derived=[{"month":m,"units":v,"source":"transactions"} for m,v in sorted(totals.get(row["id"],{}).items()) if m not in occupied]
        row["demand_history"]=sorted([r for r in manual if r["month"]<current]+derived,key=lambda r:r["month"])
        row["manual_demand_history"]=manual
        row["transaction_demand_history"]=derived
        out.append(row)
    return out

def summary(data,start=None,end=None):
    tx=[r for r in data.get(TX,[]) if (not start or r["date"]>=start) and (not end or r["date"]<=end)]
    movements=[r for r in data.get(MOV,[]) if (not start or r["date"]>=start) and (not end or r["date"]<=end)]
    revenue=sum(r["revenue_cents"] for r in tx)
    known=[r for r in tx if r["profit_cents"] is not None]
    known_revenue=sum(r["revenue_cents"] for r in known)
    profit=sum(r["profit_cents"] for r in known) if known else None
    return {"transactions":sorted(tx,key=lambda r:r["date"],reverse=True),
            "movements":sorted(movements,key=lambda r:r["date"],reverse=True),
            "revenue_cents":revenue,"units":sum(r["quantity"] for r in tx),
            "profit_cents":profit,"known_cost_revenue_cents":known_revenue,
            "unknown_cost_transactions":len(tx)-len(known),
            "margin_percent":round(profit/known_revenue*100,2) if known_revenue else None,
            "products":[product_view(r) for r in data[PRODUCTS]]}
