---
name: wang-timerwheel
description: "Schedule deterministic bounded timer IDs with a tick-based wheel."
---

<!-- wang-library-agent-skill:v1 -->
# wang-timerwheel

Use the exact package API, not a guessed standard-library equivalent.

- Package: `wang-timerwheel`, manifest version `0.1.0`, entry `src/lib.wang`.
- Source revision: `ae52ef7b519fed4ac38548cc1ebb988a0b644a8d` (reviewed source, not a release tag).
- Catalog source evidence: `not catalogued (not a runtime proof)` (historical proof may differ from the source revision).
- Declared dependency aliases: none. Preserve a checked lock and the configured shared cache.
- Read `wang.toml`, `src/lib.wang`, and `README.md` before implementing a consumer; exact signatures and limitations live there. Relative imports are case-sensitive.
- For a new consumer, the named-ref descriptor is `timerwheel = { git = "https://github.com/neko233-com/wang-timerwheel", branch = "main" }` under `[dependencies]`. Verify the resolved commit against the source you reviewed and retain its exact lock. Import with `import timerwheel;`. Do not silently update an existing lock.

## Choose the API

`New`, `Add`, `Cancel`, `Pending`, `AdvanceTicks`, `AdvanceMs`

- Use explicit tick duration and advance monotonically; handle cancel and due IDs in deterministic order.

## Boundaries

- Single-owner timer data structure, not wall-clock scheduling, background tasks or distributed timers.

## Local validation

- Start with `wang check .`; run only the affected existing test group(s): `tests/TimerWheel.test.wang`.
- Example from repo root: `wang test tests/TimerWheel.test.wang --strict -j 1` and `wang test tests/TimerWheel.test.wang --strict --native -j 1`. These are commands, not new verification receipts. Use only the changed test group during development; use explicit synthetic/local service fixtures and remove only owned scratch processes/files.
- If the checked compiler or dependency rejects older syntax, migrate intentionally with tests; never disable ownership to hide a diagnostic. Do not claim TLS, live service, platform or production acceptance beyond actual evidence.
