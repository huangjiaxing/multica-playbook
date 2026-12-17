# 加固模式(Hardening Patterns)

`security-and-hardening` skill 的代码模式与决策辅助。skill 正文陈述每条规则;本文件给出每条规则的一种具体实现。写到哪段代码时再打开对应的节——不需要从头读到尾。

> **技术栈中立:** 下文代码示例用 Node/Express,原则语言无关。用于 Java 服务时换成等价实践:参数化查询用 MyBatis 的 `#{}`(绝不用 `${}` 拼接用户输入),Schema 校验用 Bean Validation(`@Valid` + `@NotBlank`/`@Size` 等),共享限流用 Redis + Lua 或 Redisson 的 `RRateLimiter`,依赖审计用 OWASP Dependency-Check 等 Maven/Gradle 插件。

共享清单(威胁建模、提交前检查、安全响应头、CORS、包管理器矩阵、安装脚本关卡,以及 OWASP 速查表)在 `ref-security-checklist`。

## OWASP Top 10 防护模式

这些是防护模式,不是排名。2025 版的编号见 `ref-security-checklist`。

### 注入

SQL、NoSQL、OS 命令同理。

`typescript
// BAD: SQL injection via string concatenation
const query = `SELECT * FROM users WHERE id = '${userId}'`;

// GOOD: Parameterized query
const user = await db.query('SELECT * FROM users WHERE id = $1', [userId]);

// GOOD: ORM with parameterized input
const user = await
`

### 认证失效

`typescript
// Password hashing
import { hash, compare } from 'bcrypt';

const SALT_ROUNDS = 12;
const hashedPassword = await hash(plaintext, SALT_ROUNDS);
const isValid = await compare(plaintext, hashedPassword);

// Session management
const SESSION_SECRET = process.env.SESSION_SECRET;  // From environment, not code
if (!SESSION_SECRET) throw new Error('SESSION_SECRET not configured');
app.use(session({
  secret: SESSION_SECRET,
  resave: false,
  saveUninitialized: false,
  cookie: {
    httpOnly: true,     // Not accessible via JavaScript
    secure: true,       // HTTPS only
    sameSite: 'lax',    // CSRF protection
    maxAge: 24 * 60 * 60 * 1000,  // 24 hours
  },
}));
SESSION_SECRET` 缺失时要在启动时就失败:否则服务照常起来,却对每个请求都回 500。

### 跨站脚本(XSS)

`typescript
// BAD: Rendering user input as HTML
element.innerHTML = userInput;

// GOOD: Use framework auto-escaping (React does this by default)
return <div>{userInput}</div>;

// If you MUST render HTML, sanitize first
import DOMPurify from 'dompurify';
const clean = DOMPurify.sanitize(userInput);
`

### 访问控制失效

`typescript
// Always check authorization, not just authentication
app.patch('/api/tasks/:id', authenticate, async (req, res) => {
  const task = await taskService.findById(req.params.id);
  if (!task) {
    return res.status(404).json({
      error: { code: 'NOT_FOUND', message: 'Task not found' }
    });
  }

  // Check that the authenticated user owns this resource
  if (task.ownerId !== req.user.id) {
    return res.status(403).json({
      error: { code: 'FORBIDDEN', message: 'Not authorized to modify this task' }
    });
  }

  // Proceed with update
  const updated = await taskService.update(req.params.id, req.body);
  return res.json(updated);
});
`

### 安全配置错误

`typescript
// Security headers (use helmet for Express)
import helmet from 'helmet';
app.use(helmet);

// Content Security Policy
app.use(helmet.contentSecurityPolicy({
  directives: {
    defaultSrc: ["'self'"],
    scriptSrc: ["'self'"],
    styleSrc: ["'self'", "'unsafe-inline'"],  // Tighten if possible
    imgSrc: ["'self'", 'data:', 'https:'],
    connectSrc: ["'self'"],
  },
}));

// CORS — restrict to known origins
app.use(cors({
  origin: process.env.ALLOWED_ORIGINS?.split(',') || 'http://localhost:3000',
  credentials: true,
}));
`

### 敏感数据暴露

`typescript
// Never return sensitive fields in API responses
function sanitizeUser(user: UserRecord): PublicUser {
  const { passwordHash, resetToken, ...publicFields } = user;
  return publicFields;
}

// Use environment variables for secrets
const API_KEY = process.env.STRIPE_API_KEY;
if (!API_KEY) throw new Error('STRIPE_API_KEY not configured');
`

### 服务端请求伪造(SSRF)

任何时候服务端去拉取一个用户能影响的 URL——webhook、"从 URL 导入"、图片代理、链接预览——攻击者都能把它对准内部服务(云元数据、`localhost`、私有 IP)。

**不完整示例——只做了 URL 预校验。** 下面的检查能在校验时拒绝不允许的 URL 和地址,但没有把之后的连接绑定到这些地址上。不要把它当作完整的 SSRF 防御照抄。

