# seed.py
# Puts sample products + one purchase + two sales into business.db.
# Run: python seed.py
# Safe: if any product already exists, we skip (no duplicates).

from database.db import Database
from models.entities import LineItem, Product
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.sales_service import SalesService

# Invented shop data — not copied from a real store.
SAMPLE_PRODUCTS = [
    Product(sku="MILK01", name="Milk 1L", category="Dairy", cost_price=40, selling_price=55, reorder_level=10),
    Product(sku="BREAD01", name="White bread", category="Bakery", cost_price=20, selling_price=35, reorder_level=15),
    Product(sku="EGGS12", name="Eggs dozen", category="Dairy", cost_price=80, selling_price=110, reorder_level=8),
    Product(sku="SOAP01", name="Hand soap", category="Household", cost_price=50, selling_price=85, reorder_level=5),
    Product(sku="RICE05", name="Rice 5kg", category="Grocery", cost_price=400, selling_price=520, reorder_level=4),
]


def main() -> None:
    db = Database()
    db.initialize()
    products = ProductService(db)
    purchases = PurchaseService(db)
    sales = SalesService(db)

    existing = products.list_all()
    if existing:
        print("Database already has products. Seed skipped.")
        print("To start over: delete business.db, then run: python seed.py")
        for p in existing:
            print(f"  already there: {p.sku} {p.name}")
        return

    ids = {}
    for p in SAMPLE_PRODUCTS:
        ids[p.sku] = products.add(p)
        print(f"Added {p.sku} — {p.name}")

    # Opening stock (this is how quantity becomes more than 0)
    purchases.record(
        "Demo Supplier",
        [
            LineItem(ids["MILK01"], 40, 40),
            LineItem(ids["BREAD01"], 30, 20),
            LineItem(ids["EGGS12"], 20, 80),
            LineItem(ids["SOAP01"], 15, 50),
            LineItem(ids["RICE05"], 10, 400),
        ],
        notes="Opening stock",
    )
    print("Recorded opening purchase")

    sales.record("Walk-in", [LineItem(ids["MILK01"], 6, 55), LineItem(ids["BREAD01"], 4, 35)])
    sales.record("Ayesha", [LineItem(ids["EGGS12"], 2, 110), LineItem(ids["SOAP01"], 1, 85)])
    print("Recorded sample sales")
    print("Done. Run: python main.py")


if __name__ == "__main__":
    main()