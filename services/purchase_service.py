# services/purchase_service.py
# Record goods we BUY from a supplier.
# Effect: save the bill in "purchases" / "purchase_items" AND increase inventory.

from database.db import Database
from models.entities import LineItem
from services.inventory_service import InventoryService
from services.product_service import ProductService
from utils.exceptions import ValidationError
from utils.validators import require_positive_int, require_positive_number


class PurchaseService:
    def __init__(self, db: Database):
        self.db = db
        self.products = ProductService(db)
        self.inventory = InventoryService(db)

    def record(self, supplier: str, items: list[LineItem], notes: str = "") -> int:
        """
        Save one purchase.
        items: list of LineItem(product_id, quantity, unit_price)
               here unit_price = cost we paid per unit.
        Returns the new purchase id.
        """
        if not items:
            raise ValidationError("Purchase must have at least one item.")

        # Check every line first (so we fail before writing half a bill).
        resolved = []
        total = 0.0
        for item in items:
            product = self.products.get_by_id(item.product_id)  # must exist
            qty = require_positive_int(item.quantity, "Quantity")
            cost = require_positive_number(item.unit_price, "Unit cost", allow_zero=True)
            resolved.append((product.id, qty, cost))
            total += qty * cost

        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO purchases (supplier, total_amount, notes) VALUES (?, ?, ?)",
                (supplier or "", total, notes or ""),
            )
            purchase_id = cur.lastrowid

            for product_id, qty, cost in resolved:
                conn.execute(
                    """
                    INSERT INTO purchase_items (purchase_id, product_id, quantity, unit_cost)
                    VALUES (?, ?, ?, ?)
                    """,
                    (purchase_id, product_id, qty, cost),
                )
                # Stock goes UP inside the same transaction.
                conn.execute(
                    "UPDATE inventory SET quantity = quantity + ? WHERE product_id = ?",
                    (qty, product_id),
                )

        return purchase_id