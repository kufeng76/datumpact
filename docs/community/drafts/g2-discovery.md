# Cover duplicate and unknown REST search parameters

## Current behavior

Product discovery already rejects ambiguous filters. The HTTP tests cover duplicate fields on health requests but miss this search boundary.

## Minimal reproduction

Open `tests/test_transports.py` and run the focused test below. Compare its cases with an authenticated GET on the same local fixture. Both `/v1/products?q=traffic&q=project` and `/v1/products?q=traffic&extra=1` return HTTP 400 with `INVALID_ARGUMENT`. A single `?q=traffic` succeeds.

## Expected behavior

Keep this behavior under regression coverage so an ambiguous request cannot silently select a product.

## Relevant files

Edit only `tests/test_transports.py`. See `src/dpr/api/rest.py` for the existing behavior.

## Acceptance criteria

- Exercise both invalid URLs through the existing loopback fixture. Check HTTP 400, business status and absence of both `products` and `data`.
- Keep a valid single-filter control and the existing visibility checks. An empty filter must match the authorized unfiltered list.
- No handler, schema, tag matching or fixture changes. Report any unexpected behavior separately.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_transports.Rest.test_authorized_discovery
uv run --locked python -m unittest tests.test_transports.Rest
```

Comment and start if unclaimed. AI assistance is welcome. Review and run the tests yourself.
