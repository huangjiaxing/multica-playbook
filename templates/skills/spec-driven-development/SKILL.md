---
name: spec-driven-development
description: |
  在写代码前先创建规格说明(spec)。当开始一个新项目、新功能或重大改动、而且还没有规格说明时使用。当需求不清晰、模糊,或只有一个笼统的想法时使用。

  触发条件:当用户提到以下意图时激活——
  - "写个 spec" / "先写规格" / "写一份 PRD" / "帮我理一下需求"
  - "这个需求怎么做" / "开始一个新功能 / 新项目"
  - 需求还很模糊、只有一句话想法时
  - 一个大需求里捆着好几个能独立测试的能力,要先拆成功能点/模块、画能力地图(capability map)再写 spec 时
  - "把目标和边界都定清楚" / "先把需求定下来" / "我们要做个新服务"
---

# 规格驱动开发(Spec-Driven Development)

## 概述

在写任何代码之前,先写一份结构化的规格说明(spec)。spec 是你与人类工程师之间共享的唯一事实来源——它定义了我们要构建什么、为什么构建,以及如何判断它已经完成。没有 spec 的代码只是在猜。

## 何时使用

- 开始一个新项目或新功能
- 需求模糊或不完整
- 改动涉及多个文件或模块
- 你即将做出一个架构决策
- 这个任务需要超过 30 分钟才能实现

**何时不要使用:** 单行修复、错别字更正,或需求明确且自成一体的改动。

## 带关卡的工作流(Gated Workflow)

规格驱动开发有四个阶段,前面还有一个第 0 步:先做范围检查(只在一个请求捆绑了多个可独立测试的能力时才真正展开),再建立需求工作区。在当前阶段通过验证之前,不要推进到下一个阶段。

`
SPECIFY ──→ PLAN ──→ TASKS ──→ IMPLEMENT
   │          │        │          │
   ▼          ▼        ▼          ▼
 Human      Human    Human      Human
 reviews    reviews  reviews    reviews
`

### 第 0 步:范围检查 + 建立需求工作区(Start)

第 0 步做两件事,顺序固定:**先判断这个请求是一个功能点还是一组功能点(0.1 范围检查)**,再为要开工的那个功能点建立工作区(0.2)。这一步把"开始一个需求"和"写规格"合二为一——用户只需 `spec-driven-development` skill,不必先记一个单独的启动命令。

#### 0.1 范围检查(Scope Check):一个需求,还是一张能力地图?

绝大多数请求只描述一个能力。如果是这样,直接跳到 0.2——范围检查是为例外准备的,不是常规流程,也不给单能力的需求强加层级。

**检测。** 当一条需求捆绑了多个**可独立测试**的能力时,先拆解再写 spec:

- 需求点名了多个各有自己的使用者或数据的能力(例如:账号、计费、通知、报表)
- 验收标准能分成几簇,每一簇可以单独交付、单独验证
- 砍掉或替换其中一个能力,不需要重写其它能力的需求

**在写任何 spec 之前,先提出一张能力地图(Capability Map)。** 小而可评审——一张模块表加一个构建顺序,不是项目计划:

`markdown
# Capability Map: 评论体系
epic: comments

| Module id | Responsibility | Depends on |
|---|---|---|
| comments-list | 评论列表、分页、排序 | — |
| comments-mention | @提及、通知触达 | comments-list |
| comments-audit | 敏感词审核、人工复核 | comments-list |
| comments-report | 评论运营报表 | comments-mention, comments-audit |

Build order: comments-list → comments-mention, comments-audit → comments-report
`

- **稳定的模块 id。** kebab-case、≤40 字符(它就是目录名,须满足 slug 规则)、同一 `requirements/` 下跨地图唯一,一次定好,整个 initiative 期间不改名。`epic:` 行的值就是 `<epic-slug>`,由 epic 标题按 slug 规则推导,与地图文件名前缀一致。**在 本工作流 里,模块 id 就是功能点的 `<slug>`**——建议同一 epic 的模块共用前缀(如 `comments-*`),spec、计划和下游命令都靠这个 id 选择工作,而不是猜哪份 spec 是当前的。
- **依赖方向单一,无环。** 箭头只指一个方向。如果两个模块互相需要对方,它们就是一个模块。
- **接口放在边界上。** 地图只记录 `comments-mention` 依赖 `comments-list`;二者之间的契约属于提供方模块的 spec(设计契约见 `api-and-interface-design`;前后端分离项目见 `spec-rd` / `spec-fe`)。

