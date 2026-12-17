# Security policy · 安全报告

This snapshot is for local development with reviewed synthetic fixtures. There are no supported production releases yet. Security fixes target the development branch. Do not run untrusted data product packages or point this reference harness at customer databases.

The M3 console is for a single trusted administrator on loopback. Never forward its port, share the launch URL, or commit the workspace. Keep the rotating console key separate from the REST/MCP consumer token. Published samples persist in local SQLite files. Review SQL and draft ZIP contents before sharing.

The optional M4 integration lab is restricted to disposable, synthetic, local Docker environments. Database administrators provision test fixtures only. Do not forward the published loopback ports, use existing customer credentials or point Docker at a remote engine. Docker administrators can inspect containers and process environments. Close the lab before leaving a shared machine.

## Report privately

Use **Security → Report a vulnerability** in the canonical GitHub repository if enabled. If unavailable, use the verified private maintainer channel supplied with your distribution. For an unpublished local copy, contact the person who supplied it privately. If neither route exists, request a private contact without posting technical details. Never disclose a vulnerability in a public issue, PR, CI log or chat.

Include the commit or version, environment, expected boundary, observed behavior and a minimal synthetic reproduction. Remove names, tokens, database addresses and real rows. Maintainers should confirm receipt privately, assess impact, reproduce with synthetic data, test a fix and coordinate disclosure. No response-time guarantee is made during the preview.

## Review priorities

- Keep all package references local and constrained to the product directory. Only isolated tests and built-in synthetic demo setup may provision reviewed fixtures. Keep the host directory private and REST bound to loopback.
- Verify authorization before data reads. Use scoped, bound, read-only statements and a single snapshot per request.
- Reject unsupported mandatory checks. Error replies must omit business data. Logs must exclude raw rows and secrets.
- Never run untrusted contributions on customer or privileged self-hosted runners. No release credentials in PR jobs.

请通过已启用的 GitHub 私密漏洞报告或发行方核实过的私密渠道联系维护者。请勿公开漏洞细节。仅提供脱敏的最小复现。
