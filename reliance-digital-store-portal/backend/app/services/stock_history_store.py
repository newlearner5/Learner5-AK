from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Iterator

from app.models import Product


DB_PATH = Path(__file__).resolve().parents[2] / "stock_history.sqlite3"


@contextmanager
def _connection() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _create_tables(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS persisted_products (
            product_id INTEGER PRIMARY KEY,
            product_json TEXT NOT NULL
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS product_stock (
            product_id INTEGER NOT NULL,
            plant TEXT NOT NULL,
            initial_quantity INTEGER NOT NULL,
            current_quantity INTEGER NOT NULL,
            last_updated_at TEXT,
            PRIMARY KEY (product_id, plant)
        )
        """
    )
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS stock_update_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            plant TEXT NOT NULL,
            previous_quantity INTEGER NOT NULL,
            new_quantity INTEGER NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )


def initialize_stock_history(products: list[Product]) -> None:
    with _connection() as connection:
        _create_tables(connection)
        for product in products:
            for location in product.locations:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO product_stock
                        (product_id, plant, initial_quantity, current_quantity)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        product.id,
                        location.plant,
                        location.stock_quantity,
                        location.stock_quantity,
                    ),
                )
                saved_stock = connection.execute(
                    """
                    SELECT current_quantity FROM product_stock
                    WHERE product_id = ? AND plant = ?
                    """,
                    (product.id, location.plant),
                ).fetchone()
                location.stock_quantity = saved_stock["current_quantity"]
            product.stock_quantity = sum(
                location.stock_quantity for location in product.locations
            )


def register_product_stock(product: Product) -> None:
    with _connection() as connection:
        _create_tables(connection)
        connection.execute(
            """
            INSERT OR REPLACE INTO persisted_products (product_id, product_json)
            VALUES (?, ?)
            """,
            (product.id, product.model_dump_json()),
        )
        for location in product.locations:
            connection.execute(
                """
                INSERT OR IGNORE INTO product_stock
                    (product_id, plant, initial_quantity, current_quantity)
                VALUES (?, ?, ?, ?)
                """,
                (
                    product.id,
                    location.plant,
                    location.stock_quantity,
                    location.stock_quantity,
                ),
            )


def load_persisted_products() -> list[Product]:
    with _connection() as connection:
        _create_tables(connection)
        saved_products = connection.execute(
            "SELECT product_json FROM persisted_products ORDER BY product_id"
        ).fetchall()

    products = [
        Product.model_validate_json(row["product_json"])
        for row in saved_products
    ]
    initialize_stock_history(products)
    return products


def record_stock_updates(
    product_id: int, updates: list[tuple[str, int]]
) -> None:
    timestamp = datetime.now(timezone.utc).isoformat()
    with _connection() as connection:
        _create_tables(connection)
        for plant, new_quantity in updates:
            current = connection.execute(
                """
                SELECT current_quantity FROM product_stock
                WHERE product_id = ? AND plant = ?
                """,
                (product_id, plant),
            ).fetchone()
            if current is None:
                raise LookupError(
                    f"Stock history is not initialized for product {product_id} at {plant}"
                )
            previous_quantity = current["current_quantity"]
            connection.execute(
                """
                INSERT INTO stock_update_history
                    (product_id, plant, previous_quantity, new_quantity, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (product_id, plant, previous_quantity, new_quantity, timestamp),
            )
            connection.execute(
                """
                UPDATE product_stock
                SET current_quantity = ?, last_updated_at = ?
                WHERE product_id = ? AND plant = ?
                """,
                (new_quantity, timestamp, product_id, plant),
            )


def get_product_stock_history(product_id: int) -> dict | None:
    with _connection() as connection:
        _create_tables(connection)
        locations = connection.execute(
            """
            SELECT plant, initial_quantity, current_quantity, last_updated_at
            FROM product_stock
            WHERE product_id = ?
            ORDER BY plant COLLATE NOCASE
            """,
            (product_id,),
        ).fetchall()
        if not locations:
            return None

        updates = connection.execute(
            """
            SELECT id, plant, previous_quantity, new_quantity, updated_at
            FROM stock_update_history
            WHERE product_id = ?
            ORDER BY id
            """,
            (product_id,),
        ).fetchall()

    location_records = [dict(location) for location in locations]
    update_records = [dict(update) for update in updates]
    last_updated_at = max(
        (
            location["last_updated_at"]
            for location in location_records
            if location["last_updated_at"] is not None
        ),
        default=None,
    )
    return {
        "product_id": product_id,
        "initial_stock_quantity": sum(
            location["initial_quantity"] for location in location_records
        ),
        "current_stock_quantity": sum(
            location["current_quantity"] for location in location_records
        ),
        "last_updated_at": last_updated_at,
        "locations": [
            {
                "plant": location["plant"],
                "initial_stock_quantity": location["initial_quantity"],
                "current_stock_quantity": location["current_quantity"],
                "last_updated_at": location["last_updated_at"],
            }
            for location in location_records
        ],
        "updates": update_records,
    }
