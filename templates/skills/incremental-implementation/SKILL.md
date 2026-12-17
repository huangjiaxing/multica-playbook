---
name: incremental-implementation
description: |
  以薄而可验证的切片增量式交付变更。当实现任何涉及多个文件的功能或改动,或从计划里领取下一个任务时使用。当要把改动放在特性开关(feature flag)后面灰度放量、当你即将一次性写下大量代码,或某个任务大到无法一步落地时使用。

  触发条件:当用户提到以下意图时激活——
  - "分步实现" / "小步快跑" / "一点一点来" / "别一次全写完"
  - 要动多个文件、改动范围较大的功能
  - 感觉任务太大、无从下手、想拆着做
  - "按计划做下一个任务" / "做计划里的 Task N" / "接着上一个切片往下做"
  - "用 feature flag 灰度放量" / "先合进主干但别对用户可见"
  - "一步步来做" / "每完成一个能跑的小增量就 commit 一次" / "薄切片交付"
---

# 增量式实现

## 概述

以窄而完整的垂直切片来构建——实现一小块、测试它、验证它,再往外扩展。避免一次性把整个功能写完。每个增量都应让系统处于可运行、可测试的状态。这是让大功能变得可控的执行纪律。

## 何时使用

- 实现任何涉及多文件的改动
- 依据任务拆解构建一个新功能
- 重构现有代码
- 任何时候,只要你想在测试前写超过约 100 行代码

**何时不用:** 范围已经极小的单文件、单函数改动。

## 启动检查:接口文档提醒

通过 `incremental-implementation` skill 调起本 skill、取第一条任务**之前**,做一次启动检查:

1. 读当前需求的 `requirements/<slug>/spec.md`
2. spec 首行是 `# Spec (RD):`(即 `spec-rd` skill 产出的后端方案,含对外接口),**但缺少 `## 接口设计(契约)` 章节** → 软提醒一次:

   > "这份后端方案涉及对外接口,但还没有「接口设计(契约)」章节(接口文档)。需要先补上吗?前端联调和后端调用方会用到。也可以跳过直接开工。"

   用户说跳过就跳过,**不再追问**;同一需求内后续任务不再重复提醒。
3. 其余情况(spec 不是 RD、或接口设计节已存在)→ 直接开工,不打扰用户。

这是软门禁——纯内部改动或用户明确不需要接口文档的场景由用户自己判断,skill 只负责在信息缺失时问一声。

## 增量循环

`
┌──────────────────────────────────────┐
│                                      │
│   Implement ──→ Test ──→ Verify ──┐  │
│       ▲                           │  │
│       └───── Commit ◄─────────────┘  │
│              │                       │
│              ▼                       │
│          Next slice                  │
│                                      │
└──────────────────────────────────────┘
`

对每个切片:

1. **实现**最小的、完整的一块功能
2. **测试**——运行测试套件(若没有测试则写一个)
3. **验证**——确认这个切片按预期工作(测试通过、构建成功、手工检查)
4. **提交**——用有描述性的信息保存进度(原子提交指引见 `git-workflow-and-versioning`)。通过 `incremental-implementation` skill 调起本 skill 时,该命令本身即是用户对逐任务提交的授权;直接对话中使用本 skill 且用户未提到提交时,先问一句"每个增量后提交吗?"再动 git
5. **进入下一个切片**——向前推进,不要推倒重来

> **与 `test-driven-development` 合用时(如 `incremental-implementation` skill)测试先行:** 上面的"实现→测试"循环描述的是**切片粒度**的节奏(一次推进一小块)。当本 skill 与 TDD 一起用时,**每个切片内部**走 TDD 的 RED→GREEN 顺序——先写会失败的测试、再写最小实现让它通过,而不是"先写实现再补测试"。切片粒度以本 skill 为准,单个切片内测试与实现的先后以 `test-driven-development` 为准,两者不冲突。

## 切片策略

### 垂直切片(首选)

构建一条贯穿整个技术栈的完整路径:

`
Slice 1: Create a task (DB + API + basic UI)
    → Tests pass, user can create a task via the UI

Slice 2: List tasks (query + API + UI)
    → Tests pass, user can see their tasks

Slice 3: Edit a task (update + API + UI)
    → Tests pass, user can modify tasks

Slice 4: Delete a task (delete + API + UI + confirmation)
    → Tests pass, full CRUD complete
`

每个切片都交付可端到端运行的功能。

### 契约优先切片

当后端和前端需要并行开发时:

`
Slice 0: Define the API contract (types, interfaces, OpenAPI spec)
Slice 1a: Implement backend against the contract + API tests
Slice 1b: Implement frontend against mock data matching the contract
Slice 2: Integrate and test end-to-end
`

### 风险优先切片

先啃最有风险、最不确定的那一块:

`
Slice 1: Prove the WebSocket connection works (highest risk)
Slice 2: Build real-time task updates on the proven connection
Slice 3: Add offline support and reconnection
`