`typescript
// BAD: fetch whatever the user gives you
await fetch(req.body.webhookUrl);

// PARTIAL: allowlist scheme + host, reject private/reserved IPs before connecting
import { lookup } from 'node:dns/promises';
import ipaddr from 'ipaddr.js';

const ALLOWED_HOSTS = new Set(['hooks.example.com']);

async function prevalidateUrl(raw: string): Promise<URL> {
  const url = new URL(raw);
  if (url.protocol !== 'https:') throw new Error('https only');
  if (!ALLOWED_HOSTS.has(url.hostname)) throw new Error('host not allowed');
  // Resolve ALL records; a single private/reserved address fails the check.
  const addrs = await lookup(url.hostname, { all: true });
  if (addrs.some((a) => ipaddr.parse(a.address).range !== 'unicast')) {
    throw new Error('private/reserved IP');
  }
  return url;
}

// INCOMPLETE: fetch resolves DNS again; the checked addresses are not pinned.
await fetch(await prevalidateUrl(req.body.webhookUrl), { redirect: 'error' });
range !== 'unicast'` 这个检查覆盖了 loopback、link-local `169.254.169.254`(云元数据,头号 SSRF 目标)、私有和 unique-local 范围,横跨 IPv4 和 IPv6。

**对不可信 URL 使用前,先补上检查与连接之间的缺口。** 攻击者用一个短 TTL 记录,可以在校验和连接之间重绑定到一个内部 IP。使用只连接已校验地址的 HTTP transport,或在连接时强制执行目的地策略的过滤 transport。HTTP `Host` 头、TLS SNI 和证书校验保留原始主机名;保持禁用重定向,并对重试和回退连接执行同样的策略。参见 [OWASP SSRF Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html#domain-name)。

## 输入校验模式

### 在边界做 Schema 校验

`typescript
import { z } from 'zod';

const CreateTaskSchema = z.object({
  title: z.string.max(200).trim.min(1),
  description: z.string.max(2000).optional,
  priority: z.enum(['low', 'medium', 'high']).default('medium'),
  dueDate: z.string.datetime.optional,
});

// Validate at the route handler
app.post('/api/tasks', async (req, res) => {
  const result = CreateTaskSchema.safeParse(req.body);
  if (!result.success) {
    return res.status(422).json({
      error: {
        code: 'VALIDATION_ERROR',
        message: 'Invalid input',
        details: result.error.flatten,
      },
    });
  }
  // result.data is now typed and validated
  const task = await taskService.create(result.data);
  return res.status(201).json(task);
});
`

### 文件上传安全

`typescript
// Restrict file types and sizes
const ALLOWED_TYPES = ['image/jpeg', 'image/png', 'image/webp'];
const MAX_SIZE = 5 * 1024 * 1024; // 5MB

function validateUpload(file: UploadedFile) {
  if (!ALLOWED_TYPES.includes(file.mimetype)) {
    throw new ValidationError('File type not allowed');
  }
  if (file.size > MAX_SIZE) {
    throw new ValidationError('File too large (max 5MB)');
  }
  // Don't trust the file extension — check magic bytes if critical
}
`

### 对派生路径的破坏性操作

一次删除、移动或覆盖有多安全,取决于给出其目标的那个值有多安全。从内核、job payload 或兄弟服务读到这个值,只能证明它*从哪里到达*,证明不了*谁写下了它*——另一个进程的命令行与表单字段一样是攻击者可控的。形状检查("绝对路径、至少一层目录深")证明的是格式合法,却常被误当成授权;清理例程删掉根目录而不是叶子,就是这么来的。

破坏性调用之前,三条必须同时满足:解析后的目标位于一个**允许列表中的根**之下(在解析 symlink 之后比较,绝不在原始字符串上比较);它至少在该根**之下一层**,这样根本身永远不会成为目标;并且它带有**属于你的证据**,这份证据要在操作*之前*、也在任何会移除它的拆卸动作之前读取——否则"不存在"和"不是我的"将无法区分。拒绝时,记录被拒的目标然后停下:一个回退到更宽泛默认路径的清理例程,正是这道防线要防的那种失败。完整示例见 `ref-security-checklist`。

两条限制,因为这个检查看起来比实际更强。树内的标记文件是自我证明——任何能写入那里的东西都能写这个标记——所以预期 owner 必须来自已认证的状态,且标记需要完整性保护(严格的属主权限,或一个 MAC)之后才算得上授权。另外,解析一条路径之后再按*名字*去操作,在任何不可信进程能换掉祖先目录的地方都是一个 check/use 竞态:在共享卷上,用文件描述符持有目标并使用 no-follow、限定在根之下的操作,或者确保层级结构在整个期间不会变动。

## 依赖审计分诊

包管理器的审计报告已知的安全公告;它们并不能证明一个包可信,也不能证明有漏洞的代码可达。用这棵决策树:

`
The native package-manager audit reports a vulnerability
├── Severity: critical or high
│   ├── Is the vulnerable code reachable in runtime, build, test, or deployment paths?
│   │   ├── YES --> Fix immediately (update, patch, or replace the dependency)
│   │   └── NO (confirmed unused across those paths) --> Fix soon, but not a blocker
│   └── Is a fix available?
│       ├── YES --> Update to the patched version
│       └── NO --> Check for workarounds, consider replacing the dependency, or add to allowlist with a review date
├── Severity: moderate
│   ├── Reachable in production? --> Fix in the next release cycle
│   └── Dev-only? --> Fix when convenient, track in backlog
└── Severity: low
    └── Track and fix during regular dependency updates
`

**关键问题:**
- 有漏洞的那个函数在你的代码路径里真的被调用了吗?
- 这个依赖是运行时依赖还是仅开发时依赖?
- 在你的部署上下文里,这个漏洞可被利用吗(例如一个服务端漏洞出现在纯客户端应用里)?

当你推迟修复时,记录下原因并设一个复查日期。

## 限流

`typescript
import rateLimit from 'express-rate-limit';

// General API rate limit
app.use('/api/', rateLimit({
  windowMs: 15 * 60 * 1000, // 15 minutes
  max: 100,                   // 100 requests per window
  standardHeaders: true,
  legacyHeaders: false,
}));

// Stricter limit for auth endpoints
app.use('/api/auth/', rateLimit({
  windowMs: 15 * 60 * 1000,
  max: 10,  // 10 attempts per 15 minutes
}));
`

**只要进程不止一个,就要在共享存储里计数。** `express-rate-limit` 默认把计数器放在进程内存里。在负载均衡后面,每个实例各自持有一份计数,实际生效的上限就变成 `max × 实例数`;在 serverless 或 edge 运行时,每次全新的调用都从零开始,所以上面那条认证限流可能永远不会触发。传入一个共享 `store`(经 `rate-limit-redis` 用 Redis),或者使用一个在维持不了长连接 TCP 的环境下也能工作的、基于 HTTP 的限流器(例如 `@upstash/ratelimit`;Java 侧等价物是 Redis + Lua 脚本或 Redisson 的 `RRateLimiter`):

`typescript
import { Ratelimit } from '@upstash/ratelimit';
import { Redis } from '@upstash/redis';

const authLimiter = new Ratelimit({
  redis: Redis.fromEnv,                       // UPSTASH_REDIS_REST_URL + _TOKEN
  limiter: Ratelimit.slidingWindow(10, '15 m'), // 10 attempts per 15 minutes, across all instances
});
const { success } = await authLimiter.limit(`login:${req.ip}`);
if (!success) return res.status(429).end;
`

## 密钥管理

`
.env files:
  ├── .env.example  → Committed (template with placeholder values)
  ├── .env          → NOT committed (contains real secrets)
  └── .env.local    → NOT committed (local overrides)

.gitignore must include:
  .env
  .env.local
  .env.*.local
  *.pem
  *.key
`

**提交前始终检查:**
`bash
# 检查是否误暂存了密钥——只打印 staged diff 命中的文件名,
# 密钥原值永远不会出现在终端输出或 agent 工具日志里。有输出就先去看这些文件再提交。
git diff --cached -i -G'password|secret|api_key|token' --name-only
`

**一旦密钥被提交过,就轮换它。** 删掉那一行或重写历史都不够——一旦它到达远端,就当它已被攻破。先吊销并重新签发密钥,然后再从历史中清除它。

## 数据分级

在添加字段时就做分级,导出与删除请求日后才找得到它:

| 分级 | 示例 | 处理方式 |
|---|---|---|
| **非个人数据** | 聚合值、匿名化的计数 | 正常处理 |
| **个人数据(PII)** | 姓名、邮箱、手机号、IP、设备/用户 ID | 最小化、访问控制、纳入导出/删除范围 |
| **敏感个人信息** | 健康、金融、位置、生物识别、身份证号等政府证件号、任何关于未成年人的信息 | 收集需要额外依据(个保法要求**单独同意**)、更严格的访问控制,通常还要加密 + 审计日志 |

## LLM 输出处理

`typescript
// BAD: trusting model output as a command or as markup
const sql = await llm.generate(`Write SQL for: ${userQuestion}`);
await db.query(sql);                                   // arbitrary query execution
container.innerHTML = await llm.reply(userMessage);   // stored XSS, via the model

// GOOD: model output is data — parse defensively, then validate, then encode
let intent;
try {
  intent = CommandSchema.parse(JSON.parse(await llm.replyJson(userMessage)));
} catch {
  throw new ValidationError('unexpected model output'); // JSON.parse or schema failed
}
await runAllowlistedAction(intent.action, intent.params);
container.textContent = await llm.reply(userMessage);
`
