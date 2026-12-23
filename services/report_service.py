# services/report_service.py
# Read-only totals for a simple financial snapshot.
# COGS uses each product's current cost_price × quantity sold (good enough for this project).

from database.db import Database
from services.inventory_service import InventoryService


class ReportService:
    def __init__(self, db: Database):
        self.db = db
        self.inventory = InventoryService(db)

    def snapshot(self) -> dict:
        """A dictionary of numbers. The AI later will receive this JSON-like data."""
        with self.db.connect() as conn:
            sales = conn.execute(
                "SELECT COALESCE(SUM(total_amount), 0) AS total, COUNT(*) AS count FROM sales"
            ).fetchone()
            cogs = conn.execute(
                """
                SELECT COALESCE(SUM(si.quantity * p.cost_price), 0) AS cogs
                FROM sale_items si
                JOIN products p ON p.id = si.product_id
                """
            ).fetchone()
            purchases = conn.execute(
                "SELECT COALESCE(SUM(total_amount), 0) AS total, COUNT(*) AS count FROM purchases"
            ).fetchone()
            product_count = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]

        inventory = self.inventory.list_all()
        stock_value = sum(i.stock_value() for i in inventory)
        revenue = float(sales["total"])
        cost_of_goods = float(cogs["cogs"])

        return {
            "product_count": product_count,
            "sales_count": sales["count"],
            "purchase_count": purchases["count"],
            "revenue": revenue,
            "cogs": cost_of_goods,
            "gross_profit": revenue - cost_of_goods,
            "purchase_spend": float(purchases["total"]),
            "inventory_value": stock_value,
            "low_stock": [
                {"sku": i.sku, "name": i.name, "qty": i.quantity, "reorder": i.reorder_level}
                for i in inventory
                if i.is_low_stock()
            ],
            "inventory": [
                {"sku": i.sku, "name": i.name, "qty": i.quantity, "value": i.stock_value()}
                for i in inventory
            ],
        }

    def format_text(self) -> str:
        """Human-readable report for the menu (option 6 later)."""
        s = self.snapshot()
        lines = [
            "=== FINANCIAL REPORT ===",
            f"Products: {s['product_count']}",
            f"Sales: {s['sales_count']} | Revenue: {s['revenue']:.2f}",
            f"COGS: {s['cogs']:.2f}",
            f"Gross profit: {s['gross_profit']:.2f}",
            f"Purchases: {s['purchase_count']} | Spend: {s['purchase_spend']:.2f}",
            f"Inventory value (at cost): {s['inventory_value']:.2f}",
            "",
            "Low stock:",
        ]
        if s["low_stock"]:
            for item in s["low_stock"]:
                lines.append(
                    f"  - {item['sku']} {item['name']}: {item['qty']} (reorder {item['reorder']})"
                )
        else:
            lines.append("  None")
        return "\n".join(lines)