**地图和每个阶段一样要过关卡。** 人类先评审模块边界、依赖方向和构建顺序,再允许写任何一个模块的 spec。地图画错代价很高;评审十行表格代价很低。`Build order:` 用 `→` 分阶段、`,` 表示同阶段可并行(解析规则见 requirement-workspace)。若 `requirements/<epic-slug>-map.md` **已经存在**,不重新出图,直接进入 0.2 取下一个模块;要改地图走 `requirement-change` skill。

**然后按模块递归。** 把批准的地图保存为 `requirements/<epic-slug>-map.md`(格式见 `ref-requirement-workspace` 的「能力地图」一节:标题、`epic:` 行、模块表、`Build order`;它是一个文件,不是功能点目录),再按依赖顺序对每个模块跑 0.2 → Specify → Plan → Tasks → Implement:每个模块一个 `requirements/<module-id>/`,一份只覆盖该模块目标、边界与成功标准的 `spec.md`。这正是"同分支多功能点 + `active` 指针"的用法——地图回答"一共有哪些功能点、先做哪个",`state.json` 回答"哪些已开工、现在做到哪个"。地图不记录模块状态,状态由 `requirement-status` skill 从 `state.json` 和磁盘推导。地图,而不是靠文件名猜,才是"存在哪些模块"的索引。

#### 0.2 建立需求工作区

为**当前要开工的这一个功能点**(单能力需求就是它本身;有能力地图时是"下一个可开的模块"——按 `Build order` 取第一个未开工、且 `Depends on` 全部已开工或已归档的模块,定义见 requirement-workspace)建立工作区。遵循 `ref-requirement-workspace` 的约定（状态文件是多需求 + `active` 指针的 v2 结构）:

0. **先问需求单 ID(必问,可跳过)**——这是新建功能点时的第一句话,不要合并进别的问题,也不要因为"看起来是 demo"就省略:"这个需求在需求管理系统里的链接或 ID 是?(如 `https://<需求系统>/story/12345`,取末段;没有就回车跳过)"。用户给了就记下 ID,后面写进条目 `req_id`;跳过就不写该键。已有 epic 且 epic 的其他模块带 `req_id` 时直接继承、不再问。

1. **判断是继续还是新建**:读 `requirements/.state.json`。
   - 用户是要继续当前 `active` 需求 —— 直接用它的 `dir`,进入阶段 1。
   - 用户在开**新的功能点/需求**(说了新名字) —— 走下面第 2 步新建,并设为 `active`。同一个大需求(epic)拆成多个功能点、在同一分支里轮流做,是**受支持的正常用法**:多个需求平级共存于 `requirements/` 下,不必为每个功能点单开 worktree。若已有其他未归档需求,不必阻拦,只需在确认时提示一句"当前工作目录已有 N 个需求,新功能点将成为 active"。若 `requirements/` 下有 `*-map.md`,先对照地图(多张时以用户点名的 epic / 模块所在那张为准,分不清就让用户选):新功能点应当是地图里的一个模块 id——用户说的是中文标题时按 `Responsibility` 列匹配,匹配不到或有歧义就问;它 `Depends on` 的模块应已开工(有条目且目录里有 spec.md)或已归档,没满足则提示"它依赖的 X 还没开工,确定先做这个?"但不阻断;不在任何地图里的新能力,先问它是否属于这个 epic——属于就把地图加一行、按依赖插进 `Build order`(让用户确认)再开工,与 epic 无关的独立需求直接按无地图方式开功能点、条目不写 `epic`。

