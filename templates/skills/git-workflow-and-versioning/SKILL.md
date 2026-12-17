---
name: git-workflow-and-versioning
description: |
  规范 git 版本控制工作流。当把代码改动 commit 入库、开分支、解决 merge 冲突,或需要把多条并行工作流组织起来时使用。当发布版本、选择语义化版本号的递增、打 tag 或写 changelog 时使用。当被要求为一处改动写 commit message 或 changelog 条目、或把改动拆成多个 commit 时使用——即便 diff 直接贴在对话里、看起来照着写一句就行。仅限 git 代码与版本场景,与界面上的表单交互无关。

  触发条件:当用户提到以下意图时激活——
  - "怎么 commit 代码" / "commit message 怎么写" / "分支怎么开"
  - "解决 merge 冲突" / "多个功能并行开发" / "拆成原子 commit"
  - "发个版本 / 打 tag" / "版本号怎么升" / "语义化版本"
  - "写 changelog / 更新日志"
  - 贴了一段 diff 说"帮我写个 commit message" / "这些改动该拆成几个 commit"
---

# Git Workflow and Versioning(Git 工作流与版本管理)

## 概述

Git 是你的安全网。把 commit 当作存档点,把分支当作沙盒,把历史当作文档。当 AI agent 高速生成代码时,有纪律的版本控制正是让改动保持可管理、可评审、可回滚的机制。

## 何时使用

始终。每一次代码改动都经由 git。

## 核心原则

### 基于主干的开发(推荐)

让 `main` 始终可部署。在短生命周期的功能分支上工作,并在 1-3 天内合回。长生命周期的开发分支是隐性成本——它们会发散、制造合并冲突、拖延集成。DORA 研究一贯表明,基于主干的开发与高绩效工程团队正相关。

`
main ──●──●──●──●──●──●──●──●──●──  (always deployable)
        ╲      ╱  ╲    ╱
         ●──●─╱    ●──╱    ← short-lived feature branches (1-3 days)
`

这是推荐的默认做法。使用 gitflow 或长生命周期分支的团队可以把这些原则(原子提交、小改动、描述性消息)适配到自己的分支模型上——提交的纪律比具体的分支策略更重要。

- **开发分支是成本。** 分支每多活一天,就多积累一分合并风险。
- **发布分支可以接受。** 当你需要稳定一个发布版本,同时 main 继续往前推进时。
- **功能开关 > 长分支。** 相比把未完成的工作在分支上留几周,更应把它藏在功能开关后面部署。

### 1. 早提交,勤提交

每一个成功的增量都有自己的一次提交。不要积攒大量未提交的改动。

`
Work pattern:
  Implement slice → Test → Verify → Commit → Next slice

Not this:
  Implement everything → Hope it works → Giant commit
`

提交就是存档点。如果下一次改动弄坏了什么,你可以立刻回退到上一个已知良好的状态。

### 2. 原子提交

每次提交只做一件逻辑上的事:

`
# Good: Each commit is self-contained
git log --oneline
a1b2c3d Add task creation endpoint with validation
d4e5f6g Add task creation form component
h7i8j9k Connect form to API and add loading state
m1n2o3p Add task creation tests (unit + integration)

# Bad: Everything mixed together
git log --oneline
x1y2z3a Add task feature, fix sidebar, update deps, refactor utils
`

### 3. 描述性消息

提交消息解释*为什么*,而不只是*做了什么*:

`
# Good: Explains intent
feat: add email validation to registration endpoint

Prevents invalid email formats from reaching the database.
Uses Zod schema validation at the route handler level,
consistent with existing validation patterns in auth.ts.

# Bad: Describes what's obvious from the diff
update auth.ts
`

**格式:**
`
<type>: <short description>

<optional body explaining why, not what>
`

**类型:**
- `feat` — 新功能
- `fix` — Bug 修复
- `refactor` — 既不修 bug 也不加功能的代码改动
- `test` — 新增或更新测试
- `docs` — 仅文档
- `chore` — 工具、依赖、配置

### 4. 关注点分离

不要把格式化改动和行为改动混在一起。不要把重构和功能混在一起。每一类改动都应是独立的一次提交——理想情况下是独立的一个 PR:

`
# Good: Separate concerns
git commit -m "refactor: extract validation logic to shared utility"
git commit -m "feat: add phone number validation to registration"

# Bad: Mixed concerns
git commit -m "refactor validation and add phone number field"
`

**把重构和功能开发分开。** 一次重构改动和一次功能改动是两种不同的改动——分别提交它们。这让每个改动都更容易评审、回滚,也更容易在历史中理解。小的清理(重命名一个变量)可由评审者酌情放进功能提交里。

### 5. 控制改动规模

