# models/entities.py
# Simple OOP "things" our shop works with.
# @dataclass writes __init__ for us so we do not type self.sku = sku for every field.

from dataclasses import dataclass
from typing import Optional


@dataclass
class Product:
    """
    One item we sell, e.g. Milk 1L.
    id is None until SQLite gives us a number after INSERT.
    """
    sku: str                 # unique code, e.g. MILK01
    name: str
    cost_price: float        # what we pay the supplier
    selling_price: float     # what the customer pays
    category: str = ""
    unit: str = "pcs"
    reorder_level: int = 0   # warn when stock is at or below this
    id: Optional[int] = None

    def margin(self) -> float:
        """Profit as a percent of selling price. 0 if price is 0 (avoid divide by zero)."""
        if self.selling_price == 0:
            return 0.0
        return (self.selling_price - self.cost_price) / self.selling_price * 100


@dataclass
class InventoryItem:
    """One product plus how many units we have right now (joined from two tables)."""
    product_id: int
    sku: str
    name: str
    quantity: int
    reorder_level: int
    cost_price: float
    selling_price: float

    def is_low_stock(self) -> bool:
        """True if we should reorder (quantity at or below the limit)."""
        return self.quantity <= self.reorder_level

    def stock_value(self) -> float:
        """Money tied up in this product, valued at cost (not selling price)."""
        return self.quantity * self.cost_price


@dataclass
class LineItem:
    """
    One row on a purchase or a sale: which product, how many, price per unit.
    unit_price means cost when buying, selling price when selling.
    """
    product_id: int
    quantity: int
    unit_price: float

    def line_total(self) -> float:
        """quantity × price for this row only."""
        return self.quantity * self.unit_price