2. **推导 slug 并建目录**:有能力地图时,`<slug>` **就是**地图里的模块 id,不另起名;没有地图时,从用户给的需求名/标题推导 `<slug>`(小写、连字符、中文可用拼音或英文关键词、截 40 字;同 epic 的功能点建议带共同前缀,如 `comments-list`、`comments-mention`)。创建 `requirements/<slug>/`。

3. **写状态文件** `requirements/.state.json`(v2 结构;若文件不存在则新建,若是 v1 旧格式则先升级为 v2):
   - 把新需求条目加入 `requirements` 字典;若是从能力地图开的功能点,条目里加 `"epic": "<epic-slug>"`(`requirement-status` skill 与 `requirement-archive` skill 靠它对照地图),`title` 取地图 `Responsibility` 列;
   - 第 0 小步问到的需求单 ID 写进条目 `"req_id": "<纯数字>"`;用户跳过则不写该键。
   - 把 `active` 设为这个新 slug。
   `json
   {
     "version": 2,
     "active": "<slug>",
     "requirements": {
       "<slug>": {
         "slug": "<slug>",
         "title": "<需求标题>",
         "dir": "requirements/<slug>",
         "branch": "<读 `git branch --show-current`>",
         "created": "<今天 YYYY-MM-DD>",
         "phase": "spec",
         "epic": "<epic-slug,仅从能力地图开的功能点才有>",
         "req_id": "<需求单 ID,纯数字;用户跳过则不写此键>"
       }
     }
   }
   requirements/` 不入 git(已在 `.gitignore`)。
   写完状态文件后:让本轮就带上刚拿到的 req_id / slug,不必等下一条命令。

4. **确认目录**:告诉用户"需求 `<slug>` 的产物将写入 `requirements/<slug>/`,已设为当前 active。用 `requirement-status` skill 可随时查看本分支下所有功能点(有地图时还会按构建顺序列出未开工的模块)。可选:不同 epic 之间用 git worktree 并行(见 requirement-workspace)。"

> **兜底**:若用户明确要求"就放项目根目录、不分文件夹"(老项目/单需求),把状态文件的 `dir` 记为 `.`,后续产物走根目录 `SPEC.md`。默认走 `requirements/<slug>/`。根目录模式只有一份 `SPEC.md`,**不支持能力地图**;0.1 判定为多能力的需求,请走分文件夹模式。

完成第 0 步后,本 skill 后续所有对 spec 文件的读写都指向 `<dir>/spec.md`(默认 `requirements/<slug>/spec.md`)。

### 阶段 1:Specify(明确规格)

从一个高层愿景开始。向人类提出澄清性问题,直到需求变得具体。

**立即暴露你的假设。** 在写任何 spec 内容之前,先列出你正在假设的东西:

`
ASSUMPTIONS I'M MAKING:
1. This is a web application (not native mobile)
2. Authentication uses session-based cookies (not JWT)
3. The database is PostgreSQL (based on existing Prisma schema)
4. We're targeting modern browsers only (no IE11)
→ Correct me now or I'll proceed with these.
`

不要悄悄地把模糊的需求自行补全。spec 的全部目的就是在代码写出来*之前*暴露误解——而假设是最危险的一种误解。

**Spec 覆盖六个区域。** 项目已有的内容（命令、目录结构、代码风格）写一句指向即可，不要重抄。写法参考 `ref-writing-style`。

1. **目标** — 做什么、给谁用、怎么算完成
2. **命令** — 完整可执行的命令（若 CLAUDE.md 已有则跳过）
3. **项目结构** — 只写 spec 涉及的模块（若已有则跳过）
4. **代码风格** — 一段真实代码片段（若已有则跳过）
5. **测试策略** — 框架、覆盖率预期
6. **边界** — Always / Ask first / Never 各几条

**Spec 模板:**

`markdown
# Spec: <功能名>

## 目标
<一句话描述做什么、给谁用>

## 验收标准
- <具体可测试的条件>
- <具体可测试的条件>

## 技术栈
<框架、关键依赖（若 CLAUDE.md 已有则省略）>

## 命令
<构建/测试/lint（若 CLAUDE.md 已有则省略）>

## 边界
- Always: <...>
- Ask first: <...>
- Never: <...>

## 待定问题
<有则写，没有写"无">
`

