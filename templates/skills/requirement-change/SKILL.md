---
name: requirement-change
description: |
  开发过程中吸收需求变更（新增 / 修改 / 删除，可一次处理多个变更点），把变更同步进当前需求的 specplanning-and-task-breakdown/todo 三份产物（默认 requirements/<slug>/，见 requirement-workspace 约定），让用户能立即继续 incremental-implementation。本 skill 不写业务代码。

  触发条件：当用户提到以下意图时激活——
  - "需求变了" / "需求变更" / "改一下需求" / "加个需求" / "去掉这个功能"
  - "把这个变更同步到 spec / 计划里"
  - "这个功能不做了" / "这块要改成……"
  - "产品加了个新需求,更新一下 spec 和任务" / "需求临时改了两点"

  不适用：首次定义需求（还没有需求 spec）——应改用 spec-driven-development；只改代码不动需求文档的场景。
---

# 需求变更（Requirement Change）

## 概述

配合 `spec-driven-development` 与 `planning-and-task-breakdown` 两个 skill，并在最后用 `doubt-driven-development` 做兜底校验。

本流程的目标：把一次需求变更（新增 / 修改 / 删除，一次调用里可能包含多个变更点）吸收进当前需求的三份产物，让用户能立即继续 `incremental-implementation` skill。**本流程不写业务代码。**

> **产物路径约定：** 本文后续提到的 `SPEC.md`、`tasks/plan.md`、`tasks/todo.md` 是历史写法。实际请遵循 `ref-requirement-workspace`：先读 `requirements/.state.json` 定位当前需求目录 `<dir>`（默认 `requirements/<slug>/`），三份产物分别是 `<dir>/spec.md`、`<dir>/plan.md`、`<dir>/todo.md`。只有在兜底的根目录模式下，才对应 `SPEC.md`、`tasks/plan.md`、`tasks/todo.md`。前置检查里"SPEC.md 存在"应理解为"当前需求目录里有 spec.md";若连活跃需求都没有，提示用户先 `spec-driven-development` skill。

## 何时使用

- 开发进行中，产品或用户临时调整了需求（新增功能、修改行为、砍掉某块）
- 已经有需求 spec（当前需求目录里有 spec.md），需要把变更同步进 spec、plan、todo 三份产物
- 一次要处理多个变更点，且希望保留变更历史（可审计）

**何时不用：** 首次定义需求（当前需求目录还没有 spec.md）——改用 `spec-driven-development`；只改代码、不动需求文档的场景。

## 前置检查（任一不满足则中止）

在改动任何文件之前，先确认：

1. **当前需求有 spec。** 读 `requirements/.state.json` 定位 active 需求目录,确认里面有 spec.md(兜底模式为根目录 SPEC.md)。若没有活跃需求或找不到 spec,停下并告知用户："没有活跃需求。若是首次定义需求,或是想给能力地图加一个新模块,请用 `spec-driven-development <需求名 / 新模块名>`(`spec-driven-development` skill 会先把地图加一行再开功能点),而不是需求变更;若是想继续某个已有功能点,先用 `requirement-status` skill 切过去。"
2. **Git 工作区状态。** 若有未提交改动，停下并让用户选择：
   - 先提交当前进行中的工作
   - `git stash` 暂存
   - 丢弃
   不要自动决策。变更必须落在干净的工作区上，diff 才可审计。

## 第 1 步 —— 分析（暂不改文件）

阅读当前需求目录的 spec.md、plan.md、todo.md(路径见文件顶部约定),以及最近的 git log，建立上下文。用户的诉求可能包含多个变更点——在这一次调用里全部处理掉。

在内存中规划三份产物：

