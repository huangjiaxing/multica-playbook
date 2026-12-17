---
name: documentation-and-adrs
description: |
  记录决策与文档,并检测文档是否已与它描述的代码脱节。当需要记录一项架构决策(ADR)或某个设计选择背后的理由、变更公共 API、发布功能,或当你需要记录未来工程师和 agent 理解代码库所需的上下文时使用。当文档可能已过期、与代码对不上,需要判断哪些模块文档仍然准确时使用。

  触发条件:当用户提到以下意图时激活——
  - "记录一下这个决策" / "记录设计决策" / "写个 ADR" / "为什么这么设计要写下来" / "为什么选 A 不选 B"
  - "改了公共 API,补下文档" / "发布了新功能,更新文档"
  - "新人上手需要什么文档" / "把这个背景记下来"
  - 反复向别人解释同一件事时
  - "这份文档是不是过期了" / "文档和代码对不上" / "哪些文档还准"
---

# 文档与 ADR(Documentation and ADRs)

## 概述

记录决策,而不只是代码。最有价值的文档捕捉的是*为什么*——那些导向某个决策的上下文、约束和权衡。代码展示*构建了什么*;文档解释*为什么这么构建*以及*考虑过哪些替代方案*。这份上下文对未来在代码库里工作的人和 agent 至关重要。

## 何时使用

- 做出一个重大架构决策
- 在相互竞争的方案之间做选择
- 新增或变更公共 API
- 发布一个改变用户可见行为的功能
- 让新团队成员(或 agent)上手项目
- 当你发现自己在反复解释同一件事时

**何时不用:** 不要给显而易见的代码写文档。不要写只是复述代码本身在说什么的注释。不要给用完即弃的原型写文档。

## 架构决策记录(ADR)

ADR 捕捉重大技术决策背后的推理过程。它们是你能写的价值最高的文档。

### 何时写 ADR

- 选择框架、库或重要依赖
- 设计数据模型或数据库 schema
- 选定认证策略
- 决定 API 架构(REST vs. GraphQL vs. tRPC)
- 在构建工具、托管平台或基础设施之间做选择
- 任何撤销代价高昂的决策

### 先匹配既有约定

创建 ADR 之前,先检查仓库里可见的上下文有没有已经确立的约定——既有 ADR、项目说明,以及与 ADR 相关的配置或工具(例如 `.adr-dir` 文件)。已确立的约定优先于下面的默认值。要匹配的有:

- **位置与格式** —— 例如 `docs/adr/*.md`、`Documentation/Decisions/*.rst`、MADR 布局,或 `adr-tools` 的配置。沿用既有目录、文件扩展名和标记语言(Markdown 还是 reStructuredText)。
- **编号与命名** —— 延续既有序列和文件名模式(`ADR-004-Title.rst`、`0004-title.md`……);不要从 001 重新开始,也不要引入第二套方案。
- **章节标题** —— 复用项目的标题集合,而不是强加本模板的。

如果可见的证据互相冲突,把冲突点明,而不是悄悄再引入一套方案。只有在完全无法确立任何约定时,才应用下面的默认值。`knowledge-harvest` skill(knowledge-harvest)提取 ADR 时同样先匹配既有约定。

匹配的范围包括**语言与小节名**:项目若有 `000-template.md` 之类的模板,或既有 ADR 用的是中文小节(背景 / 决策 / 理由 / 影响)、`- 日期:- 状态:` 这样的元数据行,新 ADR 照抄那套写法,不要用下面英文 MADR 的 `## Status` / `## Context`;若有 `README.md` 索引,新增后登记一行。下面的模板只是"项目里什么都没有"时的默认值。

### ADR 模板

把 ADR 存放在 `docs/decisions/` 下,文件名用连续编号 `<NNN>-<title>.md`(如 `001-use-postgres.md`;文件名不带 `ADR-` 前缀,`ADR-<NNN>` 只用于文档内的标题;若项目已使用其他位置或方案,以既有约定为准——见上文):

ADR 每节一到三句，参考 `ref-writing-style`：没有内容的节直接删掉。

