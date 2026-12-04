from copy import deepcopy
from pathlib import Path
import tempfile

import pytest
from fastapi.testclient import TestClient

from app.services import stock_history_store

_TEST_DATABASE_DIRECTORY = tempfile.TemporaryDirectory()
stock_history_store.DB_PATH = (
    Path(_TEST_DATABASE_DIRECTORY.name) / "stock-history.sqlite3"
)

from app.main import app
from app.services import product_service

client = TestClient(app)
_INITIAL_PRODUCTS = deepcopy(product_service._PRODUCTS)


@pytest.fixture(autouse=True)
def isolate_products_and_stock_history(monkeypatch, tmp_path):
    products = deepcopy(_INITIAL_PRODUCTS)
    monkeypatch.setattr(product_service, "_PRODUCTS", products)
    monkeypatch.setattr(
        stock_history_store, "DB_PATH", tmp_path / "stock-history.sqlite3"
    )
    stock_history_store.initialize_stock_history(products)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_products():
    response = client.get("/api/products")
    assert response.status_code == 200
    products = response.json()
    assert len(products) == 5
    android_mobile = next(product for product in products if product["id"] == 105)
    assert android_mobile["name"] == "Android Mobile"
    assert android_mobile["description"] == "Android mobile phone"
    assert android_mobile["condition"] == "New"
    assert android_mobile["stock_quantity"] == 12
    assert android_mobile["availability"] == "In stock"
    assert android_mobile["locations"] == [
        {"plant": "Delhi Plant", "stock_quantity": 7},
        {"plant": "Bengaluru Plant", "stock_quantity": 5},
    ]
    out_of_stock = next(product for product in products if product["id"] == 103)
    assert out_of_stock["availability"] == "Out of stock"


def test_create_product(monkeypatch):
    monkeypatch.setattr(product_service, "_PRODUCTS", list(product_service._PRODUCTS))
    response = client.post(
        "/api/products",
        json={
            "name": "Test Android Mobile",
            "category": "Mobiles",
            "price": 26000,
            "stock_quantity": 12,
        },
    )

    assert response.status_code == 201
    product = response.json()
    assert product["id"] == 106
    assert product["stock_quantity"] == 12
    assert product["availability"] == "In stock"
    assert product["locations"] == [
        {"plant": "Main Store", "stock_quantity": 12}
    ]
    history = client.get(
        f"/api/products/{product['id']}/stock-history"
    ).json()
    assert history["initial_stock_quantity"] == 12
    assert history["current_stock_quantity"] == 12
    assert history["updates"] == []

    restored_products = stock_history_store.load_persisted_products()
    restored_product = next(item for item in restored_products if item.id == 106)
    assert restored_product.name == "Test Android Mobile"
    assert restored_product.stock_quantity == 12

    update_response = client.patch(
        "/api/products/106/locations/Main%20Store/stock",
        json={"stock_quantity": 15},
    )
    assert update_response.status_code == 200
    restored_product = next(
        item
        for item in stock_history_store.load_persisted_products()
        if item.id == 106
    )
    assert restored_product.stock_quantity == 15
    assert len(stock_history_store.get_product_stock_history(106)["updates"]) == 1


def test_create_product_with_multiple_plant_locations(monkeypatch):
    monkeypatch.setattr(product_service, "_PRODUCTS", list(product_service._PRODUCTS))
    response = client.post(
        "/api/products",
        json={
            "name": "Multi-plant Product",
            "category": "Mobiles",
            "description": "A product stored at multiple plants",
            "price": 100,
            "condition": "Refurbished",
            "locations": [
                {"plant": " Mumbai Plant ", "stock_quantity": 3},
                {"plant": "Delhi Plant", "stock_quantity": 2},
            ],
        },
    )

    assert response.status_code == 201
    product = response.json()
    assert product["stock_quantity"] == 5
    assert product["condition"] == "Refurbished"
    assert product["locations"] == [
        {"plant": "Mumbai Plant", "stock_quantity": 3},
        {"plant": "Delhi Plant", "stock_quantity": 2},
    ]
    totals_response = client.get("/api/locations/stock-totals")
    assert {
        row["plant"]: row["stock_quantity"] for row in totals_response.json()
    } == {
        "Bengaluru Plant": 17,
        "Delhi Plant": 14,
        "Mumbai Plant": 27,
    }


def test_location_stock_totals():
    response = client.get("/api/locations/stock-totals")

    assert response.status_code == 200
    assert {
        row["plant"]: row["stock_quantity"] for row in response.json()
    } == {
        "Bengaluru Plant": 17,
        "Delhi Plant": 12,
        "Mumbai Plant": 24,
    }


def test_create_product_rejects_invalid_price_and_quantity():
    payload = {
        "name": "Invalid Product",
        "category": "Mobiles",
        "price": 100,
        "stock_quantity": 1,
    }
    for invalid_values in ({"price": 0}, {"stock_quantity": -1}):
        response = client.post("/api/products", json={**payload, **invalid_values})
        assert response.status_code == 422


