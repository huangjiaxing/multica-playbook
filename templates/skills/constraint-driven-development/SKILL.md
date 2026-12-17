---
name: constraint-driven-development
description: |
  把项目的质量标准写成一份成文契约(CONSTRAINTS.md),并阻止 agent 悄悄降低门槛。先访谈用户哪些维度重要,用户没数字时给出合理的默认阈值,把一切记进 CONSTRAINTS.md,再盯着 diff 找"门槛被削弱"的迹象——新增的 @ts-ignore / eslint-disable / @SuppressWarnings 抑制注释、被跳过或删掉的测试、被抽掉的断言、没实现的 stub、被调低的阈值。当项目没有成文的质量标准、用户要"定质量标准 / 定约束 / 加质量门禁"、用户想把关心的维度(无障碍、Web 性能、覆盖率)变成强制约束、agent 老是屏蔽检查或跳过测试来凑绿、需要一个覆盖率或性能阈值却不知道定多少,或 agent 写的代码多到没人读得完时使用。

  触发条件:当用户提到以下意图时激活——
  - "把项目的质量标准定下来" / "定一下我们的约束" / "定质量红线 / 质量底线"
  - "写个 CONSTRAINTS.md" / "质量门禁应该卡什么" / "哪些检查该阻断合并"
  - "覆盖率门槛定多少合适" / "性能预算定多少" / "阈值不知道怎么定"
  - "agent 老是 skip 测试 / 加 suppress 凑绿,怎么管" / "别让 agent 偷偷放水"
  - 准备跑 `incremental-implementation auto` 等自主循环之前,想先给它设一道机械可查的底线

  不适用:现在就要 review 一段代码(用 code-review-and-quality);要搭 CI 流水线本身(用 ci-cd-and-automation);要写单测(用 test-driven-development);项目已有 CONSTRAINTS.md 且不打算改——读它、照做即可。
---

# Constraint-Driven Development

## 概述

这套 skill 包里的其它 skill 描述的是"好是什么样"。`code-review-and-quality` 给你五个评审维度,`test-driven-development` 给你一个循环,`security-and-hardening` 给你一张威胁清单。它们全都以散文的形式存在,agent 读了可能照做、可能不照做,而且没有一条能活过会话结束。

本 skill 产出的东西不一样:一份关于**这个项目**的门槛的成文记录,带数字,比对话活得更久,而且能被机械地检查。

原因很重要。以前代码是你自己写的,读一遍就知道好不好。而 agent 一个下午写出来的东西,比你一周读得完的还多,所以"判断"必须从你脑子里挪出来,变成围绕开发循环运转的检查。这些检查得真的存在、得有你亲自选的数字,而且得离工作足够近,让 agent 能修自己的输出。

规格驱动开发说的是"要建什么"。测试驱动开发证明它能跑。约束驱动开发定义"好到什么程度才算能上线"——在有人到 PR 里争论之前就定下来。

> **技术栈中立:** 上游原文以 JS/TS 与 Python 生态为主(tsc、eslint、vitest、Semgrep、Lighthouse 等)。本团队以 Java(Spring Boot / Maven / MyBatis)+ 前端为主,下文工具表已补上 Java 对应项(Checkstyle / PMD / SpotBugs、JaCoCo、OWASP Dependency-Check、PIT、ArchUnit)。"底线不可削弱、每个数字有理由、每条约束有命令、按代价决定检查位置"这些原则与语言无关。

## 何时使用

在以下情况应用本 skill:

- 启动一个项目或一个重要功能,而质量标准还没有成文
- 用户要求"定一下约束"、"加质量门禁"、"定义我们的标准",或"别让 agent 交垃圾"
- agent 正在产出大量没人逐行读的代码
- CI 里有检查,但没人说得清哪些会阻断合并、哪些只是装饰
- 覆盖率、性能、无障碍的数字在每个 PR 里被反复争论,而不是一次定下来
- 你即将跑 `incremental-implementation auto` 或任何自主循环,而它和 main 之间唯一的屏障,是一套同样由 agent 写出来的测试

