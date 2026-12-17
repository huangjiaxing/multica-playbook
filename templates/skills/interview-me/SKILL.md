---
name: interview-me
description: |
  挖出用户真正想要的东西,而不是他们以为自己应该想要的。做法是每次只问一个问题的访谈,直到对底层意图有约 95% 的把握。当一个请求信息不足时使用("给我做个 X",却没说"给谁用"或"为什么现在"),当用户明确调用时使用("访谈我"、"拷问我"、"我们确定吗?"、"给我的想法做压力测试"),或当你发现自己在任何计划、规格、代码存在之前,正默默替模糊需求填空时使用。

  它的特色是一次只问一个问题、逐个追问,直到把需求问清楚——这点区别于一次性给出整份规格的 spec-driven-development。

  触发条件:当用户提到以下意图时激活——
  - "访谈我" / "拷问我" / "盘问我" / "狠狠地追问我" / "帮我理清我到底想要什么"
  - "一次问我一个问题" / "一次问一个问题" / "逐个问" / "把需求问清楚" / "追问我直到搞明白"
  - "我们确定吗?" / "给我的想法做压力测试" / "先别急,方向对吗?"
  - 请求很笼统("给我做个 X"、"让它更快点"),缺"给谁用/为什么/成功标准/约束"
  - 你正准备默默替一个模糊需求填空、然后就动手时
---

# Interview Me

## 概述

人们要的东西和他们真正想要的东西是两回事。他们要"一个仪表盘",是因为这是人们通常会要的东西,而不是因为仪表盘解决了他们的问题。他们说"让它更快",却没有一个要达到的数字。

发现这个鸿沟最便宜的时机,是在任何计划、规格或代码存在之前。一旦你开始构建,切换成本就是真实的,用户会把那个错的东西合理化成一个"够用"的东西。这种错配就被锁死了。

这个 skill 在鸿沟产生任何代价之前把它填上。其他 Define 阶段的 skill 假设你已经大致知道自己想要什么:`idea-refine` 从一个想法生成变体,`spec-driven-development` 把需求写下来,`doubt-driven-development` 在你起草计划后对它做压力测试。interview-me 是所有这些之前的那一步,你每次只问一个问题、并附上你的最佳猜测,直到你能在用户开口之前就预测出他会说什么。

## 何时使用

在以下情况应用这个 skill:

- 请求至少缺了以下之一:用户是**谁**、他们**为什么**想要它、**成功**是什么样子、绑定的**约束**是什么
- 请求是惯例式的而非具体的("给我做个 X"、"让它更快"),而你不靠猜就没法拆解这个惯例
- 你很想用一些自己还没摊开的假设直接开工
- 当两个都说得通的取向存在张力时(简约 vs. 灵活、成本 vs. 速度),用户没说他在优化哪个价值
- 用户明确调用:"访谈我"、"拷问我"、"开工前,我们确定吗?"、"给我的想法做压力测试"

**何时不要用:**

- 请求毫无歧义且自洽("重命名这个变量"、"修这个错别字")
- 用户已明确要求速度优先于验证
- 纯信息请求("X 是怎么工作的?"、"这段代码是做什么的?")
- 机械操作(重命名、格式化、移动文件)
- 你已经有 ≥95% 的把握;在假设自己没有之前,先重读下面的停止条件

## 加载约束

这个 skill 需要一个在线的、能响应的用户。**不要在非交互场景中调用**,比如 CI 流水线、定时运行、`/loop` 或自主循环。如果你身处其中之一、且请求信息不足,那就把这一点作为阻塞项标记给用户,而不是猜。

## 流程

### 第 1 步:提出假设,并附一个把握度数字

在问任何东西之前,用**一句话**写下你当前对用户想要什么的最佳解读,再加一个诚实的把握度数字(0–100%):

`
HYPOTHESIS: You want a way to answer "how are we doing?" in standup, and "dashboard" was the convention that came to mind.
CONFIDENCE: ~30% — missing: who it's for, what "metrics" means in context, and what success looks like
`

这个数字逼你诚实。如果你写了个高数字,却其实预测不出用户对你接下来会问的三个问题的反应,那这个数字就是错的。从你能站得住脚的把握度起步。

当把握度低于约 70% 时,在同一行附一句简短的理由——还有什么没解决或缺失。这明确告诉用户访谈需要挖出什么,也防止这个数字沦为一个含糊的信号。

### 第 2 步:每次只问一个问题,每个都附一个猜测

格式:

`
Q: <one focused question>
GUESS: <your hypothesis for the answer, with the reasoning that produced it>
`

等用户对上一个做出反应,再问下一个。

**为什么一次一个,而不是一批:**

- 如果你把假设埋在一个列表里,用户就没法对它们做出反应
- 成批会助长略读和敷衍的回答
- 第三个问题往往取决于第一个的答案;一次全问会把错误的框架锁死
- 用户认真思考的精力是有限的;一次一个问题地花它

