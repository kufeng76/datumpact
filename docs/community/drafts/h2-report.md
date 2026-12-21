# Run a Python report against an existing REST host

## Current behavior

`tools/client.py rest` already works outside the checkout, discovers the contract and checks department results. It starts its own demo host with the same interpreter. A report process cannot point it at a running service or use a single query's exit code.

## Minimal reproduction

Run `uv run --locked python tools/client.py --help` and `uv run --locked python tools/client.py rest`. The only modes are rest and mcp. The built-in run includes a pending department and exits successfully after the demo. There is no external port or single-station option.

## Expected behavior

An independent Python process can query a separately launched loopback demo using the standard library alone. The caller can distinguish a verified value, a business rejection and a connection error.

## Relevant files

Add `examples/clients/python/report.py` and `tests/test_python_report.py`. Consult `tools/client.py`, `tests/test_external.py` and `docs/clients.md`. Keep the self-starting demo intact.

## Acceptance criteria

- Document invocation and exit codes. Accept a loopback port and one synthetic request. Read DPR_TOKEN from the environment. Never echo it, forward it through a proxy or follow redirects.
- Test the client from outside the repository with Python in isolated mode and no site packages. No Runtime or MCP imports, host startup or server teardown by the report process.
- Discover the product and check request fields, product identity, version and result type. D06 prints verified 0 and exits 0. D04, S009 and malformed success responses give nonzero exits without a count.
- Test a closed port with a bounded timeout and a distinct transport error. The test harness owns the temporary server and cleanup.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_external tests.test_demo_clients
```

After adding the example, run `uv run --locked python -m unittest tests.test_python_report`. Include the isolated invocation and sanitized outcomes.

Please coordinate the CLI and exit codes before coding. AI assistance is welcome with human verification.