`markdown
# ADR-001: 选用 PostgreSQL 作为主数据库

## 状态
Proposed | Accepted | Superseded by ADR-XXX | Deprecated

## 日期
2025-01-15

## 背景
<一到两句说清楚为什么要做这个决策>

## 决策
<选了什么，一句话>

## 备选方案
- **MongoDB** — 拒绝：数据天然是关系型，用文档库会导致复杂 join 或数据冗余
- **SQLite** — 拒绝：不支持多用户并发写，无生产级托管方案

## 影响
<决策带来的主要约束或收益，三条以内>
`

### ADR 生命周期

`
PROPOSED → ACCEPTED → (SUPERSEDED or DEPRECATED)
`

- **不要删除旧的 ADR。** 它们承载着历史上下文。
- 当一个决策发生变更时,写一份新的 ADR,引用并取代(supersede)旧的那份。

## 内联文档(Inline Documentation)

### 何时写注释

注释*为什么*,而不是*是什么*:

`typescript
// BAD: Restates the code
// Increment counter by 1
counter += 1;

// GOOD: Explains non-obvious intent
// Rate limit uses a fixed window that opens on the first request after the
// previous one expires, not on a clock schedule. Known gap: a client can spend
// the full limit just before a reset and again just after (2x in a moment)
if (now - windowStart > WINDOW_SIZE_MS) {
  counter = 0;
  windowStart = now;
}
`

### 何时不写注释

`typescript
// Don't comment self-explanatory code
function calculateTotal(items: CartItem[]): number {
  return items.reduce((sum, item) => sum + item.price * item.quantity, 0);
}

// Don't leave TODO comments for things you should just do now
// TODO: add error handling  ← Just add it

// Don't leave commented-out code
// const oldImplementation =  => { ... }  ← Delete it, git has history
`

### 记录已知的坑(Gotchas)

`typescript
/**
 * IMPORTANT: This function must be called before the first render.
 * If called after hydration, it causes a flash of unstyled content
 * because the theme context isn't available during SSR.
 *
 * See ADR-003 for the full design rationale.
 */
export function initializeTheme(theme: Theme): void {
  // ...
}
`

## API 文档

针对公共 API(REST、GraphQL、库接口):

### 与类型内联(TypeScript 首选)

`typescript
/**
 * Creates a new task.
 *
 * @param input - Task creation data (title required, description optional)
 * @returns The created task with server-generated ID and timestamps
 * @throws {ValidationError} If title is empty or exceeds 200 characters
 * @throws {AuthenticationError} If the user is not authenticated
 *
 * @example
 * const task = await createTask({ title: 'Buy groceries' });
 * console.log(task.id); // "task_abc123"
 */
export async function createTask(input: CreateTaskInput): Promise<Task> {
  // ...
}
`

### REST API 用 OpenAPI / Swagger

`yaml
paths:
  /api/tasks:
    post:
      summary: Create a task
      requestBody:
        required: true
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/CreateTaskInput'
      responses:
        '201':
          description: Task created
          content:
            application/json:
              schema:
                $ref: '#/components/schemas/Task'
        '422':
          description: Validation error
`

## README 结构

每个项目都应该有一份 README,涵盖:

`markdown
# Project Name

One-paragraph description of what this project does.

## Quick Start
1. Clone the repo
2. Install dependencies: `npm install`
3. Set up environment: `cp .env.example .env`
4. Run the dev server: `npm run dev`

## Commands
| Command | Description |
|---------|-------------|
| `npm run dev` | Start development server |
| `npm test` | Run tests |
| `npm run build` | Production build |
| `npm run lint` | Run linter |

## Architecture
Brief overview of the project structure and key design decisions.
Link to ADRs for details.

## Contributing
How to contribute, coding standards, PR process.
`

## 变更日志维护(Changelog)

针对已发布的功能:

`markdown
# Changelog

## [1.2.0] - 2025-01-20
### Added
- Task sharing: users can share tasks with team members (#123)
- Email notifications for task assignments (#124)

### Fixed
- Duplicate tasks appearing when rapidly clicking create button (#125)

### Changed
- Task list now loads 50 items per page (was 20) for better UX (#126)
`

## 面向 agent 的文档

对 AI agent 上下文的特别考量:

