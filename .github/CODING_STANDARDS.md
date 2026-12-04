# Coding Standards

This document defines repository-wide coding standards for the Reliance Digital Store Operations Portal. Apply these standards to implementation and review work. Use the existing project conventions and architecture before introducing a new pattern.

## Scope and priorities

- Preserve working behavior unless a change explicitly requires a behavior change.
- Make the smallest complete change that satisfies the requirement.
- Keep changes relevant to the requested task; do not refactor unrelated code.
- Prefer readable, maintainable code over clever or highly abstract solutions.
- Use the repository's established stack unless the task or current architecture requires a migration.
- Keep the FastAPI backend and React frontend independent processes.

## General engineering standards

### Code clarity

- Use descriptive names for modules, functions, variables, components, props, and test cases.
- Follow the naming style already used by the relevant language and layer.
- Keep functions focused on one responsibility.
- Avoid unnecessary comments. Use comments only for non-obvious constraints or logic.
- Do not leave debug logging, commented-out code, temporary markers, or unused imports.
- Return clear errors with enough context for callers to understand and recover.
- Validate inputs at system boundaries; do not rely only on downstream code to catch invalid values.

### Changes and dependencies

- Inspect relevant existing code and tests before editing.
- Reuse existing helpers and patterns instead of duplicating behavior.
- Change dependencies only when required, and update the dependency manifest and lockfile consistently.
- Do not introduce framework-specific solutions for problems that can be handled by the existing architecture.
- Never commit credentials, tokens, local environments, build output, or machine-specific configuration.
- Keep secrets in environment variables or an established secrets mechanism.

### Data and compatibility

- Treat API schemas and response shapes as contracts.
- Preserve current public route paths and field names unless a change explicitly updates them.
- Return appropriate HTTP status codes and use the framework's standard error shape.
- For unknown resources, preserve existing 404 behavior.
- Avoid breaking existing clients; if a contract must change, implement and document a migration path.

## Repository architecture

### Backend

The backend uses Python 3.11+, FastAPI, Pydantic, and pytest.

- Put HTTP routes, middleware, and status-code handling in `backend/app/main.py`.
- Put domain and catalogue operations in `backend/app/services/product_service.py`.
- Put Pydantic request and response schemas in `backend/app/models.py`.
- Use FastAPI response models rather than manually constructing JSON responses.
- Use Pydantic models for validation and serialization.
- Keep service behavior independent of route-handler implementation details.

When adding persistence or replacing the in-memory catalogue:

- Keep the `_PRODUCTS` in-memory catalogue behavior unchanged until persistence is part of the implemented requirement.
- Introduce repository or data-access abstractions only if the changed requirements justify them.
- Do not move route concerns into the service layer or data concerns into route handlers.

### Frontend

The frontend uses React 18, JavaScript ES modules, and Vite.

- Keep React component state and page behavior in `frontend/src/App.jsx` when they belong to the catalogue page.
- Keep product-creation form behavior in `frontend/src/AddInventory.jsx`.
- Keep HTTP calls and backend URL configuration in `frontend/src/api.js`.
- Keep `React` in JSX module scope because the current JSX setup requires it.
- Use React hooks consistently and safely.
- Clean up async effects or prevent state updates after unmount when appropriate.
- Keep inline styles consistent with the existing implementation unless a stylesheet or design system is introduced.

## Product behavior

Preserve the following existing product contracts:

- `Product.price` must be greater than zero.
- `Product.stock_quantity` must be zero or greater.
- `Product.active` defaults to `true`.
- Product creation uses `ProductCreate`; clients must not supply an ID.
- The backend assigns the next product ID.
- Search is trimmed and case-insensitive.
- Search matching is based on product names and belongs in the service layer.
- Low stock means `stock_quantity <= threshold`.
- The low-stock threshold is inclusive and defaults to `5`.
- The backend rejects a negative low-stock threshold.
- Only active products appear in catalogue and low-stock results.
- Unknown product IDs return FastAPI's existing 404 response shape.

