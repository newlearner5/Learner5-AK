# Reliance Digital – Store Operations Portal

A small starter repository for the Reliance Digital case study. It provides a product catalogue and inventory view that can be extended by a development team using an AI coding assistant.

## Technology stack
- Backend: Python 3.11+, FastAPI
- Frontend: React 18, Vite, JavaScript
- Tests: pytest

## Repository layout
```text
reliance-digital-store-portal/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── models.py
│   │   └── services/
│   │       ├── product_service.py
│   │       └── stock_history_store.py
│   ├── tests/
│   │   └── test_products.py
│   ├── .gitignore
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── AddInventory.jsx
│   │   ├── App.jsx
│   │   ├── StockInventory.css
│   │   ├── StockInventory.jsx
│   │   ├── api.js
│   │   └── main.jsx
│   ├── index.html
│   ├── package-lock.json
│   └── package.json
├── .gitignore
├── NEGATIVE_TEST_REPORT.md
├── PROJECT_EXECUTION_PLAN.md
└── README.md
```

## Run the backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
- **API:** http://127.0.0.1:8000
- **API docs:** http://127.0.0.1:8000/docs

## Run the frontend
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the URL printed by Vite (normally http://localhost:5173).

## Run backend tests
```bash
cd backend
pytest
```

## Current functionality
- List products
- Keep the product catalogue table separate from the stock-inventory page
- View product details, availability, condition, pricing, and stock per plant
- View aggregate item totals for each plant
- Add inventory products from the catalogue navigation with details and stock at multiple plants
- View a product by ID
- Search products by name
- View low-stock products

Prices must be greater than zero and quantities must be zero or more. Stock quantities are limited to JavaScript's maximum safe integer (`9,007,199,254,740,991`) so values remain exact across the API, database, and browser. The backend assigns product IDs. The sample catalogue is seeded by the application; newly added products, current stock, and stock-update history are stored in `backend/stock_history.sqlite3` and restored when the backend restarts.

The initial stock baseline is captured when the stock-history database is first initialized. Each later stock update records the product, plant, previous and new quantities, and UTC timestamp. History is available from the stock-inventory page and the API; changes made before history tracking was enabled cannot be reconstructed.

## Product API

The frontend uses the FastAPI service at `http://127.0.0.1:8000`.

- `GET /api/products` lists active products; pass `search=<term>` to search by name.
- `GET /api/locations/stock-totals` returns aggregate item counts for each plant.
- `GET /api/products/low-stock?threshold=5` lists active products whose combined stock across plants is at or below the threshold.
- `GET /api/products/{product_id}` returns one product.
- `GET /api/products/{product_id}/stock-history` returns the initial stock, current stock, last update time, per-plant baselines, and the complete recorded update list.
- `GET /api/stock-history` returns stock history for all listed products.
- `PATCH /api/products/{product_id}/locations/{plant}/stock` updates a plant quantity and records the change.
- `POST /api/products` creates a product and returns it with HTTP `201 Created`.

The create request is JSON and does not include an ID:

```json
{
  "name": "Android Mobile",
  "category": "Mobiles",
  "description": "Android mobile phone",
  "price": 26000,
  "condition": "New",
  "locations": [
    { "plant": "Mumbai Plant", "stock_quantity": 8 },
    { "plant": "Delhi Plant", "stock_quantity": 4 }
  ]
}
```

`stock_quantity` in product responses is the sum of the quantities in `locations`.
For compatibility, create requests may still provide only `stock_quantity`; those
items are assigned to `Main Store`.

## Case-study extension
The development team wants AI-assisted changes to follow consistent repository conventions, project-specific expectations, quality practices, and safe-change boundaries. Use this repository to inspect the existing application and establish a consistent approach before asking the coding assistant to implement a new feature.

Do not assume that every future project will use this technology stack. The practices you establish should be adaptable to other languages and frameworks.
