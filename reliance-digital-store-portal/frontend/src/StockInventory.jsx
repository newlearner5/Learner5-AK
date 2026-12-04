import React, { useState } from "react";
import { updateLocationStock } from "./api.js";
import "./StockInventory.css";

const MAX_STOCK_QUANTITY = Number.MAX_SAFE_INTEGER;

function formatDate(value) {
  return value ? new Date(value).toLocaleString() : "Never";
}

export default function StockInventory({
  products,
  plantTotals,
  isLoading,
  errorMessage,
  onStockUpdated,
  stockHistories,
}) {
  const [stockValues, setStockValues] = useState({});
  const [updatingKey, setUpdatingKey] = useState("");
  const [updateError, setUpdateError] = useState("");
  const [expandedProductId, setExpandedProductId] = useState(null);
  const historyByProductId = Object.fromEntries(
    stockHistories.map((history) => [history.product_id, history]),
  );
  const totalStock = products.reduce(
    (total, product) => total + product.stock_quantity,
    0,
  );
  const outOfStockCount = products.filter(
    (product) => product.stock_quantity === 0,
  ).length;

  async function handleStockUpdate(product, location) {
    const key = `${product.id}-${location.plant}`;
    const enteredValue = stockValues[key] ?? String(location.stock_quantity);
    const stockQuantity = Number(enteredValue);

    if (
      enteredValue.trim() === "" ||
      !Number.isSafeInteger(stockQuantity) ||
      stockQuantity < 0 ||
      stockQuantity > MAX_STOCK_QUANTITY
    ) {
      setUpdateError(
        `Enter a whole stock quantity between 0 and ${MAX_STOCK_QUANTITY.toLocaleString("en-IN")}.`,
      );
      return;
    }

    setUpdateError("");
    setUpdatingKey(key);
    try {
      const updatedProduct = await updateLocationStock(
        product.id,
        location.plant,
        stockQuantity,
      );
      onStockUpdated(updatedProduct, location.plant);
    } catch (error) {
      setUpdateError(error.message);
    } finally {
      setUpdatingKey("");
    }
  }

  if (isLoading) {
    return <p className="stock-page__message">Loading stock inventory...</p>;
  }

  if (errorMessage) {
    return (
      <p className="stock-page__message stock-page__message--error" role="alert">
        {errorMessage}
      </p>
    );
  }

  return (
    <section aria-labelledby="stock-inventory-title" className="stock-page">
      <header className="stock-page__header">
        <div>
          <p className="stock-page__eyebrow">Inventory management</p>
          <h2 id="stock-inventory-title">Stock inventory</h2>
          <p className="stock-page__intro">
            Review availability by plant, update quantities, and follow every
            stock change.
          </p>
        </div>
        <div className="stock-page__product-count">
          <strong>{products.length}</strong>
          <span>{products.length === 1 ? "product" : "products"}</span>
        </div>
      </header>

      {updateError && (
        <p className="stock-page__message stock-page__message--error" role="alert">
          {updateError}
        </p>
      )}

      <section aria-label="Inventory summary" className="stock-page__summary">
        <article className="stock-page__summary-card stock-page__summary-card--primary">
          <span className="stock-page__summary-label">Total units</span>
          <strong>{totalStock.toLocaleString("en-IN")}</strong>
          <span>Across all listed products</span>
        </article>
        <article className="stock-page__summary-card">
          <span className="stock-page__summary-label">Plants</span>
          <strong>{plantTotals.length}</strong>
          <span>With tracked inventory</span>
        </article>
        <article className="stock-page__summary-card">
          <span className="stock-page__summary-label">Out of stock</span>
          <strong>{outOfStockCount}</strong>
          <span>Products needing attention</span>
        </article>
      </section>

      <section aria-labelledby="plant-stock-title" className="stock-page__plants">
        <div className="stock-page__section-heading">
          <div>
            <h3 id="plant-stock-title">Stock by plant</h3>
            <p>Combined quantities across all products</p>
          </div>
        </div>
        {plantTotals.length > 0 ? (
          <div className="stock-page__plant-totals">
            {plantTotals.map((plant) => (
              <article className="stock-page__plant-total" key={plant.plant}>
                <span>{plant.plant}</span>
                <strong>{plant.stock_quantity.toLocaleString("en-IN")}</strong>
                <small>units</small>
              </article>
            ))}
          </div>
        ) : (
          <p className="stock-page__empty">No plant stock totals available.</p>
        )}
      </section>

      <section aria-label="Product inventory" className="stock-page__products">
        <div className="stock-page__section-heading">
          <div>
            <h3>Products</h3>
            <p>Stock levels and controls for each product</p>
          </div>
        </div>

        {products.length > 0 ? (
          <div className="stock-page__product-list">
            {products.map((product) => {
              const history = historyByProductId[product.id];
              const isExpanded = expandedProductId === product.id;

              return (
                <article className="stock-product" key={product.id}>
                  <div className="stock-product__header">
                    <div className="stock-product__identity">
                      <span className="stock-product__category">
                        {product.category}
                      </span>
                      <h4>{product.name}</h4>
                      {product.description && (
                        <p className="stock-product__description">
                          {product.description}
                        </p>
                      )}
                    </div>
                    <div
                      className={`stock-product__status ${
                        product.stock_quantity > 0
                          ? "stock-product__status--available"
                          : "stock-product__status--empty"
                      }`}
                    >
                      {product.stock_quantity > 0
                        ? "In stock"
                        : "Out of stock"}
                    </div>
                  </div>

                  <div className="stock-product__metrics">
                    <div>
                      <span>Total available</span>
                      <strong>
                        {product.stock_quantity.toLocaleString("en-IN")}{" "}
                        <small>units</small>
                      </strong>
                    </div>
                    <div>
                      <span>Initial stock</span>
                      <strong>
                        {history?.initial_stock_quantity?.toLocaleString(
                          "en-IN",
                        ) ?? "—"}
                      </strong>
                    </div>
                    <div>
                      <span>Last updated</span>
                      <strong className="stock-product__last-updated">
                        {formatDate(history?.last_updated_at)}
                      </strong>
                    </div>
                    <div>
                      <span>Condition · Price</span>
                      <strong>
                        {product.condition} · ₹
                        {product.price.toLocaleString("en-IN")}
                      </strong>
                    </div>
                  </div>

                  <div className="stock-product__locations">
                    <h5>Plant quantities</h5>
                    <div className="stock-product__location-list">
                      {product.locations.map((location) => {
                        const key = `${product.id}-${location.plant}`;
                        const isAvailable = location.stock_quantity > 0;

                        return (
                          <div
                            className="stock-location"
                            key={location.plant}
                          >
                            <div className="stock-location__details">
                              <strong>{location.plant}</strong>
                              <span
                                className={
                                  isAvailable
                                    ? "stock-location__availability"
                                    : "stock-location__availability stock-location__availability--empty"
                                }
                              >
                                {isAvailable ? "Available" : "Out of stock"}
                              </span>
                            </div>
                            <label className="stock-location__quantity">
                              <span className="stock-page__visually-hidden">
                                Quantity at {location.plant}
                              </span>
                              <input
                                aria-label={`Stock quantity for ${product.name} at ${location.plant}`}
                                max={MAX_STOCK_QUANTITY}
                                min="0"
                                onChange={(event) =>
                                  setStockValues((current) => ({
                                    ...current,
                                    [key]: event.target.value,
                                  }))
                                }
                                step="1"
                                type="number"
                                value={
                                  stockValues[key] ??
                                  String(location.stock_quantity)
                                }
                              />
                              <span>units</span>
                            </label>
                            <button
                              className="stock-location__update"
                              disabled={updatingKey === key}
                              onClick={() =>
                                handleStockUpdate(product, location)
                              }
                              type="button"
                            >
                              {updatingKey === key ? "Saving..." : "Update"}
                            </button>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  <div className="stock-product__footer">
                    <span>
                      {history?.updates.length ?? 0}{" "}
                      {(history?.updates.length ?? 0) === 1
                        ? "stock update"
                        : "stock updates"}{" "}
                      recorded
                    </span>
                    <button
                      aria-expanded={isExpanded}
                      className="stock-product__history-toggle"
                      onClick={() =>
                        setExpandedProductId((current) =>
                          current === product.id ? null : product.id,
                        )
                      }
                      type="button"
                    >
                      {isExpanded ? "Hide history" : "View history"}
                      <span aria-hidden="true">{isExpanded ? "−" : "+"}</span>
                    </button>
                  </div>

                  {isExpanded && (
                    <div className="stock-history">
                      <h5>Stock history</h5>
                      <div className="stock-history__baselines">
                        {history?.locations.map((location) => (
                          <div key={location.plant}>
                            <span>{location.plant}</span>
                            <strong>
                              {location.initial_stock_quantity} initial
                            </strong>
                            <small>
                              {location.current_stock_quantity} currently
                            </small>
                          </div>
                        ))}
                      </div>
                      {history?.updates.length ? (
                        <div className="stock-history__table-wrap">
                          <table className="stock-history__table">
                            <thead>
                              <tr>
                                <th scope="col">Date and time</th>
                                <th scope="col">Plant</th>
                                <th scope="col">Previous</th>
                                <th scope="col">Updated to</th>
                              </tr>
                            </thead>
                            <tbody>
                              {history.updates.map((update) => (
                                <tr key={update.id}>
                                  <td>{formatDate(update.updated_at)}</td>
                                  <td>{update.plant}</td>
                                  <td>{update.previous_quantity}</td>
                                  <td>{update.new_quantity}</td>
                                </tr>
                              ))}
                            </tbody>
                          </table>
                        </div>
                      ) : (
                        <p className="stock-history__empty">
                          No stock changes have been recorded for this product
                          yet.
                        </p>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        ) : (
          <p className="stock-page__empty">
            No products found in the stock inventory.
          </p>
        )}
      </section>
    </section>
  );
}