- **CLAUDE.md / 规则文件** —— 记录项目约定让 agent 遵循。**注意分工:** 本 skill 不直接改 CLAUDE.md——它的结构分层见 `context-engineering`,从开发中增量沉淀教训进去见 `knowledge-harvest`。本 skill 只负责 ADR、README、内联注释、API 文档。
- **Spec 文件** —— 保持规格文档更新,让 agent 构建出正确的东西
- **ADR** —— 帮助 agent 理解过去的决策为什么这么做(避免重新决策)
- **内联的坑(gotchas)** —— 防止 agent 掉进已知陷阱

## 文字评审

技术内容核对完之后,再站在读者角度过一遍文字。措辞可以更清楚,但不能改变决策本身或它的限定条件。篇幅与写法规则见 `ref-writing-style`,这里只管"改字不改义"。

1. 先标出改写后必须保留的细节:名称、数字和单位、命令、路径、链接、条件、取舍、不确定性。对照现有代码和决策背景核实;核实不了的标出来。
2. 把套话开头、宣传式形容词、重复的总结换成读者真正需要的具体信息。不要用编造的例子或更强的保证去替换一个缺乏依据的说法。必要的技术性重复和项目既有术语保留。
3. 把改后的文档与原文及其来源对比。补回丢掉的限定语和注意事项,确认命令和代码示例仍按文档所写那样可用;遇到悬而未决的事实问题要说明,而不是把它润色掉。

## 文档漂移

文档写的时候是对的,代码往前走之后它读起来依然很权威。怀疑文档过期时,用版本控制判断,而不是看文档语气有多笃定:

`bash
code=$(git log -1 --format=%H -- src/rate-limiter.js)
doc=$(git log -1 --format=%H -- docs/rate-limiter.md)
if [ "$code" = "$doc" ]; then echo "current: changed together"
elif git merge-base --is-ancestor "$doc" "$code"; then echo "stale: code changed after the doc"
elif git merge-base --is-ancestor "$code" "$doc"; then echo "current: doc changed after the code"
else echo "can't tell"; fi
`

历史无法排序(分叉的分支、rebase、浅克隆)就是"判断不了"。照实说,绝不报成"是最新的"。

修正一份带变更日志的文档时,追加一条带日期的记录说明为什么改。绝不重写或合并更早的条目:git 留着旧文本,但日志是"为什么改"的唯一记录。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "代码是自解释的" | 代码展示是什么。它不展示为什么、拒绝了哪些替代方案、适用什么约束。 |
| "等 API 稳定了我们再写文档" | 你写文档 API 才稳定得更快。文档是对设计的第一次检验。 |
| "没人看文档" | agent 看。未来的工程师看。三个月后的你自己也看。 |
| "ADR 是额外负担" | 一份 10 分钟的 ADR,能省下半年后就同一个决策再吵两小时的架。 |
| "注释会过时" | 关于*为什么*的注释是稳定的。关于*是什么*的注释会过时——这正是你只写前者的原因。 |
| "顺手把变更日志整理一下" | git 存着旧文本,日志存着理由。重写它会毁掉理由的唯一副本,什么也保不住。 |

## 危险信号

- 架构决策没有任何书面理由
- 公共 API 没有文档或类型
- README 没有说明如何运行项目
- 用注释掉的代码代替删除
- TODO 注释已经放在那里好几周了
- 在有重大架构选择的项目里没有 ADR
- 文档在复述代码,而不是解释意图
- 变更日志被重写了,而不是追加
- 文档和对应代码的提交先后无法判定,却被说成"是最新的"

## 验证

> 写 ADR 和文档前先读 `ref-writing-style`：每节一到三句，没有内容的节直接删。

写完文档后:

- [ ] 所有重大架构决策都有对应的 ADR
- [ ] README 覆盖了快速开始、命令和架构概览
- [ ] API 函数有参数和返回类型的文档
- [ ] 已知的坑在它们重要的地方被内联记录
- [ ] 没有残留任何注释掉的代码
- [ ] 文字改写保留了来源细节、决策取舍和限定语,没有加入无依据的保证
- [ ] 变更日志是追加的,不是重写的
- [ ] 无法判定是否过期的文档被报告为"判断不了",而不是"是最新的"
（CLAUDE.md/规则文件的更新不在本 skill 范围——见 `knowledge-harvest` / `context-engineering`）
