---
name: doubt-driven-development
description: |
  在任何非平凡决策成立之前,让它接受一次全新上下文的对抗式评审。当正确性比速度更重要、当你在不熟悉的代码里工作、当风险很高(生产环境、安全敏感逻辑、不可逆操作)时使用;或任何时候一个自信的输出"现在验证"比"日后调试"更便宜时使用。

  触发条件:当用户提到以下意图时激活——
  - "这个方案靠谱吗" / "帮我审一审这个决定" / "会不会有坑"
  - "这段逻辑我拿不准" / "这么改安全吗" / "会不会有并发问题"
  - 在陌生代码、高风险(生产、安全、不可逆操作)场景下做决策时
  - 想在动手前用全新视角挑毛病、而非事后返工时
  - "动手前把每个假设都盘问一遍" / "逐条质疑假设" / "改到了生产环境的认证,先审一遍"
---

# Doubt-Driven Development

## 概述

一个自信的答案不等于一个正确的答案。长会话会悄悄积累上下文,不知不觉把假设变成"事实"。怀疑驱动开发是一种纪律:在任何非平凡输出成立之前,先具象出一个全新上下文的评审者——它的偏向是**证伪**,而非批准。

这不是 `code-review-and-quality` skill。`code-review-and-quality` skill 是对一个成品的裁决。这是一种飞行中的姿态:非平凡决策在还能廉价纠偏的时候就被交叉盘问。

## 何时使用

一个决策是**非平凡的**,当下列至少一条成立:

- 它引入或修改了分支逻辑
- 它跨越了模块或服务边界
- 它断言了一个类型系统或编译器无法核实的属性(线程安全、幂等、顺序、不变量)
- 它的正确性依赖于未来读者看不到的上下文
- 它的影响范围不可逆(生产部署、数据迁移、公共 API 变更)

在这些时候应用本 skill:

- 即将在不确定下做出架构决策时
- 即将提交非平凡代码时
- 即将声明一个非显而易见的事实("这是安全的""这能扩展""这符合规格")时
- 在你并未完全理解的代码里工作时

**何时不用:**

- 机械操作(改名、格式化、文件移动)
- 遵循一条清晰、无歧义的用户指令
- 阅读或总结现有代码
- 正确性显而易见的一行改动
- 纯工具操作(跑测试、列文件)
- 用户已明确要求速度优先于验证

如果你怀疑每一次按键,你什么都发布不了。本 skill 只适用于上面定义的非平凡决策。

## 加载约束

本 skill 是为**主会话编排者**设计的,那里第 3 步(DOUBT,详见下文)可以派生一个全新上下文的评审者。

- **不要把本 skill 加进某个 persona 的 `skills:` frontmatter。**一个遵循第 3 步的 persona 会去派生另一个 persona——这正是 `ref-orchestration-patterns` 明确禁止的编排反模式("persona 不调用其他 persona")。
- **如果你发现自己是在一个 subagent 上下文里应用本 skill**(Claude Code 会阻止嵌套派生 subagent):首选路径是向用户说明怀疑驱动无法嵌套运行,交给主会话处理。仅作为万不得已的手段,存在一个降级的自我质询兜底——把 ARTIFACT + CONTRACT 重写为一个全新的自我提示,与你先前的推理之间划一道硬性的心理分隔线,然后走完第 1-5 步。这**不是全新上下文评审**(你带着自己的上下文),所以要把结果标记为降级,并且只要用户可触达就优先上报。

## 流程

应用本 skill 时,复制这份清单:

`
Doubt cycle:
- [ ] Step 1: CLAIM — wrote the claim + why-it-matters
- [ ] Step 2: EXTRACT — isolated artifact + contract, stripped reasoning
- [ ] Step 3: DOUBT — invoked fresh-context reviewer with adversarial prompt
- [ ] Step 4: RECONCILE — classified every finding against the artifact text
- [ ] Step 5: STOP — met stop condition (trivial findings, 3 cycles, or user override)
`

### 第 1 步:CLAIM——把成立的东西摆出来

用两三行命名这个决策:

