---
name: ref-orchestration-patterns
description: |
  共享规范：orchestration-patterns。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-orchestration-patterns` skill 引用。

# 编排模式(Orchestration Patterns)

本仓库认可的 agent 编排模式参考目录,以及应避免的反模式。在新增一个协调多个 persona 的 slash 命令之前,或在引入一个"包装"已有 persona 的新 persona 之前,先读这份文档。

支配性规则:**用户(或 slash 命令)才是编排者。persona 不调用其他 persona。** skill 是 persona 工作流内部的强制环节。

---

## 认可的模式

### 1. 直接调用(无编排)

单个 persona、单一视角、单份产物。默认且最省的选项。

`
user → code-reviewer → report → user
`

**何时用:** 工作是对单份产物的单一视角,且你能用一句话描述它。

**示例:**
- "评审这个 PR" → `code-reviewer`
- "找出 `auth.ts` 里的安全问题" → `security-auditor`
- "结账流程缺哪些测试?" → `test-engineer`

**成本:** 一次往返。你应始终拿它作为编排模式的对照基线。

---

### 2. 单 persona slash 命令

用项目的 skill 包装一个 persona 的 slash 命令。省得用户每次都重新解释工作流。

`
code-review-and-quality → code-reviewer (with code-review-and-quality skill) → report
`

**何时用:** 同样的单 persona 调用,带着同样的配置,反复发生。

**本仓库中的示例:** `code-review-and-quality` skill、`test-driven-development` skill、`code-simplification` skill。

**成本:** 与直接调用相同。slash 命令只是一条存好的提示。

**反信号:** 如果 slash 命令的主体大部分是"决定该调哪个 persona",删掉它,让用户直接调 persona。

---

### 3. 并行分发 + 合并(fan-out with merge)

多个 persona 并发处理同一输入,各自产出独立报告。一个合并步骤(在主 agent 的上下文里)把它们综合成单一决策。

`
                       ┌─→ code-reviewer    ─┐
多专家评审 → fan out ───┼─→ security-auditor ─┤→ merge → go/no-go + rollback
                       └─→ test-engineer    ─┘
