---
name: ci-cd-and-automation
description: |
  自动化 CI/CD 流水线搭建。当搭建或修改构建、部署流水线时使用。当你需要自动化质量门禁、在 CI 里配置测试执行器,或制定部署策略时使用。

  触发条件:当用户提到以下意图时激活——
  - "搭一套 CI" / "配置流水线" / "加个 GitHub Actions"
  - "自动跑测试 / lint / 构建" / "加质量门禁"
  - "CI 挂了帮我看看" / "流水线失败"
  - "部署流程怎么做" / "怎么自动部署"
---

# CI/CD and Automation(CI/CD 与自动化)

## 概述

把质量门禁自动化,让任何改动不通过测试、lint、类型检查和构建就无法进入生产环境。CI/CD 是其他所有 skill 的执行机制——它能抓住人和 agent 遗漏的东西,而且对每一次改动都稳定地做到这一点。

**左移(Shift Left):** 尽可能早地在流水线中抓住问题。一个在 lint 阶段被抓住的 bug 只花几分钟;同一个 bug 到了生产环境要花几小时。把检查往上游移——静态分析先于测试,测试先于预发,预发先于生产。

**更快即更安全:** 更小的批量和更频繁的发布降低而非增加风险。一次 3 个改动的部署比一次 30 个改动的部署更容易排查。频繁发布本身也建立起对发布流程的信心。

## 何时使用

- 为新项目搭建 CI 流水线
- 新增或修改自动化检查
- 配置部署流水线
- 当某次改动应触发自动化验证时
- 排查 CI 失败

## 质量门禁流水线

每次改动在合并前都要经过这些门禁:

`
Pull Request Opened
    │
    ▼
┌─────────────────┐
│   LINT CHECK     │  eslint, prettier
│   ↓ pass         │
│   TYPE CHECK     │  tsc --noEmit
│   ↓ pass         │
│   UNIT TESTS     │  jest/vitest
│   ↓ pass         │
│   BUILD          │  npm run build
│   ↓ pass         │
│   INTEGRATION    │  API/DB tests
│   ↓ pass         │
│   E2E (optional) │  Playwright/Cypress
│   ↓ pass         │
│   SECURITY AUDIT │  npm audit
│   ↓ pass         │
│   BUNDLE SIZE    │  bundlesize check
└─────────────────┘
    │
    ▼
  Ready for review
`

**任何门禁都不能跳过。** 如果 lint 失败,就修 lint——不要禁用规则。如果测试失败,就修代码——不要跳过测试。

## GitHub Actions 配置

### 基础 CI 流水线

`yaml
# .github/workflows/ci.yml
name: CI

on:
  pull_request:
    branches: [main]
  push:
    branches: [main]

jobs:
  quality:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6

      - uses: actions/setup-node@v6
        with:
          node-version: '22'
          cache: 'npm'

      - name: Install dependencies
        run: npm ci

      - name: Lint
        run: npm run lint

      - name: Type check
        run: npx tsc --noEmit

      - name: Test
        run: npm test -- --coverage

      - name: Build
        run: npm run build

      - name: Security audit
        run: npm audit --audit-level=high
`

### 带数据库的集成测试

`yaml
  integration:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env:
          POSTGRES_DB: testdb
          POSTGRES_USER: ci_user
          POSTGRES_PASSWORD: ${{ secrets.CI_DB_PASSWORD }}
        ports:
          - 5432:5432
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5

    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with:
          node-version: '22'
          cache: 'npm'
      - run: npm ci
      - name: Run migrations
        run: npx
        env:
          DATABASE_URL: postgresql://ci_user:${{ secrets.CI_DB_PASSWORD }}@localhost:5432/testdb
      - name: Integration tests
        run: npm run test:integration
        env:
          DATABASE_URL: postgresql://ci_user:${{ secrets.CI_DB_PASSWORD }}@localhost:5432/testdb
`

> **注意:** 即便是仅用于 CI 的测试数据库,凭据也要用 GitHub Secrets 而非硬编码值。这能养成好习惯,也能防止测试凭据在其他场景被意外复用。

### E2E 测试

`yaml
  e2e:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with:
          node-version: '22'
          cache: 'npm'
      - run: npm ci
      - name: Install Playwright
        run: npx playwright install --with-deps chromium
      - name: Build
        run: npm run build
      - name: Run E2E tests
        run: npx playwright test
      - uses: actions/upload-artifact@v6
        if: failure
        with:
          name: playwright-report
          path: playwright-report/
`

## 把 CI 失败反馈给 agent

CI 配合 AI agent 的威力在于这个反馈循环。当 CI 失败时:

`
CI fails
    │
    ▼
Copy the failure output
    │
    ▼
Feed it to the agent:
"The CI pipeline failed with this error:
[paste specific error]
Fix the issue and verify locally before pushing again."
    │
    ▼
Agent fixes → pushes → CI runs again
`

**关键模式:**

`
Lint failure → Agent runs `npm run lint -- --fix` and commits
Type error  → Agent reads the error location and fixes the type
Test failure → Agent follows debugging-and-error-recovery skill
Build error → Agent checks config and dependencies
`

## 部署策略

### 预览部署(Preview Deployments)

每个 PR 都获得一个用于手动测试的预览部署:

`yaml
# Deploy preview on PR (Vercel/Netlify/etc.)
deploy-preview:
  runs-on: ubuntu-latest
  if: github.event_name == 'pull_request'
  steps:
    - uses: actions/checkout@v6
    - name: Deploy preview
      run: npx vercel --token=${{ secrets.VERCEL_TOKEN }}
`