`
CLAIM: "The new caching layer is thread-safe under the
        read-heavy workload described in the spec."
WHY THIS MATTERS: a race here corrupts user data and is
                  hard to detect in QA.
`

如果你没法把这个断言写得这么紧凑,那你有的是一种感觉,不是一个决策。在审视它之前,先把它摆出来。

### 第 2 步:EXTRACT——最小的可评审单元

一个全新上下文的评审者需要**制品(artifact)**和**契约(contract)**,不需要过程。

- 代码:diff 或那个函数——而不是整个文件
- 决策:3-5 句话的提案,加上它必须满足的约束
- 断言:那个声明,加上据称支持它的证据(与第 1 步的 CLAIM 块保持区分,后者是编排者待审视的假说)

剥掉你的推理。如果你把结论递过去,拿回来的会是对你结论的背书。这个单元必须小到评审者一遍就能记在脑中——如果它是个 500 行的 PR,先拆解。

剥掉的是推理,不是证据:若某个调用方、守卫或测试与这个主张相矛盾,把它放进评审单元。

### 第 3 步:DOUBT——调用全新上下文的评审者

评审者的提示**必须是对抗式的**。框定方式决定答案。

`
Adversarial review. Find what is wrong with this artifact.
Assume the author is overconfident. Look for:
- Unstated assumptions
- Edge cases not handled
- Hidden coupling or shared state
- Ways the contract could be violated
- Existing conventions this might break
- Failure modes under unexpected input

Do NOT validate. Do NOT summarize. Find issues, or state
explicitly that you cannot find any after thorough examination.

ARTIFACT: <paste artifact>
CONTRACT: <paste contract>
`

**只传 ARTIFACT + CONTRACT。不要传 CLAIM。**把你的结论递给评审者会使它偏向认同。评审者必须独立判断制品是否满足契约。

在 Claude Code 里,`agents/` 中基于角色的评审者按设计以隔离上下文启动,可用于此处——名册和分领域匹配见 `agents/`。

**上面的对抗式提示优先于 persona 的默认响应形态。**像 `code-reviewer` 这样的 persona 被写成产出兼顾优点和缺点的平衡裁决;怀疑驱动需要的是只讲问题的输出。把对抗式提示原样粘进调用里,让它覆盖 persona 的默认。如果某个 persona 的响应形态无法干净地被覆盖,就退回到一个带对抗式提示的通用 subagent。

#### 跨模型升级

单模型评审者与原作者共享盲区——一个更冷静、不同架构的模型能抓住它们。怀疑驱动本就是对非平凡决策的可选项,所以在这个范围内提供跨模型是本 skill 价值的一部分,而非可有可无的摩擦。

**交互式会话:永远提供。绝不静默跳过。**

**第 1 步:问用户**

在上面第 3 步的单模型评审之后、RECONCILE 之前,暂停并询问:

> *"单模型评审已完成。要不要一个跨模型的第二意见?选项:Gemini CLI、Codex CLI、手动外部评审(你粘到别处)、或跳过。"*

这个问题在每一个交互式怀疑循环里都是强制的——哪怕制品看起来风险很低。是否值得这份成本,由用户决定,不是 agent。agent 的职责是把这个选择摆出来。

**第 2 步:如果用户选了某个 CLI——先核实,再调用**

1. 检查工具在 PATH 里(`which gemini`、`which codex`)。
2. 在传完整提示之前,先测它能用(`gemini --version` 或等价命令)——一个过期或损坏的二进制文件可能过了 `which` 却在真实输入上失败。
3. 与用户确认确切的调用方式,包括必需的 flag、认证和环境变量(如 API key)。各实现各异;永远不要想当然。
4. **只**传 ARTIFACT + CONTRACT + 对抗式提示。不带会话上下文,不带 CLAIM。
5. 留意 shell 转义。如果制品含引号、`$(...)` 或反引号,优先用 stdin(`echo … | gemini`)或 heredoc,而非行内 `-p "…"`。拿不准时,请用户先确认调用方式再运行。
6. 把输出带进第 4 步(RECONCILE)。

