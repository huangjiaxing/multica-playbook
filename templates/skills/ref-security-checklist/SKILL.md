---
name: ref-security-checklist
description: |
  共享规范：security-checklist。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-security-checklist` skill 引用。

# 安全清单

Web 应用安全的速查参考。配合 `security-and-hardening` skill 使用。

## 目录

- [威胁建模(从这里开始)](#威胁建模从这里开始)
- [提交前检查](#提交前检查)
- [认证](#认证)
- [授权](#授权)
- [输入校验](#输入校验)
- [安全响应头](#安全响应头)
- [CORS 配置](#cors-配置)
- [数据保护](#数据保护)
- [依赖安全](#依赖安全)
- [AI / LLM 安全](#ai--llm-安全)
- [错误处理](#错误处理)
- [OWASP Top 10 速查](#owasp-top-10-速查)
- [OWASP Top 10 for LLMs 速查](#owasp-top-10-for-llms-速查)

## 威胁建模(从这里开始)

在动用各种防护手段之前,先花五分钟像攻击者一样思考:

- [ ] 梳理信任边界(请求、上传、webhook、第三方 API、LLM 输出,以及由你不掌控的进程写下的本地值)
- [ ] 明确资产(凭据、PII、支付数据、管理员操作、资金流动)
- [ ] 对每个边界跑一遍 STRIDE(欺骗 Spoofing、篡改 Tampering、抵赖 Repudiation、信息泄露 Info disclosure、拒绝服务 DoS、提权 Elevation)
- [ ] 在用例旁边写好滥用用例("我会怎么滥用这个功能?")

## 提交前检查

- [ ] 代码中无密钥(`git diff --cached -i -G'password|secret|api_key|token' --name-only`——只列出 staged diff 命中的文件名,绝不打印密钥原值;有输出就先去看这些文件再提交)
- [ ] `.gitignore` 覆盖:`.env`、`.env.local`、`*.pem`、`*.key`
- [ ] `.env.example` 使用占位值(而非真实密钥)

## 认证

- [ ] 密码使用 bcrypt(≥12 轮)、scrypt 或 argon2 做哈希
- [ ] 会话 cookie:`httpOnly`、`secure`、`sameSite: 'lax'`
- [ ] 配置会话过期(合理的 max-age)
- [ ] 登录接口做限流(每 15 分钟 ≤10 次尝试)
- [ ] 密码重置令牌:有时效(≤1 小时)、一次性使用
- [ ] 多次失败后锁定账户(可选,并附通知)
- [ ] 敏感操作支持 MFA(可选但推荐)

## 授权

- [ ] 每个受保护接口都做认证检查
- [ ] 每次资源访问都校验归属/角色(防止 IDOR)
- [ ] 管理员接口要求验证管理员角色
- [ ] API key 限定为最小必要权限
- [ ] JWT 令牌经过校验(签名、过期时间、签发者)

## 输入校验

- [ ] 所有用户输入在系统边界处校验(API 路由、表单处理器)
- [ ] 校验使用允许列表(allowlist)而非拒绝列表(denylist)
- [ ] 约束字符串长度(最小/最大)
- [ ] 校验数值范围
- [ ] 用合适的库校验 email、URL 和日期格式
- [ ] 文件上传:限制类型、限制大小、校验内容
- [ ] SQL 查询参数化(不做字符串拼接)
- [ ] HTML 输出做编码(使用框架的自动转义)
- [ ] 重定向前校验 URL(防止开放重定向)
- [ ] 服务端发起的 URL 请求走允许列表;屏蔽私有/保留 IP(防止 SSRF)
- [ ] 破坏性路径操作(删除/移动/覆盖):已解析 symlink、位于允许列表根下、满足最小深度、在调用前读到归属证据

### 破坏性路径操作

对一个由数据命名的目标做限定(containment)。先解析、再决定——并且把结果当作候选,而非授权:

`typescript
import { realpath, readFile } from 'node:fs/promises';
import { resolve, relative, isAbsolute, join, sep } from 'node:path';

