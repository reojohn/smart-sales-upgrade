"""Synthetic, deterministic sample store. Never reads owner files."""
from datetime import date
from pathlib import Path
import math
import random
import uuid
from .storage import JsonStore, STATE, VERSION, FILES, atomic_write, file_lock, validate, StorageError

CATALOG = (
 ("Bottled Water", "Beverages", 900, 1500, 96, 12),
 ("Coffee Mix", "Beverages", 650, 1000, 72, 145),
 ("Rice", "Pantry", 4200, 5500, 48, 8),
 ("Canned Sardines", "Pantry", 1800, 2500, 64, 140),
 ("Bread", "Food", 2800, 4000, 45, 90),
 ("Soap", "Personal care", 2200, 3500, 38, 4),
 ("Laundry Detergent", "Household", 3500, 4900, 40, 100),
 ("Juice Drink", "Beverages", 1200, 2000, 60, 65),
)
def uid(value):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "smartsales-synthetic-v1/"+value))

def sample_state(as_of=None):
    as_of = as_of or date.today()
    end=as_of.year*12+as_of.month-1
    rng=random.Random(82026)
    data={name:[] for name in FILES}
    data["data.json"]={}
    data.update({"transactions.json":[],"stock_movements.json":[]})
    tx=data["transactions.json"]; moves=data["stock_movements.json"]
    for i,(name,cat,cost,price,base,stock) in enumerate(CATALOG):
        pid=uid("product/"+name); sku=f"DEMO-{i+1:03d}"
        row={"id":pid,"product":name,"sku":sku,"category":cat,"unit_cost_cents":cost,
             "unit_price_cents":price,"stock":stock,"last_sales":0,"low_stock_threshold":10}
        data["product_data.json"].append(row)
        current=0
        def move(kind, when, after, key, txid=None):
            nonlocal current
            moves.append({"id":uid(f"{pid}/{key}"),"product_id":pid,"product":name,"kind":kind,
                          "date":when,"before":current,"after":after,"quantity":after-current,"transaction_id":txid})
            current=after
        for j,n in enumerate(range(end-36,end)):
            y,m=divmod(n,12); month=f"{y:04d}-{m+1:02d}"
            slope=(1.5,-.8,.65,0,.25,-.35,.5,1.1)[i]
            seasonal=base*.16*math.sin((m+1)*math.pi/6)
            q=max(8,round(base+slope*j+seasonal+rng.randint(-7,7)))
            # Two dated sales each month; coherent stock movements and historical costs.
            target=stock if j==35 else 35+i*4
            opening=month+"-01"
            restock=q+target-current
            if restock>0: move("restock",opening,current+restock,month+"/restock")
            for k,qty in enumerate((q//2,q-q//2)):
                when=month+("-08" if k==0 else "-22")
                tid=uid(f"{pid}/{month}/sale/{k}")
                tx.append({"id":tid,"product_id":pid,"product":name,"sku":sku,"category":cat,
                           "date":when,"quantity":qty,"unit_price_cents":price,"unit_cost_cents":cost,
                           "revenue_cents":qty*price,"profit_cents":qty*(price-cost)})
                move("sale",when,current-qty,month+f"/sale/{k}",tid)
            # If carried stock exceeds target and demand, record adjustment explicitly.
            if current!=target: move("adjustment",month+"-28",target,month+"/adjust")
            row["last_sales"]=q*price/100
    state={"schema_version":VERSION,"revision":0,"data":data,"synthetic":True}
    validate(state)
    return state

def prepare_demo(directory):
    store=JsonStore(directory)
    store.directory.mkdir(parents=True,exist_ok=True)
    with file_lock(store.lock):
        if store.path.exists():
            state=store._load()
            if state.get("synthetic") is not True:
                raise StorageError("Refusing to use a non-demo database as demo data.")
        else:
            if any((store.directory/name).exists() for name in FILES) or (store.backups.exists() and any(store.backups.iterdir())):
                raise StorageError("Demo directory contains existing records or backups; refusing to overwrite.")
            state=sample_state()
            store._snapshot(state,"migration")
            atomic_write(store.path,state)
    return store
