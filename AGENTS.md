# wang-timerwheel agent guidance

- Load [the repository skill](.agents/skills/wang-timerwheel/SKILL.md) before changing or consuming this library. It contains exact API routing, known bounds, source pin and targeted validation.
- Follow Wang canonical `const` / `var`, `@Test`, PascalCase names and exact import paths unconditionally; use exact case-sensitive filenames and aliases, no legacy fallback.
- Prefer local incremental checks; reuse the configured shared dependency cache. Keep logs, temporary fixtures and generated build data out of commits. Do not assume authority to contact an external service or push unrelated files.
- Update the skill when public APIs, failure semantics, dependencies, or verification commands change.
- Keep every type declaration at module top level. No inner classes or hidden ownership graph. Use checked receiver-owned pools, explicit clock/capacity and scoped generation tickets; never scan all ticks, use a linear Map as a hash index, or allocate time-sized data. Follow the [canonical Wang language guide](https://github.com/neko233-com/wang-mig/blob/main/docs/style-guide.md).

<!-- wang-cwang-policy:v2 -->
## Native dependency policy

- Default validation and final acceptance for every official Wang library/feature, including optional TLS, H2, H3 and QUIC, require explicit `CWANG=0` with compiler-shipped verified target providers. No user-installed external archive, native library or C toolchain for official features. Prefer only affected VM/WBC or supported stock native tests.
- Never silently set `CWANG=1` or retry using a hosted toolchain after a stock failure. Unset transitional behavior or a link-only artifact is not proof of stock native execution. Report unsupported targets and actual gaps honestly.
- `CWANG=1` is restricted to an explicitly selected user-supplied foreign C ABI, dynamic library or external provider. Current official adapters that still need a separately supplied archive may have explicitly selected `CWANG=1` transitional compatibility receipts only; this is not final/default acceptance. Keep exact pins and do not broaden runtime/platform claims.
<!-- /wang-cwang-policy:v2 -->