const ALLOWED_ROOTS = ['/var/lib/myapp/sessions']; // an allowlist, not a pattern
const MIN_DEPTH = 1;                               // so a root is never the target

async function resolveDeletable(candidate: string, expectedOwner: string) {
  const target = await realpath(resolve(candidate)); // symlinks resolved BEFORE the check
  const inRoot = ALLOWED_ROOTS.some((root) => {
    const rel = relative(root, target);
    // `rel === '..'` / `'../'` only — a plain `startsWith('..')` would also
    // reject a legitimate child named `..cache`.
    if (rel === '' || rel === '..' || rel.startsWith(`..${sep}`) || isAbsolute(rel)) return false;
    return rel.split(sep).length >= MIN_DEPTH;
  });
  if (!inRoot) throw new Error(`refusing: outside allowed roots (${target})`);

  const owner = await readFile(join(target, '.owner'), 'utf8').catch( => null);
  if (owner?.trim !== expectedOwner) throw new Error(`refusing: unproven owner (${target})`);
  return target;
}
`

这段代码做不到的事,必须在复制它的地方一并说明:

- **标记文件是自我证明。** 任何能在根下写入的东西都能写 `.owner`。`expectedOwner` 必须来自已认证的状态,且标记需要完整性保护(严格的属主权限,或一个 MAC)之后才算授权;否则它只是对一个误推导出的目标做的一致性检查。
- **返回一条路径就留下了 check/use 竞态。** 凡是不可信进程能在检查与调用之间换掉祖先目录的地方,就要在文件描述符上操作,使用 no-follow、限定在根之下的语义,或者保证层级结构在整个期间不可变。

## 安全响应头

`
Content-Security-Policy: default-src 'self'; script-src 'self'
Strict-Transport-Security: max-age=31536000; includeSubDomains
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
X-XSS-Protection: 0  (disabled, rely on CSP)
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=, microphone=, geolocation=
`

## CORS 配置

`typescript
// Restrictive (recommended)
cors({
  origin: ['https://yourdomain.com', 'https://app.yourdomain.com'],
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization'],
})

