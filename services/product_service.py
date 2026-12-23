# services/product_service.py
# All product actions live here: add, find, list, update prices.
# We validate first, then run SQL, then turn the database row into a Product object.

from database.db import Database
from models.entities import Product
from utils.exceptions import NotFoundError, ValidationError
from utils.validators import require_non_empty, require_positive_int, require_positive_number


class ProductService:
    def __init__(self, db: Database):
        # We receive the Database object from outside (easy to test later).
        self.db = db

    def add(self, product: Product) -> int:
        """Insert a product. Returns the new id from SQLite. Stock starts at 0."""
        product.sku = require_non_empty(product.sku, "SKU").upper()
        product.name = require_non_empty(product.name, "Name")
        product.cost_price = require_positive_number(product.cost_price, "Cost price", allow_zero=True)
        product.selling_price = require_positive_number(product.selling_price, "Selling price", allow_zero=True)
        product.reorder_level = require_positive_int(product.reorder_level, "Reorder level", allow_zero=True)

        with self.db.connect() as conn:
            try:
                cur = conn.execute(
                    """
                    INSERT INTO products (sku, name, category, unit, cost_price, selling_price, reorder_level)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        product.sku,
                        product.name,
                        product.category or "",
                        product.unit or "pcs",
                        product.cost_price,
                        product.selling_price,
                        product.reorder_level,
                    ),
                )
                product_id = cur.lastrowid  # id SQLite just created
                # Every product must have an inventory row, even if quantity is 0.
                conn.execute(
                    "INSERT INTO inventory (product_id, quantity) VALUES (?, 0)",
                    (product_id,),
                )
                return product_id
            except Exception as exc:
                # UNIQUE on sku → same code added twice
                if "UNIQUE" in str(exc).upper():
                    raise ValidationError(f"SKU '{product.sku}' already exists.") from exc
                raise

    def get_by_id(self, product_id: int) -> Product:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
        if not row:
            raise NotFoundError(f"Product id {product_id} not found.")
        return self._from_row(row)

    def get_by_sku(self, sku: str) -> Product:
        sku = require_non_empty(sku, "SKU").upper()
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM products WHERE sku = ?", (sku,)).fetchone()
        if not row:
            raise NotFoundError(f"Product SKU '{sku}' not found.")
        return self._from_row(row)

    def list_all(self) -> list[Product]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM products ORDER BY name").fetchall()
        return [self._from_row(r) for r in rows]

    def update_prices(self, sku: str, cost_price: float, selling_price: float) -> None:
        product = self.get_by_sku(sku)
        cost_price = require_positive_number(cost_price, "Cost price", allow_zero=True)
        selling_price = require_positive_number(selling_price, "Selling price", allow_zero=True)
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE products SET cost_price = ?, selling_price = ? WHERE id = ?",
                (cost_price, selling_price, product.id),
            )

    @staticmethod
    def _from_row(row) -> Product:
        """Turn one SQLite row into a Product object."""
        return Product(
            id=row["id"],
            sku=row["sku"],
            name=row["name"],
            category=row["category"],
            unit=row["unit"],
            cost_price=row["cost_price"],
            selling_price=row["selling_price"],
            reorder_level=row["reorder_level"],
        )