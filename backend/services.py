"""Business operations and validation; API contracts stay compatible."""
from decimal import Decimal, InvalidOperation
from collections import defaultdict, deque
from .storage import InputError, MissingError, new_id
from .forecasting import parse_period
from . import ledger
from datetime import date
import csv, io

SALES = "sales_data.json"
PRODUCTS = "product_data.json"


def text(value, name):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 200:
        raise InputError(f"Invalid {name}")
    return value.strip()


def period(value):
    value=text(value,"month")
    try:
        return parse_period(value)
    except ValueError:
        raise InputError("Use YYYY-MM or an existing legacy month name.") from None


def number(value, name, integer=False, positive=False):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise InputError(f"Invalid {name}")
    try:
        n = Decimal(str(value))
        if not n.is_finite() or n < 0 or n > 1_000_000_000_000 or (positive and n == 0):
            raise ValueError()
        if integer and n != n.to_integral_value():
            raise ValueError()
        return int(n) if integer else float(n)
    except (InvalidOperation, ValueError, OverflowError):
        raise InputError(f"Invalid {name}") from None


class BusinessService:
    def __init__(self, store):
        self.store = store

    def add_sale(self, body):
        row = {"month": text(body.get("month"), "month"),
               "sales": number(body.get("sales"), "sales", integer=True), "id": new_id()}
        def op(data):
            key=period(row["month"])
            for old in data[SALES]:
                try: old_key=period(old["month"])
                except InputError: continue
                if key==old_key: raise InputError("Monthly record already exists; edit it in the dashboard.")
            data[SALES].append(row)
            return row, data[SALES]
        return self.store.update(op)

    def replace_sales(self, body):
        rows = body.get("data")
        if not isinstance(rows, list) or len(rows) > 10000:
            raise InputError("Invalid data format. Must be a list of at most 10000 records.")
        prepared = []
        for row in rows:
            if not isinstance(row, dict):
                raise InputError("Invalid sales record")
            prepared.append((text(row.get("month"), "month"), number(row.get("sales"), "sales", integer=True), row.get("id")))
        keys=[period(month) for month,_,_ in prepared]
        if len(set(keys))!=len(keys): raise InputError("Duplicate monthly periods.")
        def op(data):
            old = {r["id"]: r for r in data[SALES]}
            by_month = defaultdict(deque)
            for r in data[SALES]:
                by_month[r["month"].casefold()].append(r)
            explicit = [uid for _, _, uid in prepared if uid is not None]
            if any(not isinstance(uid, str) or uid not in old for uid in explicit) or len(set(explicit)) != len(explicit):
                raise InputError("Invalid or duplicate sales record ID")
            used = set(explicit)
            result = []
            for month, sales, uid in prepared:
                if uid is None:
                    queue = by_month[month.casefold()]
                    while queue and queue[0]["id"] in used:
                        queue.popleft()
                    uid = queue.popleft()["id"] if queue else new_id()
                    used.add(uid)
                row = {**old.get(uid, {}), "month": month, "sales": sales, "id": uid}
                result.append(row)
            data[SALES] = result
            return result
        return self.store.update(op, expected_revision=body.get("revision"))

    def delete_sale(self, body):
        month = text(body.get("month"), "month")
        def op(data):
            data[SALES] = [r for r in data[SALES] if r["month"] != month]
            return data[SALES]
        return self.store.update(op)

    def upsert_product(self, body):
        name = text(body.get("product"), "product")
        sales = number(body.get("last_sales"), "last_sales")
        stock = None if body.get("stock") in (None,"") else number(body.get("stock"), "stock", integer=True)
        def op(data):
            for row in data[PRODUCTS]:
                if row["product"].casefold() == name.casefold():
                    before=int(row["stock"])
                    new_stock=before if stock is None else stock
                    row.update(last_sales=sales, stock=new_stock)
                    if before!=new_stock: ledger.movement(data,row,"adjustment",before,new_stock)
                    return row, False
            row = {"product": name, "last_sales": sales, "stock": stock or 0, "id": new_id()}
            data[PRODUCTS].append(row)
            if stock: ledger.movement(data,row,"opening",0,stock)
            return row, True
        return self.store.update(op)

    def delete_product(self, body):
        name = text(body.get("product"), "product")
        def op(data):
            rows = data[PRODUCTS]
            new = [r for r in rows if r["product"].casefold() != name.casefold()]
            if len(rows) == len(new):
                raise MissingError("Product not found")
            for row in rows:
                if row["product"].casefold() == name.casefold():
                    ledger.movement(data,row,"archive",int(row["stock"]),0)
            data[PRODUCTS] = new
            return new
        return self.store.update(op)

    def restock(self, name, quantity):
        name = text(name, "product")
        qty = number(quantity, "quantity", integer=True, positive=True)
        def op(data):
            for row in data[PRODUCTS]:
                if row["product"].casefold() == name.casefold():
                    before=int(row["stock"])
                    row["stock"] = number(before + qty, "stock", integer=True)
                    ledger.movement(data,row,"restock",before,row["stock"])
                    break
            else:
                row={"product": name, "last_sales": 0, "stock": qty, "id": new_id()}
                data[PRODUCTS].append(row)
                ledger.movement(data,row,"restock",0,qty)
            return data[PRODUCTS]
        return self.store.update(op)

    def sell(self, body):
        name = text(body.get("product"), "product")
        qty = number(body.get("sold_quantity"), "sold_quantity", integer=True, positive=True)
        # Legacy cost_per_unit field was actually the selling price.
        price = ledger.cents(body.get("unit_price",body.get("cost_per_unit")), "selling price", positive=True)
        when = ledger.day(body.get("date"))
        total_cents = qty * price
        if total_cents > ledger.MAX:
            raise InputError("Sale total too large")
        total=total_cents/100
        def op(data):
            for row in data[PRODUCTS]:
                if row["product"].casefold() == name.casefold():
                    if row["stock"] < qty:
                        raise InputError(f"Not enough stock. Current stock: {row['stock']}")
                    before=int(row["stock"])
                    unit_cost=row.get("unit_cost_cents")
                    # Historical/backdated sales require explicit cost; current catalog cost is not historical evidence.
                    if "unit_cost" in body:
                        unit_cost=None if body["unit_cost"] is None else ledger.cents(body["unit_cost"],"unit cost")
                    elif when != ledger.today():
                        unit_cost=None
                    profit=None if unit_cost is None else total_cents-qty*unit_cost
                    if profit is not None and abs(profit)>ledger.MAX:
                        raise InputError("Sale profit magnitude too large")
                    row["last_sales"] = number(str(round(Decimal(str(row["last_sales"])) + Decimal(str(total)),2)), "last_sales")
                    row["stock"] = before-qty
                    tx={"id":new_id(),"product_id":row["id"],"product":row["product"],"sku":ledger.sku(row),
                        "category":row.get("category","Uncategorized"),"date":when,"quantity":qty,
                        "unit_price_cents":price,"unit_cost_cents":unit_cost,"revenue_cents":total_cents,"profit_cents":profit}
                    data.setdefault(ledger.TX,[]).append(tx)
                    ledger.movement(data,row,"sale",before,row["stock"],when,tx["id"])
                    return row,total
            raise MissingError("Product not found")
        return self.store.update(op)

    def update_details(self, body):
        uid=text(body.get("id"),"product ID")
        code=text(body.get("sku"),"SKU")
        category=text(body.get("category"),"category")
        cost=None if body.get("unit_cost") in (None,"") else ledger.cents(body["unit_cost"],"unit cost")
        price=None if body.get("unit_price") in (None,"") else ledger.cents(body["unit_price"],"selling price")
        threshold=number(body.get("low_stock_threshold"),"low-stock threshold",integer=True)
        def op(data):
            if any(r["id"]!=uid and ledger.sku(r).casefold()==code.casefold() for r in data[PRODUCTS]):
                raise InputError("SKU already in use")
            for r in data[PRODUCTS]:
                if r["id"]==uid:
                    r.update(sku=code,category=category,unit_cost_cents=cost,unit_price_cents=price,low_stock_threshold=threshold)
                    return ledger.product_view(r)
            raise MissingError("Product not found")
        return self.store.update(op)

    def import_monthly(self, body):
        raw=body.get("csv")
        if not isinstance(raw,str) or len(raw)>500000:
            raise InputError("CSV must be text, maximum 500,000 characters.")
        prepared=[]
        seen=set()
        try:
            reader=csv.DictReader(io.StringIO(raw.lstrip("\\ufeff")),strict=True)
            if reader.fieldnames != ["month","sales"]:
                raise InputError("CSV headers must be month,sales")
            for r in reader:
                if None in r or set(r)!={"month","sales"}:
                    raise InputError("Invalid CSV row")
                month=text(r["month"],"month")
                try:
                    dated,_=parse_period(month)
                    if not dated: raise ValueError()
                except ValueError:
                    raise InputError("CSV months must use YYYY-MM.") from None
                if month>=date.today().strftime("%Y-%m") or month in seen:
                    raise InputError("CSV months must be unique, completed months.")
                seen.add(month)
                prepared.append({"id":new_id(),"month":month,"sales":number(r["sales"],"sales",integer=True)})
                if len(prepared)>1200: raise InputError("Too many CSV rows")
        except csv.Error as exc:
            raise InputError("Invalid CSV format") from exc
        if not prepared: raise InputError("No CSV records")
        def op(data):
            existing={r["month"] for r in data[SALES]}
            if existing & seen:
                raise InputError("CSV overlaps existing manual months. Edit those in the dashboard first.")
            data[SALES].extend(prepared)
            return len(prepared)
        return self.store.update(op)

    def save_demand(self, body):
        uid = text(body.get("id"), "product ID")
        month = text(body.get("month"), "month")
        try:
            dated, _ = parse_period(month)
            if not dated:
                raise ValueError()
        except ValueError:
            raise InputError("Use YYYY-MM for monthly demand.") from None
        units = number(body.get("units"), "units", integer=True)
        def op(data):
            for row in data[PRODUCTS]:
                if row["id"] == uid:
                    history = row.setdefault("demand_history", [])
                    for item in history:
                        if item["month"] == month:
                            if body.get("replace") is not True:
                                raise InputError("Month already exists. Explicit replacement is required.")
                            item["units"] = units
                            return row
                    if len(history) >= 1200:
                        raise InputError("Monthly demand history limit reached.")
                    history.append({"month":month,"units":units})
                    history.sort(key=lambda r:r["month"])
                    return row
            raise MissingError("Product not found")
        return self.store.update(op)