如果 Slice 1 失败,你会在投入 Slice 2 和 3 之前就发现问题。

## 实现规则

### 规则 0:简单优先

写任何代码之前,先问:"能跑起来的最简单做法是什么?"

写完代码后,对照以下几点复查:
- 这能用更少的行数完成吗?
- 这些抽象配得上它带来的复杂度吗?
- 资深工程师看到会不会说"你为什么不直接……"?
- 我是在为假想的未来需求写代码,还是为当前任务?

`
SIMPLICITY CHECK:
✗ Generic EventBus with middleware pipeline for one notification
✓ Simple function call

✗ Abstract factory pattern for two similar components
✓ Two straightforward components with shared utilities

✗ Config-driven form builder for three forms
✓ Three form components
`

三行相似的代码好过一个过早的抽象。先实现朴素、显然正确的版本。只有在用测试证明了正确性之后,才做优化。

### 规则 0.5:范围纪律

只动任务要求你动的东西。

不要做这些:
- "顺手清理"改动附近的代码
- 重整你并未修改的文件里的 import
- 删除你并不完全理解的注释
- 加入规格里没有、只是"看着有用"的功能
- 给你只是读一读的文件"现代化"语法

如果你注意到任务范围之外有值得改进的地方,记下来——别去改:

`
NOTICED BUT NOT TOUCHING:
- src/utils/format.ts has an unused import (unrelated to this task)
- The auth middleware could use better error messages (separate task)
→ Want me to create tasks for these?
`

### 规则 1:一次只做一件事

每个增量只改动一个逻辑上的东西。不要混淆关注点:

**差:** 一个提交里既加了新组件、又重构了现有组件、还更新了构建配置。

**好:** 拆成三个独立提交——每个改动一个。

### 规则 2:保持可编译

每个增量之后,项目必须能构建,现有测试必须通过。不要在切片之间让代码库处于损坏状态。

### 规则 3:未完成功能用特性开关

如果某个功能还不能面向用户,但你需要合并增量:

`typescript
// 进行中工作的特性开关
const ENABLE_TASK_SHARING = process.env.FEATURE_TASK_SHARING === 'true';

if (ENABLE_TASK_SHARING) {
  // 新的分享 UI
}
`

这让你能把小增量合入主分支,而不暴露未完成的工作。

### 规则 4:安全默认值

新代码应默认采用安全、保守的行为:

`typescript
// 安全:默认关闭,需显式开启
export function createTask(data: TaskInput, options?: { notify?: boolean }) {
  const shouldNotify = options?.notify ?? false;
  // ...
}
`

### 规则 5:便于回滚

每个增量都应能被独立地还原:

- 新增型改动(新文件、新函数)容易还原
- 对现有代码的修改应保持最小且聚焦
- 数据库迁移应有对应的回滚迁移
- 避免在同一个提交里既删除某物又替换它——把它们分开

## 与 agent 协作

当指挥一个 agent 做增量实现时:

`
"Let's implement Task 3 from the plan.

Start with just the database schema change and the API endpoint.
Don't touch the UI yet — we'll do that in the next increment.

After implementing, run the repository's test and build commands to
verify nothing is broken."
`

对每个增量,明确说清楚哪些在范围内、哪些不在范围内。

## 增量检查清单

每个增量之后,用仓库自身的命令验证(见 `test-driven-development` skill 的「先摸清技术栈」一节):

- [ ] 这个改动只做一件事,并且把它做完整了
- [ ] 所有现有测试仍然通过(仓库的测试命令:`./mvnw test`、`./gradlew test`、`npm test`、`pytest`……)
- [ ] 构建成功(仓库的构建命令)
- [ ] 类型检查通过——如果该技术栈有的话(`npx tsc --noEmit`、`mypy`……)
- [ ] 代码检查通过(仓库的 lint 命令)
- [ ] 新功能按预期工作
- [ ] 改动已用有描述性的信息提交

**注意:** 每次做出可能影响某项检查的改动后,运行对应的验证命令。一次成功运行之后,除非代码此后有变更,否则不要重复同一命令——在未改动的代码上重跑不带来任何信息。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "我最后一起测就行" | Bug 会累积。Slice 1 里的 bug 会让 Slice 2-5 全错。每个切片都要测。 |
| "一次全做完更快" | 在出问题之前*感觉*更快;一旦出问题,你无法从 500 行改动里找出是哪行导致的。 |
| "这些改动太小,不值得单独提交" | 小提交是零成本的。大提交会藏 bug,还让回滚变得痛苦。 |
| "特性开关我以后再加" | 如果功能没完成,就不该对用户可见。现在就加开关。 |
| "这个重构够小,顺手一起做了" | 重构和功能混在一起,会让两者都更难评审和调试。分开做。 |
| "让我再跑一遍构建命令,保险起见" | 一次成功运行之后,除非代码此后有变更,重复同一命令没有任何意义。改动之后再跑,不要当作心理安慰。 |

## 危险信号