// NEVER use in production:
cors({ origin: '*' })  // Allows any origin
`

## 数据保护

- [ ] API 响应中排除敏感字段(`passwordHash`、`resetToken` 等)
- [ ] 不记录敏感数据(密码、令牌、完整信用卡号)
- [ ] PII 静态加密(如法规要求)
- [ ] 所有对外通信走 HTTPS
- [ ] 数据库备份加密
- [ ] 个人数据已分级、按明确目的收集并最小化
- [ ] 个人数据有保留期限和能用的删除路径(含备份、缓存、索引)
- [ ] 按要求支持导出/删除(数据主体)请求;向第三方共享有同意和数据处理协议

## 依赖安全

首先定位**安装边界**。如果该包被上级的 `workspaces` 声明匹配到,就用那个 workspace 根;否则用同时拥有自身清单和依赖图的最近项目根。在该边界处,交叉核对 `packageManager`(若存在)、lockfile 和 CI 命令。若三者不一致,或该处存在多个相互竞争的管理器 lockfile,则停止。只有当嵌套项目位于上级 workspace 之外时,它才算独立;独立的子项目可以合理地使用不同的管理器。

| 管理器/版本信号 | 冻结/不可变的 CI 安装 | 已知漏洞审计 |
|---|---|---|
| npm(`package-lock.json` 或 `npm-shrinkwrap.json`) | `npm ci` | `npm audit` |
| pnpm | `pnpm install --frozen-lockfile` | `pnpm audit` |
| Yarn 2+ | `yarn install --immutable` | `yarn npm audit -A -R` |
| Yarn 1 | `yarn install --frozen-lockfile` | `yarn audit` |

对于未列出的管理器或版本,查阅其官方文档;不要用其他管理器的命令或更新的默认值来替代。

### 安装脚本关卡

绝不要通过在默认行为尚未核实的客户端上先执行一次普通安装,来"顺便发现"依赖的生命周期脚本。

1. 以禁用依赖脚本的方式引导,或采用有文档记录的默认拒绝策略加上失败即拒(fail-closed)的强制执行。
2. 在批准前检查确切的脚本源码和包版本。
3. 在安装边界处记录范围最窄的原生允许/拒绝策略,并提交入库。
4. 使用该策略执行一次干净的冻结/不可变安装,并验证所需的包仍能正常构建。

**时间点快照:**包管理器的默认行为和命令名变化很快。在依赖此表之前,先对照所固定客户端的当前官方文档核实。

| 管理器版本 | 原生策略 |
|---|---|
| npm 未启用经核实的细粒度批准 | 用 `npm ci --ignore-scripts` 引导,或在需要项目级阻断时持久化 `ignore-scripts=true`。在允许任何已评审的依赖脚本之前,保持脚本禁用或有意升级。 |
| npm 11.18.x(在 11.18.0 上核实) | 默认情况下未评审的依赖脚本会带警告运行。在普通安装前强制 `strict-allow-scripts=true`,然后从安装边界处使用不感知 workspace 的 `npm install-scripts ls`;批准按版本固定,拒绝按包名全局生效。 |
| npm 12.x(在 12.0.1 上核实) | 默认情况下未评审的依赖脚本会被跳过;`strict-allow-scripts=true` 会让其存在在执行前就使安装失败。使用同样的 `npm install-scripts` 评审与批准流程。 |
| pnpm 11+ | 使用 `pnpm approve-builds` 并提交 `allowBuilds` 决策;`strictDepBuilds` 默认为 `true`,因此未评审的构建会失败。 |
| pnpm 10.26–10.x | 显式配置 `allowBuilds`,或结合旧版 `onlyBuiltDependencies` / `ignoredBuiltDependencies` 列表使用 `pnpm approve-builds`。设置 `strictDepBuilds: true`;其 v10 默认值为 `false`。 |
| pnpm 10.1–10.25 | `pnpm approve-builds` 记录旧版列表;在支持处(10.3+)启用 `strictDepBuilds`。 |
| 更旧或未知的 pnpm | 用 `pnpm install --frozen-lockfile --ignore-scripts` 引导。除非所固定版本有文档记录可强制执行的策略,否则保持脚本禁用。 |
| Yarn 4.14+ | 依赖的 postinstall 默认禁用。仅用顶层 `dependenciesMeta.<package>.built: true` 授予必要的例外。 |
| Yarn 2–4.13 | 在 `.yarnrc.yml` 中设置 `enableScripts: false`,然后仅用顶层 `dependenciesMeta.<package>.built: true` 授予必要的例外;不要全局启用脚本。 |
| Yarn 1 | 用 `yarn install --ignore-scripts` 引导;除非每个必要例外都在所固定客户端有文档记录的流程下经过评审,否则保持脚本禁用。 |

权威查证:[npm install-scripts](https://docs.npmjs.com/cli/v11/commands/npm-install-scripts/)、[install policy](https://docs.npmjs.com/cli/v11/commands/npm-install/) 和 [CLI releases](https://github.com/npm/cli/releases);[pnpm approve-builds](https://pnpm.io/cli/approve-builds) 和 [build settings](https://pnpm.io/settings#allowbuilds);[Yarn security](https://yarnpkg.com/features/security) 和 [manifest](https://yarnpkg.com/configuration/manifest#dependenciesMeta)。

**供应链卫生**(漏洞审计无法捕获新出现的恶意包):
- [ ] 每个项目/workspace 根有且仅有一个权威 lockfile 被提交,且 CI 从不重写它
- [ ] critical/high 级别的发现按可达性分诊;延后处理需有理由和复审日期
- [ ] 强制审计修复(`npm audit fix --force` 或等价命令)绝不自动执行;修复的 diff 和 changelog 都经过评审
- [ ] 在管理器支持处,校验 registry 签名/来源(provenance)
- [ ] 依赖的生命周期脚本在首次执行前被阻断,只通过所固定管理器的原生策略批准
- [ ] 新依赖就归属、维护状况、发布时长、来源、传递依赖图和 typosquatting 进行评审

## AI / LLM 安全

对于任何调用 LLM 的功能(聊天机器人、摘要器、agent、RAG):

- [ ] 将模型输出视为不可信 —— 绝不直接进入 `eval`/SQL/shell/`innerHTML`/文件路径
- [ ] 假定存在提示注入(prompt injection);权限在代码中强制执行,而非在系统提示中
- [ ] 密钥、跨租户数据和完整系统提示都不进入上下文窗口
- [ ] 工具/agent 权限受限;破坏性或不可逆操作需确认
- [ ] 设置 token、速率和递归/循环上限(约束消耗)

## 错误处理

`typescript
// Production: generic error, no internals
res.status(500).json({
  error: { code: 'INTERNAL_ERROR', message: 'Something went wrong' }
});

