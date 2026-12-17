---
name: code-simplification
description: |
  为了清晰而简化代码。当你想在不改变行为的前提下重构代码以提升清晰度时使用。当代码能跑但比它本该有的样子更难读、更难维护、更难扩展时使用。当评审那些积累了不必要复杂度的代码时使用。当被要求简化、清理一个已经能跑的函数或模块、或减少它的嵌套时使用——即便代码直接贴在对话里、别的都不用改。

  触发条件:当用户提到以下意图时激活——
  - "简化一下这段代码" / "这段代码太复杂了" / "帮我重构得清爽点"
  - "这段逻辑太绕了" / "看不懂这个函数在干嘛"
  - 功能已经跑通、测试通过,但实现看起来比需要的更臃肿时
  - 评审代码时发现命名不清、嵌套过深、函数过长时
  - 贴了一段能跑的代码说"把嵌套拍平" / "清理一下这个函数"
---

# Code Simplification

> 灵感来自 [Claude Code Simplifier plugin](https://github.com/anthropics/claude-plugins-official/blob/main/plugins/code-simplifier/agents/code-simplifier.md)。这里改编为一个与模型无关、以流程驱动的 skill,适用于任何 AI 编码 agent。

## 概述

在完整保留行为的前提下降低复杂度来简化代码。目标不是更少的行数,而是让代码更容易读、理解、修改和调试。每一次简化都必须通过一个简单的检验:"一个新加入团队的成员,能比看原版更快理解这个版本吗?"

## 何时使用

- 功能已经跑通、测试通过,但实现感觉比需要的更重时
- 代码评审中被指出可读性或复杂度问题时
- 遇到深层嵌套逻辑、超长函数或含糊命名时
- 重构在时间压力下写出的代码时
- 整合散落在多个文件里的相关逻辑时
- 合并了引入重复或不一致的改动之后

**何时不用:**

- 代码已经干净可读——不要为了简化而简化
- 你还没弄懂代码在做什么——先理解再简化
- 代码是性能关键路径,而"更简单"的版本会明显更慢
- 你马上要整个重写这个模块——简化一段马上要丢弃的代码是浪费精力

## 五条原则

### 1. 完整保留行为

不要改变代码做什么,只改变它如何表达。所有输入、输出、副作用、错误行为和边界情况都必须保持一致。如果你不确定某次简化是否保留了行为,就不要做。

`
每次改动前都问自己:
→ 对每一种输入,它是否都产生相同的输出?
→ 它是否保持了相同的错误行为?
→ 它是否保留了相同的副作用和顺序?
→ 所有现有测试是否都不用修改就能通过?
`

### 2. 遵循项目约定

简化意味着让代码与代码库更一致,而不是强加外部偏好。简化之前:

`
1. 阅读 CLAUDE.md / 项目约定
2. 研究相邻代码如何处理类似模式
3. 在这些方面对齐项目风格:
   - import 顺序和模块系统
   - 函数声明风格
   - 命名约定
   - 错误处理模式
   - 类型注解深度
`

破坏项目一致性的简化不是简化——那是无谓的搅动。

### 3. 清晰优先于取巧

当紧凑的写法需要停下来在脑子里解析时,显式的代码好过紧凑的代码。

`typescript
// UNCLEAR: Dense ternary chain
const label = isNew ? 'New' : isUpdated ? 'Updated' : isArchived ? 'Archived' : 'Active';

// CLEAR: Readable mapping
function getStatusLabel(item: Item): string {
  if (item.isNew) return 'New';
  if (item.isUpdated) return 'Updated';
  if (item.isArchived) return 'Archived';
  return 'Active';
}
typescript
// UNCLEAR: Chained reduces with inline logic
const result = items.reduce((acc, item) => ({
  ...acc,
  [item.id]: { ...acc[item.id], count: (acc[item.id]?.count ?? 0) + 1 }
}), {});

// CLEAR: Named intermediate step
const countById = new Map<string, number>;
for (const item of items) {
  countById.set(item.id, (countById.get(item.id) ?? 0) + 1);
}
`

### 4. 保持平衡

简化有一种失败模式:过度简化。当心这些陷阱:

- **内联得太激进**——移除一个给概念命了名的辅助函数,反而让调用处更难读
- **合并不相关的逻辑**——把两个简单函数合成一个复杂函数并不更简单
- **移除"不必要的"抽象**——有些抽象是为了可扩展性或可测试性而存在,不是复杂度
- **为行数优化**——更少的行数不是目标,更容易理解才是

### 5. 限定在改动范围内

默认只简化最近改动过的代码。除非明确要求扩大范围,否则避免顺手重构不相关的代码。不限定范围的简化会在 diff 里制造噪声,并有引入意外回归的风险。

## 简化流程

### 第 1 步:动手前先理解(切斯特顿栅栏)

在改动或移除任何东西之前,先弄清它为什么存在。这就是切斯特顿栅栏原则:如果你看到一道横在路上的栅栏、却不明白它为什么在那儿,别拆它。先搞懂原因,再判断这个原因是否还成立。

`
简化之前,先回答:
- 这段代码的职责是什么?
- 什么在调用它?它又调用了什么?
- 边界情况和错误路径有哪些?
- 有没有定义了预期行为的测试?
- 它为什么可能被写成这样?(性能?平台约束?历史原因?)
- 查一下 git blame:这段代码最初的上下文是什么?
`

如果你答不上来这些,你还没准备好简化。先读更多上下文。

### 第 2 步:识别可简化的地方

扫描这些模式——每一个都是具体信号,而非模糊的"味道":

**结构复杂度:**

| 模式 | 信号 | 简化方式 |
|---------|--------|----------------|
| 深层嵌套(3 层以上) | 控制流难以跟踪 | 把条件抽成卫语句或辅助函数 |
| 超长函数(50 行以上) | 承担多个职责 | 拆成职责单一、命名描述清晰的函数 |
| 嵌套三元表达式 | 需要在脑中压栈才能解析 | 换成 if/else 链、switch 或查表对象 |
| 布尔参数标志 | `doThing(true, false, true)` | 换成选项对象或拆成独立函数 |
| 重复的条件判断 | 同一个 `if` 检查出现在多处 | 抽成一个命名良好的谓词函数 |

**命名与可读性:**

| 模式 | 信号 | 简化方式 |
|---------|--------|----------------|
| 泛化命名 | `data`、`result`、`temp`、`val`、`item` | 改成描述内容的名字:`userProfile`、`validationErrors` |
| 缩写命名 | `usr`、`cfg`、`btn`、`evt` | 用完整单词,除非缩写是通用的(`id`、`url`、`api`) |
| 误导性命名 | 名为 `get` 的函数却顺带改了状态 | 改名以反映实际行为 |
| 解释"是什么"的注释 | `count++` 上面写着 `// increment counter` | 删掉注释——代码本身已经够清楚 |
| 解释"为什么"的注释 | `// Retry because the API is flaky under load` | 保留——它们承载了代码无法表达的意图 |

**冗余:**

| 模式 | 信号 | 简化方式 |
|---------|--------|----------------|
| 重复逻辑 | 同样的 5 行以上出现在多处 | 抽成共享函数 |
| 死代码 | 不可达分支、未使用变量、被注释掉的代码块 | 移除(确认确实是死代码之后) |
| 不必要的抽象 | 不增加价值的包装 | 内联掉这个包装,直接调用底层函数 |
| 过度设计的模式 | 工厂的工厂、只有一种策略的策略模式 | 换成简单直接的写法 |
| 冗余的类型断言 | 断言成一个本已推断出来的类型 | 移除断言 |

### 第 3 步:增量式应用改动

一次只做一处简化。每次改动后跑测试。**把重构改动与功能或缺陷修复改动分开提交。**一个既重构又加功能的 PR 其实是两个 PR——拆开它们。

`
对每一次简化:
1. 做这一处改动
2. 跑测试套件
3. 测试通过 → 提交(或继续下一处简化)
4. 测试失败 → 回退并重新考虑
`

避免把多处简化打包进一次未经测试的改动。如果出了问题,你得知道是哪一处简化引起的。

**500 行法则:** 如果一次重构会触及超过 500 行,就投入自动化(codemod、sed 脚本、AST 变换),而不是手工改。在那种规模上手动编辑既容易出错,也让评审者精疲力竭。

### 第 4 步:验证结果

所有简化做完后,退一步、整体评估:

`
对比前后:
- 简化后的版本是否真的更容易理解?
- 你有没有引入与代码库不一致的新模式?
- diff 是否干净、易于评审?
- 队友会批准这次改动吗?
`

如果"简化后"的版本更难理解或更难评审,就回退。不是每次简化尝试都会成功。

## 分语言指引

### TypeScript / JavaScript

`typescript
// SIMPLIFY: Unnecessary async wrapper
// Before
async function getUser(id: string): Promise<User> {
  return await userService.findById(id);
}
// After
function getUser(id: string): Promise<User> {
  return userService.findById(id);
}

// SIMPLIFY: Verbose conditional assignment
// Before
let displayName: string;
if (user.nickname) {
  displayName = user.nickname;
} else {
  displayName = user.fullName;
}
// After
const displayName = user.nickname || user.fullName;

// SIMPLIFY: Manual array building
// Before
const activeUsers: User[] = [];
for (const user of users) {
  if (user.isActive) {
    activeUsers.push(user);
  }
}
// After
const activeUsers = users.filter((user) => user.isActive);

// SIMPLIFY: Redundant boolean return
// Before
function isValid(input: string): boolean {
  if (input.length > 0 && input.length < 100) {
    return true;
  }
  return false;
}
// After
function isValid(input: string): boolean {
  return input.length > 0 && input.length < 100;
}
`

### Python

`python
# SIMPLIFY: Verbose dictionary building
# Before
result = {}
for item in items:
    result[item.id] = item.name
# After
result = {item.id: item.name for item in items}

# SIMPLIFY: Nested conditionals with early return
# Before
def process(data):
    if data is not None:
        if data.is_valid:
            if data.has_permission:
                return do_work(data)
            else:
                raise PermissionError("No permission")
        else:
            raise ValueError("Invalid data")
    else:
        raise TypeError("Data is None")
# After
def process(data):
    if data is None:
        raise TypeError("Data is None")
    if not data.is_valid:
        raise ValueError("Invalid data")
    if not data.has_permission:
        raise PermissionError("No permission")
    return do_work(data)
`

### React / JSX

`tsx
// SIMPLIFY: Verbose conditional rendering
// Before
function UserBadge({ user }: Props) {
  if (user.isAdmin) {
    return <Badge variant="admin">Admin</Badge>;
  } else {
    return <Badge variant="default">User</Badge>;
  }
}
// After
function UserBadge({ user }: Props) {
  const variant = user.isAdmin ? 'admin' : 'default';
  const label = user.isAdmin ? 'Admin' : 'User';
  return <Badge variant={variant}>{label}</Badge>;
}

// SIMPLIFY: Prop drilling through intermediate components
// Before — consider whether context or composition solves this better.
// This is a judgment call — flag it, don't auto-refactor.
`

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "能跑就行,不用动它" | 难读的可用代码在出问题时也会难修。现在简化能省下未来每次改动的时间。 |
| "行数越少总是越简单" | 一行嵌套三元并不比五行 if/else 更简单。简单说的是理解速度,不是行数。 |
| "顺手把这段不相关的代码也快速简化一下" | 不限定范围的简化会制造嘈杂的 diff,并在你本没打算改的代码里引入回归风险。保持专注。 |
| "类型让代码自解释了" | 类型描述结构,不描述意图。命名良好的函数比类型签名更能解释*为什么*,而不只是*是什么*。 |
| "这个抽象以后可能有用" | 不要保留投机性的抽象。如果现在用不上,它就是没有价值的复杂度。删掉它,需要时再加回来。 |
| "原作者肯定有他的理由" | 也许。查 git blame——套用切斯特顿栅栏。但积累起来的复杂度往往没有理由,只是压力下反复迭代留下的残渣。 |
| "我加这个功能时顺便重构一下" | 把重构和功能工作分开。混在一起的改动更难评审、更难回退,也更难在历史里理解。 |

## 危险信号

- 简化时需要改测试才能通过(你很可能改变了行为)
- "简化后"的代码比原版更长、更难跟读
- 按你个人偏好而非项目约定改名
- 因为"让代码更干净"而移除错误处理
- 简化你并未完全理解的代码
- 把很多处简化打包进一次庞大、难以评审的提交
- 在没被要求的情况下重构当前任务范围之外的代码

## 验证

完成一轮简化后:

- [ ] 所有现有测试都不用修改即可通过
- [ ] 构建成功,没有新增告警
- [ ] Linter/formatter 通过(没有风格回归)
- [ ] 每一处简化都是可评审的增量改动
- [ ] diff 干净——没有混入不相关的改动
- [ ] 简化后的代码遵循项目约定(对照 CLAUDE.md 或等价文件检查过)
- [ ] 没有移除或削弱任何错误处理
- [ ] 没有留下死代码(未使用的 import、不可达的分支)
- [ ] 队友或评审 agent 会认为这次改动是净改进而批准它

## 阶段入口：code-simplify（原 slash 命令 code-simplification）

用户要求做「code-simplify」这一步时，按本节执行。

调用 `code-simplification` skill。

在完全保留行为的前提下,简化最近改动的代码(或指定范围):

1. 读 AGENTS.md,研究项目约定
2. 确定目标代码 —— 默认是最近的改动,除非指定更大范围
3. 动手前先理解代码的用途、调用方、边界情况和测试覆盖
4. 扫描简化机会:
   - 深层嵌套 → 卫语句或提取辅助函数
   - 长函数 → 按职责拆分
   - 嵌套三元 → if/else 或 switch
   - 通用命名 → 描述性命名
   - 重复逻辑 → 共享函数
   - 死代码 → 确认后删除
5. 每处简化增量应用 —— 每改一处跑测试
6. 验证所有测试通过、构建成功、diff 干净

若某处简化后测试失败,回滚该改动并重新考虑。用 `code-review-and-quality` 评审结果。
