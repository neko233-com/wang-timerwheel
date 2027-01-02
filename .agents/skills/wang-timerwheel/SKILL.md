---
name: wang-timerwheel
description: "Schedule deterministic bounded timing-wheel events with exact scoped generation tickets and a caller clock."
---

<!-- wang-library-agent-skill:v1 -->
# wang-timerwheel

- Package: wang-timerwheel, manifest version 0.1.0, entry src/Lib.wang. Historical reviewed source revision: cf049b62b12fd1cb22058b91e278be4a120fe90b (exact reviewed source, not a release tag).
- No dependency aliases. Consume explicit Git source with a retained exact lock; example dependency descriptor: ExternalTimerWheel = { git = "https://github.com/neko233-com/wang-timerwheel", branch = "main" }. Use `import ExternalTimerWheel;`; this exact PascalCase dependency alias is distinct from the compiler-owned canonical `TimerWheel` import. Keep the existing distribution/package name `wang-timerwheel` and exact Git URL/commit. Verify resolved commit. Never silently update an existing lock.
- Read README.md / README-CN.md and src/Lib.wang before consumption. Current public API is intentionally a breaking source-level migration from the former scan-based Add/Cancel(id)/AdvanceTicks/AdvanceMs.

## Choose the API

- New(scope,tickMs,maxPending,maxNodes,maxBatch) creates lazy private pools; choose a generation-unique nonempty scope, positive explicit budgets; check Stats().Valid.
- DelayMsToTicks converts nonnegative delay milliseconds using checked ceil; ScheduleOnce, ScheduleFixedRate, ScheduleFixedDelay accept positive integer ticks. Keep exact successful Scope and Ticket, even when labels duplicate.
- Reschedule(scope,ticket,delayTicks) preserves live identity/mode, changes due relative to the current observation, preflights node capacity; unchanged due is no-op. Cancel(scope,ticket) exact scope/index/generation, not label scan.
- AdvanceTo(targetTick,maxEvents) supplies monotonic absolute caller clock. On MoreDue, continue same or later observation with bounded batch. Handle terminal periodic TickOverflow/NodeCapacity event explicitly. Fixed rate catches up; fixed delay from observation skips missed periods. Pending and Stats expose actual live/high-water counts. NodeProbes counts min-search visits only.

## Boundaries

- Single-owner pure Wang data structure. No background threads, hidden wall-clock, network, callback invocation, concurrent access, runtime coroutine integration or persistence. Scope uniqueness is caller contract, not authentication; same-scope reuse across wheels unsupported. Raw numeric tickets can repeat across distinct wheel scopes.
- Sparse radix-16 hierarchy (16 levels, bounded sibling search), direct numeric slot/index/generation and path pruning, FIFO same deadline, lazy pooled reuse. No empty tick sweep, no linear Map, no allocation by logical duration. Per-scope record and working set/batch limits explicit; no claim recoverable platform OOM, real large-disk/throughput proof, general native runtime built-in or all platforms. Top-level classes only, checked owner receiver mutations.
- Actual Mac arm64 Wang 1.0.10 compiler SHA256 286b2568e9837d3766715da2d1a9071a1aa927de1b814fcd240b52eb22fe1ec8, CWANG=0 strict and source VM/WBC/native 8/8 each; virtual near-int64 32-timer example 861 actual minimum-node probes, 0 active nodes/timers after drain. See README evidence. PascalCase consumer-only follow-up source/WBC/native 8/8 each on exact compiler 616b2be56a96a984b0030d12a108f9f30ce8451371cd9a71d641bc66603c0e2b, source body unchanged.

## Local validation

- CWANG=0 wang check .; only affected tests/TimerWheel.test.wang --strict -j 1, --wbc and --native supported scope separately. CWANG=0 wang run examples/VirtualJump.wang. Never retry with hosted CWANG=1 or fake a native platform gate. Use tiny synthetic clocks and bounded actual events; never create huge files or one OS worker per timer.

Canonical migration acceptance: Mac arm64 source VM compiler SHA-256 f8303db48a093b74e3ba1adf12b2ecd46d1b04853b11157df075572e2818b3c2, strict ownership zero and 8/8 targeted tests. No cross-platform/native rerun in this stage.

## Exact live ticket inspection

- `wheel.InspectTicket(scope,ticket)` is an opt-in O(1) owner-local read of an exact live generation ticket. It returns a detached scalar `TicketSnapshot`: `Ok, Code, Label, DueTick, PeriodTicks, Mode, ObservedTick, DueAtObserved`. Mode is `Once`, `FixedRate` or `FixedDelay`; a stale or foreign ticket returns `StaleOrForeignTicket`, an invalid wheel returns `InvalidConfiguration`, both with no live metadata (due tick -1). A live timer can be overdue during a bounded partial drain; inspect its absolute due tick relative to the current observation rather than calling Reschedule to probe it. Changing the returned snapshot does not change the wheel. Existing schedule, cancel, reschedule, drain, FIFO order and periodic cadence are unchanged. The original wheel still requires a caller-chosen unique generation scope and exclusive single-owner use; scope/ticket are not authentication, permission, concurrency, persistence or remote identity.
- Actual focused acceptance: retained official Wang 1.1.0 Linux x64 stock with explicit `CWANG=0`: strict ownership checks on the entry and new fixture, then exactly `InspectTicketKeepsExactOwnerAndFifo` and `InspectTicketReportsOverdueWithoutChangingCadence` in Source and native (2/2 each). This covers stale/reused/foreign/invalid receipts, detached result mutation, unchanged pool counters/FIFO and overdue cadence in tiny synthetic ticks. No WBC, previous suite, other platform, runtime scheduler, physical network or performance claim.
