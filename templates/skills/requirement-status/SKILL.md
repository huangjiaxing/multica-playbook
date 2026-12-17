---
name: requirement-status
description: |
  查看当前研发工作流的状态:正在开发哪个需求、中间产物(specplanning-and-task-breakdown/todo)齐不齐、下一步该做什么。并可总览所有并行需求(git worktree)。这是给新手的傻瓜式导航——任何时候不知道"我在哪、接下来干嘛"就用它。

  触发条件:当用户提到以下意图时激活——
  - "现在什么状态" / "我在哪一步" / "进行到哪了" / "下一步做什么"
  - "当前在开发哪个需求" / "有哪些产物" / "spec 写了没"
  - "我并行开了哪几个需求" / "看看所有 worktree"
  - 手动:说 "status" / "状态" / "进度"
  - "spec 和 todo 写了没" / "todo 做到哪了" / "看看当前需求进度"
  - "能力地图里还有哪些模块没开工" / "这个 epic 做到第几个模块了" / "下一个该做哪个功能点"

  不适用:需要真正推进某一步时(该用对应的 spec-driven-development、planning-and-task-breakdown、incremental-implementation 等);本 skill 只读、只报告、只导航,不改任何产物。
---

# 需求状态导航（Requirement Status）

## 概述

这是整套研发工作流的"你在这里"地图。它**不碰任何产物文件**:读取当前需求的状态与产物,告诉用户三件事——正在开发哪个需求、产物齐不齐、下一步该做什么。让一个新手也能傻瓜式地一步步走完 `spec-driven-development → planning-and-task-breakdown → incremental-implementation → code-review-and-quality → knowledge-harvest → requirement-archive`。唯一的写操作是应用户要求切换 `active` 指针(只动 `requirements/.state.json` 里的一个字段,不碰 specplanning-and-task-breakdown/todo)。

路径与状态约定见 `ref-requirement-workspace`。

## 何时使用

- 用户不确定当前进行到哪一步、接下来该做什么
- 想确认某个中间产物(spec / plan / todo)是否已存在
- 想总览自己并行开着的多个需求(通过 git worktree)
- 每次准备继续工作前,先看一眼状态再决定动作

**何时不要使用:** 需要实际推进某一步时(用对应命令 `spec-driven-development` skill、`planning-and-task-breakdown` skill、`incremental-implementation` skill 等)。本 skill 不创建、不修改任何产物文件(specplanning-and-task-breakdown/todo);切换 active 指针除外。

## 本地视图:当前工作区

这是最常用的视图。步骤:

1. **读状态文件** `requirements/.state.json`(v2 多需求结构;v1 旧格式视作单需求)。
   - **文件不存在** → 报告"当前没有活跃需求。下一步:用 `spec-driven-development <需求名>` 开始一个新需求。"结束。
   - **文件存在但 `active` 为空**(刚归档完、还没切到或新建下一个功能点)→ 跳过第 2-4 步,**仍执行 1b 和第 5 步**:列出本工作目录的其他功能点和能力地图,下一步按第 4 步表格最后两行给出。这是有地图时最常见的状态,不要在这里"结束"。
   - **有 active** → 取它指向的需求条目(`slug`、`title`、`dir`、`branch`、`phase`、可选的 `epic`),同时记下 `requirements` 里的**其他**功能点,供第 5 步列出。

1b. **读能力地图**(若有):扫 `requirements/*-map.md`(只认这个文件名模式,格式见 `ref-requirement-workspace` 的「能力地图」一节)。对每张地图,按其 `Module id` 列逐个推导状态,**用 requirement-workspace「模块状态推导规则」那张表**(先看 state.json 条目,再用磁盘兜底:`docs/history/*-<slug>/` 存在 → 已归档;`requirements/<slug>/spec.md` 存在 → 进行中;都没有 → 未开工——同事在别的机器归档的模块本机没有条目,不能只看状态文件)。"下一个可开的模块"用 requirement-workspace 的唯一定义:按 `Build order` 从左到右、同阶段按书写顺序,取第一个未开工且 `Depends on` 全部已开工或已归档的模块。若 `requirements/` 下没有地图、但 `docs/history/*-<epic>-map.md` 存在,说明该 epic 已完成,不再列出。没有地图就跳过这一步。

2. **实时扫描 active 需求目录** `<dir>/`(不要只信状态文件里的 phase),检查三份产物是否存在:
   - `<dir>/spec.md`
   - `<dir>/plan.md`
   - `<dir>/todo.md`
   （兜底根目录模式下对应 `SPEC.md`、`tasks/plan.md`、`tasks/todo.md`。）

