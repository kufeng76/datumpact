# Find authorized products by their top-level tags

## Current behavior

Search matches product names and purposes as documented. A report author who knows only a product tag can get an empty result. This is a discovery enhancement. Discuss the visibility of tags and matching semantics before implementation.

## Minimal reproduction

From a synced checkout, start `uv run --locked datumpact-runtime serve --demo --port 0` with a temporary DPR_TOKEN as in `docs/04-M2.md`. On its printed loopback URL, send authenticated GET requests to `/v1/products` with one URL-encoded q at a time. Repeat with `search_products` via `mcp --demo`.

- Omit q to see both products. `traffic` and `通行车次` find the traffic product.
- `收费站` and `项目交付` return OK with empty lists on both transports, although each occurs in a product's top-level tags.

Stop both demo hosts and clear the token. Use only synthetic data.

## Expected behavior

Subject to design review, a single literal substring of an approved product-level tag can find the same authorized product over either transport. Search must not reveal hidden products or private metadata.

## Relevant files

`examples/{station-volume,project-overdue}/product.odps.yaml`, `src/dpr/contracts/{loader,model}.py`, `src/dpr/runtime/service.py`, `src/dpr/api/mcp_server.py`, `docs/04-M2.md`, `tests/test_demo_clients.py`, `tests/test_transports.py`.

## Acceptance criteria

- Before coding, agree on which tags may be searchable. A match itself discloses metadata. Keep nested tags, Studio's directory filter, new fields and new query syntax out of scope.
- Add failing tests for tag-only terms in both domains, then demonstrate REST/MCP parity. Keep name, purpose, case-insensitive matching, omitted q, absent tags and no-match behavior. A product matching two fields appears once.
- Preserve authorization, deployment filtering and the existing response shape. Check a restricted identity cannot discover a hidden product by tag. No tag list or broader grants in responses.
- Align MCP guidance and the search documentation with the reviewed behavior. Preserve existing fixtures and schemas.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_demo_clients tests.test_transports tests.test_m2_review tests.test_loader
uv run --locked python tools/ci.py --m2
```

Please comment with the visibility cases you would test. AI assistance is welcome with human review.
