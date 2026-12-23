# tests/test_sales_service.py

import pytest

from models.entities import LineItem
from utils.exceptions import InsufficientStockError


def test_purchase_increases_stock_then_sale_decreases(services):
    pid = services["product_id"]
    services["purchases"].record("Farm Co", [LineItem(pid, 10, 40)])
    assert services["inventory"].get_item(pid).quantity == 10

    services["sales"].record("Ali", [LineItem(pid, 3, 55)])
    assert services["inventory"].get_item(pid).quantity == 7


def test_sale_without_stock_fails(services):
    pid = services["product_id"]
    # Product exists but quantity is still 0 — selling must fail
    with pytest.raises(InsufficientStockError):
        services["sales"].record("Ali", [LineItem(pid, 1, 55)])