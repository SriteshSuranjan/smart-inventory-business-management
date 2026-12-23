# tests/conftest.py
# Fixtures = reusable setup. tmp_path is a temporary folder Pytest creates and deletes.

import pytest

from database.db import Database
from models.entities import Product
from services.inventory_service import InventoryService
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.sales_service import SalesService


@pytest.fixture
def db(tmp_path):
    """Brand-new SQLite file for one test. Never uses business.db."""
    database = Database(tmp_path / "test.db")
    database.initialize()
    return database


@pytest.fixture
def services(db):
    """One sample product (MILK01) already inserted, stock still 0."""
    products = ProductService(db)
    pid = products.add(
        Product(
            sku="MILK01",
            name="Milk 1L",
            cost_price=40,
            selling_price=55,
            reorder_level=5,
        )
    )
    return {
        "db": db,
        "products": products,
        "inventory": InventoryService(db),
        "purchases": PurchaseService(db),
        "sales": SalesService(db),
        "product_id": pid,
    }