每次提交/PR 以约 100 行为目标。超过约 1000 行的改动应当拆分。如何拆分大改动,见 `code-review-and-quality` 中的拆分策略。

`
~100 lines  → 容易评审,容易回滚
~300 lines  → 单个逻辑改动可以接受
~1000 lines → 拆成更小的改动
`

## 分支策略

### 功能分支

`
main (always deployable)
  │
  ├── feature/task-creation    ← One feature per branch
  ├── feature/user-settings    ← Parallel work
  └── fix/duplicate-tasks      ← Bug fixes
`

- 从 `main`(或团队默认分支)开分支
- 保持分支短生命周期(1-3 天内合并)——长分支是隐性成本
- 合并后删除分支
- 对未完成的功能,优先用功能开关而非长生命周期分支

### 分支命名

`
feature/<short-description>   → feature/task-creation
fix/<short-description>       → fix/duplicate-tasks
chore/<short-description>     → chore/update-deps
refactor/<short-description>  → refactor/auth-module
`

## 使用工作树(Worktrees)

对于并行的 AI agent 工作,用 git worktree 同时运行多个分支:

`bash
# Create a worktree for a feature branch
git worktree add ../project-feature-a feature/task-creation
git worktree add ../project-feature-b feature/user-settings

# Each worktree is a separate directory with its own branch
# Agents can work in parallel without interfering
ls ../
  project/              ← main branch
  project-feature-a/    ← task-creation branch
  project-feature-b/    ← user-settings branch

# When done, merge and clean up
git worktree remove ../project-feature-a
`

好处:
- 多个 agent 可同时在不同功能上工作
- 不需要切换分支(每个目录有自己的分支)
- 如果某个实验失败,删掉该工作树——什么都不会丢
- 改动在显式合并前是隔离的

## 存档点模式

`
Agent starts work
    │
    ├── Makes a change
    │   ├── Test passes? → Commit → Continue
    │   └── Test fails? → Revert to last commit → Investigate
    │
    ├── Makes another change
    │   ├── Test passes? → Commit → Continue
    │   └── Test fails? → Revert to last commit → Investigate
    │
    └── Feature complete → All commits form a clean history
`

这个模式意味着你损失的工作永远不会超过一个增量。如果一个 agent 跑偏了,`git reset --hard HEAD` 会把你带回上一个成功的状态。

## 改动摘要

任何修改之后,给出一份结构化摘要。这让评审更容易,记录了范围纪律,也能暴露意料之外的改动:

`
CHANGES MADE:
- src/routes/tasks.ts: Added validation middleware to POST endpoint
- src/lib/validation.ts: Added TaskCreateSchema using Zod

THINGS I DIDN'T TOUCH (intentionally):
- src/routes/auth.ts: Has similar validation gap but out of scope
- src/middleware/error.ts: Error format could be improved (separate task)

POTENTIAL CONCERNS:
- The Zod schema is strict — rejects extra fields. Confirm this is desired.
- Added zod as a dependency (72KB gzipped) — already in package.json
`

这个模式能及早抓住错误的假设,并给评审者一张清晰的改动地图。"DIDN'T TOUCH"(未触碰)那一节尤其重要——它表明你守住了范围纪律,没有去做没人要求的大改造。

## 提交前的卫生检查

每次提交前:

`bash
# 1. Check what you're about to commit
git diff --staged

# 2. Ensure no secrets (lists matching file names only — any output means review them)
git diff --staged -i -G'password|secret|api_key|token' --name-only

# 3. Run tests
npm test

# 4. Run linting
npm run lint

# 5. Run type checking
npx tsc --noEmit
`

用 git hook 把它自动化:

`json
// package.json (using lint-staged + husky)
{
  "lint-staged": {
    "*.{ts,tsx}": ["eslint --fix", "prettier --write"],
    "*.{json,md}": ["prettier --write"]
  }
}
`

## 处理生成文件

- **提交生成文件**仅当项目预期它们存在时(如 `package-lock.json`、Prisma 迁移)
- **不要提交**构建产物(`dist/`、`.next/`)、环境文件(`.env`)或 IDE 配置(`.vscode/settings.json`,除非是共享的)
- **要有一个 `.gitignore`**,覆盖:`node_modules/`、`dist/`、`.env`、`.env.local`、`*.pem`

## 用 Git 做调试

`bash
# Find which commit introduced a bug
git bisect start
git bisect bad HEAD
git bisect good <known-good-commit>
# Git checkouts midpoints; run your test at each to narrow down

# View what changed recently
git log --oneline -20
git diff HEAD~5..HEAD -- src/

# Find who last changed a specific line
git blame src/services/task.ts

# Search commit messages for a keyword
git log --grep="validation" --oneline
`

## 发布与版本管理

