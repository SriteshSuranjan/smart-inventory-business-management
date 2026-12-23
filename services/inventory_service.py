# services/inventory_service.py
# Stock levels live in the "inventory" table (one row per product).
# We JOIN products so we can show SKU and name together with quantity.

from database.db import Database
from models.entities import InventoryItem
from utils.exceptions import InsufficientStockError, NotFoundError
from utils.validators import require_positive_int


class InventoryService:
    def __init__(self, db: Database):
        self.db = db

    def get_item(self, product_id: int) -> InventoryItem:
        """One product's stock. Raises NotFoundError if that product has no inventory row."""
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT i.product_id, i.quantity, p.sku, p.name, p.reorder_level,
                       p.cost_price, p.selling_price
                FROM inventory i
                JOIN products p ON p.id = i.product_id
                WHERE i.product_id = ?
                """,
                (product_id,),
            ).fetchone()
        if not row:
            raise NotFoundError(f"Inventory for product {product_id} not found.")
        return self._from_row(row)

    def list_all(self) -> list[InventoryItem]:
        """Every product and its current quantity."""
        with self.db.connect() as conn:
            rows = conn.execute(
                """
                SELECT i.product_id, i.quantity, p.sku, p.name, p.reorder_level,
                       p.cost_price, p.selling_price
                FROM inventory i
                JOIN products p ON p.id = i.product_id
                ORDER BY p.name
                """
            ).fetchall()
        return [self._from_row(r) for r in rows]

    def low_stock(self) -> list[InventoryItem]:
        """Products at or below reorder level (including quantity 0)."""
        return [item for item in self.list_all() if item.is_low_stock()]

    def increase(self, product_id: int, quantity: int) -> None:
        """Add units (purchase / delivery). Quantity must be a whole number > 0."""
        quantity = require_positive_int(quantity, "Quantity")
        self.get_item(product_id)  # fail early if product does not exist
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE inventory SET quantity = quantity + ? WHERE product_id = ?",
                (quantity, product_id),
            )

    def decrease(self, product_id: int, quantity: int) -> None:
        """Remove units (sale). Refuses if we do not have enough."""
        quantity = require_positive_int(quantity, "Quantity")
        item = self.get_item(product_id)
        if item.quantity < quantity:
            raise InsufficientStockError(
                f"Not enough stock for {item.sku}: have {item.quantity}, need {quantity}."
            )
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE inventory SET quantity = quantity - ? WHERE product_id = ?",
                (quantity, product_id),
            )

    @staticmethod
    def _from_row(row) -> InventoryItem:
        """Turn one joined SQL row into an InventoryItem object."""
        return InventoryItem(
            product_id=row["product_id"],
            sku=row["sku"],
            name=row["name"],
            quantity=row["quantity"],
            reorder_level=row["reorder_level"],
            cost_price=row["cost_price"],
            selling_price=row["selling_price"],
        )