**模糊需求先翻译成验收标准再问确认：**

`
需求："让仪表盘快一点"

验收标准草稿：
- 4G 网络下 LCP < 2.5s
- 首屏数据加载 < 500ms
- CLS < 0.1
→ 目标对吗？
`

**写完 spec 就停(关键)。** spec 保存到 `<dir>/spec.md` 后:

1. 概括 spec 内容,列出待定问题。
2. 请人类批准,或提出修改意见。
3. **立即结束本轮。** 本轮不进入阶段 2、不调用 `planning-and-task-breakdown`、不写代码。规划要等人类在后续轮次批准 spec 之后才开始。

### 阶段 2:Plan(规划)

拿着通过验证的 spec,生成一份技术实现计划:

1. 识别主要组件及其依赖关系
2. 确定实现顺序(什么必须先构建)
3. 记录风险与缓解策略
4. 识别哪些可以并行构建、哪些必须串行
5. 定义各阶段之间的验证检查点

> 关于这些步骤背后的依赖图梳理和垂直切片机制,请遵循 `planning-and-task-breakdown`;它是权威来源。上面的要点只是一份轻量摘要;若二者出现分歧,以 `planning-and-task-breakdown` 为准。
>
> **输出约定:** 按 `ref-requirement-workspace` 的路径约定,把计划保存到当前需求目录下的 `<dir>/plan.md`,任务列表记录到 `planning-and-task-breakdown` 定义的**任务清单目标**(默认 `<dir>/todo.md`;项目也可以指定外部 tracker,如 TAPD)。默认 `requirements/<slug>/`;兜底根目录模式下为 `tasks/plan.md`、`tasks/todo.md`。下游命令(`incremental-implementation` skill 等)依赖这些默认路径。

计划应当是可评审的:人类应当能够读完它然后说"对,这个思路没错"或"不对,把 X 改掉"。

### 阶段 3:Tasks(任务拆分)

把计划拆分成一个个离散的、可实现的任务:

- 每个任务应当能在一次专注的会话中完成
- 每个任务都有明确的验收标准
- 每个任务都包含一个验证步骤(测试、构建、人工检查)
- 任务按依赖关系排序,而不是按主观重要性
- 任何单个任务都不应需要改动超过约 5 个文件

> 关于完整的任务定量和依赖排序机制,请遵循 `planning-and-task-breakdown`;它是权威来源。下面的模板只是一份轻量的内联形式;若二者出现分歧,以 `planning-and-task-breakdown` 为准。

**任务模板:**
`markdown
- [ ] Task: [Description]
  - Acceptance: [What must be true when done]
  - Verify: [How to confirm — test command, build, manual check]
  - Files: [Which files will be touched]
`

### 阶段 4:Implement(实现)

按照 `skills/incremental-implementation/SKILL.md`(`incremental-implementation`)和 `skills/test-driven-development/SKILL.md`(`test-driven-development`),一次只执行一个任务。用 `skills/context-engineering/SKILL.md`(`context-engineering`)在每一步加载正确的 spec 章节和源文件,而不是把整份 spec 一股脑塞给 agent。

## 让 Spec 保持鲜活

spec 是一份活文档,而不是一次性产物:

- **决策变了就更新** — 如果你发现数据模型需要变,先更新 spec,再去实现。
- **范围变了就更新** — 增加或砍掉的功能都应反映在 spec 里。
- **提交 spec** — spec 应当与代码一起纳入版本控制。
- **在 PR 中引用 spec** — 把每个 PR 链接回它所实现的那一节 spec。

## 常见的自我合理化(Common Rationalizations)

