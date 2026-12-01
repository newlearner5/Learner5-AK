---
name: code-standard-review
description: Review code and enforce repository coding standards and SDLC Level 3 process controls for implementation, testing, traceability, change management, and verification.
---

# Coding Standard and SDLC Level 3 Review

Use this skill for code implementation, code review, security or quality review, test planning, documentation updates, and release preparation. It translates repository conventions and a defined SDLC Level 3 process into repeatable engineering controls.

## SDLC Level 3 principles

At SDLC Level 3, work must follow defined and repeatable processes rather than ad hoc actions:

- Requirements, acceptance criteria, implementation decisions, tests, and verification evidence must remain traceable.
- Use repository-approved patterns and the existing architecture.
- Perform peer or independent review for meaningful changes.
- Use baseline and change control: modify only in-scope files and explain every relevant change.
- Record assumptions, exceptions, risks, and unresolved dependencies.
- Treat testing and verification as required work products, not optional final steps.
- Use reproducible commands and measurable outcomes.
- Preserve an audit trail through clear diffs, test evidence, and concise documentation.
- Apply consistent standards across backend, frontend, reviews, and releases.

This skill establishes process discipline; it does not claim CMMI certification or replace an organization's formal assessment.

## Before making a change

1. Read the repository README, Copilot instructions, and [coding standards](/.github/CODING_STANDARDS.md).
2. Identify the requirement or defect and derive explicit acceptance criteria.
3. Locate relevant models, routes, services, components, and tests.
4. Identify affected files, interfaces, data, and behavior.
5. Define the implementation approach and verification scope.
6. Record exceptions or assumptions in the final summary when they affect the change.
7. Avoid unrelated refactoring and preserve unrelated working-tree changes.

Do not begin implementation when acceptance criteria are materially ambiguous. Ask for the missing decision before changing code.

## Repository scope

The application is divided into independent processes:

- `reliance-digital-store-portal/backend/`: Python 3.11+, FastAPI, Pydantic, and pytest.
- `reliance-digital-store-portal/frontend/`: React 18, JavaScript ES modules, and Vite.

Run commands from the relevant subdirectory. Keep backend and frontend concerns separate.

### Backend ownership

- Keep routes, HTTP status handling, middleware, and CORS in `backend/app/main.py`.
- Keep catalogue operations and domain behavior in `backend/app/services/product_service.py`.
- Keep Pydantic request and response models in `backend/app/models.py`.
- Use response models and framework validation instead of hand-built JSON.
- Keep shared in-memory state protected when concurrent mutation is possible.

### Frontend ownership

- Keep catalogue navigation, search, loading, and error state in `frontend/src/App.jsx`.
- Keep product creation form state and submission behavior in `frontend/src/AddInventory.jsx`.
- Keep the fixed backend URL and HTTP request functions in `frontend/src/api.js`.
- Keep `React` imported in JSX components for the current transform.

## Coding standards

- Preserve current behavior unless the requirement explicitly changes it.
- Make complete, surgical changes.
- Prefer clear, descriptive names and focused functions.
- Follow PEP 8 in Python and ES module/React conventions in JavaScript.
- Add type hints where they improve public interfaces and Python maintainability.
- Avoid unnecessary abstractions, comments, debug output, and unrelated cleanup.
- Validate inputs at system boundaries.
- Reuse existing helpers and patterns before introducing new ones.
- Make API and UI errors explicit and recoverable.
- Never commit credentials, secrets, local environment files, or build artifacts.
- Keep secrets outside source code and configuration defaults.

### Product contracts

Preserve these invariants unless the requirement explicitly changes them:

- Prices must be greater than zero.
- Stock quantities must be non-negative integers.
- Product creation uses `ProductCreate` and excludes client-supplied IDs.
- The backend assigns product IDs.
- Search names are trimmed and matched case-insensitively.
- Low stock means `stock_quantity <= threshold`.
- The low-stock default is `5`, and thresholds cannot be negative.
- Only active products are listed or returned for low-stock queries.
- Unknown product IDs retain the existing FastAPI 404 response shape.

### Python rules

