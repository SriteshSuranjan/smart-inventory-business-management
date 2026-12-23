# database/db.py
# Talks to SQLite (a database stored as one file: business.db).
# Other parts of the app will not write "CREATE TABLE" themselves — this file does it once.

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH

# SQL that creates every table we need.
# "IF NOT EXISTS" means: first run creates them; later runs do nothing (safe).
# PRAGMA foreign_keys = ON  →  SQLite will enforce "this product must exist".
SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sku TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    category TEXT DEFAULT '',
    unit TEXT DEFAULT 'pcs',
    cost_price REAL NOT NULL CHECK(cost_price >= 0),
    selling_price REAL NOT NULL CHECK(selling_price >= 0),
    reorder_level INTEGER NOT NULL DEFAULT 0 CHECK(reorder_level >= 0),
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS inventory (
    product_id INTEGER PRIMARY KEY,
    quantity INTEGER NOT NULL DEFAULT 0 CHECK(quantity >= 0),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier TEXT DEFAULT '',
    total_amount REAL NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS purchase_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_cost REAL NOT NULL CHECK(unit_cost >= 0),
    FOREIGN KEY (purchase_id) REFERENCES purchases(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);

CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer TEXT DEFAULT '',
    total_amount REAL NOT NULL,
    notes TEXT DEFAULT '',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS sale_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL CHECK(quantity > 0),
    unit_price REAL NOT NULL CHECK(unit_price >= 0),
    FOREIGN KEY (sale_id) REFERENCES sales(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id)
);
"""


class Database:
    """Small wrapper so the rest of the app does not repeat connect/close code."""

    def __init__(self, path: Path | None = None):
        # Default: business.db from config.py
        # Tests later can pass a temporary file so they never touch your real DB.
        self.path = Path(path) if path else DB_PATH

    def initialize(self) -> None:
        """Create tables if they are missing. Safe to call every time the app starts."""
        with self.connect() as conn:
            conn.executescript(SCHEMA)

    @contextmanager
    def connect(self):
        """
        Open a connection, give it to the caller, then commit or rollback.

        Usage later:
            with db.connect() as conn:
                conn.execute("SELECT ...")

        row_factory = sqlite3.Row  →  you can write row["name"] instead of row[2]
        """
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()    # save changes if nothing crashed
        except Exception:
            conn.rollback()  # undo changes if something crashed
            raise
        finally:
            conn.close()