`

**何时用:**
- 子任务确实相互独立(无共享可变状态、无顺序依赖)
- 每个子 agent 都受益于自己的上下文窗口
- 合并步骤小到能留在主上下文里
- 墙钟延迟(wall-clock latency)很重要

**本仓库中的示例:** `code-review-and-quality` skill 通过后,手动在同一轮次内并行调用 `code-reviewer`、`security-auditor`、`test-engineer` 三个 persona 做多角度评审,再合并成一个发布结论。

**成本:** N 个并行子 agent 上下文 + 一次合并轮次。高于直接调用,但墙钟更快,且因为每个子 agent 都专注于其单一视角,产出的报告更好。

**采用此模式前的校验清单:**
- [ ] 我能否同时跑所有子 agent 而不出现顺序问题?
- [ ] 每个 persona 是否产出*不同种类*的发现,而不只是从不同角度重复同一发现?
- [ ] 合并步骤能否装进主 agent 的剩余上下文?
- [ ] 用户的等待时间是否长到让并行真的能被察觉?

只要有一个答案是"否",就退回到直接调用或单 persona 命令。

---

### 4. 由用户驱动的顺序流水线(sequential pipeline)

用户按既定顺序运行 slash 命令,在它们之间携带上下文(或提交历史)。没有编排者 agent——用户就是编排者。

`
user runs:  spec-driven-development  →  planning-and-task-breakdown  →  incremental-implementation  →  code-review-and-quality  →  knowledge-harvest  →  requirement-archive
`

**何时用:** 工作流存在依赖(每一步都需要上一步的输出),且步骤之间的人类判断能带来价值。

**本仓库中的示例:** 整个 DEFINE → PLAN → BUILD → REVIEW → HARVEST → ARCHIVE 生命周期。

**成本:** 每步一个子 agent 上下文。对编排层而言是免费的,因为没有编排者 agent。

**为何不自动化:** 一个 LLM"生命周期编排者"会(a)因为要为交接而做总结,在步骤之间丢失细微之处;(b)跳过那些能及早发现方向错误的人类检查点;(c)因为多出的转述轮次而使 token 成本翻倍。

---

### 5. 研究隔离(上下文保护)

当某个任务需要阅读大量不该污染主上下文的材料时,派生一个只返回摘要的研究子 agent。

`
main agent → research sub-agent (reads 50 files) → digest → main agent continues
`

**何时用:**
- 主会话需要保持专注于下游任务
- 调查结果远小于它消耗的输入
- 决策质量受益于主 agent 事后还有空间思考

**示例:** "找出这个已废弃 API 在整个 monorepo 里的每一处调用点","总结这 30 份 ADR 关于缓存的说法"。

**成本:** 一个隔离的子 agent 上下文。任何时候只要替代方案是把成百上千个文件塞进主上下文,它就值得。

**在 Claude Code 上,使用内置的 `Explore` 子 agent**,而不是自定义一个研究 persona。`Explore` 跑在 Haiku 上,被禁用写/编辑工具,专为此模式而生。仅在 `Explore` 不合适时(如你需要模型无法推断出的领域专属系统提示)才自定义研究子 agent。

---

## Claude Code 兼容性

本目录与 harness 无关,但大多数读者会在 Claude Code 上运行它。下面说明每个模式如何映射到 Claude Code 的原语——以及平台在哪些地方替我们强制执行规则。

### persona 放在哪里

插件子 agent 放在插件根目录的 `agents/` 下。本仓库是一个插件(`.claude-plugin/plugin.json`),因此启用插件时 `agents/code-reviewer.md`、`agents/security-auditor.md` 和 `agents/test-engineer.md` 会被自动发现。无需配置路径。

### 子 agent(Subagents) vs. Agent Teams

Claude Code 有两种并行原语。模式 3(并行分发 + 合并)映射到 **subagents**。如果你需要能相互对话的队友,改用 **Agent Teams**。

| | Subagents | Agent Teams |
|--|-----------|-------------|
| 协调方式 | 主 agent 分发,子 agent 只回报 | 队友相互发消息、共享任务列表 |
| 上下文 | 每个 subagent 有自己的上下文窗口 | 每个队友有自己的上下文窗口 |
| 何时用 | 产出报告的独立任务 | 需要讨论的协作工作 |
| 状态 | 稳定 | 实验性——需要 `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` |
| 成本 | 更低 | 更高——每个队友都是一个独立的 Claude 实例 |

**本仓库中的 persona 在两种模式下都能工作。** 当作为 subagent 派生时(例如发布前的多专家评审扇出),它们向主会话回报发现。当作为队友派生时(`Spawn a teammate using the security-auditor agent type…`),它们可以直接质疑彼此的发现。persona 定义是一样的;只有派生的上下文不同。

一个细微之处:persona 中的 `skills` 和 `mcpServers` frontmatter 字段在它作为 subagent 运行时会被遵守,但**在它作为队友运行时会被忽略**——队友从你的项目和用户设置加载 skill 和 MCP 服务,与常规会话一样。如果某个 persona 依赖特定 skill 或 MCP 服务被加载,请在会话层面配置它,使其在两种模式下都可用。

### 平台强制执行的规则

本目录中有两条规则不只是约定——Claude Code 会强制执行它们:

- **"子 agent 不能派生其他子 agent"**(逐字引自文档)。反模式 B(persona 调用 persona)和反模式 D(深层 persona 树)在 Claude Code 上从构造上就不可能存在。
- **"不允许嵌套团队"**——队友不能派生自己的团队。同样的反模式在团队层面被阻止。

这意味着你可以采用本目录中的模式,而不必担心贡献者会不小心搭出这些反模式。它们只会加载失败。

### 值得了解的内置子 agent

在自定义子 agent 之前,先看看下面某一个是否已覆盖该角色:

| 内置 | 用途 |
|----------|---------|
| `Explore` | 只读的代码库搜索与分析。用于模式 5(研究隔离)。 |
| `Plan` | plan 模式期间的只读研究。 |
| `general-purpose` | 需要既探索又修改的多步骤任务。 |

不要重新定义这些。把你的专家 persona(code-reviewer、security-auditor、test-engineer)叠加在它们之上。

### 插件 agent 的 frontmatter 限制

插件子 agent **不**支持 `hooks`、`mcpServers` 或 `permissionMode` frontmatter 字段——这些会被静默忽略。如果未来某个 persona 需要其中任何一个,用户必须改为把该文件复制到 `编码 agent 的 agents 目录` 或 。

在插件 agent 中确实生效的字段有:`name`、`description`、`tools`、`disallowedTools`、`model`、`maxTurns`、`skills`、`memory`、`background`、`effort`、`isolation`、`color`、`initialPrompt`。如果你想优化成本,可以按 persona 使用 `model`(例如 `test-engineer` 覆盖率扫描用 Haiku,`code-reviewer` 用 Sonnet,`security-auditor` 用 Opus)。

### 并行派生多个子 agent

在 Claude Code 中,并行分发(模式 3)需要**在单个 assistant 轮次内发出多个 Agent 工具调用**。分散在多个连续轮次会使执行串行化。发布前的多专家评审扇出正是这么做的。任何新的编排命令都应照做。

---

## 实战示例:用 Agent Teams 做竞争假设调试

这个示例展示了何时应该动用 **Agent Teams**,而不是并行评审扇出的 subagent 分发。这两种模式远看很像——都派生同样的三个 persona——但价值来自不同的地方。

### 场景

> *结账偶尔会在完成前挂起约 30 秒。大约每 50 次会话发生一次。日志里没有报错。上周发版之后开始出现。*

可能的根因(相互排斥,都符合症状):

1. 新的支付确认流程中存在竞态条件
2. 某个鉴权检查偶尔会落到一个缓慢的同步网络调用上
3. 某个查询缺少索引,随购物车大小线性变差
4. 某个不稳定的第三方 API,SDK 在超时前静默重试

单个 agent 会挑第一个看似合理的理论就停止调查。并行评审扇出式的 subagent 分发会让每个 persona 独立回报——但它们的报告永远不会相遇,因此无法排除错误的理论。

这正是 Agent Teams 文档所描述的情形:*"当多个独立调查者主动地试图推翻彼此时,存活下来的理论更有可能是真正的根因。"*

### 为何这*不是*并行评审扇出的活

| | 并行评审扇出(subagents) | Agent Teams |
|--|--------------------|-------------|
| 子 agent 看到 | 同一份 diff,不同视角 | 一个共享任务列表、彼此的消息 |
| 输出 | 三份独立报告 → 一次合并 | 对抗式辩论 → 共识根因 |
| 适用时机 | 你想对一个已知产物下结论 | 你想在多个假设中*找出*那个产物 |

并行评审扇出是下结论;Agent Teams 是做调查。

### 搭建(一次性,按环境)

Agent Teams 是实验性的。在 `编码 agent 的设置文件` 中:

`json
{
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  }
}
`

需要 Claude Code v2.1.32 或更高版本。本仓库中的 persona 会被自动识别——无需手写团队配置文件。

### 触发提示词

用自然语言输入到 lead 会话中:

`
Users report checkout hangs for ~30 seconds intermittently after last
week's release. No errors in logs.

