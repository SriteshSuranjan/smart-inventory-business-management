# tests/test_product_service.py

import pytest

from models.entities import Product
from utils.exceptions import NotFoundError, ValidationError


def test_add_and_get_product(services):
    # SKU is stored in UPPERCASE, so "milk01" still finds MILK01
    product = services["products"].get_by_sku("milk01")
    assert product.name == "Milk 1L"
    assert product.sku == "MILK01"


def test_duplicate_sku_rejected(services):
    with pytest.raises(ValidationError):
        services["products"].add(
            Product(sku="MILK01", name="Other", cost_price=1, selling_price=2)
        )


def test_missing_product(services):
    with pytest.raises(NotFoundError):
        services["products"].get_by_sku("NOPE")