# wang-timerwheel

English | [简体中文](README-CN.md)

A deterministic, single-owner sparse hierarchical timing wheel in Wang. No thread, wall-clock read, external dependency, hash map or callback execution. It indexes absolute int64 due ticks in a radix-16 hierarchy and consumes due events in FIFO order for equal deadlines. Empty time ranges are skipped, including enormous **logical** jumps with tiny actual data.

## API

Use `[dependencies] ExternalTimerWheel = { git = "https://github.com/neko233-com/wang-timerwheel", branch = "main" }` (as a key inside the section) with an exact reviewed lock; it is distinct from the compiler-owned canonical `TimerWheel` import. Retain the package/delivery name `wang-timerwheel`.

```wang
import ExternalTimerWheel;
fn main() {
    const wheel = ExternalTimerWheel.New("scene-1-generation-1", 10, 32, 512, 8);
    const first = wheel.ScheduleOnce("effect", 3);
    Assert(first.Ok);
    const repeat = wheel.ScheduleFixedRate("pulse", 2, 5);
    Assert(repeat.Ok);
    const batch = wheel.AdvanceTo(3, 8);
    Assert(batch.Ok && batch.Reached);
    AssertEq(batch.Events.Len(), 2);
    Assert(wheel.Cancel(repeat.Scope, repeat.Ticket));
}
```

| Operation | Result and semantics |
|---|---|
| `New(scope:string,tickMs:int64,maxPending:int32,maxNodes:int32,maxBatch:int32)->Wheel` | Scope is a caller-chosen unique active **wheel generation** identity, 1–256 UTF-8 bytes, tick duration and all quotas positive. Invalid configuration creates an inert wheel; `Stats().Valid` must be checked. Pools start small, not preallocated to maximum. Node quota excludes root/sentinel. |
| `wheel.DelayMsToTicks(delayMs:int64)->DelayResult` | Ceil nonnegative milliseconds/tick without adding `tickMs-1`; zero converts to one. `Ok, Code, Ticks`; invalid returns `InvalidDelay`. Scheduling and advancing use explicit integer ticks. |
| `wheel.ScheduleOnce(label:string,delayTicks:int64)->ScheduleResult` | `Ok, Code, Scope, Ticket, DueTick`. Delay >0, label 1–256 UTF-8 bytes. Duplicate labels permitted; receipts disambiguate exact live tickets. No callback invocation. |
| `wheel.ScheduleFixedRate(label,delayTicks,periodTicks)->ScheduleResult` | Positive period; next due = prior due + period, catching up missed events through bounded batches, not coalescing. |
| `wheel.ScheduleFixedDelay(label,delayTicks,periodTicks)->ScheduleResult` | Positive period; next due = `AdvanceTo` supplied observation tick + period, skipping missed intervals, not waiting for an application callback to finish. |
| `wheel.Reschedule(scope,ticket,delayTicks)->ScheduleResult` | Move exact live ticket relative to observed tick, preserve label/mode/period; unchanged due is no-op (preserves FIFO), changed due joins tail. Conservative node admission occurs before any mutation; might require spare quota rather than optimistically freeing old path. |
| `wheel.Cancel(scope:string,ticket:int64)->bool` | Reject foreign scope, stale generation, missing/invalid ticket or second cancel. Direct slot index + generation lookup, unlink + bounded path pruning. Never scan timers by label. |
| `wheel.AdvanceTo(targetTick:int64,maxEvents:int32)->DrainResult` | Monotonic caller observation, 1..configured maxBatch; `Ok,Code,Reached,FrontierTick,ObservedTick,NodeProbes,Events`. `MoreDue` requires another call at same or later target; bounded output, no event dropped. Scheduling after partial drain is relative to observation, not processed frontier. Invalid/backwards request leaves wheel unchanged. |
| `wheel.Pending()->int32`, `wheel.Stats()->WheelStats` | Live count O(1); active/allocated node and timer pool high-water counters; current observation/frontier and scope. |

`FiredTimer` has `Scope,Ticket,Label,DueTick,ObservedTick,NextDueTick,Retired,Code`. One-shot has `Retired=true`, next due −1. Recurring timer that cannot reschedule because tick overflow or node capacity emits its final due event with `Retired=true`, `TickOverflow` or `NodeCapacity`; retired ticket cannot cancel/replay. No silent loss. Rejected schedules/reschedules leave old state unchanged. Schedule errors include `InvalidConfiguration`, `InvalidTimer`, `TickOverflow`, `PendingCapacity`, `NodeCapacity`, `TicketCapacity`; wrong owner/stale reschedule: `StaleOrForeignTicket`.

