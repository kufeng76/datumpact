# ADR-0001 · Bind reviewed product versions to a local host

Implementation record for DP-09 through DP-15, 2026-12-17. Maintainer review remains open.

Serving directly from a mutable directory can mix SQL and contracts when files change during a request. An in-memory pointer alone also loses the approved version on restart. The preview stores a bounded snapshot and deployment records in SQLite. A single transaction updates the active reference after successful validation, trial, approval and connection checks. Requests verify the selected bytes and hold their compiled plan through completion. Host credentials stay outside the snapshot.

This adds a compile cost per request and assumes an administrator-controlled host directory. Local operators can disable a product or roll back through the same validation path. The protocol processes share the executor and a separate observation database. The original draft CLI remains available. See [operations](../04-M2.md) and [verification](../STATUS.md).
