# Negative Testing and Coordinator Fix Report

**Date:** 2026-12-03
**Status:** Fixed and verified

## Purpose

Exercise invalid stock-update requests and boundary quantities, document actual outcomes, and verify that rejected requests do not change stock or audit history.

## Delegation status

The requested Reliance Store Test Engineer task agent did not execute: the agent runtime returned `400 The requested model is not supported`. No test-agent findings are attributed in this report. The coordinator ran the negative cases directly against the FastAPI app using a temporary SQLite database, then added regression tests and implemented the correction.

## Negative test matrix before the fix

| Input / case | Expected | Observed |
|---|---:|---:|
| Negative plant quantity (`-1`) | HTTP 422 | HTTP 422 |
| Fractional quantity (`2.5`) | HTTP 422 | HTTP 422 |
| Unknown product ID | HTTP 404 | HTTP 404 |
| Unknown plant for an existing product | HTTP 404 | HTTP 404 |
| Quantity above SQLite's signed 64-bit integer range (`9223372036854775808`) | HTTP 422, with no change | **HTTP 500** due to SQLite integer binding overflow |
| A plant update that made the product total exceed JavaScript's exact integer range | HTTP 422, with no change | **HTTP 200**; the unsafe total was accepted |

After the negative requests in the isolated run, the sample product remained at 12 units with no history updates. The aggregate-overflow scenario was isolated by its test fixture.

The two new regression tests were run before the correction and both failed:

- Oversized individual quantity: expected 422, received 500.
- Product total beyond the safe integer limit: expected 422, received 200.

## Coordinator correction

- Added a shared maximum stock quantity of `2^53 - 1`, the largest integer exactly representable in JavaScript.
- Applied the limit to plant quantities, stock update requests, product totals, create payload validation, and history response quantities.
- Added a service-level check to reject plant changes that would push the product total above the limit, before writing the update or audit record.
- Converted that aggregate validation error to HTTP 422.
- Added a browser-side safe-integer check and matching input maximum.
- Documented the quantity limit in the project README.

## Verification after the fix

- Re-ran all six negative cases: **6 passed** with expected HTTP 422/404 responses.
- After all six rejected requests, stock remained **12** and history remained at **0 records**.
- Focused regression tests: **2 passed**.
- Full backend suite (`python -m pytest -q`): **19 passed, 0 failed**.
- Frontend production build (`npm run build`): **passed**, 25 modules transformed.
- The rejected overflow cases assert HTTP 422 and confirm that stock and history remain unchanged.

Pytest still reports one Starlette/AnyIO `BlockingPortal` deprecation warning. It is unrelated to these changes and does not fail the suite.

## Final result

The reproduced server error and unsafe total acceptance are corrected. Negative quantities, fractional quantities, missing products, missing plants, and out-of-range values now receive validation or not-found responses rather than modifying inventory. Existing backend regression tests and the frontend build pass.
