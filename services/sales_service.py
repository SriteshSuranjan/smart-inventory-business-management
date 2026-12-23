# services/sales_service.py
# Record goods we SELL to a customer.
# Effect: save the bill in "sales" / "sale_items" AND decrease inventory.
# If any line needs more stock than we have, the whole sale is rejected.

from database.db import Database
from models.entities import LineItem
from services.inventory_service import InventoryService
from services.product_service import ProductService
from utils.exceptions import InsufficientStockError, ValidationError
from utils.validators import require_positive_int, require_positive_number


class SalesService:
    def __init__(self, db: Database):
        self.db = db
        self.products = ProductService(db)
        self.inventory = InventoryService(db)

    def record(self, customer: str, items: list[LineItem], notes: str = "") -> int:
        """
        Save one sale.
        items: list of LineItem(product_id, quantity, unit_price)
               here unit_price = selling price per unit.
        Returns the new sale id.
        """
        if not items:
            raise ValidationError("Sale must have at least one item.")

        # Check products, quantities, AND stock before writing anything.
        resolved = []
        total = 0.0
        for item in items:
            product = self.products.get_by_id(item.product_id)
            qty = require_positive_int(item.quantity, "Quantity")
            price = require_positive_number(item.unit_price, "Unit price", allow_zero=True)
            stock = self.inventory.get_item(product.id)
            if stock.quantity < qty:
                raise InsufficientStockError(
                    f"Not enough stock for {product.sku}: have {stock.quantity}, need {qty}."
                )
            resolved.append((product.id, qty, price))
            total += qty * price

        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO sales (customer, total_amount, notes) VALUES (?, ?, ?)",
                (customer or "", total, notes or ""),
            )
            sale_id = cur.lastrowid

            for product_id, qty, price in resolved:
                conn.execute(
                    """
                    INSERT INTO sale_items (sale_id, product_id, quantity, unit_price)
                    VALUES (?, ?, ?, ?)
                    """,
                    (sale_id, product_id, qty, price),
                )
                # Stock goes DOWN inside the same transaction.
                conn.execute(
                    "UPDATE inventory SET quantity = quantity - ? WHERE product_id = ?",
                    (qty, product_id),
                )

        return sale_id