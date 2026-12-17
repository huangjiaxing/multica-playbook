---
name: planning-and-task-breakdown
description: |
  把工作拆解成有序的任务。当你已有规格文档或清晰需求、需要把工作拆成可实现的任务时使用。当某个任务大到无从下手、当你需要估算范围、或存在并行开工的可能时使用。

  触发条件:当用户提到以下意图时激活——
  - "拆一下任务" / "怎么排期" / "先列个 todo" / "这活儿怎么分步做"
  - 已有 spec,想把它落成一条条可开工的任务
  - 任务太大不知从哪开始,或想估一估工作量
  - 想并行开工、多线程推进
  - "动手写代码前先把活儿拆成一块块能实现的" / "拆成能开工的小块"
---

# 任务规划与拆解

## 概述

把工作分解成小而可验证、带明确验收标准的任务。好的任务拆解,是"能可靠完成工作的 agent"和"产出一团乱麻的 agent"之间的分水岭。每个任务都应小到能在一个专注的会话里实现、测试并验证完成。

## 何时使用

- 你有一份规格文档,需要把它拆成可实现的单元
- 某个任务大到或含糊到无从下手
- 工作需要跨多个 agent 或多个会话并行
- 你需要向人类沟通范围
- 实现顺序不显而易见

**何时不用:** 范围显而易见的单文件改动,或规格文档里已包含定义良好的任务时。

## 规划流程

### 第 1 步:进入计划模式

写任何代码之前,以只读模式运作:

- 阅读规格文档和相关代码段
- 识别现有的模式和约定
- 梳理各组件之间的依赖
- 记下风险和未知项

**规划期间不要写代码。** 产出是一份保存到当前需求目录 `<dir>/plan.md` 的计划文档,以及一份记录到**任务清单目标**(见「输出文件」;默认 `<dir>/todo.md`)的任务清单,而不是实现。目录按 `ref-requirement-workspace` 解析(默认 `requirements/<slug>/`;兜底根目录模式为 `tasks/plan.md`、`tasks/todo.md`)。

### 第 2 步:识别依赖图

梳理出谁依赖谁:

`
Database schema
    │
    ├── API models/types
    │       │
    │       ├── API endpoints
    │       │       │
    │       │       └── Frontend API client
    │       │               │
    │       │               └── UI components
    │       │
    │       └── Validation logic
    │
    └── Seed data / migrations
`

实现顺序自底向上沿着依赖图走:先建地基。

### 第 3 步:垂直切片

不要先建完所有数据库、再建完所有 API、再建完所有 UI——而是一次构建一条完整的功能路径:

**差(横向切片):**
`
Task 1: Build entire database schema
Task 2: Build all API endpoints
Task 3: Build all UI components
Task 4: Connect everything
`

**好(垂直切片):**
`
Task 1: User can create an account (schema + API + UI for registration)
Task 2: User can log in (auth schema + API + UI for login)
Task 3: User can create a task (task schema + API + UI for creation)
Task 4: User can view task list (query + API + UI for list view)
`

每个垂直切片都交付可运行、可测试的功能。

### 第 4 步:编写任务

每个任务遵循如下结构——无论它落在 markdown 任务清单里,还是外部 tracker 的一条 item 里(见「输出文件」):

`markdown
## Task [N]: [Short descriptive title]

**Description:** One paragraph explaining what this task accomplishes.

**Acceptance criteria:**
- [ ] [Specific, testable condition]
- [ ] [Specific, testable condition]

**Verification:**
- [ ] Tests pass: [仓库自身的聚焦测试命令,如 `mvn -Dtest=XxxTest test` / `npm test -- --grep "feature-name"`]
- [ ] Build succeeds: [仓库自身的构建命令,如 `mvn -q compile` / `npm run build`]
- [ ] Manual check: [description of what to verify]

**Dependencies:** [Task numbers this depends on, or "None"]

**Files likely touched:**
- `src/path/to/file.ts`
- `tests/path/totest-driven-development.ts`

**Estimated scope:** [Small: 1-2 files | Medium: 3-5 files | Large: 5+ files]
`

### 第 5 步:排序与设检查点

安排任务顺序,使得:

1. 依赖被满足(先建地基)
2. 每个任务都让系统处于可运行状态
3. 每 2-3 个任务之后设一个验证检查点
4. 高风险任务靠前(快速失败)

把明确的检查点记进任务清单目标:

`markdown
## Checkpoint: After Tasks 1-3
- [ ] All tests pass
- [ ] Application builds without errors
- [ ] Core user flow works end-to-end
- [ ] Review with human before proceeding
`