**不适用的情况:**

- 项目已经有 `CONSTRAINTS.md`,用户也不打算改它——读它、照做即可
- **项目已经有一套等价的质量门**——例如 `pnpm check`(lint + typecheck + test 一把过)配上 lefthook / husky / 全局门神的 pre-commit 与 commit-msg 钩子、CI 里的同名步骤、CLAUDE.md 的「硬性约束」段。这时**不要再写一份 CONSTRAINTS.md、不要新建 `check:fast/task/full` 脚本、不要引入 gitleaks / dependency-cruiser 等新工具**,否则就是两套门互相打架。第 1 步探测到这种情况就停下汇报:"本项目已有 X 作为质量门,覆盖了 A/B/C;缺的只有 D",然后**只**在用户点头后把缺的那一项补进既有的门(加到 `pnpm check` 或 hooks 里),`constraint-driven-development guard` 仍可用于盯 diff 里的降门槛动作
- 一次性脚本、技术探针(spike)、用完即弃的原型
- 用户现在就要一次代码评审(`code-review-and-quality`),或者要搭一条 CI 流水线(`ci-cd-and-automation`)
- 还没找到产品市场契合(PMF)、预期只活两周的代码——下面的"底线"仍然值得,其余的不值

## 加载约束

访谈需要一个活人在场。**不要在非交互场景里跑访谈**(CI、`/loop`、自主运行)。如果约束缺失而你正处于这些场景,直接应用下面的"底线",说明你这样做了,其余部分标记出来留给人处理。

## 流程

### 第 1 步:先探测,再提问

能读到的东西绝不要问。第一个问题之前,先收集:

| 收集什么 | 去哪找 |
|------|---------------|
| 语言与技术栈 | `pom.xml` / `build.gradle`、`package.json`、`pyproject.toml`、`go.mod`、`Cargo.toml` |
| 测试运行器 | dev 依赖、`test` 脚本、`surefire` / `failsafe` 配置、现有测试文件 |
| 现有 linter | `checkstyle.xml`、`pmd-ruleset.xml`、`spotbugs-exclude.xml`、`eslint.config.*`、`biome.json`、`.ruff.toml` |
| 当前覆盖率 | `target/site/jacoco/`、`coverage/` 输出,或跑一遍测试套件 |
| CI | `.github/workflows/`、`.gitlab-ci.yml`、`Jenkinsfile` |
| Agent 工具链 | `.claude/`、`.codex/`、`AGENTS.md`、`CLAUDE.md` |

用两行汇报你找到的东西,然后只问剩下的。

### 第 2 步:四个问题,每个都带默认值

沿用 `interview-me` 的"一次只问一个问题"纪律,但有一处不同:这里每个问题都有默认值,所以"我不知道"是一个完整的回答,照样能产出一份可用的配置。

`
Q1:除了底线之外,下面哪些你想强制执行?
    (a) 新代码的测试覆盖率
    (b) 安全扫描
    (c) 性能预算
    (d) 无障碍
    (e) 架构边界
猜测:(a) 和 (b)——你已经有测试运行器,而且在处理用户输入。
不确定时默认:(a) 和 (b)。
说明每个选项的代价:(c) 和 (d) 需要一个能访问的 URL,(e) 需要写一份规则文件。

Q2:agent 做任务中途检查失败了,应该阻断还是只警告?
猜测:阻断。你在无人值守地跑 agent,没人读的警告就等于没有警告。
不确定时默认:底线阻断,其它全部只警告,先跑两周。

Q3:你心里有目标数字吗,还是我先量出今天的水位、然后守住这条线?
猜测:量。多数团队没有数字,而拍脑袋定的数字会被忽略。
不确定时默认:量出来并守住。见下文"棘轮"。

Q4:agent 交回工作之前,你能忍受的最慢检查是多久?
猜测:大约 90 秒。再长你就不会跑它了。
不确定时默认:任务结束时 90 秒,CI 里不限。
`

问到四个就停。十二个问题的接收流程只会产出一份没人看得懂的配置,和一个后悔开始的用户。

