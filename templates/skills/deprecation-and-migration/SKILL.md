---
name: deprecation-and-migration
description: |
  管理废弃(deprecation)与迁移(migration)。当把老功能、旧系统、旧 API 或老接口下掉、下线而又不想影响现有用户时使用。当把用户从一种实现平滑迁移到另一种时使用。当决定是维护还是下线现有代码时使用。

  触发条件:当用户提到以下意图时激活——
  - "这个老功能怎么下掉" / "下线又不影响现有用户" / "老接口怎么废弃"
  - "把这个旧系统 / 旧 API 下掉" / "废弃这个功能" / "sunset 掉"
  - "把用户从旧实现迁到新实现" / "怎么平滑迁移"
  - "这段没人管的代码要不要删" / "合并重复实现"
  - 数据库 schema 变更、字段改名、扩容/缩容(expand/contract)时
---

# 废弃与迁移(Deprecation and Migration)

## 概述

代码是负债,不是资产。每一行代码都有持续的维护成本——要修的 bug、要更新的依赖、要打的安全补丁,以及要让新工程师上手的负担。废弃是移除那些不再"物有所值"的代码的纪律,而迁移是把用户从旧到新安全搬迁的过程。

大多数工程组织擅长构建东西。很少有组织擅长移除它们。这个 skill 弥补的正是这道缺口。

## 何时使用

- 用新的系统、API 或库替换旧的
- 下线一个不再需要的功能
- 合并重复的实现
- 移除没人拥有、却人人依赖的死代码
- 规划一个新系统的生命周期(废弃规划从设计时就开始)
- 决定是维护一个遗留系统,还是投入迁移

## 核心原则

### 代码是负债

每一行代码都有持续的成本:它需要测试、文档、安全补丁、依赖更新,以及在其附近工作的任何人的心智负担。代码的价值是它提供的功能,而不是代码本身。当同样的功能可以用更少的代码、更低的复杂度或更好的抽象来提供时——旧代码就该走了。

### Hyrum 定律让移除变难

当用户足够多时,每一个可观测的行为都会被依赖——包括 bug、时序上的怪癖和未文档化的副作用。这就是为什么废弃需要主动迁移,而不只是发个公告。当用户依赖的行为在替代品中并不复现时,他们没法"直接切换"。

### 废弃规划从设计时就开始

构建新东西时,问一句:"三年后我们要怎么移除它?"用干净的接口、feature flag 和最小表面积设计的系统,比那些到处泄露实现细节的系统更容易废弃。

## 废弃决策

在废弃任何东西之前,回答这些问题:

`
1. Does this system still provide unique value?
   → If yes, maintain it. If no, proceed.

2. How many users/consumers depend on it?
   → Quantify the migration scope.

3. Does a replacement exist?
   → If no, build the replacement first. Don't deprecate without an alternative.

4. What's the migration cost for each consumer?
   → If trivially automated, do it. If manual and high-effort, weigh against maintenance cost.

5. What's the ongoing maintenance cost of NOT deprecating?
   → Security risk, engineer time, opportunity cost of complexity.
`

## 强制废弃 vs 建议废弃

| 类型 | 何时使用 | 机制 |
|------|-------------|-----------|
| **建议式(Advisory)** | 迁移是可选的,旧系统稳定 | 警告、文档、提示(nudge)。用户按自己的节奏迁移。 |
| **强制式(Compulsory)** | 旧系统有安全问题、阻碍进展,或维护成本不可持续 | 硬性截止日期。旧系统将在 X 日期前被移除。提供迁移工具。 |

**默认用建议式。** 只有当维护成本或风险足以证明有理由强制迁移时,才用强制式。强制废弃要求提供迁移工具、文档和支持——你不能只是宣布一个截止日期。

## 迁移流程

### 第 1 步:构建替代品

没有可用的替代品,就不要废弃。替代品必须:

- 覆盖旧系统所有关键的用例
- 有文档和迁移指南
- 在生产环境被验证过(而不只是"理论上更好")

### 第 2 步:公告与文档

