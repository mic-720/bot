"""SQLite persistence for tracked products and their observed prices."""
from __future__ import annotations
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from config import DATABASE_PATH, ensure_directories

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    platform TEXT NOT NULL,
    url TEXT NOT NULL UNIQUE,
    date_added TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);
CREATE TABLE IF NOT EXISTS price_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    price_paise INTEGER,
    original_price_paise INTEGER,
    availability TEXT,
    checked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_price_history_product_checked
    ON price_history(product_id, checked_at DESC);
"""

@contextmanager
def connection(database_path: Path = DATABASE_PATH) -> Iterator[sqlite3.Connection]:
    ensure_directories()
    conn = sqlite3.connect(database_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except sqlite3.Error:
        conn.rollback()
        raise
    finally:
        conn.close()

def initialise_database(database_path: Path = DATABASE_PATH) -> None:
    with connection(database_path) as conn:
        conn.executescript(SCHEMA)

def add_product(name: str, platform: str, url: str, database_path: Path = DATABASE_PATH) -> int:
    """Save a product and return its ID. A duplicate URL raises IntegrityError."""
    with connection(database_path) as conn:
        cursor = conn.execute(
            "INSERT INTO products (name, platform, url) VALUES (?, ?, ?)",
            (name, platform, url),
        )
        return int(cursor.lastrowid)

def list_products(database_path: Path = DATABASE_PATH) -> list[sqlite3.Row]:
    with connection(database_path) as conn:
        return conn.execute("SELECT id, name, platform, url, date_added, active FROM products ORDER BY id DESC").fetchall()

def price_history(product_id: int, database_path: Path = DATABASE_PATH) -> list[sqlite3.Row]:
    with connection(database_path) as conn:
        return conn.execute("SELECT product_id, price_paise, original_price_paise, availability, checked_at FROM price_history WHERE product_id = ? ORDER BY checked_at DESC", (product_id,)).fetchall()
