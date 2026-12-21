# Match the SQL migration guide to English Studio controls

## Current behavior

The English orders walkthrough uses Chinese button names even after Studio gained an English interface. Readers cannot find the same labels on screen.

## Minimal reproduction

Open `docs/sql-migration.md` at “Choose a route”. Compare the bold controls with the English values in `src/dpr/web/i18n.js`. For example, the guide says 解析 SQL while English Studio shows “Parse SQL”. The mismatch continues through review.

## Expected behavior

Someone using English Studio can follow both the prefilled orders route and the existing SQL route by matching visible labels.

## Relevant files

Edit `docs/sql-migration.md`. Add a focused guide check to `tests/test_experience.py`. Consult the UI dictionary above.

## Acceptance criteria

- Use the current English control names from route selection through mapping, validation, review and integration. Keep SQL, CSV order, manifest requirements and independent expected count intact.
- Add a small automated check for representative route and review labels in the orders instructions. No browser installation required.
- Leave UI strings, screenshots, translations and new unsupported SQL examples out of scope.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_experience.Discovery tests.test_orders_trial
```

Comment and start if unclaimed. AI assistance is welcome. Check the guide against the actual labels before submitting.