Create an agent team to debug this with competing hypotheses. Spawn
three teammates using the existing agent types:

  - code-reviewer  — investigate race conditions and blocking calls
                     in the checkout code path
  - security-auditor — investigate auth checks, session handling,
                       and any synchronous network calls added recently
  - test-engineer  — propose tests that would distinguish between the
                     hypotheses and check coverage gaps in checkout

Have them message each other directly to challenge each other's
theories. Update findings as consensus emerges. Only converge when
two teammates agree they can disprove the others'.
`

lead 会引用已有的 persona 名字派生三个队友。persona 主体会被**追加**到每个队友的系统提示中作为附加指令(叠加在 lead 安装的团队协调指令之上);上面的触发提示词成为它们的任务。

### 会发生什么

1. 每个队友在自己的上下文窗口中运行,从各自视角探索代码库。
2. 队友用 `message` 直接把发现发给彼此。lead 无需转发。
3. 共享任务列表显示谁在调查什么——随时可通过 `Ctrl+T`(进程内模式)或 tmux 分屏(分屏模式)查看。
4. 当 `code-reviewer` 发现一处本应顺序执行的 `Promise.all` 时,它给 `security-auditor` 发消息确认鉴权调用是否是竞态的一部分。`security-auditor` 检查后回复——要么确认竞态就是真正的问题,要么给出反证。
5. `test-engineer` 为当前占优的理论提出一个聚焦的集成测试,团队在宣布达成共识前用它来验证。
6. lead 综合收敛后的发现并呈现给你。

你可以通过 `Shift+Down` 循环切换并输入,在任意队友处打断——这对把走错路的调查者拉回来很有用。

### 何时清理

当调查落定到某个根因时,告诉 lead:

`
Clean up the team
`

始终通过 lead 清理,而不是通过某个队友(据文档:队友不具备用于清理的完整团队上下文)。

### 成本预期

三个 Sonnet 队友运行约 10-15 分钟的调查,其成本明显高于同样三个 persona 作为 subagent 并行派生。其理由是*结论质量*——对于修错代价高昂的生产调试,多出的 token 是划算的。而对于常规 PR 评审,坚持用并行评审扇出的 subagent 分发。

### 此场景中的反模式

**不要**把这个重建成一个分发 subagent 的 `/debug` slash 命令。subagent 无法相互发消息——你会失去使该模式奏效的对抗式辩论。如果某个工作流反复出现,把上面的触发提示词记录为一个代码片段,而不是把它包进一个误用 subagent 的 slash 命令里。

### 何时*不要*用 Agent Teams

- 面向生产、对已知 diff 下结论 → 并行评审扇出(subagents)。
- 对单份产物的单一专家视角 → 直接调用 persona。
- 顺序生命周期(spec → plan → build)→ 由用户驱动的 slash 命令(模式 4)。
- 阅读量大、摘要小的研究 → 内置 `Explore` 子 agent。

只有当队友**需要**相互质疑才能得出正确答案时,才动用 Agent Teams。

---

## 反模式

### A. 路由 persona("元编排者")

一个职责是决定该调用哪个其他 persona 的 persona。

`
/work → router-persona → "this needs a review" → code-reviewer → router (paraphrases) → user
`

**为何失败:**
- 纯路由层,无领域价值
- 增加两次转述跳转 → 信息损失 + 约 2 倍 token 成本
- 用户本就知道他们想要评审;他们本可以直接调 `code-review-and-quality` skill
- 重复了 slash 命令和 `AGENTS.md` 中意图映射已经做的工作

**应改为:** 新增或改进 slash 命令。在 `AGENTS.md` 中记录意图 → 命令的映射。

---

### B. 调用另一个 persona 的 persona

一个 `code-reviewer` 在看到鉴权代码时内部调用 `security-auditor`。

**为何失败:**
- persona 被设计为产出单一视角;把它们串起来违背了这一点
- 调用方 persona 传递的总结丢失了被调用 persona 所需的上下文
- 失败模式成倍增加(哪个 persona 的输出格式胜出?谁的规则适用?)
- 对用户隐藏了成本

**应改为:** 让调用方 persona 在其报告中*建议*一次后续审计。由用户或 slash 命令来运行第二轮。

---

### C. 做转述的顺序编排者

一个代替用户去调用 `spec-driven-development` skill、然后 `planning-and-task-breakdown` skill、然后 `incremental-implementation` skill 等的 agent。

**为何失败:**
- 丢失那些能发现方向错误的人类检查点
- 每次交接都要总结上下文——在长流水线上累积漂移
- 使 token 成本翻倍:每步都有编排者轮次 + 子 agent 轮次
- 恰恰在最需要判断的节点上剥夺了用户的能动性

**应改为:** 让用户保持为编排者。在 `README.md` 中记录推荐的顺序,让用户自己调用。

---

### D. 深层 persona 树

一个并行评审命令调用一个 `pre-review-coordinator`,后者又调用一个 `quality-coordinator`,后者再调用 `code-reviewer`。

**为何失败:**
- 每一层都增加延迟和 token,却无决策价值
- 调试变成多层级的排查
- 叶子 persona 经过多次总结步骤丢失上下文

**应改为:** 把编排深度保持在最多 1 层(slash 命令 → persona)。合并发生在主 agent 中。

---

## 决策流程

在考虑一个新的编排工作流时,走一遍这个流程:

`
Is the work one perspective on one artifact?
├── Yes → Direct invocation. Stop.
└── No  → Will the same composition repeat?
         ├── No  → Direct invocation, ad hoc. Stop.
         └── Yes → Are sub-tasks independent?
                  ├── No  → Sequential slash commands run by user (Pattern 4).
                  └── Yes → Parallel fan-out with merge (Pattern 3).
                           Validate against the checklist above.
                           If any check fails → fall back to single-persona command (Pattern 2).
`

---

## 何时向本目录新增一个模式

仅在满足以下条件后才新增一个条目:

1. 你已在真实工作中至少用过该模式两次
2. 你能指出本仓库中一个具体的产物来演示它
3. 你能解释为何现有模式行不通
4. 你能描述它的反模式影子(人们会错误地转而搭出什么)

过早的目录条目会变成无人遵循的理想化文档。