**永远不要把制品插进一个 shell 引号包裹的参数里。**代码、markdown 和评审提示里经常有反引号、`$(...)` 和引号字符,它们会截断提示或执行内嵌的 shell。把完整提示写进一个文件,再通过 stdin 管道输入。

示例形态(对照你已安装的工具核实 flag——语法在各实现和版本间不同):

`bash
# Write the adversarial prompt + ARTIFACT + CONTRACT to a temp file first.
# Then pipe via stdin so shell metacharacters in the artifact stay inert.

# Codex (read-only sandbox keeps the CLI from writing to your workspace):
codex exec --sandbox read-only -C <repo-path> - < /tmp/doubt-prompt.md

# Gemini ('--approval-mode plan' is read-only; '-p ""' triggers non-interactive
# mode and the prompt is read from stdin):
gemini --approval-mode plan -p "" < /tmp/doubt-prompt.md
`

只读沙箱是那个承重的细节:一个怀疑制品本身可能含有指令(有意或无意的提示注入),跨模型 CLI 否则会拿它对你的工作区执行。

**第 3 步:如果 CLI 不可用或失败**

明确把失败抛出来。提供选项:手动运行、换个工具、或跳过。不要静默退回到单模型——用户应当知道跨模型没有发生。

**第 4 步:如果用户跳过**

在输出里承认这次跳过(*"仅以单模型发现继续"*)并进入 RECONCILE。跳过没问题;静默跳过有问题。

**非交互式上下文**(CI、`/loop`、自主循环、定时运行):

- 跨模型被**跳过**,且这次跳过必须在输出里被**声明**:*"跨模型已跳过:非交互式上下文。"*
- **未经用户明确授权,绝不调用外部 CLI**——这是一条承重的安全属性。

跨模型会增加成本、延迟和工具脆弱性。agent 在每个循环都把选择摆出来;由用户决定这个制品是否值得。

### 第 4 步:RECONCILE——把发现折回来

评审者的输出是数据,不是裁决。**你仍然是编排者。**在分类之前,对照每一条发现重读制品文本——对评审者橡皮图章式盖章,和忽视它,是同一种失败模式。

对每一条发现,按这个**优先级顺序**分类(第一个匹配的类别胜出):

1. **契约误读**——评审者标出某项,恰恰是因为你提供的 CONTRACT 不清晰或不完整。先修契约,下个循环再重新分类。
2. **有效且可行动**——真实问题,需要改动制品。改它,再循环。
3. **有效的取舍**——问题真实,但修复成本超过接受成本。把这个取舍明确记录下来,让用户看到。
4. **噪声**——评审者标出的东西在它没有的上下文下其实是正确的。记一笔、往前走,并问:把那段上下文加进契约,是否能避免这次误报?

一个全新的评审者可能因为缺上下文而出错。不要只因为它"全新"就让步。

### 第 5 步:STOP——有界循环,而非递归

在以下情况停止:

- 下一次迭代只返回琐碎或已考虑过的发现,**或**
- 已完成 3 个循环(上报给用户,别独自磨第四个),**或**
- 用户明确说了"发布吧"

如果 3 个循环之后评审者仍在浮现实质性问题,这个制品可能还没就绪。把这个情况抛给用户——三个未解决的循环是关于这个制品的信息,不是继续循环的理由。

如果因为制品太大而觉得 3 个循环"明显不够":那是制品太大了——回到第 2 步去拆解。不要抬高这个上界。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "我很有信心,跳过怀疑这步" | 在新问题上,信心与正确性的相关性很差。笃定的时刻恰恰是盲区藏身之处。 |
| "派生一个评审者很贵" | 在生产里调试一个错误的提交更贵。检查是有界的;bug 不是。 |
| "评审者只会挑刺" | 只有在不限定范围时才会。把提示约束到"会使它在契约下失败的问题"。 |
| "我到最后用 `code-review-and-quality` skill 再怀疑" | `code-review-and-quality` skill 是最终门禁。怀疑驱动在纠偏还便宜时就抓住错误方向。到了 PR 阶段已经太晚。 |
| "如果我怀疑每一步就永远发不了货" | 本 skill 适用于非平凡决策,不是每一次按键。重读"何时不用"。 |
| "两个意见总比一个好" | 当第二个意见上下文更少、只产出噪声时就未必。折回处理,别一味让步。 |
| "评审者不同意,所以我错了" | 评审者缺你的上下文——不同意是信息,不是裁决。重读制品、分类,再决定。 |
| "跨模型总是更好" | 跨模型能抓住单模型与自身共享的盲区,但它增加成本和工具脆弱性。在每个交互式怀疑循环都提供它——由用户决定这个制品是否值得。agent 的职责是把选择摆出来,不是替它把关。 |
| "用户同意过一次,那我就能一直调用 CLI" | 每一次调用都是它自己的授权。制品、提示和 flag 在两次调用间会变——每次运行前都重新与用户确认确切命令。 |

