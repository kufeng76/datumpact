# Governance · 项目治理

DatumPact begins as a maintainer-led project. The initial scope is a local engine that can execute distinct, reviewed data products under the same rules. Development discussions and contributions may be in English or Chinese.

| Role | Responsibility |
|---|---|
| Contributor | Propose a reproducible issue, test, implementation, translation or example and respond to review |
| Reviewer | Reproduce the change and check contract behavior, error handling, portability and data exposure |
| Maintainer | Own scope, merge decisions, compatibility, release checks and private reports |

The repository owner acts as initial maintainer. Record additional maintainers and their consent through a governance PR. No individual or organization is named by this template.

## Decisions

1. A small, reversible change can be discussed and reviewed in one PR. File an issue before changing a public interface. Record the options, consequences and migration in `docs/decisions/` for decisions affecting contracts, authorization, connectors or architecture.
2. Prefer agreement. If views differ, the maintainer records the choice and evidence in the issue. A new reproducer can reopen a decision. Treat code review and automated checks as separate evidence.
3. Merge after relevant checks pass and blocking comments are resolved. Prefer independent human review for permission boundaries and release changes. A solo maintainer records a self-review and the remaining risks. AI review does not count as independent human approval.
4. Only a maintainer can authorize public tags, releases and package uploads. External publication requires explicit authorization. See [release checklist](docs/releasing.md).

## Open project boundary

The shared runtime, DPS profile, reference cases, CLI and test suite belong together. A community change must be testable without a private service. Customer-specific schemas, credentials, deployment overlays, signed contracts, production SQL and operational records live outside this repository. Use invented examples with the same failure pattern. Enterprise support or hosted offerings may evolve separately. The shared scope and license change only through explicit review.