Owner boundaries: pass back the **exact** Scope and Ticket from a successful receipt, never reuse a scope across live wheel generations (even different objects). Scope is caller-provided, not a permission/authentication token or a process-global registry. Independently created wheels can mint identical numeric ticket values; distinct scopes prevent accidental foreign cancellation. Same-scope reuse is unsupported. Single owner only, no concurrency, task scheduler integration, distributed timers, persistence or wall-clock provider.

## Architecture and bounds

- Sparse absolute tick radix-16 tree: at most 16 levels, sibling child search at most 16 steps per level; per-deadline FIFO doubly-linked list. Advance visits only populated paths, not every tick or slot. NodeProbes counts actual min-search child visits during a drain; not a wall-clock speed benchmark. Work O(levels × radix) per search/insert, indexed cancel plus O(levels) prune, O(1) live count. No claim of constant end-to-end cost independent of key/levels; ordinary Wang Map currently linear, deliberately unused.
- Numeric tickets encode a slot index and nonwrapping generation (positive int64); slots retired at generation exhaustion. Free nodes and timers are reused, labels cleared on retire. Node/timer pool high-water remains until wheel owner released; no unbounded tombstone history or preallocation by logical time. Explicit node/pending/batch quotas; int32 collection index representation is checked by constructor. No arbitrary hard tiny project-wide limit; actual allocation failure is not promised recoverable by this library. Scope/label cap is a per-record input budget, not overall project size.
- Checked monotonic nonnegative int64 clock and `max - current` addition guard, no proportional allocation or scanning by duration. Reschedule refuses before mutation if conservative free node budget insufficient. Same due preserves FIFO; periodic reinsertion joins tail of next due queue.

### Source migration (breaking)

The old fixed-slot `New(slotCount,tickMs)`, `Add(w,id,delayMs)`, `Cancel(w,id)`, `Pending(w)`, `AdvanceTicks(w,ticks)` and `AdvanceMs(w,deltaMs)` used scan/tick loops and unchecked ceil/offset narrowing. Migrate intentionally: choose a generation scope and explicit capacity budgets, convert milliseconds with `DelayMsToTicks`, use `ScheduleOnce` / named periodic method, retain `Scope` + `Ticket`, call receiver `Cancel`/`Pending` and drive `AdvanceTo` with a monotonic absolute clock. Old wrappers and ambiguous ID cancellation are not preserved. This is a source revision (not a new release tag); update exact Git lock deliberately.

## Actual verification

With Wang 1.0.10 compiler SHA-256 `286b2568e9837d3766715da2d1a9071a1aa927de1b814fcd240b52eb22fe1ec8`, explicit `CWANG=0`, Mac arm64: strict check, source VM/WBC/native **8/8 each**. Includes equal deadline FIFO, duplicate label distinct ticket, cancellation and stale-generation reuse, two independent scopes with same ticket integer, conservative reschedule rejection, pending/slot/node caps, fixed-rate catchup/fixed-delay, explicit periodic node/overflow retirement, 32 tiny timers and a virtual jump near `int64` maximum. `examples/VirtualJump.wang` actual 32 timers: 49 live sparse nodes, 861 node probes over four 8-event batches, 0 active timers/nodes after drain (49 node/32 timer slots retained for reuse). Genuine operation counts, not real TB data or throughput. No Linux/Windows physical or scheduler/native-runtime built-in integration claim. PascalCase consumer-only follow-up compiler SHA-256 `616b2be56a96a984b0030d12a108f9f30ce8451371cd9a71d641bc66603c0e2b`: strict and VM/WBC/native 8/8 each, same operation-count probe. Source body unchanged.

```sh
CWANG=0 wang check .
CWANG=0 wang test tests/TimerWheel.test.wang --strict -j 1
CWANG=0 wang test tests/TimerWheel.test.wang --wbc --strict -j 1
CWANG=0 wang test tests/TimerWheel.test.wang --native --strict -j 1
CWANG=0 wang run examples/VirtualJump.wang
```