### 第 3 步:写 CONSTRAINTS.md

一个文件,放在仓库根目录。任何工具链上的任何 agent 都能读到它,对它的修改也会出现在评审里——那正是它该出现的地方。

`markdown
# Constraints

Last reviewed: 2026-08-08 by @addy

## 底线(始终强制,无需任何安装)

- 不新增抑制注释:`@ts-ignore`、`eslint-disable`、`# noqa`、`# type: ignore`、`@SuppressWarnings`、`// NOSONAR`
- 不留未实现的 stub:`throw new Error("Not implemented")`、`throw new UnsupportedOperationException`、空 `catch {}`
- 不跳过、不删除测试,除非 commit message 里给出理由(含 `@Disabled` / `@Ignore`)
- 源码中不出现密钥
- 本文件不得为了让某次改动通过而被削弱

## 带数字的强制约束

| 维度 | 规则 | 检查方式 | 运行时机 |
|-----------|------|-----------|---------|
| 类型/编译 | 零编译错误 | `tsc --noEmit` / `mvn -q compile` | 每次编辑 |
| Lint | 我们的配置零 error | `biome check` / `mvn checkstyle:check pmd:check` | 每次编辑 |
| 密钥 | 源码中无密钥 | `gitleaks dir . --redact` | 每次编辑 |
| 覆盖率 | 变更行覆盖率 ≥ 80% | `vitest run --coverage` + git diff / `mvn jacoco:report` + git diff | 任务结束、CI |
| 安全:代码 | high 及以上为零 | `npm run check:security` / `mvn spotbugs:check` | CI |
| 安全:依赖 | 无 high 及以上漏洞 | `osv-scanner scan source -r .` / `mvn dependency-check:check` | CI |
| 无障碍 | 零 critical 或 serious | `npm run check:a11y` | 预览部署 |
| 性能 | LCP ≤ 2500ms,CLS ≤ 0.1 | `lighthouse $PREVIEW_URL --output=json` | 预览部署 |

每一行都写明产出裁决的那条命令。一个有数字却没有命令的维度是愿望,不是约束。

## 只测量、暂不强制

| 指标 | 今日值 | 方向 |
|--------|-------|-----------|
| 项目整体覆盖率 | 62.4% | 不得下降 |
| 主包体积 | 184 kB | 不得增长 |

## 例外