3. **若有 todo.md,统计任务进度**:数一下已完成 `- [x]` 与未完成 `- [ ]` 的条目,给出"已完成 N / 共 M"。若 plan.md 注明任务跟踪在外部 tracker(TAPD / Jira 等),进度以 tracker 为准,本 skill 只提示"任务在 <tracker>,请到那里看进度",不统计。

4. **推断下一步**(按产物就绪程度,不是死读 phase):

   | 产物现状 | 当前阶段 | 建议下一步 |
   |---|---|---|
   | 无 spec.md | 未开始 | `spec-driven-development` skill 写规格 |
   | 有 spec.md,无 plan.md | 已定义 | `planning-and-task-breakdown` skill 拆任务 |
   | 有 plan.md/todo.md,有未完成任务 | 开发中 | `incremental-implementation` skill 实现下一个任务 |
   | todo.md 全部完成 | 待审查 / 沉淀 / 归档 | 依次 `code-review-and-quality` skill → `knowledge-harvest` skill → `requirement-archive` skill。`code-review-and-quality` skill 与 `knowledge-harvest` skill 不落任何状态,本 skill 判断不出它们是否已做,直说"若已 review 通过且已 knowledge-harvest,可 requirement-archive" |
   | `active` 为空,某张地图还有未开工模块 | epic 进行中 | `spec-driven-development <下一个可开的模块 id>`(定义见 1b) |
   | `active` 为空,地图模块全部归档(或地图已在 docs/history/) | epic 完成 | `spec-driven-development` skill 开新需求 |
   | `active` 为空,没有地图,还有其他非 archived 功能点 | 多功能点轮转 | 说"切到 <slug>"继续,或 `spec-driven-development` skill 开新的 |

5. **输出本地视图**(当前 active 需求 + 本工作目录的其他功能点):

`
当前需求(active):<title>（<slug>）
  目录:   <dir>
  分支:   <branch>
  阶段:   <phase>

产物:
  [✓/✗] spec.md
  [✓/✗] plan.md
  [✓/✗] todo.md    （若有:已完成 3 / 共 6）

下一步 → <建议动作>

本工作目录的其他功能点(同分支):
  [phase] <slug>  <title>            ← 只展开非 archived 的;已归档的只报一句"另有 N 个已归档"
  ...（无则省略这一段）
  切到其他功能点:说"切到 <slug>",或 spec-driven-development <新功能点> 新建

能力地图 <epic-slug>(requirements/<epic-slug>-map.md):已归档 1 / 进行中 1 / 未开工 2
  [已归档]  comments-list      评论列表、分页、排序
  [进行中]  comments-mention   @提及、通知触达          ← active
  [未开工]  comments-audit     敏感词审核、人工复核      依赖 comments-list ✓
  [未开工]  comments-report    评论运营报表              依赖 comments-mention, comments-audit
  按 Build order 下一个可开:spec-driven-development comments-audit
  ...（没有地图则省略这一段;多张地图各列一块）
`

- 若 `active` 为空(刚归档)而 `requirements` 里还有未完成的功能点,主动提示:"当前功能点已归档,本分支还有 N 个功能点未完成,要切到哪个?或用 `spec-driven-development` skill 开新的。"若有地图且还有未开工模块,把"下一个可开的模块"一并给出(`spec-driven-development <模块 id>`),不要只说泛泛的"spec-driven-development"。
- **不一致检查**(只报告,不替用户改任何一方):(a)某个**非 archived** 条目带 `epic`,但 `requirements/` 下既没有对应地图、`docs/history/` 里也没有——报"epic 指向不存在的地图";(b)条目带 `epic` 且地图存在,但地图里没有这个模块 id——报"功能点不在地图里"。**不带 `epic` 字段的条目是独立需求,不与任何地图对照**,不算不一致;已归档条目的 `epic` 指向已进 history 的地图是正常态,不报。
- **切换动作**:当用户说"切到 `<slug>`"时,把状态文件的 `active` 改成该 slug(这是本 skill 唯一允许的写操作——只动指针,不碰产物),然后重新输出本地视图。切换后若 `.

## 全局视图:所有并行需求

当用户问"我并行开了哪几个需求""看看所有 worktree"时:

1. 跑 `git worktree list` 列出所有工作区(包含主工作区)。
2. 对每个 worktree 路径,读它的 `requirements/.state.json`(存在的话),取 `active` 条目的 `slug` / `title`;`active` 为空则标"(无活跃需求,N 个功能点)"。
3. "阶段 / 下一步"两列**按本地视图同样的规则扫该 worktree 的 `<dir>/` 产物推断**(有没有 spec.md / plan.md、todo 完成度),不要读 `phase`——它只有 `spec` / `archived` 两个值,推不出开发进度。
4. 汇总成一张表:

`
并行需求总览:
  worktree                         需求            阶段(按产物推断)   下一步
  ~/proj                （主）      评论功能        开发中 todo 3/6     incremental-implementation
  ~/proj-mentions                  @提及           已定义(有 spec)     planning-and-task-breakdown
  ~/proj-search                    搜索优化         待审查(todo 全完成)  code-review-and-quality → knowledge-harvest → requirement-archive