`markdown
## Deprecation Notice: OldService

**Status:** Deprecated as of 2025-03-01
**Replacement:** NewService (see migration guide below)
**Removal date:** Advisory — no hard deadline yet
**Reason:** OldService requires manual scaling and lacks observability.
            NewService handles both automatically.

### Migration Guide
1. Replace `import { client } from 'old-service'` with `import { client } from 'new-service'`
2. Update configuration (see examples below)
3. Run the migration verification script: `npx migrate-check

### 第 3 步:增量迁移

一次迁移一个消费方,而不是一次性全迁。对每个消费方:

`
1. Identify all touchpoints with the deprecated system
2. Update to use the replacement
3. Verify behavior matches (tests, integration checks)
4. Remove references to the old system
5. Confirm no regressions
`

**流失规则(The Churn Rule):** 如果你拥有正在被废弃的基础设施,那么迁移你的用户就是你的责任——或者提供无需迁移的向后兼容更新。不要宣布废弃后就把用户丢在一边让他们自己琢磨。

### 第 4 步:移除旧系统

只有在所有消费方都迁移完之后:

`
1. Verify zero active usage (metrics, logs, dependency analysis)
2. Remove the code
3. Remove associated tests, documentation, and configuration
4. Remove the deprecation notices
5. Celebrate — removing code is an achievement
`

## 迁移模式

### 绞杀者模式(Strangler Pattern)

让新旧系统并行运行。把流量从旧到新增量地切过去。当旧系统承载 0% 流量时,移除它。

`
Phase 1: New system handles 0%, old handles 100%
Phase 2: New system handles 10% (canary)
Phase 3: New system handles 50%
Phase 4: New system handles 100%, old system idle
Phase 5: Remove old system
`

### 适配器模式(Adapter Pattern)

创建一个适配器,把对旧接口的调用翻译到新实现。消费方继续用旧接口,而你在后端做迁移。

`typescript
// Adapter: old interface, new implementation
class LegacyTaskService implements OldTaskAPI {
  constructor(private newService: NewTaskService) {}

  // Old method signature, delegates to new implementation
  getTask(id: number): OldTask {
    const task = this.newService.findById(String(id));
    return this.toOldFormat(task);
  }

  // Translate the new shape back into what old consumers expect
  private toOldFormat(task: Task): OldTask {
    return { id: Number(task.id), title: task.title, done: task.status === 'done' };
  }
}
`

### Feature Flag 迁移

用 feature flag 一次一个地把消费方从旧系统切到新系统:

`typescript
function getTaskService(userId: string): TaskService {
  if (featureFlags.isEnabled('new-task-service', { userId })) {
    return new NewTaskService;
  }
  return new OldTaskService;
}
`

### 数据库 Schema 迁移(扩展/收缩,Expand/Contract)

schema 变更是风险最高的迁移,因为数据是唯一一样你没法靠回退一次部署就回滚的东西。失效模式是把 schema 变更和代码变更耦合在一起:在同一个发布里给列改名、又开始用新名字,于是在滚动发布的窗口期——当新旧代码同时运行时——其中一方在查询一个不存在的列。修法是**永远不要就地(in place)改一个列**。以追加式的分阶段迁移,让新旧代码在每一步都合法。

`
EXPAND ──────────────→ MIGRATE ──────────────→ CONTRACT
add the new column,    backfill existing rows,  once no code reads the
nullable, alongside    dual-write old+new from  old column, drop it in
the old one            the app                  a later, separate deploy
`

**实例演示——把 `name` 改名为 `full_name`:**

1. **Expand(扩展)。** 新增 `full_name`,允许为 null。部署。(旧代码忽略它;什么都不会坏。)
2. **Dual-write(双写)。** 应用在每次 insert/update 时同时写 `name` 和 `full_name`。部署。
3. **Backfill(回填)。** 为存量行把 `name → full_name` 复制过去,分批进行,这样不会锁表。
4. **Switch reads(切读)。** 把应用指向 `full_name`,继续双写。部署并观察一段时间(bake)。
5. **Contract(收缩)。** 停止写 `name`,然后——在一次*独立的、更晚的*部署里——删掉这一列。

每一步都能独立部署且可逆:如果第 4 步出问题,把代码回滚,而 `full_name` 仍在被填充。把每个阶段当作一个薄薄的垂直切片来处理——见 `incremental-implementation`(增量实现)skill。

