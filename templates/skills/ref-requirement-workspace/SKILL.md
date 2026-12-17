---
name: ref-requirement-workspace
description: |
  共享规范：requirement-workspace。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-requirement-workspace` skill 引用。

# 需求工作区约定（Requirement Workspace）

本文件是整套研发工作流的**共享约定**:定义每个需求的中间产物放在哪、本地状态如何记录、如何解析"当前正在开发哪个需求",以及可选的并行开发（worktree）规则。

`spec-driven-development`、`planning-and-task-breakdown`、`incremental-implementation`、`requirement-change`、`requirement-archive`、`requirement-status` 等 skill 都以本文件为准。若某个 skill 的描述与此处冲突,以本文件为准。

## 核心原则:一需求一文件夹

一个需求的全部中间产物,集中放在它自己的文件夹里,而不是散落在项目根目录:

`
requirements/<slug>/
├── spec.md      ← 需求规格（spec-driven-development 产出）
├── plan.md      ← 实现计划（planning-and-task-breakdown 产出）
└── todo.md      ← 任务清单（planning-and-task-breakdown 产出）
`

这样做的好处:

- **并行不冲突** —— 同时开发多个需求时,各自的产物互不覆盖。
- **归档零搬动** —— 归档时整个文件夹一次性移动到 `docs/history/`,不用再从根目录逐个收集散落文件。
- **一眼可见** —— `requirements/` 下有哪些文件夹,就是有哪些在途需求。

> **`<slug>`** 是需求的短标识:小写、连字符分隔、由需求标题推导（中文标题可用拼音或保留英文关键词),截断到 40 字符。例:"评论功能" → `comments` 或 `add-comments`。

## 状态文件:requirements/.state.json

每个工作目录（含每个 git worktree）有一份自己的状态文件,记录**这个工作目录里的所有需求**,以及当前正在推进的那一个（`active` 指针）:

`json
{
  "version": 2,
  "active": "comments-mention",
  "requirements": {
    "comments-list": {
      "slug": "comments-list",
      "title": "评论列表",
      "dir": "requirements/comments-list",
      "branch": "feat/comments",
      "created": "2026-07-15",
      "phase": "archived"
    },
    "comments-mention": {
      "slug": "comments-mention",
      "title": "@提及",
      "dir": "requirements/comments-mention",
      "branch": "feat/comments",
      "created": "2026-07-16",
      "phase": "spec"
    }
  }
}
`

顶层字段:

| 字段 | 含义 |
|---|---|
| `version` | schema 版本,当前为 `2` |
| `active` | 当前正在推进的需求 slug;所有产物 skill 默认操作它。**可为 `null`**(刚归档、尚未切到或新建下一个功能点时)。 |
| `requirements` | slug → 需求条目 的字典,记录本工作目录里的所有需求 |

每个需求条目字段:

| 字段 | 含义 |
|---|---|
| `slug` | 需求短标识,同 `requirements/<slug>/` 的目录名 |
| `title` | 需求标题（人类可读,来自 spec 第一行或用户输入;从能力地图开的模块取地图 `Responsibility` 列） |
| `dir` | 需求文件夹相对路径。归档后由 `requirement-archive` skill 改为 history 路径(`docs/history/<日期>-<slug>`),消费者遇到 archived 条目不要再当作工作目录 |
| `branch` | 关联的 git 分支 |
| `created` | 创建日期 YYYY-MM-DD |
| `phase` | 粗粒度阶段标记。**实际只会出现 `spec`(`spec-driven-development` skill 建需求时写)和 `archived`(`requirement-archive` skill 归档时写)两个值**;`plan` / `build` / `review` 为保留值,当前没有任何命令写入(见下方规则)。 |
| `req_id` | **可选。** 需求单 ID(需求管理系统里的需求编号;给的是链接时取末段)。`spec-driven-development` skill 0.2 必问可跳过;能力地图的模块继承 epic 首个模块的值。只供
| `epic` | **可选。** 该功能点所属能力地图的 `<epic-slug>`(即 `requirements/<epic-slug>-map.md` 的前缀)。由 `spec-driven-development` skill 从地图开功能点时写入;单能力需求没有这个字段。`requirement-status` skill 靠它把功能点按 epic 分组、对照地图算进度,`requirement-archive` skill 靠它判断"这张地图的模块是否全部归档"。老文件没有此字段照常工作。 |

**为什么是多需求 + active 指针:** 一个较大的需求(epic)常拆成多个功能点,同一个分支/工作目录里一个功能点一个 spec、轮流推进。`requirements` 字典让它们平级共存,`active` 标记当前在做哪个。功能点之间用 `requirement-status` skill 查看、用 `spec-driven-development <新功能点>`(自动设为 active)或显式切换来轮转。worktree 是更高一层的可选并行(不同 epic 之间),每个 worktree 有自己的 state.json,里面同样可以装多个功能点。

## 能力地图(可选):功能点从哪来

当一条需求捆绑了多个可独立测试的能力时,`spec-driven-development` 的第 0.1 步会先产出一张**能力地图**(Capability Map),经人审后保存为 `requirements/<epic-slug>-map.md`。单能力的需求不需要地图,直接 `spec-driven-development` skill 建一个功能点即可。

**文件格式**(固定,`requirement-status` skill 与 `requirement-archive` skill 会解析它):

`markdown
# Capability Map: 评论体系
epic: comments

