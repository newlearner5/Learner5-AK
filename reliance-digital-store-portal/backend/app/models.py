from datetime import datetime
from typing import Literal, Self

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator


ProductCondition = Literal["New", "Used", "Refurbished"]
MAX_STOCK_QUANTITY = 2**53 - 1


class ProductLocation(BaseModel):
    plant: str = Field(min_length=1)
    stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)

    @field_validator("plant")
    @classmethod
    def normalize_plant(cls, value: str) -> str:
        plant = value.strip()
        if not plant:
            raise ValueError("Plant name must not be empty")
        return plant


def validate_unique_plants(locations: list[ProductLocation]) -> list[ProductLocation]:
    plant_names = [location.plant.casefold() for location in locations]
    if len(plant_names) != len(set(plant_names)):
        raise ValueError("Each plant may only be listed once per product")
    return locations


class Product(BaseModel):
    id: int
    name: str
    category: str
    description: str = ""
    price: float = Field(gt=0)
    stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    condition: ProductCondition = "New"
    locations: list[ProductLocation] = Field(min_length=1)
    active: bool = True

    @field_validator("locations")
    @classmethod
    def require_unique_plants(
        cls, locations: list[ProductLocation]
    ) -> list[ProductLocation]:
        return validate_unique_plants(locations)

    @model_validator(mode="after")
    def validate_total_stock(self) -> Self:
        location_total = sum(location.stock_quantity for location in self.locations)
        if location_total != self.stock_quantity:
            raise ValueError("stock_quantity must equal the sum of location quantities")
        return self

    @computed_field
    @property
    def availability(self) -> Literal["In stock", "Out of stock"]:
        return "In stock" if self.stock_quantity > 0 else "Out of stock"


class PlantStockSummary(BaseModel):
    plant: str
    stock_quantity: int = Field(ge=0)


class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    category: str = Field(min_length=1)
    description: str = ""
    price: float = Field(gt=0)
    condition: ProductCondition = "New"
    locations: list[ProductLocation] | None = Field(default=None, min_length=1)
    stock_quantity: int | None = Field(
        default=None, ge=0, le=MAX_STOCK_QUANTITY
    )

    @field_validator("locations")
    @classmethod
    def require_unique_plants(
        cls, locations: list[ProductLocation] | None
    ) -> list[ProductLocation] | None:
        return validate_unique_plants(locations) if locations is not None else None

    @model_validator(mode="after")
    def validate_inventory(self) -> Self:
        if self.locations is None and self.stock_quantity is None:
            raise ValueError("Provide stock_quantity or at least one plant location")
        if (
            self.locations is not None
            and sum(location.stock_quantity for location in self.locations)
            > MAX_STOCK_QUANTITY
        ):
            raise ValueError(
                f"Total stock quantity must not exceed {MAX_STOCK_QUANTITY}"
            )
        if (
            self.locations is not None
            and self.stock_quantity is not None
            and sum(location.stock_quantity for location in self.locations)
            != self.stock_quantity
        ):
            raise ValueError("stock_quantity must equal the sum of location quantities")
        return self


class StockUpdate(BaseModel):
    stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)


class LocationStockUpdate(BaseModel):
    stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)


class StockHistoryLocation(BaseModel):
    plant: str
    initial_stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    current_stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    last_updated_at: datetime | None


class StockHistoryEntry(BaseModel):
    id: int
    plant: str
    previous_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    new_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    updated_at: datetime


class ProductStockHistory(BaseModel):
    product_id: int
    initial_stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    current_stock_quantity: int = Field(ge=0, le=MAX_STOCK_QUANTITY)
    last_updated_at: datetime | None
    locations: list[StockHistoryLocation]
    updates: list[StockHistoryEntry]
