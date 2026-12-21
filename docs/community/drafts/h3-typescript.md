# Validate REST decisions in a standalone TypeScript example

## Current behavior

The repository includes a Python walkthrough and a REST decision table. It has no TypeScript example that checks untrusted JSON before a reporting app reads a count.

## Minimal reproduction

From the source root run `git ls-files 'examples/clients/typescript/*'` and compare the empty result with the four cases in `docs/clients.md`. The existing Python demo cannot exercise a TypeScript consumer's narrowing or fetch failures.

## Expected behavior

A Node user can run a local example with validated success and failure types and a repeatable test command, independently of the Python development setup.

## Relevant files

New example and tests under `examples/clients/typescript/`. See `docs/clients.md` and `tests/test_demo_clients.py` for expected decisions.

## Acceptance criteria

- Agree on isolated tooling first. Document tested Node version, installation, a loopback demo run and cleanup. Keep Node out of core setup and default CI.
- Use fetch with a bounded timeout and temporary environment token. Keep requests on loopback, reject redirects and never print credentials.
- Validate HTTP status, JSON structure and count before narrowing. Demonstrate D06 verified zero, D04 pending and S009 denied. Only validated success exposes a count.
- Include offline cases for timeout, malformed JSON, missing or invalid count on success and unexpected data on failure. Include sanitized results from a separate local demo run.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_demo_clients
```

After the documented example setup, run `npm test --prefix examples/clients/typescript`. The Python check covers the host only.

Please propose the example-only toolchain before adding dependencies. AI assistance is welcome with human review.
