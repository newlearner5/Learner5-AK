from threading import Lock

from app.models import (
    MAX_STOCK_QUANTITY,
    PlantStockSummary,
    Product,
    ProductCreate,
    ProductLocation,
)
from app.services.stock_history_store import (
    get_product_stock_history as read_product_stock_history,
    initialize_stock_history,
    load_persisted_products,
    record_stock_updates,
    register_product_stock,
)


_PRODUCTS = [
    Product(
        id=101,
        name="4K Smart Television",
        category="Televisions",
        description="4K UHD LED smart television",
        price=42999,
        stock_quantity=12,
        locations=[
            ProductLocation(plant="Mumbai Plant", stock_quantity=7),
            ProductLocation(plant="Delhi Plant", stock_quantity=5),
        ],
    ),
    Product(
        id=102,
        name="Wireless Headphones",
        category="Audio",
        description="Wireless over-ear headphones",
        price=2499,
        stock_quantity=4,
        locations=[
            ProductLocation(plant="Mumbai Plant", stock_quantity=2),
            ProductLocation(plant="Bengaluru Plant", stock_quantity=2),
        ],
    ),
    Product(
        id=103,
        name="Front Load Washing Machine",
        category="Appliances",
        description="Front-loading washing machine",
        price=31990,
        stock_quantity=0,
        locations=[ProductLocation(plant="Delhi Plant", stock_quantity=0)],
    ),
    Product(
        id=104,
        name="Android Smartphone",
        category="Mobiles",
        description="5G Android smartphone",
        price=18999,
        stock_quantity=25,
        locations=[
            ProductLocation(plant="Mumbai Plant", stock_quantity=15),
            ProductLocation(plant="Bengaluru Plant", stock_quantity=10),
        ],
    ),
    Product(
        id=105,
        name="Android Mobile",
        category="Mobiles",
        description="Android mobile phone",
        price=26000,
        stock_quantity=12,
        locations=[
            ProductLocation(plant="Delhi Plant", stock_quantity=7),
            ProductLocation(plant="Bengaluru Plant", stock_quantity=5),
        ],
    ),
]
_PRODUCTS_LOCK = Lock()
initialize_stock_history(_PRODUCTS)
_PERSISTED_PRODUCTS = load_persisted_products()
_PRODUCT_IDS = {product.id for product in _PRODUCTS}
_PRODUCTS.extend(
    product for product in _PERSISTED_PRODUCTS if product.id not in _PRODUCT_IDS
)


def add_product(product_data: ProductCreate) -> Product:
    with _PRODUCTS_LOCK:
        locations = product_data.locations or [
            ProductLocation(
                plant="Main Store",
                stock_quantity=product_data.stock_quantity or 0,
            )
        ]
        product = Product(
            id=max((item.id for item in _PRODUCTS), default=100) + 1,
            name=product_data.name,
            category=product_data.category,
            description=product_data.description,
            price=product_data.price,
            stock_quantity=sum(location.stock_quantity for location in locations),
            condition=product_data.condition,
            locations=locations,
        )
        register_product_stock(product)
        _PRODUCTS.append(product)
        return product


def list_location_stock_totals() -> list[PlantStockSummary]:
    totals: dict[str, tuple[str, int]] = {}
    for product in _PRODUCTS:
        if not product.active:
            continue
        for location in product.locations:
            key = location.plant.casefold()
            plant, quantity = totals.get(key, (location.plant, 0))
            totals[key] = (plant, quantity + location.stock_quantity)

    return [
        PlantStockSummary(plant=plant, stock_quantity=quantity)
        for plant, quantity in sorted(totals.values(), key=lambda item: item[0].casefold())
    ]


def list_products(search: str | None = None) -> list[Product]:
    products = [product for product in _PRODUCTS if product.active]
    if search:
        term = search.strip().casefold()
        products = [product for product in products if term in product.name.casefold()]
    return products


def get_product(product_id: int) -> Product | None:
    return next((product for product in _PRODUCTS if product.id == product_id), None)


def update_product_stock(product_id: int, stock_quantity: int) -> Product | None:
    with _PRODUCTS_LOCK:
        product = get_product(product_id)
        if product is None:
            return None

        if len(product.locations) == 1:
            quantities = [stock_quantity]
        else:
            remaining = stock_quantity
            quantities = []
            for index, location in enumerate(product.locations):
                if index == len(product.locations) - 1:
                    quantities.append(remaining)
                else:
                    share = stock_quantity // len(product.locations)
                    quantities.append(share)
                    remaining -= share
        record_stock_updates(
            product_id,
            [
                (location.plant, quantity)
                for location, quantity in zip(product.locations, quantities)
            ],
        )
        for location, quantity in zip(product.locations, quantities):
            location.stock_quantity = quantity
        product.stock_quantity = stock_quantity
        return product


def update_location_stock(
    product_id: int, plant: str, stock_quantity: int
) -> Product | None:
    with _PRODUCTS_LOCK:
        product = get_product(product_id)
        if product is None:
            return None

        normalized_plant = plant.strip().casefold()
        location = next(
            (
                item
                for item in product.locations
                if item.plant.casefold() == normalized_plant
            ),
            None,
        )
        if location is None:
            return product

        updated_total = (
            product.stock_quantity - location.stock_quantity + stock_quantity
        )
        if updated_total > MAX_STOCK_QUANTITY:
            raise ValueError(
                f"Total stock quantity must not exceed {MAX_STOCK_QUANTITY}"
            )

        record_stock_updates(
            product_id, [(location.plant, stock_quantity)]
        )
        location.stock_quantity = stock_quantity
        product.stock_quantity = updated_total
        return product


def get_product_stock_history(product_id: int) -> dict | None:
    return read_product_stock_history(product_id)
def list_low_stock_products(threshold: int = 5) -> list[Product]:
    return [
        product
        for product in _PRODUCTS
        if product.active and product.stock_quantity <= threshold
    ]