**为什么要附猜测:**

- 用户对一个错误猜测的反应,比从零生成一个答案更快
- 它把你绑在一个你可能被明显证伪的假设上,这让你保持诚实
- 它摊开了*你的*假设,而这正是访谈要暴露的东西

这里的风险是一个礼貌的用户为了随和而附和你的猜测。缓解办法是显得你乐于被证错,并偶尔往一个你预期用户会反驳的方向猜。

### 第 3 步:听出"想要 vs. 以为该想要"

最危险的答案是用户说出一个深思熟虑的答案*听起来*该是什么样、而不是他真正想要什么。留意:

- 模式匹配最佳实践腔的答案("我想要它可扩展"、"干净的架构"),却没有具体内容
- 诉诸惯例的答案("大多数 App 那样做"、"标准做法")
- 类似"我大概应该……"、"我觉得我该……"、"好的工程实践说……"的措辞
- 把流行词当目标——当"现代"、"可扩展"、"健壮"成了答案,而不是一个具体结果

当你听到这些时,该问的问题是:

> *"如果你不用向任何人交代,你到底真正想要什么?"*

这一个问题往往比前面五个加起来做的功还多。

### 第 4 步:用用户自己的话复述意图

当你把握度高时,把你现在认为用户想要的东西写回去。写紧凑些(5–8 行),尽量用他的语言,并组织成用户能逐行确认或修正的结构:

`
Here's what I now think you want:

- Outcome:      <one line>
- User:         <one line — who benefits>
- Why now:      <one line — what changed>
- Success:      <one line — how we know it worked>
- Constraint:   <one line — the binding limit>
- Out of scope: <one line — what we're explicitly not doing>

Yes / no / refine?
`

包含 "Out of scope"(不在范围内)这一项不容商量。一半的错配来自对*不*构建什么的沉默分歧。

### 第 5 步:确认——明确的 yes,而不是"你看着办"

关卡是一个明确的 "yes"。以下**都不是** yes:

- "你看着办吧。" → 用户在委派,这意味着他自己也没有 95% 的把握。用两个具体选项、以选择的形式重新问。
- "听起来不错。" → 含糊。问:"有什么你想改的吗?"沉默不是确认。
- "行,那就开始吧。" → 常常是礼貌的退出,不是背书。同样的追问。
- 沉默之后接一句"好吧那开始吧。" → 用户是放弃了访谈,不是达成了共识。停下来问是不是漏了什么。

如果他们纠正你,把纠正吸收进去再复述。循环,直到你拿到一个明确的 yes。

### 第 6 步:终止轮与停止规则(关键)

用户以明确的 "yes" 确认意图陈述后:

1. **交付已确认的意图陈述。**
2. **给出下游路径**(可选:存到 `docs/intent/<主题>.md`、用 `spec-driven-development` skill 写需求规格、spec 之后再 `planning-and-task-breakdown` skill 拆任务)。
3. **立即结束本轮。** 本轮不调用工具、不开始下游工作,把下一步的选择权交还给用户。

### 95% 把握度停止条件

当你能对这个问题回答 yes 时,你就完成了:

> *我能预测用户对我接下来会问的三个问题的反应吗?*

如果能,你们就有了共同理解。停止访谈,产出复述。如果不能,你还没完成;问下一个问题。

这是一个可检验的测试,不是凭感觉。它还有一个下限:如果你已经走了好几轮、仍然预测不出,那是关于这个请求的信息,而不是继续硬磨的理由。停下来告诉用户:"我已经问了 X 个问题,还是预测不出你的反应。有个根本性的东西缺失了。要不要退一步?"

## 输出

这个 skill 的输出是一份**已确认的意图陈述**:第 4 步的复述,加上第 5 步的明确 yes。这就是交付物。规格、计划和任务清单都是下游的;它们消费这个 skill 产出的意图。

如果用户想让意图持久化(一个跨多次会话的项目、交接给另一个协作者),提出把它保存到 `docs/intent/[topic].md`。只有在他们确认后才保存。

## 示例

一个简短的前后对比。

**没有 `interview-me`:**

`
User:  build me a dashboard for our metrics
Agent: <starts proposing chart libraries and layouts>
`

agent 已经假设了:给谁用、什么指标、"给我们团队"是什么意思、成功是什么样。这些都没被说明。每一个假设都是一个用户日后能说"我不是这个意思"的地方。

**有 `interview-me`:**