- 写了超过 100 行代码却没运行过测试
- 一个增量里塞进多个不相关的改动
- "顺手把这个也加上吧"式的范围膨胀
- 为了赶进度跳过测试/验证步骤
- 增量之间构建或测试处于损坏状态
- 大量未提交改动不断堆积
- 在第三个用例真正需要之前就构建抽象
- "既然来了"顺手动了任务范围之外的文件
- 为一次性操作创建新的工具文件
- 中间没有任何代码改动,却连续两次运行同一个构建/测试命令

## 验证

完成一个任务的所有增量后:

- [ ] 每个增量都被单独测试并提交过
- [ ] 完整测试套件通过
- [ ] 构建干净
- [ ] 功能按规格端到端可用
- [ ] 没有遗留的未提交改动

## 另见

单增量验证是局部检查。在宣布任务完成之前,把项目级的完成定义(Definition of Done)作为最终关卡来套用——它是每个增量无论任务如何都要跨过的标准线。见 `ref-definition-of-done`。

## 阶段入口：build（原 slash 命令 incremental-implementation）

用户要求做「build」这一步时，按本节执行。

调用 `incremental-implementation` skill,配合 `test-driven-development`。

## 模式

- **`incremental-implementation` skill** —— 实现*下一个* pending 任务,然后停下(谨慎,一次一片)。
- **`incremental-implementation auto`** —— 需要时先生成计划,取得一次批准后,不停顿地实现*每一个*任务。

 选择模式。`auto`(标准)或 `all` 视为自主模式;其他(或为空)是默认的单任务模式。注意:自主模式*每个任务*并不更快 —— 它跑的是同一套测试驱动循环 —— 只是省去了任务之间的人工停顿。

## 默认:单任务

先按 `references/requirement-workspace.md` 读 `requirements/.state.json` 定位当前需求目录 `<dir>`(默认 `requirements/<slug>/`;兜底根目录模式为 `tasks/`),从 `<dir>/todo.md` 取下一个 pending 任务(plan.md 注明外部 tracker 时,从 tracker 取),然后:

1. 读取任务的验收标准
2. 加载相关上下文(现有代码、模式、类型)
3. 为期望行为写一个会失败的测试(RED)
4. 写最小实现让测试通过(GREEN)
5. 跑全量测试套件检查回归
6. 跑构建验证能编译
7. 用描述性信息提交 commit——**用户敲 `incremental-implementation` skill 本身就是对「每任务一个 commit」的明确授权**,不必再逐次询问;这是本命令与全局「仅用户明确要求才 commit」规范的衔接点。message 遵循项目 / 公司规范(`<type>(scope): 中文描述`,禁止 `--no-verify`);项目 CLAUDE.md 若明确禁止 agent 提交,则改为 stage 并停下让用户提交
8. 标记任务完成并停下——在 `<dir>/todo.md` 把该任务的 `- [ ]` 改为 `- [x]`(外部 tracker 则在 tracker 里关闭);`requirement-status` skill 靠这个记法统计进度

## 自主:整个计划(`incremental-implementation auto`)

当 spec 已存在、且你想把规划 + 构建合并成一次运行时用它。它省去的是任务之间的手动停顿 —— **不是**验证。每个任务仍然要有通过的测试和自己独立的 commit。

1. 要求有 spec。先读 `requirements/.state.json` 定位当前需求目录(遵循 `references/requirement-workspace.md`),在 `<dir>/spec.md` 找 spec。若没有活跃需求或找不到 spec,停下并让用户先跑 `spec-driven-development <需求名>` —— 不要编造需求。(兜底根目录模式下,spec 在仓库根 `SPEC.md`。)
2. 建立干净基线。跑 `git status --porcelain`。若有需求产物目录(`requirements/<slug>/` 或兜底的 `SPEC.md`、`tasks/plan.md`、`tasks/todo.md`)之外的未提交改动,停下并让用户提交、stash 或确认如何处理。
3. 需要时先规划。若当前需求目录没有 `<dir>/plan.md`,调用 `planning-and-task-breakdown` skill 生成。
4. 单一检查点。呈现完整计划并等待明确肯定(如 "approve"、"go"、"yes")。含糊回应视为未批准。这是唯一的人工闸门 —— 批准后自主运行。
5. 按依赖顺序执行每个任务。逐个跑上面的默认循环(RED → GREEN → 回归 → 构建 → commit → 标记完成)。每个任务只 stage 它触碰的文件加任务状态更新,每个任务一个 commit。
6. 遇到以下情况停下问用户:测试无法通过或构建损坏且无明显修法(走 `debugging-and-error-recovery`);spec 有歧义;任务高风险或不可逆(鉴权、破坏性数据迁移、支付、删除、部署、涉密)—— 走 `doubt-driven-development` 并取得明确签字。
7. 结束时总结:完成的任务、新增的测试、做的 commit,以及跳过、标记或留给用户的事项。

任何步骤失败,走 `debugging-and-error-recovery` skill。
