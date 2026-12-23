# main.py
# This is the "front door" of the app: a text menu in the terminal.
# It does not contain business rules. It only asks questions and calls services.

from database.db import Database
from models.entities import LineItem, Product
from services.inventory_service import InventoryService
from services.llm_service import LLMService
from services.product_service import ProductService
from services.purchase_service import PurchaseService
from services.report_service import ReportService
from services.sales_service import SalesService
from utils.exceptions import AppError


class InventoryApp:
    """Holds one Database and all services for one run of the program."""

    def __init__(self):
        self.db = Database()
        self.db.initialize()  # create tables if this is the first run
        self.products = ProductService(self.db)
        self.inventory = InventoryService(self.db)
        self.purchases = PurchaseService(self.db)
        self.sales = SalesService(self.db)
        self.reports = ReportService(self.db)
        self.llm = LLMService(self.reports)

    def run(self) -> None:
        """Loop until the user chooses 0."""
        actions = {
            "1": self.add_product,
            "2": self.list_products,
            "3": self.view_inventory,
            "4": self.record_purchase,
            "5": self.record_sale,
            "6": self.show_report,
            "7": self.ask_llm,
        }
        while True:
            print(
                "\n=== Smart Inventory ===\n"
                "1. Add product\n"
                "2. List products\n"
                "3. View inventory\n"
                "4. Record purchase\n"
                "5. Record sale\n"
                "6. Financial report\n"
                "7. Ask AI about the business\n"
                "0. Exit"
            )
            choice = input("Choose: ").strip()
            if choice == "0":
                print("Bye.")
                return
            action = actions.get(choice)
            if not action:
                print("Invalid choice.")
                continue
            try:
                action()
            except AppError as exc:
                # ValidationError, NotFoundError, InsufficientStockError all inherit AppError
                print(f"Error: {exc}")
            except Exception as exc:
                print(f"Unexpected error: {exc}")

    def add_product(self) -> None:
        product = Product(
            sku=input("SKU: "),
            name=input("Name: "),
            category=input("Category: "),
            cost_price=float(input("Cost price: ")),
            selling_price=float(input("Selling price: ")),
            reorder_level=int(input("Reorder level: ") or 0),
        )
        pid = self.products.add(product)
        print(f"Added product id {pid}. Stock starts at 0 — record a purchase to add stock.")

    def list_products(self) -> None:
        items = self.products.list_all()
        if not items:
            print("No products yet.")
            return
        for p in items:
            print(
                f"[{p.id}] {p.sku} | {p.name} | cost {p.cost_price:.2f} | "
                f"price {p.selling_price:.2f} | margin {p.margin():.1f}%"
            )

    def view_inventory(self) -> None:
        items = self.inventory.list_all()
        if not items:
            print("No inventory yet.")
            return
        for item in items:
            flag = " LOW" if item.is_low_stock() else ""
            print(f"{item.sku} {item.name}: {item.quantity}{flag}")

    def _collect_lines(self, price_label: str) -> list[LineItem]:
        """
        Ask for SKU / qty / price until the user leaves SKU blank.
        price_label is "cost" for purchases or "price" for sales.
        Press Enter on the price to use the product's saved cost or selling price.
        """
        lines = []
        while True:
            sku = input("Product SKU (blank to finish): ").strip()
            if not sku:
                break
            product = self.products.get_by_sku(sku)
            qty = int(input("Quantity: "))
            default = product.cost_price if price_label == "cost" else product.selling_price
            raw = input(f"Unit {price_label} [{default}]: ").strip()
            price = float(raw) if raw else default
            lines.append(LineItem(product_id=product.id, quantity=qty, unit_price=price))
        return lines

    def record_purchase(self) -> None:
        supplier = input("Supplier: ")
        items = self._collect_lines("cost")
        pid = self.purchases.record(supplier, items)
        print(f"Purchase #{pid} saved. Stock updated.")

    def record_sale(self) -> None:
        customer = input("Customer: ")
        items = self._collect_lines("price")
        sid = self.sales.record(customer, items)
        print(f"Sale #{sid} saved. Stock updated.")

    def show_report(self) -> None:
        print(self.reports.format_text())

    def ask_llm(self) -> None:
        question = input("Your question: ")
        print(self.llm.ask(question))


# Only run the menu when you type: python main.py
# (not when another file imports InventoryApp)
if __name__ == "__main__":
    InventoryApp().run()