### 功能开关(Feature Flags)

功能开关把"部署"和"发布"解耦。把未完成或有风险的功能藏在开关后面部署,这样你可以:

- **发布代码但不启用它。** 尽早合入 main,准备好了再启用。
- **不重新部署就回滚。** 关掉开关,而不是回退代码。
- **金丝雀发布新功能。** 先对 1% 用户启用,再到 10%,再到 100%。
- **做 A/B 测试。** 对比开启与关闭该功能时的行为。

`typescript
// Simple feature flag pattern
if (featureFlags.isEnabled('new-checkout-flow', { userId })) {
  return renderNewCheckout;
}
return renderLegacyCheckout;
`

**开关生命周期:** 创建 → 启用做测试 → 金丝雀 → 全量放量 → 移除开关和无用代码。永远活着的开关会变成技术债——创建时就设一个清理日期。

### 分阶段灰度发布

`
PR merged to main
    │
    ▼
  Staging deployment (auto)
    │ Manual verification
    ▼
  Production deployment (manual trigger or auto after staging)
    │
    ▼
  Monitor for errors (15-minute window)
    │
    ├── Errors detected → Rollback
    └── Clean → Done
`

### 回滚方案

每次部署都应该是可回滚的:

`yaml
# Manual rollback workflow
name: Rollback
on:
  workflow_dispatch:
    inputs:
      version:
        description: 'Version to rollback to'
        required: true

jobs:
  rollback:
    runs-on: ubuntu-latest
    steps:
      - name: Rollback deployment
        env:
          VERSION: ${{ inputs.version }}
          VERCEL_TOKEN: ${{ secrets.VERCEL_TOKEN }}
        run: |
          # Deploy the specified previous version. Pass the input through env,
          # never interpolate it into the script (shell injection). The runner
          # has no Vercel login, so the CLI needs the token explicitly.
          npx vercel rollback "$VERSION" --token "$VERCEL_TOKEN" --yes
`

## 环境管理

`
.env.example       → 提交(给开发者的模板)
.env                → 不提交(本地开发)
.env.test           → 提交(测试环境,无真实密钥)
CI secrets          → 存于 GitHub Secrets / vault
Production secrets  → 存于部署平台 / vault
`

CI 绝不应持有生产密钥。CI 测试要用独立的密钥。

## CI 之外的自动化

### Dependabot / Renovate

`yaml
# .github/dependabot.yml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
    open-pull-requests-limit: 5
`

### 构建警长(Build Cop)角色

指定一个人负责保持 CI 为绿。构建挂掉时,构建警长的职责是修复或回退——而不是让引入问题的那个人来负责。这能防止在人人都以为别人会修的情况下,坏掉的构建不断堆积。

### PR 检查项

- **必需评审:** 合并前至少 1 个 approval
- **必需状态检查:** 合并前 CI 必须通过
- **分支保护:** 禁止向 main 强推
- **自动合并:** 若所有检查通过且已 approve,自动合并

## CI 优化

当流水线超过 10 分钟时,按影响大小依次采用这些策略:

`
Slow CI pipeline?
├── Cache dependencies
│   └── Use the setup-node cache option (or actions/cache) for the package manager cache, not node_modules
├── Run jobs in parallel
│   └── Split lint, typecheck, test, build into separate parallel jobs
├── Only run what changed
│   └── Use path filters to skip unrelated jobs (e.g., skip e2e for docs-only PRs)
├── Use matrix builds
│   └── Shard test suites across multiple runners
├── Optimize the test suite
│   └── Remove slow tests from the critical path, run them on a schedule instead
└── Use larger runners
    └── GitHub-hosted larger runners or self-hosted for CPU-heavy builds
`

**示例:缓存与并行**
`yaml
jobs:
  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with: { node-version: '22', cache: 'npm' }
      - run: npm ci
      - run: npm run lint

  typecheck:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with: { node-version: '22', cache: 'npm' }
      - run: npm ci
      - run: npx tsc --noEmit

  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-node@v6
        with: { node-version: '22', cache: 'npm' }
      - run: npm ci
      - run: npm test -- --coverage
`

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "CI 太慢了" | 优化流水线(见下方 CI 优化),别跳过它。5 分钟的流水线能省掉几小时的调试。 |
| "这个改动很小,跳过 CI" | 小改动照样能弄挂构建。反正 CI 对小改动本来就快。 |
| "这个测试不稳定,重跑一下就行" | 不稳定的测试会掩盖真实 bug,还浪费所有人的时间。修掉它的不稳定性。 |
| "CI 之后再加" | 没有 CI 的项目会不断累积坏掉的状态。第一天就把它搭起来。 |
| "手动测试就够了" | 手动测试无法规模化,也不可重复。能自动化的就自动化。 |

## 危险信号

- 项目里没有 CI 流水线
- CI 失败被忽略或消音
- 为了让流水线通过而在 CI 里禁用测试
- 生产部署没经过预发验证
- 没有回滚机制
- 密钥存在代码或 CI 配置文件里(而非密钥管理器)
- CI 耗时很长却没有任何优化努力

## 验证

搭建或修改 CI 后:

- [ ] 所有质量门禁齐全(lint、类型、测试、构建、审计)
- [ ] 流水线在每个 PR 和推送到 main 时运行
- [ ] 失败会阻止合并(已配置分支保护)
- [ ] CI 结果能反馈进开发循环
- [ ] 密钥存于密钥管理器,而非代码中
- [ ] 部署有回滚机制
- [ ] 测试套件的流水线在 10 分钟内跑完
