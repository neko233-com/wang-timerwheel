# wang-timerwheel

[English](README.md) | 简体中文

纯 Wang 确定性单所有者稀疏分层时间轮。16 叉绝对到期 tick 索引，同一到期时间 FIFO；只访问已有节点，不逐 tick 扫空槽。不读墙上时钟、不创建线程、不执行回调、不使用线性 Map 冒充索引。

在 `[dependencies]` 中声明 `ExternalTimerWheel = { git = "https://github.com/neko233-com/wang-timerwheel", branch = "main" }`，使用精确审阅的 lock，区分编译器内置 `TimerWheel`。发行坐标仍为 `wang-timerwheel`。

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

| API | 行为与边界 |
|---|---|
| `New(scope:string,tickMs:int64,maxPending:int32,maxNodes:int32,maxBatch:int32)->Wheel` | scope 是调用者为当前轮代际选择的唯一身份（1–256 UTF-8 bytes），tick 时长、待触发数、树节点数（不含根/哨兵）、输出批大小均为正。非法配置创建不可操作的轮，先查 `Stats().Valid`；池惰性增长。 |
| `DelayMsToTicks(delayMs:int64)->DelayResult` | 非负毫秒安全向上取整，0 变1 tick，不先加 `tickMs-1`；返回 `Ok/Code/Ticks`。调度与推进均显式使用整数 tick。 |
| `ScheduleOnce(label:string,delayTicks:int64)->ScheduleResult` | 正延迟；label 为1–256 UTF-8 bytes，可重复；保存成功 receipt 的 `Scope/Ticket`，不是 label 取消。 |
| `ScheduleFixedRate(label,delayTicks,periodTicks)` | 到期 tick + 正周期，落后事件按 bounded batch 逐次补发、不合并。 |
| `ScheduleFixedDelay(label,delayTicks,periodTicks)` | 从本次 `AdvanceTo` 提供的观测 tick + 正周期重新定时，跳过遗漏周期；并非等待业务 callback 完成。 |
| `Reschedule(scope,ticket,delayTicks)->ScheduleResult` | 精确存活 ticket、相对于观测 tick 重置延迟，保留 label、周期与模式。同 due 不变，修改后加入新 due FIFO 尾；先保守检查空余节点预算，拒绝不修改旧定时器。 |
| `Cancel(scope:string,ticket:int64)->bool` | 精确 scope+slot+generation，拒绝外部 scope、过期及重复取消；直接索引、摘链、有限路径裁剪，不扫全部计时器。 |
| `AdvanceTo(targetTick:int64,maxEvents:int32)->DrainResult` | 非递减绝对观测 tick 和配置内正 batch。返回 `Ok/Code/Reached/FrontierTick/ObservedTick/NodeProbes/Events`，`MoreDue` 时继续同或更晚目标，不丢事件；批不足时 processed frontier 保持最后到期 tick，但新注册以观测 tick 为基准。非法请求不修改轮。 |
| `Pending()` / `Stats()` | O(1) 活跃计数，当前观测和处理 tick、scope、当前/已分配 node/timer 池。 |

`ScheduleResult` 包含 `Ok/Code/Scope/Ticket/DueTick`。`FiredTimer` 含 `Scope/Ticket/Label/DueTick/ObservedTick/NextDueTick/Retired/Code`。一次性定时器退役（next due −1）；周期重排溢出或节点预算耗尽时，仍发出真实到期事件并显式以 `TickOverflow` / `NodeCapacity` 退役。拒绝代码包括 `InvalidConfiguration`、`InvalidTimer`、`TickOverflow`、`PendingCapacity`、`NodeCapacity`、`TicketCapacity`；过期/外部重排 `StaleOrForeignTicket`。

**所有权**：scope 必须由调用者保证活跃代际唯一；scope 不提供认证或权限证明，也不是进程级注册中心。两个轮可能生成同一 int64 ticket，必须同时比较 scope；同 scope 重用不支持。仅单所有者，不是真实协程调度器/后台时钟/网络分布式 timer/持久化服务。

**复杂度与规模**：最多16层，每层最多16个 sibling 检查；同 tick 双向 FIFO；直接 ticket slot 索引取消后仅裁剪有限路径，计数 O(1)。节点及 timer slot 复用，代际不回绕，退役清空 label；池保留高水位供复用，释放 Wheel 才释放整个池。显式 node/pending/batch 工作集配额，构造器检查 int32 collection 索引表示；不是给项目设置任意小总量限制。int64 时间溢出通过 `max-current` 检查，不因逻辑时长分配数据或扫描空 tick；不承诺底层内存耗尽可恢复。`NodeProbes` 是实际 min-search child 访问计数，不是吞吐基准。

**破坏性源 API 迁移**：旧 `New(slotCount,tickMs)`/`Add`/ID `Cancel`/`AdvanceTicks`/`AdvanceMs` 含全扫与窄化风险，已移除。使用新构造器显式 scope 和配额；毫秒转换 `DelayMsToTicks`；调用 receiver 的 Schedule/Cancel/Pending/AdvanceTo；以绝对单调 tick 推进。确保 exact Git lock 迁移；此为源修订，未新打 Release tag。

**实测**：Wang 1.0.10 SHA-256 `286b2568e9837d3766715da2d1a9071a1aa927de1b814fcd240b52eb22fe1ec8`，Mac arm64 `CWANG=0` 严格检查、源 VM/WBC/native 各8/8，覆盖同 due FIFO、重复 label、取消/复用旧 ticket、不同 scope 相同数字 ticket、重排拒绝、容量、两类周期、周期溢出/节点耗尽及 32 timer/虚拟 int64 边界。`examples/VirtualJump.wang` 实际 32 timer、初始49活跃节点、四批累计861 node probes，结束活跃0/节点0、保留49节点/32slot。未生成大体量数据；未宣称真实 TB 吞吐、Windows/Linux 同候选或内置 runtime 集成。 PascalCase 调用方迁移后编译器 SHA-256 `616b2be56a96a984b0030d12a108f9f30ce8451371cd9a71d641bc66603c0e2b` 严格/源 VM/WBC/native 各8/8，实际计数不变，库源码 body 未改。

```sh
CWANG=0 wang check .
CWANG=0 wang test tests/TimerWheel.test.wang --strict -j 1
CWANG=0 wang test tests/TimerWheel.test.wang --wbc --strict -j 1
CWANG=0 wang test tests/TimerWheel.test.wang --native --strict -j 1
CWANG=0 wang run examples/VirtualJump.wang
```