| 自我合理化 | 现实 |
|---|---|
| "这很简单,我不需要 spec" | 简单任务不需要*长*的 spec,但仍然需要验收标准。两行的 spec 也可以。 |
| "我写完代码再补 spec" | 那是文档,不是规格说明。spec 的价值在于*在写代码之前*逼出清晰度。 |
| "spec 会拖慢我们" | 一份 15 分钟的 spec 能省下几小时的返工。花 15 分钟走"瀑布"胜过花 15 小时调试。 |
| "反正需求会变" | 所以 spec 才是活文档。一份过时的 spec 仍然好过没有 spec。 |
| "用户知道自己想要什么" | 即便是清晰的请求也带有隐含假设。spec 会把这些假设暴露出来。 |
| "这就是一个大功能,拆开反而是负担" | 如果验收标准能分成几簇独立可测的组,一份大一统的 spec 会逼着下游每个任务都得对着整份契约推理。十行的能力地图是便宜得多的替代。 |
| "拆解的事留到规划阶段再说" | 规划是在一份 spec 内部切任务。到那时超大的产物已经生成了——模块边界和依赖方向必须在写 spec 之前定,不是之后。 |

## 危险信号(Red Flags)

- 在没有任何书面需求的情况下就开始写代码
- 在澄清"完成"意味着什么之前就问"我可以直接开始构建了吗?"
- 实现任何 spec 或任务列表中都没有提到的功能
- 做出架构决策却不做记录
- 因为"要构建什么很明显"而跳过 spec
- 写完 spec 后在同一轮里就开始做计划或写代码
- 一份 spec 的需求横跨了多个可独立测试的能力
- 因为事前没有批准过能力地图,模块边界或构建顺序在实现过程中被"顺手"决定了

## 验证(Verification)

> 写 spec 前先读 `ref-writing-style`：项目已有的内容不重复写，没有内容的小节直接删，总字数控制在 1500 字以内。

在推进到实现之前,确认:

- [ ] spec 覆盖了全部六个核心领域
- [ ] 人类已评审并批准了 spec
- [ ] 保存 spec 后本轮即结束,批准来自后续轮次
- [ ] 成功标准是具体且可测试的
- [ ] 边界(Always / Ask First / Never)已定义
- [ ] 已建立需求工作区:`requirements/<slug>/` 与 `requirements/.state.json`(第 0 步)
- [ ] spec 已保存到需求目录 `<dir>/spec.md`(默认 `requirements/<slug>/spec.md`)
- [ ] 新建功能点时问过需求单 ID(用户可跳过);有则已写进 `requirements/.state.json` 条目的 `req_id`
- [ ] 若请求捆绑了多个可独立测试的能力:能力地图(模块 id、依赖方向、构建顺序)已在写任何模块 spec 之前获批,并保存为 `requirements/<epic-slug>-map.md`
- [ ] 每个模块的 spec 都能追溯到已批准地图里的一个模块 id(= 它的 `<slug>`)

## 阶段入口：spec（原 slash 命令 spec-driven-development）

用户要求做「spec」这一步时，按本节执行。

调用 `spec-driven-development` skill。

**第 0 步(合并了"开始需求"):** 先做范围检查——若描述的需求捆绑了多个可独立测试的能力,按 skill 的 0.1 先提出一张能力地图(模块 id、依赖方向、构建顺序),经用户批准后保存为 `requirements/<epic-slug>-map.md`,再按构建顺序逐模块进行;每个模块 id 就是一个功能点的 slug。然后按 `references/requirement-workspace.md` 为当前要开工的功能点建立需求工作区——**先问一次需求管理系统里的需求链接或 ID(可跳过,epic 已有则继承)**,再推导 slug(有地图时直接用模块 id)、创建 `requirements/<slug>/`、写 `requirements/.state.json`(有需求 ID 则写进 `req_id`)。之后 spec 及后续所有中间产物都写进这个需求目录。需求名或标题取本条指令里给的名称。

先弄清用户想构建什么,围绕以下几点提出澄清问题:
1. 目标与目标用户
2. 核心功能与验收标准
3. 技术栈偏好与约束
4. 已知边界(总是要做的、需先问的、绝不做的)

然后产出一份结构化 spec,覆盖六个核心区:目标、命令、项目结构、代码风格、测试策略、边界。

把 spec 保存到需求目录 `requirements/<slug>/spec.md`(而非项目根目录),然后概括 spec、列出待定问题,请用户批准或提修改意见,**并立即结束本轮**——不在同一轮里开始 `planning-and-task-breakdown` skill 或写代码。