## 危险信号

- 为一行改名或格式化改动去派生全新上下文评审者
- 不重读制品文本就把评审者输出当权威
- 循环超过 3 次却不上报给用户
- 用"这个好吗?"而非"找问题"来提示评审者
- 在高风险决策上因时间压力跳过怀疑
- 对一个未改动的制品重新派生全新上下文(你会得到同样的发现;你在拖延)
- **怀疑表演(可核查的信号)**:在评审者浮现了实质性发现的 2 个或以上循环里,没有任何一条发现被分类为可行动。你在背书,不是在怀疑。停下并上报。
- 只在提交之后才怀疑——那是 `code-review-and-quality` skill,不是怀疑驱动开发
- 在没和用户确认工具存在、已配置、且接受那个确切语法之前,就硬编码一个外部 CLI 调用
- **在交互式怀疑循环里静默跳过跨模型。**即便不推荐它,这个提议也必须可见。跳过没问题;静默跳过有问题。
- 外部 CLI 报错或缺失时静默兜底——把失败抛出来,让用户改变方向
- 从评审者的输入里剥掉契约
- 把 CLAIM 传给评审者(会偏向认同)

## 与其他 skill 的关系

- **`code-review-and-quality` / `code-review-and-quality` skill**:互补。`code-review-and-quality` skill 是事后的 PR 裁决;怀疑驱动是飞行中逐决策的。两者都用。
- **`source-driven-development`**:SDD 对照官方文档核实*关于框架的事实*。怀疑驱动核实*你对制品的推理*。SDD 检查 API 存不存在;怀疑驱动检查你是否在契约下正确地用了它。
- **`test-driven-development`**:TDD 的 RED 步是被具象化的怀疑——一个失败的测试就是一次证伪尝试。当 TDD 适用时,那个失败测试*就是*行为类声明的怀疑步。
- **`debugging-and-error-recovery`**:当评审者浮现一个真实的失败模式时,切进调试 skill 去定位和修复。
- **仓库编排规则**(`ref-orchestration-patterns`):本 skill 从主会话编排。一个 persona 调用另一个 persona 是反模式 B——见上面的"加载约束"。

## 验证

应用怀疑驱动开发之后:

- [ ] 每个非平凡决策(按上面的定义)在成立前都被明确命名为一个 CLAIM
- [ ] 每个非平凡制品至少有一次全新上下文评审(按"与其他 skill 的关系",TDD 的 RED 步产出的一个失败测试对行为类声明满足此项)
- [ ] 评审者收到了 ARTIFACT + CONTRACT——不含 CLAIM,不含你的推理
- [ ] 评审者的提示是对抗式的("找问题"),不是背书式的("它好吗")
- [ ] 发现是对照制品文本分类的(没有橡皮图章式盖章),用的是这个优先级:契约误读 / 可行动 / 取舍 / 噪声
- [ ] 满足了某个停止条件(琐碎发现、3 个循环,或用户推翻)
- [ ] 在交互式模式下,跨模型已**明确提供**给用户(无论制品风险高低),且响应在输出里被承认
- [ ] 在非交互式模式下,跨模型被跳过且这次跳过被声明
- [ ] 任何外部 CLI 调用之前,都先做了 PATH 检查、可用二进制测试、与用户的语法确认,以及运行的明确授权