| ID | 规则 | 路径 | 原因 | 负责人 | 到期 |
|----|------|------|--------|-------|---------|
| W1 | `no-explicit-any` | `src/legacy/**` | 重写工作在 ENG-441 跟踪 | @addy | 2026-11-01 |
`

然后给 `AGENTS.md` 和 `CLAUDE.md` 各加一行:`写代码前先读 CONSTRAINTS.md。不得为了让改动通过而削弱它。`

### 第 4 步:给每个维度装上它需要的东西

选了一个维度就意味着要装点东西。不要留给用户一个数字却没有机制;也不要在已有事实标准工具时自己造一个检查器——列出这些工具,是因为它们的规则格式和阈值正是生态里其它一切所针对的,团队现有的配置才能继续生效。

**JS / TS / Python 生态(上游原表):**

| 维度 | 工具 | 安装 | 运行 | 卡什么 |
|-----------|------|---------|-----|---------|
| 类型(TS) | tsc | 已有 | `tsc --noEmit` | 任何错误 |
| 类型(Python) | mypy | `pip install mypy` | `mypy .` | 任何错误 |
| Lint | 你现有的配置 | 已有 | `eslint .` / `biome check` / `ruff check` | 任何错误 |
| 覆盖率(JS) | 你的测试运行器 | Vitest:`npm i -D @vitest/coverage-v8`;Jest:已有 | `vitest run --coverage`(或 `jest --coverage`) | 变更行覆盖率 |
| 覆盖率(Python) | pytest-cov | `pip install pytest-cov` | `pytest --cov --cov-report=lcov` | 同上 |
| 安全:代码 | Semgrep | `pipx install semgrep` | `npm run check:security`(见下) | high 或 critical,含旧版的 `ERROR` |
| 安全:密钥 | gitleaks | `brew install gitleaks` | `gitleaks dir . --redact --no-banner` | 任何发现 |
| 安全:依赖 | osv-scanner | `brew install osv-scanner` | `osv-scanner scan source -r .` | high 及以上 |
| 性能:页面 | Lighthouse | `npm i -D lighthouse` | `lighthouse $URL --output=json --quiet` | LCP、CLS、性能分 |
| 性能:包体积 | size-limit | `npm i -D size-limit` | `size-limit --json` | 每个入口的字节预算 |
| 无障碍 | axe-core | `npm i -D @axe-core/cli` | `npm run check:a11y`(见下) | 零 critical 或 serious |
| 架构 | dependency-cruiser | `npm i -D dependency-cruiser` | `depcruise src` | 任何违规 |
| 断言质量 | Stryker | `npm i -D @stryker-mutator/core` | `stryker run --mutate <变更文件>` | 变异得分 |

**Java(Spring Boot / Maven)生态(本团队补充):**

| 维度 | 工具 | 安装 | 运行 | 卡什么 |
|-----------|------|---------|-----|---------|
| 类型/编译 | javac | 已有 | `mvn -q compile`(可加 `-Dmaven.compiler.showWarnings=true` 或 `javac -Xlint:all`) | 任何编译错误 |
| Lint | Checkstyle / PMD(可挂 Alibaba p3c 规则集) | `pom.xml` 加 `maven-checkstyle-plugin` / `maven-pmd-plugin` | `mvn checkstyle:check pmd:check` | 任何 error 级违规 |
| 静态缺陷 | SpotBugs | `pom.xml` 加 `spotbugs-maven-plugin` | `mvn spotbugs:check` | high 级缺陷 |
| 覆盖率 | JaCoCo | `pom.xml` 加 `jacoco-maven-plugin`,在 `jacoco:check` 的 `rules` 里配 `minimum` | `mvn test jacoco:report jacoco:check` | 变更行覆盖率(`jacoco.xml` 与 git diff 求交集) |
| 安全:依赖 | OWASP Dependency-Check | `pom.xml` 加 `dependency-check-maven` | `mvn dependency-check:check`(`failBuildOnCVSS` 设 7);配合 `mvn dependency:tree` 定位引入路径 | CVSS ≥ 7(high 及以上) |
| 安全:密钥 | gitleaks | `brew install gitleaks` | `gitleaks dir . --redact --no-banner` | 任何发现(与前端通用) |
| 架构边界 | ArchUnit | 测试依赖 `com.tngtech.archunit:archunit-junit5` | 作为单测跑:`mvn test -Dtest=ArchitectureTest` | 任何分层/依赖违规 |
| 断言质量 | PIT(pitest) | `pom.xml` 加 `pitest-maven` | `mvn pitest:mutationCoverage -DtargetClasses=<变更类>` | 变异得分(`mutationThreshold`) |

跳过就会咬你一口的五件事:

1. **gitleaks 的 `--redact` 不是可选项。** 没有它,匹配到的密钥会原样落进 agent 的记录,而这就是一个泄露的 key 最终出现在日志、总结或 commit message 里的路径。只报规则和位置,永远不报值。
2. **Lighthouse 和 axe 需要一个 URL。** 它们只能对着运行中的应用工作,所以属于运行时阶段——对着预览部署或你先启动的本地服务跑。如果项目根本没有可访问的 URL(CLI、类库、桌面应用、纯后端 RPC 服务),明说,然后放弃这个维度,而不是发明一个跑不起来的检查。
3. **把昂贵的检查限定到 diff。** 对整个仓库跑 `stryker run --mutate` 或 `mvn pitest:mutationCoverage` 要好几个小时、然后被人关掉;只对改动碰到的文件跑,不到一分钟。Semgrep 也一样,它接受路径列表。
4. **覆盖率不需要第二次跑测试。** 读你的测试套件本来就会写出的 lcov / `jacoco.xml`,和 `git diff` 求交集。为了拿一个数字把套件跑两遍,是让人讨厌这套东西的最快方式。
5. **Semgrep 的注册表规则可以免费运行;再分发前先查许可证。** 如果这对你的法务重要,`opengrep` 是一个规则格式、JSON 输出都相同的直接替代分支。

`semgrep scan` 和 `axe` 在有发现时也可能以 0 退出;把 [scripts/quality-gate.mjs](scripts/quality-gate.mjs) 拷到项目的 `scripts/` 目录,由它按阈值判定。扫描器要放在 `&&` 之前,这样扫描本身失败也会中止命令。

把每一项加进项目自己的脚本里,这样没有 agent 也能复现:

`json
{
  "scripts": {
    "check:fast": "tsc --noEmit && eslint . && gitleaks dir . --redact --no-banner",
    "check:task": "npm run check:fast && vitest run --coverage",
    "check:security": "semgrep scan --config p/default --strict --json > semgrep-results.json && node scripts/quality-gate.mjs semgrep semgrep-results.json",
    "check:a11y": "axe \"$PREVIEW_URL\" --tags wcag2a,wcag2aa,wcag21aa --stdout > axe-results.json && node scripts/quality-gate.mjs axe axe-results.json",
    "check:full": "npm run check:task && npm run check:security && osv-scanner scan source -r ."
  }
}
`

Java 项目没有 `package.json`,等价做法是在 `pom.xml` 里定义三个 Maven profile(`-Pcheck-fast` 只挂编译 + Checkstyle + gitleaks 的 exec 插件,`-Pcheck-task` 再挂 `jacoco:check`,`-Pcheck-full` 再挂 SpotBugs + Dependency-Check),或者写一个 `Makefile`,用 `make check-fast / check-task / check-full` 三个目标包住对应的 `mvn` 命令——命名与分层含义保持一致即可。

这个映射比工具本身更重要。`check:fast` 是编辑之后跑的,`check:task` 是 agent 认为自己做完时跑的,`check:full` 在 CI 里跑。`check:a11y` 在预览可访问后、设好 `PREVIEW_URL` 再跑(示例用 POSIX shell 语法)。

在把任何一行称为"已强制"之前,用一个已知违规和一个干净对照实际跑一遍它在 CI 里的命令:确认违规会失败、对照会通过、扫描器自身出错也会失败。有严重级别阈值的,再确认低于阈值的发现会通过。每个维度都要这样验,包括覆盖率和 Lighthouse:只生成报告并不等于强制了 `CONSTRAINTS.md` 里的那个数字。Java 侧同理——`jacoco:check`、`spotbugs:check`、Dependency-Check 的 `failBuildOnCVSS` 都要先用一个违规样例证明它真的会让构建失败。

现在命令存在两处——`CONSTRAINTS.md` 里的"检查方式"一列,和这些脚本。`CONSTRAINTS.md` 是唯一的权威来源:它把理由和每条命令放在一起,而且会出现在评审里。脚本是便利包装,必须与之镜像,而不是第二个事实来源;两者不一致时,以文件为准。

### 第 5 步:接进生命周期

最大的一个错误是把所有检查在所有地方都跑。让 agent 卡住的检查会被关掉,而一道被人关掉的门比没有门更糟——因为门槛看起来还在。

| 阶段 | 命令 | 跑什么 | 预算 |
|-------|---------|-----------|--------|
| BUILD | `incremental-implementation` skill | 类型、lint、密钥、底线 | 5 秒以内,只查变更文件 |
| VERIFY | `test-driven-development` skill | 相关测试、变更行覆盖率 | 90 秒以内 |
| REVIEW | `code-review-and-quality` skill | 全部,加上下文的守卫检查 | 分钟级 |
| SHIP | CI / 发布流水线 | 方向性检查,无回归 | CI |

两条让这一切可以忍受的规则:

1. **限定到 diff。** 检查这次改动碰到的行,不是整个仓库。变更行覆盖率是 agent 能推动的数字,项目整体覆盖率是它继承来的。
2. **代价决定位置。** 超过几秒的东西都挪出编辑循环。整仓库的变异测试要几小时,只跑改动碰到的文件不到一分钟——这就是"人们会跑的检查"和"不会跑的检查"之间的差别。

### 第 6 步:守住门槛本身

有人会指出:如果代码和检查都是 agent 写的,那检查什么也证明不了。对了一半,而且值得围着它做工程。

agent 不会精心设计巧妙的漏洞。它遇到一个红的检查,然后走通往绿色的最便宜的那条路。在评审时,盯着 diff 里的这五种动作:

1. **阈值动了。** 预算被调低、严重级别被降档、某个检查被从 fast 阶段移走。把 `CONSTRAINTS.md` 和它在分支点时的状态做比较。
2. **测试变容易了。** 加了 `.skip`、加了 `@Disabled` / `@Ignore` / `@Test(enabled = false)`、删了测试文件、留下来的测试里断言被抽掉。
3. **检查器被静音了。** 新增的 `@ts-ignore`、`eslint-disable`、`@SuppressWarnings`、`// NOSONAR`。有四类抑制尤其要注意,因为它们关掉的正是你依赖的检查:`istanbul ignore` 把代码从覆盖率里剔除而不是去测它,`Stryker disable` 隐藏一个存活的变异体,`nosemgrep` 和 `gitleaks:allow` 对安全发现做同样的事。
4. **活没干完。** 一个会 throw 的 stub、一个把失败变成沉默的空 `catch`、一个站在本该是实现的地方的 `TODO`。
5. **冒出一个例外。** 例外表里多了一行,没人讨论过。