- Target Python 3.11 or newer.
- Use Pydantic `Field` constraints for validation.
- Use modern union and collection syntax consistently.
- Keep route concerns out of service functions.
- Do not catch broad exceptions unless converting one defined failure mode into a repository-standard response.
- Use the existing `_PRODUCTS_LOCK` for shared catalogue mutations.

### React and JavaScript rules

- Keep state updates and async cleanup correct.
- Use controlled inputs and stable list keys.
- Trim text values and convert numeric form values before API submission.
- Encode search terms with `encodeURIComponent`.
- Keep API configuration and HTTP calls in `src/api.js`.
- Preserve accessible labels, `role="alert"` errors, and `role="status"` notices.

## SDLC implementation workflow

Apply the defined workflow consistently:

1. **Requirements**
   - Convert the request into testable acceptance criteria.
   - Identify in-scope and out-of-scope behavior.

2. **Design**
   - Follow existing route, service, model, component, and API boundaries.
   - Identify compatibility risks and contract changes.

3. **Implementation**
   - Make the smallest coherent set of edits.
   - Preserve public response shapes and current behavior.
   - Update directly related documentation.

4. **Verification**
   - Run the narrowest relevant tests or build.
   - Escalate to the full suite only when the change warrants it.
   - Verify observable outputs, not only that code executed.

5. **Review**
   - Review the complete diff for scope, correctness, security, and maintainability.
   - Check for accidental changes, secrets, debug code, and unrelated modifications.

6. **Release readiness**
   - Confirm setup and commands remain valid.
   - Document known limitations or verification gaps.
   - Do not describe a change as complete until the expected outcome is verified and persistent.

## Testing and traceability

Every behavior change should map to a focused test or explicit verification where no test runner exists.

### Backend

- Use FastAPI's `TestClient` against `app.main.app`.
- Add tests under `backend/tests/`.
- Assert status codes and response JSON.
- Cover success, validation failures, missing resources, empty results, search, and low-stock boundaries.
- Isolate mutable `_PRODUCTS` state in tests.
- Run focused tests before the complete suite.

Example commands:

```powershell
cd reliance-digital-store-portal/backend
python -m pytest -q tests/test_products.py
python -m pytest -q tests/test_products.py::test_search_products
python -m pytest -q
```

### Frontend

- There is no configured frontend test or lint script.
- Run `npm run build` after frontend changes.
- When browser tooling is available, verify loading, empty, success, and error states.
- Do not add a test framework solely as an incidental implementation unless the requirement requires it.

Example commands:

```powershell
cd reliance-digital-store-portal/frontend
npm run build
npm run dev
```

## Code review checklist

Check every applicable item:

- [ ] The request and acceptance criteria are understood.
- [ ] The change is scoped to the requirement.
- [ ] Existing behavior is preserved unless explicitly changed.
- [ ] File placement follows backend and frontend architecture.
- [ ] Product validation and low-stock semantics remain correct.
- [ ] API status codes and response shapes remain compatible.
- [ ] Inputs are encoded, trimmed, converted, and validated appropriately.
- [ ] Loading, success, empty, and error states are handled.
- [ ] Tests cover behavior that would fail without the change.
- [ ] Tests assert observable results rather than implementation constants.
- [ ] Secrets and machine-specific values are absent.
- [ ] Documentation reflects changed setup or external behavior.
- [ ] The diff contains no unrelated changes.
- [ ] Relevant verification has been run and reported.

## Change control and documentation

- Update directly related README or API documentation for changed setup, routes, fields, or behavior.
- Preserve public contracts unless a contract change is explicitly requested.
- State assumptions and risks clearly rather than silently choosing an interpretation.
- Report commands that could not be run and explain why.
- Do not claim passing tests or builds without observed results.
- Summarize changed files, behavior, verification, and residual risks.

## Response format for reviews

For implementation or review work, provide:

1. **Scope**: requirement and acceptance criteria handled.
2. **Changes**: concise list of implementation or review findings.
3. **Verification**: exact commands run and outcomes.
4. **Residual risks**: verification gaps, assumptions, or follow-up needed.

For severe correctness, security, data-loss, or contract issues, identify the issue explicitly and stop the affected implementation or release step until it is resolved.