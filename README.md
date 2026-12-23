# Smart Inventory & Business Management System

A terminal-based shop manager built with **Python**, **OOP**, and **SQLite**.

You can:

- add products (SKU, prices, reorder level)
- track inventory
- record purchases (stock goes up)
- record sales (stock goes down; blocked if not enough stock)
- see a financial report (revenue, COGS, gross profit, inventory value, low stock)
- ask natural-language questions about the shop
- run automated tests with **Pytest**

Input is validated. Custom errors (`ValidationError`, `NotFoundError`, `InsufficientStockError`) are shown as clear messages instead of a crash.

## Features

| Area | What it does |
|------|----------------|
| Products | Unique SKU, cost price, selling price, margin |
| Inventory | Quantity per product, low-stock flag |
| Purchases | Supplier bill + stock increase in one transaction |
| Sales | Customer bill + stock decrease in one transaction |
| Reports | Revenue, COGS, profit, purchase spend, stock value |
| Q&A | OpenAI if a key and credits exist; otherwise local answers from the same snapshot (no payment required) |
| Tests | Pytest uses a temporary database, not `business.db` |

## Project structure

```text
smart-inventory-business-management/
├── main.py
├── seed.py
├── config.py
├── requirements.txt
├── pytest.ini
├── database/
│   └── db.py
├── models/
│   └── entities.py
├── services/
│   ├── product_service.py
│   ├── inventory_service.py
│   ├── purchase_service.py
│   ├── sales_service.py
│   ├── report_service.py
│   └── llm_service.py
├── utils/
│   ├── exceptions.py
│   └── validators.py
└── tests/
    ├── conftest.py
    ├── test_validators.py
    ├── test_product_service.py
    └── test_sales_service.py
```

## Requirements

- Python 3.10+ (developed on 3.14)
- A virtual environment is recommended

Python packages (see `requirements.txt`):

- `python-dotenv`
- `openai` (optional live API)
- `pytest`

SQLite is included with Python. You do **not** install a separate database server.

## Setup (Windows)

```bash
cd D:\Mine\PYTHON\smart-inventory-business-management
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

You should see `(.venv)` at the start of the prompt. Keep it on while you run the app or tests.

**Mac / Linux:** `python3 -m venv .venv` then `source .venv/bin/activate`.

## Run the app

```bash
python main.py
```

Menu:

1. Add product
2. List products
3. View inventory
4. Record purchase
5. Record sale
6. Financial report
7. Ask AI about the business
0. Exit

**Typical flow**

1. Add a product (stock starts at **0**)
2. Record a **purchase** so stock increases
3. Record a **sale**
4. Open the financial report

New products cannot be sold until you buy stock.

## Sample data

```bash
python seed.py
python main.py
```

If products already exist, seed **skips** so SKUs are not duplicated.

To start over:

```bash
del business.db
python seed.py
```

(`rm business.db` on Mac/Linux)

All sample names and prices are invented. Nothing is scraped from a real store.

## Tests

```bash
python -m pytest -q
```

Tests create a throwaway SQLite file. They do **not** use `business.db`.

## Optional: OpenAI (menu 7)

Live LLM calls need an API key **and** account credit.

1. Create a key at [OpenAI API keys](https://platform.openai.com/api-keys)
2. Create a file named `.env` in the project root:

```text
OPENAI_API_KEY=sk-your-key-here
OPENAI_MODEL=gpt-4o-mini
```

- No quotes
- No spaces around `=`
- Never commit `.env` or paste the key in chat / GitHub

If there is **no key**, or OpenAI returns **no credits (HTTP 429)**, menu 7 still answers using **local shop data** (profit, revenue, stock, low stock). The rest of the app does not need OpenAI.

## How data is stored

Everything lives in **`business.db`** (SQLite file in this folder).

```text
You / seed.py
    -> products          (catalog)
    -> purchase          -> inventory +
    -> sale              -> inventory -
    -> ReportService     (totals)
    -> LLM / local Q&A   (same snapshot, not the public internet)
```

Purchases and sales update the bill **and** stock in the same transaction.

## Example

| SKU | Name | Cost | Sell | Reorder |
|-----|------|------|------|---------|
| MILK01 | Milk 1L | 40 | 55 | 10 |

- Buy 5 at cost 40 -> spend 200, stock +5
- Sell 2 at 55 -> revenue 110, COGS 80, profit 30

## Git

Suggested `.gitignore`:

```text
.venv/
.env
business.db
__pycache__/
.pytest_cache/
*.pyc
.vscode/
```

Do not publish API keys.

## Web UI (Streamlit)

Same database as the terminal app (`business.db`).

```bash
python -m pip install streamlit
streamlit run app.py
```

Opens in the browser (usually http://localhost:8501). Stop with Ctrl+C.

## Assignment mapping

| Requirement | Where |
|-------------|--------|
| Python + OOP | `models/entities.py`, service classes, `InventoryApp` |
| SQLite | `database/db.py` |
| Product / inventory / purchase / sales | `services/` + `main.py` |
| Web UI | `app.py` (Streamlit) |
| Financial reporting | `ReportService` |
| LLM / NL queries | `LLMService` |
| Validation | `utils/validators.py` |
| Exception handling | `utils/exceptions.py` + menu try/except |
| Pytest | `tests/` |

## License

For coursework / personal use unless you add another license.