def test_create_product_rejects_duplicate_plant_locations():
    response = client.post(
        "/api/products",
        json={
            "name": "Duplicate Plant Product",
            "category": "Mobiles",
            "price": 100,
            "locations": [
                {"plant": "Mumbai Plant", "stock_quantity": 1},
                {"plant": "mumbai plant", "stock_quantity": 2},
            ],
        },
    )

    assert response.status_code == 422


def test_search_products():
    response = client.get("/api/products?search=headphones")
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == 102


def test_product_not_found():
    response = client.get("/api/products/999")
    assert response.status_code == 404


def test_low_stock_products():
    response = client.get("/api/products/low-stock?threshold=5")
    assert response.status_code == 200
    assert {item["id"] for item in response.json()} == {102, 103}


def test_update_location_stock(monkeypatch):
    monkeypatch.setattr(product_service, "_PRODUCTS", list(product_service._PRODUCTS))
    response = client.patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 9},
    )

    assert response.status_code == 200
    product = response.json()
    assert product["stock_quantity"] == 14
    assert product["locations"] == [
        {"plant": "Mumbai Plant", "stock_quantity": 9},
        {"plant": "Delhi Plant", "stock_quantity": 5},
    ]


def test_update_location_stock_rejects_negative_quantity():
    response = client.patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": -1},
    )
    assert response.status_code == 422


def test_update_location_stock_rejects_quantity_above_safe_limit():
    response = TestClient(app, raise_server_exceptions=False).patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 9223372036854775808},
    )

    assert response.status_code == 422
    history = client.get("/api/products/101/stock-history").json()
    assert history["current_stock_quantity"] == 12
    assert history["updates"] == []


def test_update_location_stock_rejects_total_above_safe_limit():
    response = client.patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 9007199254740991},
    )

    assert response.status_code == 422
    history = client.get("/api/products/101/stock-history").json()
    assert history["current_stock_quantity"] == 12
    assert history["updates"] == []


def test_update_location_stock_product_not_found():
    response = client.patch(
        "/api/products/999/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 3},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}


def test_update_location_stock_plant_not_found():
    response = client.patch(
        "/api/products/101/locations/Unknown%20Plant/stock",
        json={"stock_quantity": 3},
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Plant location 'Unknown Plant' not found"}


def test_stock_history_records_initial_quantity_and_all_updates():
    response = client.patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 9},
    )
    assert response.status_code == 200
    response = client.patch(
        "/api/products/101/locations/Mumbai%20Plant/stock",
        json={"stock_quantity": 11},
    )
    assert response.status_code == 200

    history_response = client.get("/api/products/101/stock-history")
    assert history_response.status_code == 200
    history = history_response.json()
    assert history["initial_stock_quantity"] == 12
    assert history["current_stock_quantity"] == 16
    assert history["last_updated_at"] is not None
    location_history = {item["plant"]: item for item in history["locations"]}
    assert location_history["Delhi Plant"]["initial_stock_quantity"] == 5
    assert location_history["Delhi Plant"]["current_stock_quantity"] == 5
    assert location_history["Delhi Plant"]["last_updated_at"] is None
    assert location_history["Mumbai Plant"]["initial_stock_quantity"] == 7
    assert location_history["Mumbai Plant"]["current_stock_quantity"] == 11
    assert location_history["Mumbai Plant"]["last_updated_at"] is not None
    assert [
        (update["previous_quantity"], update["new_quantity"])
        for update in history["updates"]
    ] == [(7, 9), (9, 11)]

    restarted_products = deepcopy(_INITIAL_PRODUCTS)
    stock_history_store.initialize_stock_history(restarted_products)
    restarted_product = next(item for item in restarted_products if item.id == 101)
    assert restarted_product.stock_quantity == 16
    assert restarted_product.locations[0].stock_quantity == 11
    restarted_history = client.get("/api/products/101/stock-history").json()
    assert len(restarted_history["updates"]) == 2

    all_history_response = client.get("/api/stock-history")
    assert all_history_response.status_code == 200
    assert any(item["product_id"] == 101 for item in all_history_response.json())


def test_total_stock_update_is_recorded_for_each_plant():
    response = client.patch("/api/products/101/stock", json={"stock_quantity": 20})
    assert response.status_code == 200
    assert response.json()["stock_quantity"] == 20

    history = client.get("/api/products/101/stock-history").json()
    assert {
        (update["plant"], update["previous_quantity"], update["new_quantity"])
        for update in history["updates"]
    } == {
        ("Mumbai Plant", 7, 10),
        ("Delhi Plant", 5, 10),
    }


def test_stock_history_product_not_found():
    response = client.get("/api/products/999/stock-history")
    assert response.status_code == 404
    assert response.json() == {"detail": "Product not found"}
