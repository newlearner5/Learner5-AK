import React, { useEffect, useState } from "react";
import {
  fetchLocationStockTotals,
  fetchProductStockHistories,
  fetchProducts,
} from "./api.js";
import AddInventory from "./AddInventory.jsx";
import StockInventory from "./StockInventory.jsx";

export default function App() {
  const [products, setProducts] = useState([]);
  const [inventoryProducts, setInventoryProducts] = useState([]);
  const [plantTotals, setPlantTotals] = useState([]);
  const [stockHistories, setStockHistories] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [isLoading, setIsLoading] = useState(true);
  const [page, setPage] = useState("catalogue");
  const [refreshVersion, setRefreshVersion] = useState(0);
  const [noticeMessage, setNoticeMessage] = useState("");

  useEffect(() => {
    let isMounted = true;

    async function loadProducts() {
      try {
        setIsLoading(true);
        const [result, allProducts, totals, histories] = await Promise.all([
          fetchProducts(searchTerm),
          fetchProducts(),
          fetchLocationStockTotals(),
          fetchProductStockHistories(),
        ]);
        if (isMounted) {
          setProducts(result);
          setInventoryProducts(allProducts);
          setPlantTotals(totals);
          setStockHistories(histories);
          setErrorMessage("");
        }
      } catch (error) {
        if (isMounted) {
          setErrorMessage(error.message);
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    }

    loadProducts();
    return () => {
      isMounted = false;
    };
  }, [searchTerm, refreshVersion]);

  function handleProductAdded(product) {
    setNoticeMessage(`${product.name} was added to inventory.`);
    setSearchTerm("");
    setRefreshVersion((version) => version + 1);
    setPage("catalogue");
  }

  return (
    <main style={{ fontFamily: "Arial, sans-serif", margin: "2rem auto", maxWidth: 900, padding: "0 1rem" }}>
      <h1>Reliance Digital – Store Operations</h1>
      <p>Product catalogue and inventory overview</p>

      <nav aria-label="Main navigation" style={{ display: "flex", gap: "0.75rem", margin: "1rem 0 1.5rem" }}>
        <button
          aria-current={page === "catalogue" ? "page" : undefined}
          onClick={() => setPage("catalogue")}
          type="button"
        >
          Product catalogue
        </button>
        <button
          aria-current={page === "stock-inventory" ? "page" : undefined}
          onClick={() => setPage("stock-inventory")}
          type="button"
        >
          Stock inventory
        </button>
        <button
          aria-current={page === "add-inventory" ? "page" : undefined}
          onClick={() => {
            setNoticeMessage("");
            setPage("add-inventory");
          }}
          type="button"
        >
          Add inventory
        </button>
      </nav>

      {noticeMessage && <p role="status">{noticeMessage}</p>}

      {page === "add-inventory" ? (
        <AddInventory
          onCancel={() => setPage("catalogue")}
          onProductAdded={handleProductAdded}
        />
      ) : page === "stock-inventory" ? (
        <StockInventory
          errorMessage={errorMessage}
          isLoading={isLoading}
          plantTotals={plantTotals}
          products={inventoryProducts}
          stockHistories={stockHistories}
          onStockUpdated={(product, plant) => {
            setNoticeMessage(
              `${product.name} stock at ${plant} was updated to ${product.locations.find((location) => location.plant === plant)?.stock_quantity ?? 0}.`,
            );
            setRefreshVersion((version) => version + 1);
          }}
        />
      ) : (
        <>
          <label htmlFor="product-search">Search products</label>
          <input
            id="product-search"
            value={searchTerm}
            onChange={(event) => setSearchTerm(event.target.value)}
            placeholder="Search by product name"
            style={{ display: "block", margin: "0.5rem 0 1.5rem", padding: "0.6rem", width: "min(100%, 360px)" }}
          />

          {isLoading && <p>Loading products...</p>}
          {errorMessage && <p role="alert">{errorMessage}</p>}

          {!isLoading && !errorMessage && (
            <table cellPadding="10" style={{ borderCollapse: "collapse", width: "100%" }}>
              <thead>
                <tr>
                  <th align="left">Product</th>
                  <th align="left">Category</th>
                  <th align="right">Price (INR)</th>
                  <th align="right">Available stock</th>
                </tr>
              </thead>
              <tbody>
                {products.map((product) => (
                  <tr key={product.id} style={{ borderTop: "1px solid #ddd" }}>
                    <td>{product.name}</td>
                    <td>{product.category}</td>
                    <td align="right">{product.price.toLocaleString("en-IN")}</td>
                    <td align="right">{product.stock_quantity}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          {!isLoading && !errorMessage && products.length === 0 && <p>No products found.</p>}
        </>
      )}
    </main>
  );
}