- 对每个变更点，判定类型（新增 / 修改 / 删除），以及它触及哪些 SPEC 块 / 任务 / 模块。
- **先判断变更点是不是一个独立的新能力**(有自己的使用者或数据、能单独交付和验证、砍掉它不需要重写现有需求——与 `spec-driven-development` 第 0.1 步的检测条件相同)。是的话,它**不该塞进当前需求的 spec**:
  - 当前需求属于某张能力地图(`state.json` 条目有 `epic`,或 `requirements/<epic>-map.md` 里有它)→ 提案里改为"给地图加一行模块 + 更新 `Build order`":新模块 id 按 slug 规则起(小写连字符、≤40 字、建议沿用 epic 前缀、跨地图唯一),`Depends on` 写清,并按依赖把它**插进** `Build order` 的正确阶段(它若是别的未开工模块的依赖,不能简单追加到末尾)。确认后只改地图,再让用户 `spec-driven-development <新模块 id>` 另开功能点。
  - 没有地图 → 提案里建议"另开一个功能点:`spec-driven-development <新功能点>`"(同分支多功能点是正常用法),必要时提议先补一张地图。
  - 只有"改现有能力的规则 / 加一个小要求"才算普通变更,走下面的 specplanning-and-task-breakdown/todo 流程。
- 把推导出的新 SPEC 与当前计划做 diff，把每个现有任务归类：不受影响、需返工、已废弃、新增。
- 在内部用 `doubt-driven-development`（质疑驱动）对规划中的变更做一遍自检，重点关注：
  - 已完成任务中被变更打破的隐含假设（数据结构、API 契约、顺序、幂等性）
  - 标记为"不受影响"的任务是否真的不受影响
  - 变更引入的新的跨边界副作用
  - 把质疑驱动得出的调整，在展示给用户之前先折叠进计划

## 第 2 步 —— 单一确认点

把完整提案一次性呈现给用户，覆盖所有变更点和三份产物：

`
变更提案（共 N 个变更点）：

  ① <变更点 1 摘要>
     类型：新增 / 修改 / 删除
     SPEC.md：<新增 / 被取代 / 移除了哪些块>
     任务：  <影响哪些现有任务，附标签>
  ② <变更点 2 摘要>
     ...
  ③ <变更点 3 摘要>
     类型：新增 —— 判定为独立新能力,不进当前 spec
     动作：能力地图 requirements/<epic>-map.md 加一行 `<新模块 id>`,Build order 追加;确认后请 spec-driven-development <新模块 id>

SPEC.md diff（预览）：
  <diff>

tasks/plan.md diff（预览）：
  ✓ 任务 1   [不受影响]
  ✓ 任务 2   [需返工] —— 原因
  ▶ 任务 3   [需返工] —— 原因
  ○ 任务 4   [已废弃] —— 原因
  + 任务 5   [新增]
  + 任务 6   [新增]

tasks/todo.md 下一个待办："<任务标题>"

已折叠进计划的质疑驱动调整：
  - <每条调整一行摘要>

应用这些变更？[Y / 修改]
`

若用户要求修改，修订后重新呈现，直到确认。**不要把它拆成多个确认步骤**——一次最终确认覆盖 SPEC + plan + todo。

## 第 3 步 —— 应用变更

确认后，按此顺序把 diff 写入磁盘(路径见文件顶部约定,默认 `<dir>/spec.md` → `<dir>/plan.md` → `<dir>/todo.md`)：

历史保留规则：

- **SPEC.md 新增：** 追加一个新的验收标准块。
- **SPEC.md 修改：** 把旧块标记为 `superseded by <新块 id>`（被……取代），并在其下方追加新块。不要删除。
- **SPEC.md 删除：** 把块标记为 `removed (yyyy-mm-dd)`（已移除），附一行原因。不要删除。
- **plan.md 中已完成任务需返工：** 追加一条后续返工任务，而不是改动原来那条已完成条目。
- **plan.md 已废弃：** 标记为已取消并附原因，不要删除。
- **plan.md 新增：** 插入到正确的依赖位置，而不是默认追加到末尾。
- **todo.md：** 反映同样的归类，让 `incremental-implementation` skill（增量实现）能挑到正确的下一个任务。用户必须能自上而下读 todo.md 并恢复工作，无需回读本次对话。

## 第 4 步 —— 交还给用户