## 任务大小指南

| 大小 | 文件数 | 范围 | 示例 |
|------|-------|-------|---------|
| **XS** | 1 | 单个函数或配置改动 | 加一条校验规则 |
| **S** | 1-2 | 一个组件或端点 | 加一个新的 API 端点 |
| **M** | 3-5 | 一个功能切片 | 用户注册流程 |
| **L** | 5-8 | 跨多组件的功能 | 带筛选和分页的搜索 |
| **XL** | 8+ | **太大——需进一步拆分** | — |

如果一个任务是 L 或更大,就应拆成更小的任务。agent 在 S 和 M 大小的任务上表现最佳。

**何时需要进一步拆分任务:**
- 它需要超过一个专注会话才能完成(大约 2 小时以上的 agent 工作量)
- 你无法用 3 个或更少的要点描述其验收标准
- 它触及两个或更多相互独立的子系统(如 auth 和 billing)
- 你发现自己在任务标题里写了"和"(这是它其实是两个任务的信号)

## 输出文件

产物统一写进**当前需求目录**,遵循 `ref-requirement-workspace`(默认 `requirements/<slug>/`):

- **计划文档:** 保存到 `<dir>/plan.md`。它永远是一份 markdown——设计决策、风险、待定问题没法干净地映射成 tracker 里的一条条 issue。
- **任务清单:** 记录到**任务清单目标**(见下文定义;默认 `<dir>/todo.md`)。

目录从 `requirements/.state.json` 的 `active` 指向的需求条目的 `dir` 解析(v1 旧格式则取 `requirement.dir`)。若还没有活跃需求(没有状态文件或没有 active),说明用户还没用 `spec-driven-development` skill 起步——提示他先跑 `spec-driven-development <需求名>`,不要静默写到项目根目录。兜底的根目录模式下,路径为 `tasks/plan.md`、`tasks/todo.md`。这些路径是 `incremental-implementation` skill 命令和其他下游工具约定期望的位置。

### 绝不覆盖未完成的计划

写 `<dir>/plan.md` 或 `<dir>/todo.md` 之前,先检查它们是否已存在、并且还有**未勾选**的任务:

- **同一项工作在重新规划**(用户要求修订或扩展这份计划)→ 就地更新现有文件。
- **不同的工作** → **停下来问。** 那些未勾选的任务可能正在另一个会话里 build 到一半。不要自行删除、覆盖或重命名现有文件;把冲突摆出来,让用户决定:先做完旧计划、明确丢弃它、或者告诉你新计划该放哪。

在 本工作流「一需求一文件夹」模式下,这种冲突通常意味着 `active` 指错了需求——正确的做法多半是 `spec-driven-development <新功能点>` 另起一个 `requirements/<slug>/`,或用 `requirement-status` skill 切换 active,而不是往当前目录里硬写。兜底的根目录模式(`tasks/`)最容易撞车,更要检查。

同一条规则也适用于外部任务清单目标:绝不批量关闭或删除另一份计划尚未完成的 tracker item 来腾地方。

### 任务清单目标

任务清单目标是任务与检查点被记录的地方。它只在这里定义一次;本 skill 里其它所有提法都以此为准。

- **默认:`<dir>/todo.md` 的勾选式 markdown 清单。** 这是 `incremental-implementation` skill 命令和其它下游工具期望的约定。除非项目另有规定,就用它。
- **外部 tracker:** 如果项目的 agent 规则(`CLAUDE.md`、`AGENTS.md` 等)或用户指定了 issue tracker(如 TAPD、Jira、GitHub Issues、Linear),就为每个任务建一条 tracker item,不再写 `<dir>/todo.md`。把第 4 步的结构映射到 tracker 的字段上:验收标准与验证步骤写进 item 正文,依赖用 tracker 自己的关联机制(「被 xx 阻塞」、父子单等)。第 5 步的检查点也记成 tracker item;若 tracker 没有自然对应物,就作为清单留在计划文档里。