提交(commit)是*你*追踪改动的方式;**版本**(version)则是你的*消费方*追踪改动的方式。一旦有别的东西开始依赖你的代码——另一个团队、一个发布出去的包、一个已部署的客户端——"main 上的最新代码"就不再足以回答"我在跑的是什么,升级它安全吗?"。一个版本号加一份 changelog 就是回答这个问题的契约。

### 语义化版本(Semantic Versioning)

对任何有消费方的东西,用 `MAJOR.MINOR.PATCH` 来版本化,并让数字承载含义:

`
  MAJOR  breaking change — consumers must change their code to upgrade
  MINOR  new functionality, backward-compatible — safe to upgrade
  PATCH  bug fix, backward-compatible — safe to upgrade
`

这个数字是一个承诺,所以要让代码与之匹配。一个改变了消费方所依赖行为的"patch",是一个乔装打扮的重大改动(Hyrum 定律——见 `api-and-interface-design` skill)。当拿不准一个改动是否破坏兼容时,就假设它是;一次意料之中的 major 远比一个被搞坏的消费方便宜。

### 给发布打 tag,并让 tag 成为唯一真相来源

一次发布是历史上一个不可变的点,而不是一个移动的分支。给它打 tag,让它永远可复现:

`bash
git tag -a v1.4.0 -m "Release 1.4.0"
git push origin v1.4.0
`

从 tag 派生版本号,而不是在散落各处的文件里手工编辑它,这样产物、tag 和 changelog 永远不会互相矛盾。

### 维护一份写给人看的 changelog

changelog 不是 `git log`。它是经过策展、面向消费方的答案,回答"变了什么,我该在意吗?"——按 `Added / Changed / Fixed / Deprecated / Removed / Security` 分组,最新的在最上面,每一条都围绕用户影响来措辞,而非内部机制。

`markdown
## [1.4.0] - 2025-06-12
### Added
- Bulk task import via CSV
### Fixed
- Timezone drift in recurring task due dates
### Deprecated
- `GET /v1/tasks/all` — use the paginated `GET /v1/tasks` (removal in 2.0)
`

在做出改动的那次改动里就写下条目,趁影响还新鲜——而不是在发布时靠 commit 考古重建。破坏兼容的改动要附一条迁移说明和一个废弃窗口(遵循 `deprecation-and-migration` skill)。本节是版本与 changelog 的契约,供审查通过、准备发布时使用。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "等功能做完再提交" | 一个巨型提交无法评审、调试或回滚。每个切片都提交一次。 |
| "消息无所谓" | 消息就是文档。未来的你(和未来的 agent)需要理解改了什么、为什么改。 |
| "我之后会一起 squash" | Squash 会毁掉开发脉络。宁可从一开始就保持干净的增量提交。 |
| "分支增加负担" | 短生命周期分支是免费的,能防止冲突的工作相撞。长分支才是问题——1-3 天内合并。 |
| "这个改动我之后再拆" | 大改动更难评审、部署风险更高、更难回滚。提交前就拆,而不是提交后。 |
| "我不需要 .gitignore" | 直到带生产密钥的 `.env` 被提交上去。立刻设好它。 |
| "只是个小修复,升个 patch" | 检查消费方能观察到什么。他们所依赖的行为改动就是 major,不管 diff 多小。 |
| "changelog 就是 commit log" | 提交是给你看的;changelog 是给消费方看的,按影响策展。从原始提交生成会埋没真正重要的东西。 |
| "发布的时候再写 changelog" | 到那时影响全靠记忆重建,一半都漏了。跟着改动一起写条目。 |

## 危险信号

- 大量未提交的改动在堆积
- 像 "fix"、"update"、"misc" 这样的提交消息
- 格式化改动和行为改动混在一起
- 项目里没有 `.gitignore`
- 提交了 `node_modules/`、`.env` 或构建产物
- 与 main 显著发散的长生命周期分支
- 向共享分支强推
- 破坏兼容的改动却以 minor 或 patch 版本号发布
- 一次没有 tag 的发布,或一个与 tag 不同步、被手工编辑的版本号
- 一次面向用户的发布没有 changelog 条目,或一份只是把 commit 消息倒进去的 changelog

## 验证

对每一次提交:

- [ ] 提交只做一件逻辑上的事
- [ ] 消息解释了为什么,遵循类型约定
- [ ] 提交前测试通过
- [ ] diff 里没有密钥
- [ ] 没有把纯格式化改动和行为改动混在一起
- [ ] `.gitignore` 覆盖了标准的排除项

对每一次发布(任何有消费方的东西):

- [ ] 版本递增与改动匹配:破坏兼容 → major,新增 → minor,修复 → patch
- [ ] 发布已打 tag,版本号从 tag 派生,而非手工编辑到不同步
- [ ] changelog 针对此版本有一条经过策展、人类可读、按影响分组的条目
