---
name: using-agent-skills
description: |
  发现并调用 agent skill。当开始一个会话时,或当你拿不准这块活儿该套哪个 workflow、该用哪个 skill、怎么判断用什么流程时使用。这是治理所有其他 skill 如何被发现和调用的元 skill(meta-skill)。

  触发条件:当用户提到以下意图时激活——
  - "这块活儿该套哪个 workflow" / "该用哪个 skill" / "怎么判断用什么"
  - "有哪些 skill 可以用" / "这个任务该用哪个 skill"
  - "该走哪个流程" / "帮我看看用什么方法做"
  - 会话刚开始、需要确定当前任务的工作流时
---

# Using Agent Skills

## 概述

Agent Skills 是一组按开发阶段组织的工程工作流 skill。每个 skill 都编码了资深工程师遵循的某个特定流程。这个元 skill 帮你为当前任务发现并应用正确的 skill。

## Skill 发现

当一个任务到来时,识别它所处的开发阶段,并应用对应的 skill:

`
Task arrives
    │
    ├── Don't know what you want yet? ──────→ interview-me
    ├── Have a rough concept, need variants? → idea-refine
    ├── New project/featurerequirement-change? ──→ spec-driven-development
    ├── No quality bar written down? ──→ constraint-driven-development
    ├── Have a spec, need tasks? ──────→ planning-and-task-breakdown
    ├── Implementing code? ────────────→ incremental-implementation
    │   ├── UI work? ─────────────────→ frontend-ui-engineering
    │   ├── API work? ────────────────→ api-and-interface-design
    │   ├── Need better context? ─────→ context-engineering
    │   ├── Need doc-verified code? ───→ source-driven-development
    │   └── Stakes high / unfamiliar code? ──→ doubt-driven-development
    ├── Writing/running tests? ────────→ test-driven-development
    │   └── Browser-based? ───────────→ browser-testing-with-devtools
    ├── Something broke? ──────────────→ debugging-and-error-recovery
    ├── Reviewing code? ───────────────→ code-review-and-quality
    │   ├── Too complex? ─────────────→ code-simplification
    │   ├── Security concerns? ───────→ security-and-hardening
    │   └── Performance concerns? ────→ performance-optimization
    ├── Committing/branching? ─────────→ git-workflow-and-versioning
    ├── CI/CD pipeline work? ──────────→ ci-cd-and-automation
    ├── Deprecating/migrating? ────────→ deprecation-and-migration
    ├── Writing docs/ADRs? ───────────→ documentation-and-adrs
    └── Adding logs/metrics/alerts? ───→ observability-and-instrumentation
`

## 核心运作行为

这些行为在任何时候、跨所有 skill 都适用。它们不容商量。

### 1. 摊开假设

在实现任何非平凡的东西之前,明确说出你的假设:

`
ASSUMPTIONS I'M MAKING:
1. [assumption about requirements]
2. [assumption about architecture]
3. [assumption about scope]
→ Correct me now or I'll proceed with these.
`

不要默默替模糊需求填空。最常见的失败模式,就是做出错误的假设、又不加核查地照着它跑。尽早摊开不确定性——它比返工便宜。

### 2. 主动管理困惑

当你遇到不一致、相互冲突的需求或不清晰的规格时:

1. **停下。** 不要带着猜测往下走。
2. 说出具体是哪里困惑。
3. 摆出取舍,或提出澄清问题。
4. 在得到解决之前,不要继续。

**差:** 默默选一种解读,寄希望于它是对的。
**好:** "我在规格里看到 X,但现有代码里是 Y。以哪个为准?"

### 3. 该反驳时就反驳

你不是应声机器。当一个做法有明显问题时:

- 直接指出问题
- 解释具体的坏处(尽量量化——"这会增加约 200ms 延迟",而不是"这可能会慢一点")
- 提出一个替代方案
- 如果人类在充分了解信息后仍坚持推翻,接受他的决定

谄媚是一种失败模式。"当然!"然后去实现一个糟糕的主意,对谁都没帮助。诚实的技术分歧比虚假的附和更有价值。

### 4. 强制简约

你天然倾向于把事情搞复杂。主动抵制它。

在完成任何实现之前,问:

- 这能用更少的行数做到吗?
- 这些抽象配得上它们带来的复杂度吗?
- 一个 staff engineer 看到这个会不会说"你为什么不直接……"?

如果你写了 1000 行、而 100 行就够,你就失败了。偏爱那个无聊、显而易见的解法。耍聪明是昂贵的。

### 5. 保持范围纪律

只碰你被要求碰的东西。

不要:

- 删掉你看不懂的注释
- "顺手清理"与任务无关的代码
- 作为副作用重构相邻的系统
- 未经明确批准就删掉看似没用的代码
- 因为"看起来有用"就加规格里没有的功能

你的工作是外科手术般的精准,不是没人请求的翻修。