## Python standards

- Target Python 3.11 or newer.
- Follow PEP 8 for layout, naming, whitespace, and imports.
- Use type hints for public functions and where they improve interface clarity.
- Use Pydantic `Field` constraints instead of duplicating validation in route handlers.
- Use `str | None`, `list[Product]`, and other modern Python type syntax consistently.
- Prefer pure or focused functions; isolate side effects.
- Use the existing lock when mutating or reading shared in-memory catalogue state.
- Do not use broad exception handlers that hide failures.
- Let FastAPI and Pydantic handle request validation and standard error responses.

## React and JavaScript standards

- Use ES modules and named or default exports consistently with the surrounding file.
- Keep components small enough to understand without extensive scrolling.
- Store controlled form values in state and update them from the event target.
- Trim text values before sending product data to the API.
- Convert numeric form values at the frontend boundary before sending them.
- Use `encodeURIComponent` for user-controlled URL query values.
- Handle loading, success, error, and empty states explicitly.
- Use accessible labels and ARIA attributes for form fields, navigation, alerts, and status notices.
- Use stable keys for rendered lists; product IDs are the preferred key.
- Preserve the `role="alert"` error pattern and `role="status"` notice pattern.
- Do not put API request details or backend configuration in React components when they belong in `api.js`.

## Testing standards

### Backend

- Run pytest from `reliance-digital-store-portal/backend/`.
- Use FastAPI's `TestClient` against `app.main.app`.
- Place API behavior tests in `backend/tests/test_products.py` or an appropriately named test module.
- Assert both HTTP status and response JSON for API contracts.
- Add focused tests for:
  - Successful operations
  - Invalid input
  - Empty or missing results
  - 404 responses
  - Search and low-stock boundary behavior
- Isolate mutable in-memory state with existing pytest monkeypatch patterns when a test mutates `_PRODUCTS`.
- Do not add tests that merely restate implementation constants without validating behavior.

### Frontend

- Add frontend tests only when a test runner is established in the project.
- For the current repository, at minimum run `npm run build` after frontend changes.
- Verify loading, error, empty, and success states for user-facing changes when browser or test tooling is available.

### Verification

Use the smallest relevant validation command first:

```powershell
cd reliance-digital-store-portal/backend
python -m pytest -q
python -m pytest -q tests/test_products.py
python -m pytest -q tests/test_products.py::test_search_products
```

```powershell
cd reliance-digital-store-portal/frontend
npm run build
npm run dev
```

Report any test or build command that could not be run. Do not claim success without observed verification.

## API conventions

The current API is:

- `GET /health`
- `GET /api/products`
- `GET /api/products?search=<term>`
- `GET /api/products/low-stock?threshold=<number>`
- `GET /api/products/{product_id}`
- `POST /api/products`

For future API changes:

- Use plural resource names for collections.
- Use existing JSON field names unless the contract is intentionally changed.
- Preserve `201` for successful product creation.
- Preserve `422` for Pydantic validation errors.
- Preserve `404` for unknown product IDs.
- Document route changes in the README or API documentation when externally visible behavior changes.

## Documentation standards

- Update the README or relevant module documentation when setup, commands, routes, or visible behavior change.
- Keep documentation accurate, concise, and runnable.
- Use repository-relative paths in documentation.
- Include required environment variables and external dependencies for any new integration.
- Do not document assumptions as established behavior.

## Change workflow

Before editing:

1. Read the relevant README and repository instructions.
2. Inspect existing implementation and tests for the affected behavior.
3. Identify the smallest set of files that needs to change.
4. Check for conflicts or unrelated working-tree changes before editing.

Before completing:

1. Review the diff for unrelated changes.
2. Run focused tests and builds.
3. Confirm the expected status codes, response shapes, and UI states.
4. Call out verification gaps or remaining risks explicitly.