这些全都不需要 `git diff` 之外的工具。收紧门槛应当是无声的;放松门槛必须是响亮的。

和带编号的维度不同,底线没有属于自己的事实标准工具,所以一个被要求执行它的 agent 往往会从零写一个检查器,而两个 agent 会写出两个不一样的。这五项检查的参考实现随本 skill 一起提供,见 [references/floor-guard.md](references/floor-guard.md)(限定到 diff、退出码 `0`/`1`/`2`、模式可按生态调整)。改造它而不是重新发明——理由和每个维度都指定事实标准工具是一样的:让机制在不同运行、不同技术栈之间保持一致。

**不是所有检查的"循环论证"程度都一样。** 用一个问题给它们排序:agent 能否靠写出不能工作的代码让这个检查通过?

- **外部的**——axe-core 编码了 WCAG,`osv-scanner` / Dependency-Check 读的是漏洞数据库,Lighthouse 测的是真实浏览器。agent 无法与它们争辩。
- **项目的**——你的 lint 规则、你的分层边界(ArchUnit 规则)。文件由人拥有。
- **套件的**——你自己的测试。最有用,也是唯一真正循环的一种。

一个完全由第三种组成的门槛,不如一个里面有外部意见的门槛值钱。确认至少存在一条外部约束。

### 第 7 步:棘轮——当你没有数字时

