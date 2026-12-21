# Make all four REST decisions reproducible from the command guides

## Current behavior

The bilingual client guides already explain four HTTP decisions. The linked curl loop in `docs/04-M2.md` covers two departments. Readers still have to work out how to reproduce a reconciliation failure and a denied station query.

## Minimal reproduction

Follow the REST section in `docs/04-M2.md` with `serve --demo` and a disposable token. Observe D06 and D04. Compare those requests with the rows in `docs/clients.md`. Look for runnable D03 and S009 requests in the command guides.

## Expected behavior

A reader of either command guide can exercise all four decisions and find the existing explanation in their language.

## Relevant files

Edit `docs/commands.md` and `docs/commands.zh-CN.md`. Refer to `docs/clients.md`, `docs/clients.zh-CN.md` and `docs/04-M2.md`.

## Acceptance criteria

- Link the existing decision table in each language. Reuse the demo setup and add the missing runnable cases without duplicating the table.
- Verify D06 200/OK, D04 409/NOT_READY, D03 422/CHECK_FAILED and finally S009 403/FORBIDDEN. Only D06 has data. Use the station product and its own fields for S009.
- Keep bearer values out of output and command arguments. Stop only the disposable server and clear its token. Include sanitized results in the PR.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_demo_clients tests.test_transports
```

Also run both edited snippets locally. The tests alone cannot check copied shell commands. Comment and start if unclaimed. AI assistance is welcome with human verification.
