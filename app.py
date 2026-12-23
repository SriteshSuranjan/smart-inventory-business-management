# app.py
# Browser UI (Streamlit). Same shop as main.py — same SQLite file, same services.
# Run: streamlit run app.py

import streamlit as st

from database.db import Database
from models.entities import LineItem, Product
from services.inventory_service import InventoryService
from services.llm_service import LLMService
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.report_service import ReportService
from services.sales_service import SalesService
from utils.exceptions import AppError


# One Database for the whole Streamlit session (not a new connection every button click).
@st.cache_resource
def get_app_services():
    db = Database()
    db.initialize()
    reports = ReportService(db)
    return {
        "products": ProductService(db),
        "inventory": InventoryService(db),
        "purchases": PurchaseService(db),
        "sales": SalesService(db),
        "reports": reports,
        "llm": LLMService(reports),
    }


st.set_page_config(page_title="Smart Inventory", layout="wide")
st.title("Smart Inventory & Business Management")
st.caption("Same data as the terminal app (business.db). Add product → purchase → sale → report.")

svc = get_app_services()
page = st.sidebar.radio(
    "Go to",
    ["Products", "Inventory", "Purchase", "Sale", "Report", "Ask the shop"],
)


def show_error(exc: Exception) -> None:
    st.error(str(exc))


# ---------- Products ----------
if page == "Products":
    st.header("Products")

    with st.form("add_product"):
        st.subheader("Add product")
        sku = st.text_input("SKU", placeholder="BREAD01")
        name = st.text_input("Name", placeholder="White bread")
        category = st.text_input("Category", placeholder="Bakery")
        cost = st.number_input("Cost price", min_value=0.0, value=0.0, step=1.0)
        sell = st.number_input("Selling price", min_value=0.0, value=0.0, step=1.0)
        reorder = st.number_input("Reorder level", min_value=0, value=0, step=1)
        submitted = st.form_submit_button("Save product")

    if submitted:
        try:
            pid = svc["products"].add(
                Product(
                    sku=sku,
                    name=name,
                    category=category,
                    cost_price=cost,
                    selling_price=sell,
                    reorder_level=int(reorder),
                )
            )
            st.success(f"Saved product id {pid}. Stock starts at 0 — record a purchase to add stock.")
        except AppError as exc:
            show_error(exc)

    st.subheader("Catalog")
    items = svc["products"].list_all()
    if not items:
        st.info("No products yet. Add one above, or run: python seed.py")
    else:
        st.table(
            [
                {
                    "id": p.id,
                    "sku": p.sku,
                    "name": p.name,
                    "cost": p.cost_price,
                    "price": p.selling_price,
                    "margin %": round(p.margin(), 1),
                    "reorder": p.reorder_level,
                }
                for p in items
            ]
        )


# ---------- Inventory ----------
elif page == "Inventory":
    st.header("Inventory")
    rows = svc["inventory"].list_all()
    if not rows:
        st.info("No inventory yet.")
    else:
        st.table(
            [
                {
                    "sku": r.sku,
                    "name": r.name,
                    "qty": r.quantity,
                    "reorder": r.reorder_level,
                    "low stock": "YES" if r.is_low_stock() else "",
                    "value at cost": round(r.stock_value(), 2),
                }
                for r in rows
            ]
        )


# ---------- Purchase ----------
elif page == "Purchase":
    st.header("Record purchase")
    st.write("Stock goes **up**. Leave unit cost empty to use the product cost price.")

    with st.form("purchase"):
        supplier = st.text_input("Supplier")
        sku = st.text_input("Product SKU")
        qty = st.number_input("Quantity", min_value=1, value=1, step=1)
        cost_raw = st.text_input("Unit cost (blank = product cost)")
        notes = st.text_input("Notes")
        submitted = st.form_submit_button("Save purchase")

    if submitted:
        try:
            product = svc["products"].get_by_sku(sku)
            cost = float(cost_raw) if cost_raw.strip() else product.cost_price
            pid = svc["purchases"].record(
                supplier,
                [LineItem(product.id, int(qty), cost)],
                notes,
            )
            st.success(f"Purchase #{pid} saved. Stock updated.")
        except AppError as exc:
            show_error(exc)
        except ValueError:
            st.error("Unit cost must be a number.")


# ---------- Sale ----------
elif page == "Sale":
    st.header("Record sale")
    st.write("Stock goes **down**. Not enough stock → error. Blank price = selling price.")

    with st.form("sale"):
        customer = st.text_input("Customer")
        sku = st.text_input("Product SKU")
        qty = st.number_input("Quantity", min_value=1, value=1, step=1)
        price_raw = st.text_input("Unit price (blank = selling price)")
        notes = st.text_input("Notes")
        submitted = st.form_submit_button("Save sale")

    if submitted:
        try:
            product = svc["products"].get_by_sku(sku)
            price = float(price_raw) if price_raw.strip() else product.selling_price
            sid = svc["sales"].record(
                customer,
                [LineItem(product.id, int(qty), price)],
                notes,
            )
            st.success(f"Sale #{sid} saved. Stock updated.")
        except AppError as exc:
            show_error(exc)
        except ValueError:
            st.error("Unit price must be a number.")


# ---------- Report ----------
elif page == "Report":
    st.header("Financial report")
    s = svc["reports"].snapshot()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Revenue", f"{s['revenue']:.2f}")
    c2.metric("COGS", f"{s['cogs']:.2f}")
    c3.metric("Gross profit", f"{s['gross_profit']:.2f}")
    c4.metric("Inventory value", f"{s['inventory_value']:.2f}")
    st.text(svc["reports"].format_text())


# ---------- Q&A ----------
else:
    st.header("Ask about this shop")
    st.write("Uses OpenAI if you have credits; otherwise local answers from your database.")
    question = st.text_input("Question", placeholder="What is my gross profit?")
    if st.button("Ask") or question:
        if question.strip():
            st.write(svc["llm"].ask(question))