在一个 62% 覆盖率的代码库上定 80%,你得到的是一个永远红的构建,然后是一个学会忽视红构建的团队。

另一条路不需要任何决策:记下你现在在哪,然后拒绝变得更差。把它放进"只测量、暂不强制"表,填上今天的数字和方向。每次检查都和记录值比,而不是和愿望比。数字变好了就更新它;掉下去了,那就是发现。

这也回应了对模型训练的一个公平质疑。模型因通过测试而获得奖励,而测试几秒钟就能评估。架构腐烂要几个月才显形,永远进不了权重。棘轮就是那个缺失的惩罚,写在构建看得见的地方。

## 合理默认值

用户没有意见时,用这些。它们的选择标准是:大多数代码库第一天就能达到。

| 约束 | 默认值 | 为什么是这个数 |
|------------|---------|-----------------|
| 变更行覆盖率 | ≥ 80% | 高到足以逼出一个测试,低到允许一行配置不被覆盖 |
| 项目整体覆盖率 | 今日值,不得下降 | 采纳它不需要任何争论 |
| 变异得分(若使用) | 起步 ≥ 60% | 对从未做过变异测试的套件是典型值;80% 算成熟 |
| 依赖漏洞 | 无 high 及以上 | 再往下多半是噪音 |
| LCP | ≤ 2500 ms | Core Web Vitals 的"良好"阈值 |
| CLS | ≤ 0.1 | 同上 |
| 无障碍 | 零 critical 或 serious 的 axe 违规 | moderate 和 minor 常有争议 |
| 例外有效期 | 90 天 | 长到够规划修复,短到还记得它 |
| 棘轮容差 | 0.5% | 吸收无关文件改动带来的数字漂移 |