`

5. 若某个 worktree 没有 `requirements/.state.json`,标注"（无活跃需求）"。

> git worktree 是可选能力(见 `ref-requirement-workspace`)。没用 worktree 时,全局视图就只有主工作区一行,等同本地视图。

## 常见的自我合理化

| 借口 | 现实 |
|---|---|
| "直接看状态文件里的 phase 就行" | phase 可能过期。产物是否就绪必须实时扫目录,以磁盘为准。 |
| "顺手帮他把缺的 spec 也写了" | 本 skill 只导航。写 spec 是 `spec-driven-development` skill 的事,越界会打乱用户节奏。 |
| "全局视图太麻烦,只报本地" | 用户明确问并行需求时,`git worktree list` 是唯一可靠数据源,必须跑。 |
| "地图上标一下哪个做完了更直观" | 地图只记模块与顺序,状态从 state.json 和磁盘推导。往地图里写状态就有了两个事实来源,迟早打架。 |

## 危险信号

- 修改了任何产物文件 specplanning-and-task-breakdown/todo(本 skill 只能读产物;唯一可写的是 active 指针)
- 只读状态文件的 phase 就下结论,没有实际扫描目录
- 没有活跃需求时,不引导用户去 `spec-driven-development` skill,而是静默什么都不报
- 用户问并行需求,却没跑 `git worktree list`
- 有能力地图却没读,归档后只会说"运行 spec-driven-development",不知道下一个该开哪个模块
- 把 `requirements/<epic>-map.md` 当成一个功能点目录来报

## 验证

报告状态后,确认:

- [ ] 读了 `requirements/.state.json`,且实时扫描了需求目录确认产物是否存在
- [ ] 给出了明确的"下一步"建议(对应某个命令)
- [ ] 全局视图(被问及时)基于 `git worktree list` 的真实输出
- [ ] 全程没有创建或修改任何产物文件(specplanning-and-task-breakdown/todo);若切换了功能点,只改了 `requirements/.state.json` 的 `active` 字段
- [ ] 有多个功能点时,列出了本工作目录的其他功能点及各自阶段
- [ ] 有能力地图时,按地图列出了每个模块的推导状态(未开工 / 进行中 / 已归档),并按 Build order 给出下一个可开的模块;地图与 state.json 不一致时如实报告

## 阶段入口：status（原 slash 命令 requirement-status）

用户要求做「status」这一步时，按本节执行。

调用 `requirement-status` skill。

**本地视图**(默认):读 `requirements/.state.json` 的 `active` 定位当前需求,实时扫描需求目录确认 spec.md / plan.md / todo.md 是否就绪,给出当前阶段和明确的"下一步"建议。同一分支下有多个功能点时,列出全部功能点及各自阶段;用户说"切到 <slug>"即切换 active。若 `requirements/` 下有能力地图(`<epic>-map.md`),按地图列出每个模块的推导状态(未开工 / 进行中 / 已归档,来自 state.json 与磁盘,不读地图里的任何状态标记),并按 Build order 给出下一个可开的模块。

**全局视图**(用户问并行需求 / 所有 worktree 时):跑 `git worktree list`,逐个读各 worktree 的 `requirements/.state.json`,汇总所有并行需求及各自阶段。

本命令不碰任何产物文件(specplanning-and-task-breakdown/todo),只报告、导航、按需切换 active 指针。状态文件不存在时引导用户 `spec-driven-development <需求名>`;状态文件存在但 `active` 为空(刚归档)时,照常列出其他功能点与地图,并给出下一个可开的模块或可切换的功能点,不要直接结束。
