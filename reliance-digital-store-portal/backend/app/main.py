from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    LocationStockUpdate,
    PlantStockSummary,
    Product,
    ProductCreate,
    ProductStockHistory,
    StockUpdate,
)
from app.services.product_service import (
    add_product,
    get_product,
    get_product_stock_history,
    list_location_stock_totals,
    list_low_stock_products,
    list_products,
    update_location_stock,
    update_product_stock,
)

app = FastAPI(title="Reliance Digital Store Operations API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/products", response_model=list[Product])
def get_products(search: str | None = None):
    return list_products(search)


@app.get("/api/locations/stock-totals", response_model=list[PlantStockSummary])
def get_location_stock_totals():
    return list_location_stock_totals()


@app.post("/api/products", response_model=Product, status_code=201)
def create_product(product_data: ProductCreate):
    return add_product(product_data)


@app.get("/api/products/low-stock", response_model=list[Product])
def get_low_stock_products(threshold: int = Query(default=5, ge=0)):
    return list_low_stock_products(threshold)


@app.get("/api/products/{product_id}", response_model=Product)
def get_product_by_id(product_id: int):
    product = get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.get(
    "/api/products/{product_id}/stock-history",
    response_model=ProductStockHistory,
)
def get_product_stock_history_by_id(product_id: int):
    product = get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    history = get_product_stock_history(product_id)
    if history is None:
        raise HTTPException(
            status_code=404,
            detail="Stock history not found for product",
        )
    return history


@app.get(
    "/api/stock-history",
    response_model=list[ProductStockHistory],
)
def get_all_product_stock_history():
    return [
        history
        for product in list_products()
        if (history := get_product_stock_history(product.id)) is not None
    ]


def _update_product_stock(product_id: int, update: StockUpdate):
    product = update_product_stock(product_id, update.stock_quantity)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.patch("/api/products/{product_id}/stock", response_model=Product)
@app.put("/api/products/{product_id}/stock", response_model=Product)
def update_product_stock_quantity(product_id: int, update: StockUpdate):
    return _update_product_stock(product_id, update)


@app.patch("/api/products/{product_id}", response_model=Product)
@app.put("/api/products/{product_id}", response_model=Product)
def update_product_resource_stock(product_id: int, update: StockUpdate):
    return _update_product_stock(product_id, update)


@app.patch(
    "/api/products/{product_id}/locations/{plant}/stock",
    response_model=Product,
)
def update_location_stock_quantity(
    product_id: int, plant: str, update: LocationStockUpdate
):
    product = get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    try:
        updated = update_location_stock(product_id, plant, update.stock_quantity)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    if updated is None:
        raise HTTPException(status_code=404, detail="Product not found")

    matching_location = next(
        (
            location
            for location in updated.locations
            if location.plant.casefold() == plant.strip().casefold()
        ),
        None,
    )
    if matching_location is None:
        raise HTTPException(
            status_code=404,
            detail=f"Plant location '{plant}' not found",
        )
    return updated