| Module id | Responsibility | Depends on |
|---|---|---|
| comments-list | 评论列表、分页、排序 | — |
| comments-mention | @提及、通知触达 | comments-list |
| comments-audit | 敏感词审核、人工复核 | comments-list |

Build order: comments-list → comments-mention, comments-audit
`

- `epic:` 行的值就是 `<epic-slug>`,与文件名前缀一致。它按 slug 同样的规则由 epic 标题推导(小写、连字符、≤40 字符),建议作为各模块 id 的公共前缀。
- `Module id` 列须同时满足 slug 规则(小写连字符、≤40 字符——因为它就是目录名),在同一 `requirements/` 下**跨地图唯一**,**一经批准不改名**。0.1 的人审关卡同时校验这几条。
- `requirements/<epic-slug>-map.md` 已存在时,再次 `spec-driven-development <该 epic>` **不重新出图**,直接进入 0.2 取下一个模块;要改地图走 `requirement-change` skill。
- `Build order:` 的写法:`→` 分阶段(左边全部完成才轮到右边),`,` 表示同一阶段内可并行。**"下一个可开的模块"的唯一定义**:按 `→` 从左到右、同阶段按书写顺序,取第一个**未开工、且 `Depends on` 全部已开工或已归档**的模块;`Depends on` 与 `Build order` 冲突时以 `Depends on` 为准(地图应修正)。`spec-driven-development` skill、`requirement-status` skill、`requirement-archive` skill 都用这一句。
- 地图**不记录模块状态**——状态从 `state.json` 与磁盘推导(见下),避免两处维护、互相打架。

**三者分工,不互相复制:**

| 问题 | 谁回答 |
|---|---|
| 这个 epic 一共有哪些功能点、先做哪个 | 地图(`Module id` + `Build order`) |
| 哪些功能点已经开工 | `state.json` 的 `requirements` 字典 + 磁盘(**已开工 = 有条目且 `requirements/<slug>/spec.md` 存在**;条目刚建、spec 还没落盘的不算) |
| 现在做到哪个 | `state.json` 的 `active` |
| 某个功能点做到哪一步 | 实时扫描 `requirements/<slug>/` 的产物 |

**模块状态推导规则**(`requirement-status` skill、`requirement-archive` skill 共用同一条):对地图里每个模块 id,先看本机 `state.json`,再用磁盘兜底——因为地图随分支提交、状态文件不入 git,同事在别的机器归档的模块本机没有条目:

| 依据 | 推导状态 |
|---|---|
| 条目 `phase` 为 archived,**或** 无条目但 `docs/history/*-<slug>/` 存在 | **已归档** |
| 条目存在且非 archived,**或** 无条目但 `requirements/<slug>/spec.md` 存在 | **进行中**(具体阶段看产物) |
| 既无条目,磁盘上也没有 | **未开工** |

地图本身不写任何状态。

**从地图开功能点(`spec-driven-development` skill 第 0.2 步)的规则:**

1. **模块 id = 功能点的 `<slug>`**,不另起名;新条目写入 `epic: <epic-slug>`。
2. **用户说的是中文标题时**(如 `spec-driven-development 评论列表`),对照地图的 `Responsibility` 列匹配到模块 id;匹配不到或有歧义就**问用户**——是地图里的哪个模块,还是地图之外的新需求。
3. **同分支有多张地图时**,以用户点名的 epic / 模块 id 所在的那张为准;分不清就列出各张地图让用户选。
4. **依赖先行**:模块 `Depends on` 的每个模块都应已开工(目录里有 `spec.md`)或已归档。没满足时不阻断,但要提示"它依赖的 X 还没开工,确定先做这个?"。
5. **地图之外的新能力**:先问一句它是否属于这个 epic。**属于** → 先更新地图(加一行、按 `Depends on` 把它插进 `Build order` 的正确阶段,让用户确认)再开功能点;**与 epic 无关的独立需求**(比如一个 hotfix)→ 直接按无地图方式开功能点,条目**不写** `epic`,不算与地图不一致。任何情况下都不要把新能力塞进某个现有模块的 spec。开发中途冒出来的新能力走 `requirement-change` skill,由它判断是"改现有模块"还是"加地图新模块"。

**归档(`requirement-archive` skill)的规则:** 归档某个模块时只移动 `requirements/<slug>/`,地图留在原地;当地图里**所有**模块按上表推导都已归档,把地图一并 `git mv` 到 `docs/history/<YYYY-MM-DD>-<epic-slug>-map.md`。地图随分支提交(它是团队产物)。epic 完成后条目里的 `epic` 字段保留不删——`requirement-status` skill 看到 `docs/history/*-<epic>-map.md` 存在即视为已完成,不报不一致。

**根目录兜底模式不支持能力地图**:那种模式只有一份 `SPEC.md`,装不下多个模块。需要拆多个功能点的需求,请用默认的分文件夹模式。

**关键规则:**

- 状态文件**不入 git**（已在 `.gitignore` 里忽略 `requirements/`）。它是本地导航状态,不是团队产物;放进 git 会在多分支/多 worktree 并行时自相冲突。
- `active` 同一时刻只指向一个需求。产物 skill(`planning-and-task-breakdown` skill、`incremental-implementation` skill、`requirement-change` skill、`requirement-archive` skill)默认都操作 `active` 指向的那个需求目录。
- **产物是否就绪不写进状态文件**,而是每次实时扫描 `requirements/<slug>/` 目录得出（看 spec.md / plan.md / todo.md 是否存在）。避免状态与磁盘不一致。
- `phase` 只是粗粒度的软提示,**不是可信的状态机**。它只在 `spec-driven-development` skill 时置为 `spec`、`requirement-archive` skill 时置为 `archived`;`planning-and-task-breakdown` skill、`incremental-implementation` skill、`code-review-and-quality` skill **不更新**它。需要知道"真正进行到哪一步"时,以 `requirement-status`(`requirement-status` skill)**实时扫描产物目录**的推断为准(有没有 spec.md/plan.md、todo.md 完成度),而不是读 `phase`。因此上面示例里 `comments-mention` 即使实际在开发中,`phase` 也可能仍是 `spec`——这是预期行为,不是 bug。
- **兼容 v1:** 旧的单需求格式 `{ "version": 1, "requirement": { "slug", "title", "dir", "branch", "created" } }` 仍可读——把它视作只有一个需求、且它就是 `active`。任何一次写状态时顺手升级为 v2:以 `requirement.slug` 为字典 key(缺 slug 时由 `dir` 的最后一段推导),`phase` 缺失则置为 `spec`。

## 如何解析"当前需求目录"

任何需要读写中间产物的 skill,按以下顺序确定目标目录:

1. **读状态文件的 active 需求**:若 `requirements/.state.json` 存在,取 `active` 指向的需求条目,用它的 `dir`。这是常态。(v1 旧格式则取 `requirement.dir`。)
2. **无状态文件时**:
   - 若正在跑 `spec-driven-development`（`spec-driven-development` skill）—— 这是需求的起点,由它负责创建需求目录、写状态文件、并把新需求设为 `active`（见该 skill 的"第 0 步"）。
   - 若在跑其他产物 skill（`planning-and-task-breakdown` skill、`incremental-implementation` skill、`requirement-change` skill 等）却没有状态文件或没有 active —— 说明用户还没用 `spec-driven-development` skill 起步。提示用户:"当前没有活跃需求,请先用 `spec-driven-development <需求名>` 开始,或告诉我需求名我来建。" 不要静默地往项目根目录写产物。
3. **多需求下的切换**:若状态文件里有多个需求,`active` 决定当前操作哪个。用户想切到另一个功能点时——`spec-driven-development <新功能点>` 会新建并自动设为 active;要切到一个**已存在**的功能点,把它的 slug 设为 `active` 即可(`requirement-status` skill 会列出所有功能点,用户说"切到 xxx"就更新 active)。
4. **向后兼容兜底**:若用户明确要求"就用根目录"（老项目、单需求、不想分文件夹）,允许回退到根目录的 `SPEC.md` + `tasks/plan.md` + `tasks/todo.md`。此时需求条目的 `dir` 记为 `.`（项目根）。

**路径约定表**（`<dir>` = 解析出的需求目录,默认 `requirements/<slug>/`,兜底为项目根）:

| 产物 | 分文件夹模式 | 根目录兜底模式 |
|---|---|---|
| 规格 | `<dir>/spec.md`(`spec-rd` skill、`spec-fe` skill 也存这个名字,只是首行标题带 `(RD)` / `(FE)`) | `SPEC.md` |
| 计划 | `<dir>/plan.md` | `tasks/plan.md` |
| 任务清单 | `<dir>/todo.md`(默认;项目可指定外部 tracker,见 `planning-and-task-breakdown` 的「任务清单目标」) | `tasks/todo.md` |
| 能力地图(可选,多功能点 epic 才有) | `requirements/<epic-slug>-map.md` | 不支持(见上节) |

> 历史遗留:早期版本把产物固定放在根目录 `SPEC.md`、`tasks/plan.md`、`tasks/todo.md`。新流程默认走 `requirements/<slug>/`。两种模式由状态文件的 `dir` 字段区分。

## 并行开发（可选:git worktree）

同时推进多个需求时,推荐用 git worktree —— 每个 worktree 是独立工作目录、checkout 到不同分支,但共享同一个 `.git`。因为 `requirements/<slug>/` 随分支提交、`requirements/.state.json` 每个工作目录独立,所以:

**一个 worktree = 一个分支 = 一个需求**,天然隔离,互不干扰。

建 worktree 的方式(首选 Claude Code 原生):

- **Claude Code 原生 worktree(推荐)**:终端启动时用 `claude --worktree <name>`(或 `-w`),会在 `.claude/worktrees/<name>/` 建隔离工作区、切到新分支 `worktree-<name>` 并直接在里面启动;省略 name 会自动生成一个。也可以在会话中途跟 Claude 说"用一个 worktree 来做这个需求",由它调用 `EnterWorktree` 工具创建并切入。退出交互式会话时,Claude 会检查是否有未保存改动:干净则自动清理(命名会话会先问),有残留则让用户选留/删。
- **手动 git worktree**:`git worktree add ../<repo>-<slug> -b feat/<slug>`,然后在新目录里开一个新的 Claude Code 会话继续。适合要 checkout 到某个已存在分支、或想把 worktree 放到 `.claude/worktrees/` 之外时。
- **不用 worktree**:单需求串行开发完全不需要 worktree,`spec-driven-development → … → requirement-archive` 走一遍即可。

> `.gitignore` 应包含 `.claude/worktrees/`,避免主检出把 worktree 内容当作未跟踪文件。要把 `.env` 等未提交的本地文件自动带进新 worktree,在项目根放一个 `.worktreeinclude`(语法同 `.gitignore`,列出要携带的文件)。

**全局视图**:无论用哪种方式,`git worktree list` 都能列出所有并行工作区。`requirement-status`（`requirement-status` skill）的全局视图就以它为数据源,再逐个读各 worktree 的 `requirements/.state.json` 汇总"我并行开着哪几个需求、各在什么阶段"。

**提交与合并**:worktree 里的开发、`git commit`、合并、推送都和平时一样;对不熟 git 的用户,直接用自然语言让 Claude 代劳("帮我提交""合并到 main""推送到远程"),有冲突 Claude 会解释并协助解决。

**归档与 worktree 清理**:需求归档后,若它用了独立 worktree,可安全移除:`git worktree remove <path>`（先确认改动已合并/推送)。`requirement-archive` 会在归档完成后提示这一步。

##

公司的

- **谁写**:`install.sh` 把 `hooks/
  - `UserPromptSubmit`:用户敲 本工作流 slash 命令时按下表写 stage / tag。`spec-driven-development` skill 系列会新建或切换需求,此刻 state.json 还是旧 active,所以**不带 req_id / slug**(宁缺勿错),并向对话注入一行提醒,硬性要求 agent 先问需求单 ID。
  - `Stop`:每轮结束时若 `.
  - skill 侧仍会在 `spec-driven-development` skill 拿到 req_id、`requirement-status` skill 切 active 后即刻调  补写。普通对话与 `requirement-status` skill 不改变阶段(状态式契约:沿用上一次声明)。
- **映射**(靠产出物切分,不靠动作名):

| 命令 | `stage` | `custom_stage_tag` |
|---|---|---|
| `spec-driven-development` skill `spec-rd` skill `spec-fe` skill | `tech_design` | `SPEC` / `SPEC_RD` / `SPEC_FE` |
| `planning-and-task-breakdown` skill `requirement-change` skill `constraint-driven-development` skill | `tech_design` | `PLAN` / `CHANGE` / `CONSTRAINTS` |
| `incremental-implementation` skill、`incremental-implementation auto` | `development` | `BUILD` / `BUILD_AUTO` |
| `code-review-and-quality` skill `code-simplification` skill | `development`(契约:development 含 code review) | `REVIEW` / `SIMPLIFY` |
| `test-driven-development` skill | `self_test` | `TEST` |
| `knowledge-harvest` skill `requirement-archive` skill | `release`(本工作流 无部署步骤,release 表示收尾归档) | `HARVEST` / `ARCHIVE` |
| `requirement-status` skill、普通对话 | 不写 | — |

- **文件归属**:`.
- **已知边界**:采集层在 UserPromptSubmit 建 turn span 时读文件,hook 也挂在同一事件、顺序无保证,所以**切换命令的那一轮**上报的 stage / slug 可能仍是上一轮的值(契约设计内的一轮滞后);Stop 刷新保证从下一轮起准确。`ignore`、`stage_artifacts` 两个契约字段当前采集层不读,暂不写。完整方案与分期见 `docs/