`
User: build me a dashboard for our metrics

Agent:
HYPOTHESIS: You want a way to answer "how are we doing?" in standup, and "dashboard" came to mind because that's the conventional answer.
CONFIDENCE: ~30% — missing: who it's for, what "metrics" are, and what success looks like

Q:     When you say "how are we doing?", who's asking — you alone, the engineering team in standup, or up the chain (e.g., your manager, an exec, a board)?
GUESS: engineering team in standup, because "we" usually scopes that way and standups are where this question gets asked. If it's for execs the metrics and the framing change a lot.

User: It's actually for me. I keep losing track of which experiments are running and what their early signal looks like.

Agent:
Updated read: not a team dashboard at all. It's a personal experiment tracker. Confidence: ~60% — still missing: what "early signal" means and what done looks like.

Q:     Is the gap that you don't know which experiments exist, or that you can't see their results in one place?
GUESS: the second one. You have a list of experiments somewhere, but their results live in five different tools, and reconciling them by hand is what you're tired of.

User: First one actually. I literally don't have a list. They're spread across different docs.

Agent: <continues>
`

问了两个问题,agent 就发现真正的请求不是"一个仪表盘"。而是"一份清单"。不同的产物、不同的范围、不同的活儿。仪表盘本来会是错的。

## 与其他 skill 的交互

- **`idea-refine`**:下游。如果确认的意图是"我想要 X,但不知道怎么划定范围",交给 `idea-refine`,针对现在已明确的意图生成变体。
- **`spec-driven-development`**:下游。如果确认的意图是具体的("我想要给 Y 用户的 X,带 Z 成功标准"),交给 `spec-driven-development` 把它写下来。
- **`planning-and-task-breakdown`**:比这个 skill 下游两跳(在规格之后)。
- **`doubt-driven-development`**:时间线的另一端。interview-me 是决策前的意图挖掘;doubt-driven 是决策后的产物评审。两者都能抓住偏离,但在不同的时刻。
- **`source-driven-development`**:正交。interview-me 澄清用户想要什么;SDD 验证框架事实。它们不冲突。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "请求已经够清楚了" | 如果你现在没法用一句话写出用户想要的结果,那请求就不清楚。在下判断前先跑第 1 步。 |
| "问太多问题浪费他们的时间" | 4–6 个精准问题浪费的时间很小。构建错东西浪费的时间是巨大的,而承担这个代价的正是用户。 |
| "我边做边搞清楚" | 代码存在之后的切换成本是现在的 10 倍。实现过程中的发现就是返工。 |
| "他们说'你看着办',所以我该自己定" | "你看着办"是委派,不是决定。用两个具体选项、以选择的形式重新问。 |
| "我该给他们几个选项来挑" | 选项在用户知道自己想要什么、在取舍之间选择时才有用。他们还不知道自己想要什么。列选项是扩大搜索;提问是收窄。 |
| "如果我附上猜测,就是在引导他们" | 引导正是重点。反应比从零生成更快。风险是谄媚,不是引导;缓解办法是显得你乐于被证错。 |
| "我们聊得够多了,我懂了" | 测一下:你能预测他们对接下来三个问题的反应吗?不能,你就还没懂。 |
| "用户说 yes 了,我们完事了" | 如果这个 yes 跟在一个含糊的复述或一个开放式的"听起来不错"后面,那这个 yes 是空的。具体地复述,重新确认。 |

## 危险信号

- 一条消息里三个或更多问题:那是成批,不是访谈
- 一个不附你假设的问题:那是调查,不是投入
- 把"你看着办"当作一个终结性答案接受
- 在用户明确确认你的复述之前,产出了规格、计划或任务清单
- 用户一确认意图就调用工具或开始下游工作,而不是结束本轮
- 把问题框成"什么是最佳实践?"而不是"你到底想要什么?"
- 用户给出一个显摆水平的答案("可扩展"、"干净"、"现代"),你没探究它是不是他真正想要的就接受了
- 三轮或更多而你的把握度没有明显上升:你在问错的问题,退一步重新构框
- 一个低于约 70% 的把握度数字却不附理由:如果用户不知道缺什么,就帮不了你填补鸿沟
- 在用户确认之前就保存意图文档(文档本身就暗示了一个用户没给出的 yes)
- 在复述里跳过 "Out of scope" 一项(对非目标的沉默分歧是一半的错配)

## 验证

应用 interview-me 之后:

- [ ] 第一轮就陈述了一个明确的假设,并附把握度数字
- [ ] 每个低于约 70% 的把握度数字都附了一句理由(还有什么没解决或缺失)
- [ ] 问题是一次一个问的,每个都附了 agent 的猜测
- [ ] 当用户给出显摆水平或诉诸惯例的答案时,至少跑了一次"如果你不用向任何人交代,你到底想要什么?"的追问
- [ ] 一份具体的复述(Outcome / User / Why now / Success / Constraint / Out of scope)被写回给了用户
- [ ] 用户以明确的 yes 确认了复述(不是"你看着办",不是"听起来不错",不是沉默)
- [ ] 在停止点上,agent 能预测出它接下来会问的三个问题的反应
- [ ] 收到明确确认后立即结束本轮,没有调用工具或开始下游工作
- [ ] 任何向下游 skill(`idea-refine`、`spec-driven-development`)的交接,都是以已确认的意图来表述的,而不是最初信息不足的请求
