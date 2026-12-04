# Copilot instructions

## Repository shape

The application is split into two independent processes under `reliance-digital-store-portal/`:

- `backend/`: Python 3.11+ FastAPI API.
- `frontend/`: React 18 application built with Vite.

Run project commands from the relevant subdirectory. The backend listens on `127.0.0.1:8000`; the Vite frontend normally listens on `localhost:5173`.

## Setup and commands

### Backend

From `reliance-digital-store-portal/backend/`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

API documentation: `http://127.0.0.1:8000/docs`

Run the complete backend test suite:

```powershell
python -m pytest -q
```

Run one test file or test:

```powershell
python -m pytest -q tests/test_products.py
python -m pytest -q tests/test_products.py::test_search_products
```

There is no separate backend lint or formatting command configured.

### Frontend

From `reliance-digital-store-portal/frontend/`:

```powershell
npm install
npm run dev
npm run build
npm run preview
```

There is no frontend test or lint script configured.

## Architecture

### Backend request flow

`app/main.py` creates the FastAPI application, enables CORS for the Vite origin, and defines the public HTTP routes. Route handlers delegate product operations to `app/services/product_service.py`; `app/models.py` provides the Pydantic `Product` schema used for validation and response serialization.

The current service is an in-memory catalogue:

- `_PRODUCTS` is the only product data store.
- `list_products(search)` filters by active status and case-insensitive name matching.
- `add_product(product_data)` allocates the next in-memory ID and appends a validated product.
- `get_product(product_id)` performs an exact ID lookup.
- `list_low_stock_products(threshold)` filters active products with stock at or below the threshold.

When introducing persistence or changing product behavior, keep route/response concerns in `main.py`, domain operations in `product_service.py`, and data shapes in `models.py`.

The API surface is:

- `GET /health`
- `GET /api/products`
- `POST /api/products` with `name`, `category`, `price`, and `stock_quantity`
- `GET /api/products?search=<term>`
- `GET /api/products/low-stock?threshold=<number>`
- `GET /api/products/{product_id}`

Unknown product IDs must return the existing FastAPI 404 response shape.

### Frontend request flow

`src/main.jsx` mounts `App.jsx` in React Strict Mode. `src/App.jsx` owns page navigation, catalogue loading, search state, loading/error state, and table rendering. `src/AddInventory.jsx` collects product details; `src/api.js` is the HTTP boundary and contains the fixed backend base URL (`http://127.0.0.1:8000`) plus product request helpers.

Search is passed from `App.jsx` into `fetchProducts` and causes the effect to refetch. API failures throw in `api.js` and are rendered through the existing `role="alert"` error state.
Keep the `React` import in JSX components; the current Vite JSX transform expects `React` in scope at runtime.

## Repository conventions

- Backend modules use Pydantic models and FastAPI response models rather than hand-built JSON structures.
- Preserve the `Product` constraints: positive `price`, non-negative `stock_quantity`, and default `active=True`.
- Product creation uses `ProductCreate` validation; the service assigns IDs rather than accepting them from the form.
- Preserve stock semantics: low-stock means `stock_quantity <= threshold`, with an inclusive threshold and a default of `5`; the backend enforces `threshold >= 0`.
- Search names are trimmed and matched case-insensitively. Keep search behavior in the service layer rather than in route handlers.
- Backend tests use FastAPI's `TestClient` against `app.main.app` and assert HTTP status plus response JSON.
- Frontend API calls belong in `src/api.js`; catalogue/page state stays in `src/App.jsx`, and the add-product form stays in `src/AddInventory.jsx`.
- The frontend uses JavaScript ES modules and JSX, inline styles, and React hooks; it has no CSS framework or established global stylesheet.
- CORS allows both `http://localhost:5173` and `http://127.0.0.1:5173`, covering Vite's default hostname and the launch URL used by this workspace.