// NEVER in production:
res.status(500).json({
  error: err.message,
  stack: err.stack,         // Exposes internals
  query: err.sql,           // Exposes database details
});
`

## OWASP Top 10 速查

编号按 [OWASP Top 10:2025](https://owasp.org/Top10/2025/)。引用某一类时带上年份(`A06:2025`),因为 2021 版里好几个同名类别的编号不同。

| # | 漏洞 | 防护 |
|---|---|---|
| A01 | 失效的访问控制(现已包含 SSRF) | 每个接口做认证检查、校验归属;服务端拉取的 URL 走允许列表校验、限制出站请求 |
| A02 | 安全配置错误 | 安全响应头、最小权限、安全默认值 |
| A03 | 软件供应链失效 | 所在生态的依赖审计(`npm audit`、`pip-audit`、OWASP Dependency-Check……)、保持依赖更新、精简依赖、评审新包及其安装脚本 |
| A04 | 加密失败 | HTTPS、强哈希、代码中无密钥 |
| A05 | 注入 | 参数化查询、输入校验 |
| A06 | 不安全的设计 | 威胁建模、规格驱动开发 |
| A07 | 认证失败 | 强密码、限流、会话管理 |
| A08 | 软件或数据完整性失败 | 校验更新、签名产物、不反序列化不可信数据 |
| A09 | 安全日志与告警失败 | 记录安全事件并对其告警、不记录密钥 |
| A10 | 异常状况处理不当 | 失败即关闭(fail closed)、处理每条错误路径、错误响应体保持通用 |

## OWASP Top 10 for LLMs 速查

适用于带 LLM 功能的应用。参见 [OWASP GenAI Security Project](https://genai.owasp.org/llm-top-10/)。

| ID | 风险 | 防护 |
|---|---|---|
| LLM01 | 提示注入 | 不要把系统提示当作边界;在代码中强制权限 |
| LLM02 | 敏感信息泄露 | 密钥/PII 不进入提示;过滤输出 |
| LLM03 | 供应链 | 像对待任何依赖一样审查模型、数据集和插件 |
| LLM04 | 数据与模型投毒 | 使用可信的模型来源、校验完整性;审查微调和 RAG 数据 |
| LLM05 | 不当的输出处理 | 将模型输出视为不可信;做校验、参数化、编码 |
| LLM06 | 过度自主(Excessive Agency) | 限定工具权限;对破坏性操作做确认 |
| LLM07 | 系统提示泄露 | 假定系统提示会泄露;不要在其中放密钥 |
| LLM08 | 向量与嵌入缺陷 | 按租户隔离 RAG 嵌入;索引前校验文档 |
| LLM09 | 错误信息(Misinformation) | 用引用来支撑回答;校验关键论断;保留人工介入 |
| LLM10 | 无界消耗 | 限制 token、请求速率和循环/递归深度 |
