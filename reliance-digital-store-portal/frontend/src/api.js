const API_BASE_URL = "http://127.0.0.1:8000";

export async function fetchProducts(searchTerm = "") {
  const query = searchTerm ? `?search=${encodeURIComponent(searchTerm)}` : "";
  const response = await fetch(`${API_BASE_URL}/api/products${query}`);
  if (!response.ok) {
    throw new Error("Unable to load products");
  }
  return response.json();
}

export async function fetchLocationStockTotals() {
  const response = await fetch(`${API_BASE_URL}/api/locations/stock-totals`);
  if (!response.ok) {
    throw new Error("Unable to load plant stock totals");
  }
  return response.json();
}

export async function fetchProductStockHistories() {
  const response = await fetch(`${API_BASE_URL}/api/stock-history`);
  if (!response.ok) {
    throw new Error("Unable to load stock update history");
  }
  return response.json();
}

export async function createProduct(product) {
  const response = await fetch(`${API_BASE_URL}/api/products`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(product),
  });
  const result = await response.json();
  if (!response.ok) {
    const detail = result.detail;
    const message = Array.isArray(detail)
      ? detail.map((issue) => issue.msg).join(", ")
      : detail;
    throw new Error(message || "Unable to add product");
  }
  return result;
}

export async function updateLocationStock(productId, plant, stockQuantity) {
  const response = await fetch(
    `${API_BASE_URL}/api/products/${productId}/locations/${encodeURIComponent(plant)}/stock`,
    {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ stock_quantity: stockQuantity }),
    },
  );
  const result = await response.json();
  if (!response.ok) {
    const detail = result.detail;
    const message = Array.isArray(detail)
      ? detail.map((issue) => issue.msg).join(", ")
      : detail;
    throw new Error(message || "Unable to update stock");
  }
  return result;
}
