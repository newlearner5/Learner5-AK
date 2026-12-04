import React, { useState } from "react";
import { createProduct } from "./api.js";

const fieldStyle = {
  display: "grid",
  gap: "0.4rem",
  fontWeight: 600,
};

const inputStyle = {
  border: "1px solid #cbd5e1",
  borderRadius: 6,
  font: "inherit",
  padding: "0.65rem",
  width: "100%",
};

export default function AddInventory({ onCancel, onProductAdded }) {
  const [form, setForm] = useState({
    name: "",
    category: "",
    description: "",
    price: "",
    condition: "New",
    locations: [{ plant: "", stock_quantity: "" }],
  });
  const [errorMessage, setErrorMessage] = useState("");
  const [isSaving, setIsSaving] = useState(false);

  function updateField(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  function updateLocation(index, field, value) {
    setForm((current) => ({
      ...current,
      locations: current.locations.map((location, locationIndex) =>
        locationIndex === index ? { ...location, [field]: value } : location,
      ),
    }));
  }

  function addLocation() {
    setForm((current) => ({
      ...current,
      locations: [...current.locations, { plant: "", stock_quantity: "" }],
    }));
  }

  function removeLocation(index) {
    setForm((current) => ({
      ...current,
      locations: current.locations.filter((_, locationIndex) => locationIndex !== index),
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setErrorMessage("");
    setIsSaving(true);

    try {
      const product = await createProduct({
        name: form.name.trim(),
        category: form.category.trim(),
        description: form.description.trim(),
        price: Number(form.price),
        condition: form.condition,
        locations: form.locations.map((location) => ({
          plant: location.plant.trim(),
          stock_quantity: Number(location.stock_quantity),
        })),
      });
      onProductAdded(product);
    } catch (error) {
      setErrorMessage(error.message);
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <section aria-labelledby="add-inventory-title" style={{ maxWidth: 620 }}>
      <h2 id="add-inventory-title">Add inventory</h2>
      <p>Enter product details and the stock at each plant.</p>

      <form onSubmit={handleSubmit} style={{ display: "grid", gap: "1rem" }}>
        <label htmlFor="product-name" style={fieldStyle}>
          Product name
          <input
            autoComplete="off"
            id="product-name"
            name="name"
            onChange={updateField}
            required
            style={inputStyle}
            value={form.name}
          />
        </label>

        <label htmlFor="product-category" style={fieldStyle}>
          Category
          <input
            autoComplete="off"
            id="product-category"
            name="category"
            onChange={updateField}
            required
            style={inputStyle}
            value={form.category}
          />
        </label>

        <label htmlFor="product-description" style={fieldStyle}>
          Product details
          <textarea
            id="product-description"
            name="description"
            onChange={updateField}
            rows={3}
            style={inputStyle}
            value={form.description}
          />
        </label>

        <label htmlFor="product-condition" style={fieldStyle}>
          Condition
          <select
            id="product-condition"
            name="condition"
            onChange={updateField}
            style={inputStyle}
            value={form.condition}
          >
            <option value="New">New</option>
            <option value="Used">Used</option>
            <option value="Refurbished">Refurbished</option>
          </select>
        </label>

        <label htmlFor="product-price" style={fieldStyle}>
          Price (INR)
          <input
            id="product-price"
            min="0.01"
            name="price"
            onChange={updateField}
            required
            step="0.01"
            style={inputStyle}
            type="number"
            value={form.price}
          />
        </label>

        <fieldset style={{ border: "1px solid #cbd5e1", borderRadius: 6, display: "grid", gap: "1rem", padding: "1rem" }}>
          <legend>Plant stock</legend>
          {form.locations.map((location, index) => (
            <div key={index} style={{ display: "grid", gap: "0.75rem", gridTemplateColumns: "2fr 1fr auto" }}>
              <label htmlFor={`product-plant-${index}`} style={fieldStyle}>
                Plant
                <input
                  autoComplete="off"
                  id={`product-plant-${index}`}
                  onChange={(event) => updateLocation(index, "plant", event.target.value)}
                  required
                  style={inputStyle}
                  value={location.plant}
                />
              </label>
              <label htmlFor={`product-quantity-${index}`} style={fieldStyle}>
                Stock quantity
                <input
                  id={`product-quantity-${index}`}
                  min="0"
                  onChange={(event) => updateLocation(index, "stock_quantity", event.target.value)}
                  required
                  step="1"
                  style={inputStyle}
                  type="number"
                  value={location.stock_quantity}
                />
              </label>
              <button
                aria-label={`Remove plant ${index + 1}`}
                disabled={form.locations.length === 1}
                onClick={() => removeLocation(index)}
                type="button"
              >
                Remove
              </button>
            </div>
          ))}
          <button onClick={addLocation} type="button">
            Add plant
          </button>
        </fieldset>

        {errorMessage && <p role="alert" style={{ color: "#b91c1c", margin: 0 }}>{errorMessage}</p>}

        <div style={{ display: "flex", gap: "0.75rem" }}>
          <button disabled={isSaving} type="submit">
            {isSaving ? "Adding..." : "Add product"}
          </button>
          <button onClick={onCancel} type="button">
            Cancel
          </button>
        </div>
      </form>
    </section>
  );
}
