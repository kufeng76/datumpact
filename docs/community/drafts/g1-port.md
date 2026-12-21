# Reject invalid ports before creating a Studio workspace

## Current behavior

Both server commands return a generic local-state error for ports outside 0–65535. Studio even creates a workspace and consumer key before failing. A typo can leave a new user wondering whether their installation is broken.

## Minimal reproduction

From a synced checkout, use a fresh directory.

```sh
trial="$(mktemp -d)"
uv run --locked datumpact-runtime console --no-open --workspace "$trial/studio" --port 65536
echo "$?"
test -f "$trial/studio/consumer.key" && echo "workspace initialized"
```

Observed on 0.2.0a2 with both 65536 and -1, exit 2 and `workspace initialized`. Never print the key. Remove only the disposable directory you created.

## Expected behavior

Reject either out-of-range port before starting Studio or setting up a demo host. Identify the option and permitted range.

## Relevant files

`src/dpr/cli/main.py`, `tests/test_cli.py`.

## Acceptance criteria

- Add failing CLI checks for `console` and `serve --demo` with -1 and 65536. No persistent workspace, stdout, secret or traceback. Exit 2 and mention `--port` and 0–65535.
- Preserve port 0 for automatic assignment and valid integer ports through 65535. Keep default ports unchanged.
- Leave occupied ports and workspace locks to a separate task.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_cli tests.test_adoption tests.test_demo_clients
```

Comment and start if unclaimed. AI assistance is welcome. Review your changes and include the test result.
