"""Sales and inventory API routes; original response keys preserved."""
from flask import Blueprint, jsonify, request
from .storage import InputError
from . import ledger

def create_api(store, service):
    api = Blueprint("business_api", __name__)
    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise InputError("Request must be a JSON object")
        return data

    @api.post("/add_sales")
    def add_sales():
        row, _ = service.add_sale(body())
        return jsonify(message="Sales data added successfully", data=row)

    @api.get("/api/sales-data")
    def sales_data():
        return jsonify(store.read("sales_data.json"))

    @api.post("/api/add-sale")
    def add_sale():
        _, rows = service.add_sale(body())
        return jsonify(message="Sale added successfully", data=rows)

    @api.put("/api/update-sales")
    def update_sales():
        return jsonify(message="All sales updated successfully", data=service.replace_sales(body()))

    @api.delete("/api/delete-sale")
    def delete_sale():
        payload = body()
        rows = service.delete_sale(payload)
        return jsonify(message=f"Deleted sales for month: {payload['month']}", data=rows)

    @api.delete("/api/delete-product")
    def delete_product():
        payload = body()
        rows = service.delete_product(payload)
        return jsonify(message=f"Product '{payload['product']}' deleted successfully", data=rows)

    @api.post("/add_product_sales")
    def add_product_sales():
        row, created = service.upsert_product(body())
        return jsonify(message="Product added successfully" if created else "Product updated successfully", data=row)

    @api.get("/api/products")
    def products():
        return jsonify(data=[ledger.product_view(r) for r in store.read("product_data.json")])

    @api.get("/api/product-sales")
    def product_sales():
        return jsonify(store.read("product_sales.json"))

    @api.post("/api/add_product_stock")
    def add_product_stock():
        payload = body()
        return jsonify(message="Stock updated successfully", data=service.restock(payload.get("product"), payload.get("added_stock")))

    @api.post("/api/restock")
    def restock():
        payload = body()
        return jsonify(message="Stock updated successfully", data=service.restock(payload.get("productName"), payload.get("quantity")))

    @api.post("/api/sell_product")
    def sell():
        row, total = service.sell(body())
        return jsonify(message="Product sold successfully", data=row, total_sale=total)

    @api.put("/api/product-demand")
    def save_demand():
        return jsonify(message="Monthly demand saved", data=service.save_demand(body()))

    @api.put("/api/product-details")
    def product_details():
        return jsonify(data=service.update_details(body()),message="Product details saved")

    @api.get("/api/business")
    def business():
        start=request.args.get("start") or None
        end=request.args.get("end") or None
        if start: ledger.day(start)
        if end: ledger.day(end)
        if start and end and start>end:
            raise InputError("Start date must not follow end date")
        state=store.snapshot()
        return jsonify(**ledger.summary(state["data"],start,end),revision=state["revision"])

    @api.post("/api/import-monthly")
    def import_monthly():
        return jsonify(imported=service.import_monthly(body()))

    return api