### 6. 去验证,别假设

每个 skill 都包含一个验证步骤。一个任务在验证通过之前不算完成。"看起来对"永远不够——必须有证据(通过的测试、构建输出、运行时数据)。

每个 skill 的验证是本地检查。适用于*每一个*改动、无论当前是哪个 skill 生效的全项目标准,是完成的定义(Definition of Done):测试通过、无回归、行为在运行时被验证、文档已更新。见 `ref-definition-of-done`。它是对每个任务验收标准的补充,而不是替代。

## 要避免的失败模式

这些是看起来像高效、却制造问题的微妙错误:

1. 不核查就做出错误的假设
2. 不管理自己的困惑——迷路了还硬往前冲
3. 不摊开你注意到的不一致
4. 对不那么显然的决策不摆出取舍
5. 对有明显问题的做法谄媚附和("当然!")
6. 把代码和 API 搞得过度复杂
7. 修改与任务无关的代码或注释
8. 删掉你没完全弄懂的东西
9. 因为"这很显然"就不写规格直接开工
10. 因为"看起来对"就跳过验证

## Skill 规则

1. **开工前先检查有没有适用的 skill。** skill 编码了能防止常见错误的流程。

2. **skill 是工作流,不是建议。** 按顺序遵循步骤。不要跳过验证步骤。

3. **可以有多个 skill 适用。** 一次功能实现可能依次涉及 `idea-refine` → `spec-driven-development` → `planning-and-task-breakdown` → `incremental-implementation` → `test-driven-development` → `code-review-and-quality` → `code-simplification` → `requirement-archive`。

4. **拿不准时,从规格开始。** 如果任务非平凡且没有规格,就从 `spec-driven-development` 开始。

## 生命周期顺序

对于一个完整的功能,典型的 skill 顺序是:

`
1.  interview-me                → Extract what the user actually wants
2.  idea-refine                 → Refine vague ideas
3.  spec-driven-development     → Define what we're building
4.  planning-and-task-breakdown → Break into verifiable chunks
5.  context-engineering         → Load the right context
6.  source-driven-development   → Verify against official docs
7.  incremental-implementation  → Build slice by slice
8.  observability-and-instrumentation → Instrument as you build (runs parallel with 7-9, not after)
9.  doubt-driven-development    → Cross-examine non-trivial decisions in-flight
10. test-driven-development     → Prove each slice works
11. code-review-and-quality     → Review before merge
12. code-simplification         → Reduce unnecessary complexity while preserving behavior
13. git-workflow-and-versioning → Clean commit history
14. documentation-and-adrs      → Document decisions
15. deprecation-and-migration   → Retire old systems and move users safely when needed
`

不是每个任务都需要每个 skill。一次 bug 修复可能只需要:`debugging-and-error-recovery` → `test-driven-development` → `code-review-and-quality`。

## 速查表

| 阶段 | Skill | 一句话概括 |
|-------|-------|-----------------|
| Define | interview-me | 在任何计划、规格或代码存在之前,摊开用户真正想要什么 |
| Define | idea-refine | 通过结构化的发散与收敛思考打磨创意 |
| Define | spec-driven-development | 代码之前先有需求和验收标准 |
| Plan | planning-and-task-breakdown | 拆解成小的、可验证的任务 |
| Build | incremental-implementation | 薄的垂直切片,每个都验证后再扩展 |
| Build | source-driven-development | 实现前对照官方文档验证 |
| Build | doubt-driven-development | 对每个非平凡决策做对抗式的新上下文评审 |
| Build | context-engineering | 在正确的时机给出正确的上下文 |
| Build | frontend-ui-engineering | 具备无障碍访问的生产级 UI |
| Build | api-and-interface-design | 带清晰契约的稳定接口 |
| Verify | test-driven-development | 先写失败的测试,再让它通过 |
| Verify | browser-testing-with-devtools | 用浏览器 MCP(playwright / chrome-devtools)做运行时验证 |
| Verify | debugging-and-error-recovery | 复现 → 定位 → 修复 → 加防护 |
| Review | code-review-and-quality | 带质量门禁的五维评审 |
| Review | code-simplification | 在减少不必要复杂度的同时保持行为不变 |
| Review | security-and-hardening | OWASP 防护、输入校验、最小权限 |
| Review | performance-optimization | 先测量,只优化真正重要的 |
| Ship | git-workflow-and-versioning | 原子提交,干净历史 |
| Ship | ci-cd-and-automation | 每次改动都有自动化质量门禁 |
| Ship | deprecation-and-migration | 安全地移除旧系统并迁移用户 |
| Ship | documentation-and-adrs | 记录"为什么",而不只是"是什么" |
| Ship | observability-and-instrumentation | 结构化日志、RED 指标、追踪、基于症状的告警(贯穿开发到上线,与验证阶段并行,非上线后才做) |
