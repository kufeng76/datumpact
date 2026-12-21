# Show why two station counts need two verified responses

## Current behavior

The existing demo withholds an incomplete department total. There is no offline station example showing why a missing observation can be mistaken for a confirmed zero.

## Minimal reproduction

Read S001, S002 and S005 in `examples/station-volume/tests/cases.yaml`. Run the trial test below. Compare the two different station outcomes with the department-only output of `tools/client.py`. Treating the missing count as zero would make an incomplete pair look complete.

## Expected behavior

A tiny offline teaching example shows the difference between a complete total and an unavailable one using synthetic station responses.

## Relevant files

Add `examples/report-total/report.py` and `tests/test_report_total.py`. Use the existing fixture only as a reference.

## Acceptance criteria

- Show S001 + S002 = 3 and two distinct synthetic confirmed zeros totaling 0. Clearly mark any invented test inputs.
- Withhold the total for S002 + S005 in either order and for a denied station. Keep any misleading fallback clearly labeled and off the default path.
- Use only the Python standard library. No live calls, credentials, runtime edits or changes to the original cases.

## Test commands

```sh
uv sync --locked
uv run --locked python -m unittest tests.test_trial
```

After adding the files, run `uv run --locked python -m unittest tests.test_report_total` and `uv run --locked python examples/report-total/report.py`.

Comment and start if unclaimed. AI assistance is welcome. Review the example and include your own test results.