以一段简短状态块收尾：

`
变更已吸收。
  SPEC.md：       新增 / 取代 / 移除 <n> 个块
  tasks/plan.md： 新增 <n> 个任务，返工 <n> 个，取消 <n> 个
  tasks/todo.md： 下一个待办任务是 "<任务标题>"

下一步：运行 incremental-implementation（增量实现）来实现下一个待办任务。
`

不要开始实现。用户会用 `incremental-implementation` skill（增量实现）恢复工作。

## 边界

- 本流程绝不改动业务代码。只碰 SPEC 与任务文件。
- 绝不从 SPEC.md 或 plan.md 删除历史。改用标记 superseded / cancelled / removed。
- 脏工作区的处理绝不自动决策，交给用户。
- 只有一个确认点。不要让用户对中间产物（归类、SPEC diff、plan diff）分别再确认。

## 常见的自我合理化

| 借口 | 现实 |
|---|---|
| "变更很小，直接改代码就行" | 不同步 spec，下一个人（或下一次 incremental-implementation）看到的就是过时的事实。小变更也要落进 spec。 |
| "旧的 spec 块删掉更干净" | 删掉历史就丢了"为什么改"的可追溯性。标记 superseded 才能审计。 |
| "顺手把代码也改了" | 混在一起后 diff 不可审计、回滚困难。需求变更只动文档，代码留给 incremental-implementation。 |

## 危险信号

- 在当前需求还没有 spec 的情况下运行本流程（应改用 `spec-driven-development`）
- 工作区有未提交改动却直接开始改 spec（变更 diff 会被污染）
- 从 SPEC.md / plan.md 里删除旧内容，而不是标记 superseded / cancelled / removed
- 把变更拆成多个确认点反复打扰用户
- 把一个能独立交付的新能力塞进当前需求的 spec,而不是加进能力地图 / 另开功能点
- 借需求变更之名顺手改了业务代码

## 验证

> 写变更提案前先读 `ref-writing-style`：只写有变动的部分，没有影响的维度不展开。

应用需求变更后，确认：

- [ ] 当前需求目录里有 spec.md,且变更前工作区是干净的
- [ ] 每个变更点都已归类（新增 / 修改 / 删除）并同步进 SPEC、plan、todo
- [ ] SPEC / plan 的历史被保留（旧块标记 superseded / cancelled / removed，未删除）
- [ ] 全过程只有一个确认点
- [ ] 没有改动任何业务代码

## 阶段入口：change（原 slash 命令 requirement-change）

用户要求做「change」这一步时，按本节执行。

调用 `requirement-change` skill,配合 `spec-driven-development` 与 `planning-and-task-breakdown`,并在最后用 `doubt-driven-development` 做兜底校验。

把一次需求变更(新增 / 修改 / 删除,一次调用里可能多个变更点)吸收进当前需求的三份产物(`<dir>/spec.md`、`<dir>/plan.md`、`<dir>/todo.md`,目录遵循 `references/requirement-workspace.md`,默认 `requirements/<slug>/`),让用户能立即继续 `incremental-implementation` skill。**本命令不写业务代码。**

关键约束(完整规范见 `requirement-change` skill):

- 前置检查:当前 active 需求目录里有 spec.md(否则改用 `spec-driven-development` skill);git 工作区必须干净(否则让用户选择提交/stash/丢弃,不自动决策)。
- 先判独立性:变更点若是一个能独立交付的新能力,不塞进当前 spec——有能力地图就给地图加一行模块并建议 `spec-driven-development <新模块 id>`,没有地图就建议另开功能点。
- 单一确认点:把所有变更点和三份产物的 diff 一次性呈现,不拆成多次确认。
- 历史保留:SPEC 旧块标记 superseded/removed 而非删除;plan 已完成任务需返工时追加新任务而非改动原条目。
- 确认后按顺序写盘:`<dir>/spec.md` → `<dir>/plan.md` → `<dir>/todo.md`(当前需求目录),然后交还用户用 `incremental-implementation` skill 恢复。
