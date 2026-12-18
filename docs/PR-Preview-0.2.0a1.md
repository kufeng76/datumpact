# DatumPact 0.2.0a1 · Studio and Runtime preview

## Who benefits

SQL authors can try the console without cloning the repository. A developer can install a wheel, run six synthetic queries and verify a published metric over REST and MCP. The two homepages lead to the demo, installation and a contributor task list.

## Changes and risk

- The wheel bundles only runtime resources, licenses and synthetic examples needed by the demo or wizard. Fixed Schema files are checked against pinned digests. The original CLI, product formats and demo fixture hashes stay in place.
- Installed Studio gives the authenticated administrator a local interpreter path for copying the verification command. No credential is embedded. Member directories, REST and MCP retain their existing access controls.
- Hatchling runs during the build. The wheel resolves runtime dependency ranges. The full checkout uses `uv.lock`. Local database labs remain optional.
- The project is a macOS and Linux local preview. The existing requirement for an independent manifest still applies. No production environment or independent user timing is claimed.

## Verification

Run `uv sync --locked`, `uv run --locked python tools/ci.py`, the explicit M1, M2, M3 and M4 gates, `uv build --wheel` and `uv run --locked python tools/check_distribution.py`. Follow [release steps](releasing.md) for the browser and database prerequisites. Check playback and estimates in both languages. Verify the downloaded artifact separately from the checkout.

## Rollback

Restore the previous source version and its untouched workspace backup. Keep historical tags. Roll back download links if verification fails. See [change history](../CHANGELOG.md).

Codex assisted with implementation, tests and documentation. The repository's review requirements still apply.