**规则:**
- **先追加,破坏性操作最后做且单独做。** 追加(新的可空列、新表、新索引)在任何部署里都安全;删除和改名要在没有任何代码引用旧结构*之后*,拿到它们自己的一次部署。
- **每个迁移都有经过测试的回退路径(down path)。** 一个你没法逆转的迁移,就是一次你没法回滚的部署。合并前先写好并跑一遍 `down`。
- **分批回填,避开热点路径。** 单条 `UPDATE` 扫过数百万行会锁表;分块并限速。
- **构建大索引时不要阻塞写入**(例如 Postgres 的 `CREATE INDEX CONCURRENTLY`)。
- **当切换有风险时,用 feature flag 与代码解耦**,正如上面的 Feature Flag 迁移模式。

## 僵尸代码(Zombie Code)

僵尸代码是没人拥有、却人人依赖的代码。它没被主动维护,没有明确的 owner,并且不断累积安全漏洞和兼容性问题。信号:

- 6 个月以上没有提交,但有活跃的消费方
- 没有指派的维护者或团队
- 有失败的测试却没人修
- 有已知漏洞的依赖却没人更新
- 文档引用了已不存在的系统

**应对:** 要么指派一个 owner 并妥善维护它,要么带着一份具体的迁移计划废弃它。僵尸代码不能停在悬而未决的状态——它要么得到投入,要么被移除。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "它还能用,为什么要移除?" | 没人维护却还在用的代码会累积安全债和复杂度。维护成本在悄悄增长。 |
| "以后可能有人会需要它" | 如果以后需要,它可以被重建。为了"以防万一"而保留无用代码,成本比重建更高。 |
| "迁移太贵了" | 把迁移成本和 2-3 年的持续维护成本比一比。长期看,迁移通常更便宜。 |
| "等我们把新系统做完再废弃它" | 废弃规划从设计时就开始。等新系统做完时,你会有新的优先级。现在就规划。 |
| "用户会自己迁移的" | 他们不会。提供工具、文档和激励——否则就自己动手做迁移(流失规则)。 |
| "我们可以无限期地维护两套系统" | 两套做同一件事的系统,意味着双倍的维护、测试、文档和上手成本。 |
| "直接给列改个名嘛,一行的事" | 在滚动发布期间,新旧代码一起跑——总有一方会查询一个已不存在的列。用 expand/contract,永远不要就地改名。 |
| "我在同一个迁移里加新列、顺手删旧列" | 那把一个安全的追加和一个破坏性的删除耦合了。删除要拿到它自己的一次部署,在没有代码引用旧结构之后。 |
| "需要回退时我们再写" | 一个没有回退路径的迁移,就是一次你没法逆转的部署。合并前先写好并跑一遍 `down`。 |

## 危险信号

- 废弃的系统没有可用的替代品
- 废弃公告没有配套的迁移工具或文档
- "软"废弃已经建议了好几年却毫无进展
- 有僵尸代码,既没有 owner 又有活跃消费方
- 往一个已废弃的系统里加新功能(应该投入到替代品上)
- 废弃时没有测量当前的使用量
- 移除代码却没有验证零活跃消费方
- 一个 schema 变更和依赖它的代码在同一次部署里发布
- 一个列被就地改名或删除,而不是通过 expand/contract
- 一个没有经过测试回退路径就合并的迁移,或一次锁表的回填

## 验证

完成一次废弃后:

- [ ] 替代品已在生产环境验证,且覆盖所有关键用例
- [ ] 迁移指南存在,有具体的步骤和示例
- [ ] 所有活跃消费方都已迁移(由指标/日志验证)
- [ ] 旧代码、测试、文档和配置已被完全移除
- [ ] 代码库中不再有对已废弃系统的引用
- [ ] 废弃公告已被移除(它们已完成使命)

一次数据库 schema 迁移后:

- [ ] 变更以追加式分阶段发布(expand → backfill → contract),而非单次就地修改
- [ ] 在每一个部署步骤,新旧代码对 schema 都合法
- [ ] 每个迁移都有经过测试的回退路径;回填以限速分批运行
- [ ] 破坏性步骤(drop/rename)在没有代码引用旧结构之后,拿到它们自己的一次部署