使用外部 tracker 时,在 `<dir>/plan.md` 里注明(例如「任务跟踪在 TAPD 需求 #12345 下」),让下游步骤和未来的会话知道去哪找;并把计划文档的「Task List」一节改成 tracker item 编号或链接的有序索引,而不是再抄一份清单。

## 计划文档模板

写 plan 时参考 `ref-writing-style`：spec 里已有的设计决策不重复，没有内容的小节直接删掉。

`markdown
# 实现计划：<功能名>

## 概述
<一句话说做什么>

## 架构决策（有才写）
- <决策 + 原因>

## 任务

### 阶段 1
- [ ] 任务 1：...
- [ ] 任务 2：...
检查点：测试通过、构建干净

### 阶段 2
- [ ] 任务 3：...
检查点：核心流程端到端可用

## 风险（有才写）
| 风险 | 影响 | 缓解 |
|------|------|------|

## 待定问题
<有则写，没有写"无">
`

任务放在外部 tracker 时,上面的 Task List 一节保留为 tracker item 编号或链接的有序索引,不要重复维护一份清单。

**涉及对外接口的需求**:spec 是 `spec-rd` skill 产出时,接口契约(接口文档)已在 spec.md「接口设计(契约)」节里,plan 无需重复;plan 过程中发现 spec 漏了接口变更,停下来提示用户回到 spec 补(接口文档与方案一体维护,不单独建文档)。

## 并行化机会

当有多个 agent 或多个会话可用时:

- **可安全并行:** 相互独立的功能切片、为已实现功能补的测试、文档
- **必须串行:** 数据库迁移、共享状态的改动、依赖链
- **需要协调:** 共享同一份 API 契约的功能(先定义契约,再并行)

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "边做边想就行" | 那正是你最后搞出一团乱麻、返工不断的原因。10 分钟规划省下数小时。 |
| "任务很明显" | 还是写下来。明确列出任务能暴露隐藏依赖和被遗忘的边界情况。 |
| "规划是额外开销" | 规划就是任务本身。没有计划的实现只是敲键盘。 |
| "我脑子里都装得下" | 上下文窗口是有限的。写下来的计划能跨越会话边界和上下文压缩存活。 |
| "旧的 plan.md 已经过时了,直接替换掉就行" | 未勾选的任务可能正在另一个会话里 build 到一半。覆盖它们会毁掉只存在于此处的工作状态。停下来问。 |

## 危险信号

- 没有书面任务清单就开始实现
- 不问一声就覆盖了一份仍有其他工作未勾选任务的 `plan.md` / `todo.md`
- 项目已指定外部 tracker,却还在写 `todo.md`(或把任务散落在两边)
- 任务只写"实现这个功能",却没有验收标准
- 计划里没有验证步骤
- 所有任务都是 XL 大小
- 任务之间没有检查点
- 没有考虑依赖顺序

## 验证

> 写 plan 前先读 `ref-writing-style`：spec 里已有的设计决策不重复，没有内容的小节直接删，plan.md 正文控制在 500 字以内。

开始实现之前,确认:

- [ ] 每个任务都有验收标准
- [ ] 每个任务都有验证步骤
- [ ] 任务依赖已识别并正确排序
- [ ] 任务已记录到任务清单目标(默认 `<dir>/todo.md`)
- [ ] 没有在未经用户明确确认的情况下覆盖任何既有的未完成计划
- [ ] 没有任务触及超过约 5 个文件
- [ ] 主要阶段之间设有检查点
- [ ] 人类已评审并批准该计划

## 另见

验收标准是逐任务的,回答"我们有没有造对东西?"。它建立在项目级的完成定义(Definition of Done)之上——那是每个任务被算作完成前都要跨过的标准线。见 `ref-definition-of-done`。

## 阶段入口：plan（原 slash 命令 planning-and-task-breakdown）

用户要求做「plan」这一步时，按本节执行。

调用 `planning-and-task-breakdown` skill。

先读取当前需求目录的 `<dir>/spec.md`(兜底根目录模式为 `SPEC.md`)和相关代码,然后:

1. 进入只读规划模式 —— 不改代码
2. 识别组件之间的依赖图
3. 纵向切片(每个任务是一条完整路径,而非横向分层)
4. 写出带验收标准和验证步骤的任务
5. 在阶段之间加检查点
6. 把计划呈现给用户评审

把计划保存到当前需求目录 `requirements/<slug>/plan.md`,任务清单保存到 `requirements/<slug>/todo.md`(目录从 `requirements/.state.json` 解析,遵循 `references/requirement-workspace.md`;兜底根目录模式为 `tasks/plan.md`、`tasks/todo.md`)。若没有活跃需求,提示用户先 `spec-driven-development` skill。

若目标 `plan.md` / `todo.md` 已存在且还有**其他工作**的未勾选任务,先停下来问,绝不静默覆盖一份未完成的计划(多半是 `active` 指错了需求——建议 `spec-driven-development <新功能点>` 或 `requirement-status` skill 切换)。若项目指定了外部 tracker(TAPD / Jira 等),任务记到 tracker,`plan.md` 里留索引。