把数字和理由一起写出来。一个没有理由的阈值,会被下一个撞上它的人删掉。

## 升级路径

约束的"牙齿"有三级。从第一级开始。

1. **只写下来。** `CONSTRAINTS.md` 存在,agent 会读它。零成本,能抓住诚实的失误,依赖 agent 的配合。
2. **脚本化。** 一个 `npm run check`(或 `make check` / Maven profile)跑 fast 检查,接进 agent 的编辑后钩子和 CI。确定性,没有新依赖。
3. **工具化。** 一个专门的运行器,处理 diff 限定、预算、棘轮和守卫检查。当配置超出一段 shell 脚本能承载的范围时使用。[references/floor-guard.md](references/floor-guard.md) 里的 floor-guard 参考实现是其中"守卫检查"那一半的起点。

大多数项目应该停在第 2 级。当你维护的检查脚本超过大约三十行 shell 时,再上第 3 级。

**第一次运行可以只有底线。** floor guard 只看 diff、不需要任何安装,所以你可以第一天就强制底线,然后随着装好每一个工具再逐个加上带数字的维度,而不是在第一个 commit 得到保护之前先把所有检查器都立起来。需要装到机器上的安全工具(gitleaks、osv-scanner)如果你想保持笔记本干净,也可以只在 CI 里跑;每个维度在哪里跑,写进"运行时机"一列。

## 常见的自我合理化

| 借口 | 现实 |
|--------|---------|
| "等代码稳定了再加约束" | 代码会沿着它在变动期间被允许的样子稳定下来 |
| "测试就是约束" | 你自己写的测试只证明你同意你自己;它们对新代码的覆盖率、依赖风险、包体积增长一句话没说 |
| "我们做不到 80% 覆盖率" | 那就别定 80%。定今天的数字,守住它 |
| "这会拖慢 agent" | 只有把慢检查放进快循环时才会。那是位置摆错了,不是反对约束的理由 |
| "我们的标准我记得" | agent 不记得,而大部分代码是它在写 |
| "约束会卡住我们发版" | 一条有负责人和到期日的例外能解开你的阻塞。删掉约束则永远解开了所有人的 |

## 危险信号

注意到以下情况时,停下来重新考虑:

- 访谈超过了四个问题,或者产出了一份用户解释不了的配置
- 定了一个代码库今天就达不到的预算,却没有达到它的计划
- 某个维度被写进 CONSTRAINTS.md,有数字却没有背后的工具
- 明明有事实标准工具却手搓了一个检查器,团队现有配置被无视
- 每一条约束都由项目自己的测试套件来判定,没有任何外部意见
- `CONSTRAINTS.md` 和那个本来会失败的功能在同一个 commit 里被改了
- 某条例外没有负责人,或者到期日在一年之后
- agent 提议放宽阈值,而不是修代码
- 慢检查落进了编辑循环,有人开始传 `--no-verify` 或 `-DskipTests`
- 自从写好之后,没人再打开过 `CONSTRAINTS.md`

## 验证

满足以下条件,说明本 skill 应用正确:

- [ ] `CONSTRAINTS.md` 存在,里面每个数字都有写明的理由
- [ ] 底线已强制执行,且在当前代码库上无需改动即可通过
- [ ] 用户选的每个维度都装好了工具,并且有一条今天就能跑的命令
- [ ] 每条约束都写明了在哪里跑,fast 阶段保持在几秒之内
- [ ] 至少有一条约束是外部的(不由本项目自己的测试判定)
- [ ] 只测量的指标记录了今日值和方向
- [ ] 例外都有负责人和到期日
- [ ] `AGENTS.md` 或 `CLAUDE.md` 指向了这个文件
- [ ] 在当前分支上试跑一次,没有产生用户不认同的失败
- [ ] 每条强制命令都在故意违规和扫描器出错时失败、在干净对照上通过,并保持约定的严重级别阈值

## 参见

- `interview-me`——本 skill 的接收流程借用的"一次只问一个问题"纪律
- `code-review-and-quality`——怎么评审;本 skill 决定评审要强制什么
- `ci-cd-and-automation`——搭建这些约束运行其中的流水线
- `test-driven-development`——覆盖率和变异约束所测量的那个测试套件
- `security-and-hardening`——安全维度应包含什么
- `performance-optimization`——性能数字从哪里来

## 阶段入口：constraints（原 slash 命令 constraint-driven-development）

用户要求做「constraints」这一步时，按本节执行。

调用 `constraint-driven-development` skill。

无参数时的默认行为:为当前仓库建立质量约束。

1. **先探测。** 读 pom.xml / package.json / pyproject.toml / go.mod、测试运行器、现有 lint 配置、当前覆盖率输出、CI 工作流、git hooks(lefthook.yml / .husky / core.hooksPath)、CLAUDE.md 的硬性约束段,以及正在使用的 agent 工具链。用两行汇报你找到的东西。能读到的东西绝不要问。**若项目已有等价的质量门**(如 `pnpm check` + pre-commit / commit-msg 钩子 + CI),到此停下:汇报已覆盖什么、缺什么,不写 CONSTRAINTS.md、不建新脚本、不装新工具;用户点头后只把缺项补进既有的门。

2. **访谈,最多四个问题。** 一次一个,每个都附上你的最佳猜测和一个可用的默认值,这样"我不知道"也能产出一份能跑的配置:
   - 底线之外要强制哪些维度(覆盖率、安全、性能、无障碍、架构)
   - 任务中途检查失败时阻断还是只警告
   - 有目标数字,还是量出今天的值并守住
   - 交回工作之前能忍受的最慢检查

3. **在仓库根目录写 CONSTRAINTS.md**,包含:底线一节、带数字的强制约束、记录今日值的只测量指标,以及带负责人和到期日的例外表。每个数字都要写明理由。

4. **给每个选中的维度装上它需要的东西。** 有数字却没有工具的维度只是愿望。用事实标准工具,让现有配置继续生效:代码扫描用 Semgrep / SpotBugs,密钥用 gitleaks(永远带 `--redact`),依赖用 osv-scanner / OWASP Dependency-Check,无障碍用 axe-core,Web 性能用 Lighthouse,包体积用 size-limit,架构边界用 dependency-cruiser / ArchUnit,断言质量用 Stryker / PIT,覆盖率用 vitest / JaCoCo。把精确命令记在 CONSTRAINTS.md 每条规则旁边。无障碍和性能需要一个运行中的 URL;项目没有的话明说并放弃该维度,不要发明一个跑不起来的检查。把命令加进 package.json 的 check:fast / check:task / check:full(Java 项目对应 Maven profile 或 make 目标)。

5. **按代价摆放每个检查。** 类型、lint、密钥放在编辑循环(秒级)。相关测试和变更行覆盖率放在任务结束(90 秒以内)。其余放在评审或 CI。检查限定到 diff,不是整个仓库。

6. **让 agent 指向它。** 在 CLAUDE.md 加一行,告诉 agent 读 CONSTRAINTS.md,并且永远不要为了让改动通过而削弱它。

7. **验证。** 对当前分支跑一遍约束。若有用户不认同的失败,现在就修约束,别留下一道人们会学着忽视的门。

子命令:
- `constraint-driven-development check` —— 对当前分支跑现有约束并汇报
- `constraint-driven-development guard` —— 检查 diff 里有没有削弱门槛的动作:调低的阈值、跳过或删掉的测试、新增的抑制注释、未完成的 stub、新增的例外
- `constraint-driven-development ratchet` —— 把今天测得的值记为不得下降的底线
