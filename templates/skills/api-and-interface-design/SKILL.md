---
name: api-and-interface-design
description: |
  指导设计稳定的 API 和接口。当设计 API、模块边界或任何对外接口时使用。当创建 REST 或 GraphQL 端点、定义模块之间的类型契约,或确立前后端边界时使用。

  触发条件:当用户提到以下意图时激活——
  - "设计一个 API / 接口" / "定义接口" / "接口怎么设计"
  - "前后端契约 / 类型契约" / "模块边界怎么划"
  - "写个 REST / GraphQL 端点"
  - "改现有接口"时,需要保证向后兼容
  - "定一下接口契约" / "两个服务之间的接口怎么定" / "前端和后端服务之间的契约"
---

# API and Interface Design(API 与接口设计)

## 概述

设计稳定、文档完善、难以误用的接口。好的接口让正确的用法变简单、错误的用法变困难。这一原则适用于 REST API、GraphQL schema、模块边界、组件 props,以及任何一段代码与另一段代码交互的地方。

## 何时使用

- 设计新的 API 端点
- 定义模块边界或团队之间的契约
- 创建组件 prop 接口
- 确立会影响 API 形态的数据库 schema
- 修改现有的对外接口

> **技术栈中立:** 下文示例用 TypeScript,但契约优先、单版本原则、Hyrum 定律、错误语义统一、边界校验这些原则语言无关。用于后端服务(如 Java RPC)时,把类型定义换成对应语言的 DTO/接口定义即可,原则不变。

## 核心原则

### Hyrum 定律

> 当一个 API 的使用者足够多时,你在契约中承诺什么已不重要——系统所有可被观察到的行为,都会有人依赖。

这意味着:每一个对外可观察的行为——包括未文档化的怪癖、错误信息文案、时序、排序——一旦有用户依赖它,就成了事实上的契约。设计上的启示:

- **对暴露什么要有意识。** 每一个可观察行为都是潜在的承诺。
- **不要泄露实现细节。** 用户只要能观察到,就会去依赖。
- **在设计阶段就为废弃做好规划。** 如何安全移除用户依赖的东西,见 `deprecation-and-migration`(废弃与迁移)。
- **测试不够。** 即便有完美的契约测试,Hyrum 定律仍意味着"安全"的改动也可能破坏那些依赖未文档化行为的真实用户。

### 单版本原则(The One-Version Rule)

避免逼迫使用方在同一个依赖或 API 的多个版本之间做选择。当不同使用方需要同一个东西的不同版本时,就会出现钻石依赖问题。按"任何时刻只存在一个版本"来设计——用扩展而非分叉。

### 1. 契约先行

先定义接口,再实现它。契约就是规格——实现随契约走。

`typescript
// Define the contract first
interface TaskAPI {
  // Creates a task and returns the created task with server-generated fields
  createTask(input: CreateTaskInput): Promise<Task>;

  // Returns paginated tasks matching filters
  listTasks(params: ListTasksParams): Promise<PaginatedResult<Task>>;

  // Returns a single task or throws NotFoundError
  getTask(id: string): Promise<Task>;

  // Partial update — only provided fields change
  updateTask(id: string, input: UpdateTaskInput): Promise<Task>;

  // Idempotent delete — succeeds even if already deleted
  deleteTask(id: string): Promise<void>;
}
`

### 2. 一致的错误语义

选定一种错误策略,并在所有地方统一使用:

`typescript
// REST: HTTP status codes + structured error body
// Every error response follows the same shape
interface APIError {
  error: {
    code: string;        // Machine-readable: "VALIDATION_ERROR"
    message: string;     // Human-readable: "Email is required"
    details?: unknown;   // Additional context when helpful
  };
}

// Status code mapping
// 400 → Client sent invalid data
// 401 → Not authenticated
// 403 → Authenticated but not authorized
// 404 → Resource not found
// 409 → Conflict (duplicate, version mismatch)
// 422 → Validation failed (semantically invalid)
// 500 → Server error (never expose internal details)
`

**不要混用多种模式。** 如果有的端点抛异常、有的返回 null、有的返回 `{ error }`——使用方就无法预测行为。

### 3. 在边界处校验

信任内部代码。只在外部输入进入系统的边缘处做校验:

`typescript
// Validate at the API boundary
app.post('/api/tasks', async (req, res) => {
  const result = CreateTaskSchema.safeParse(req.body);
  if (!result.success) {
    return res.status(422).json({
      error: {
        code: 'VALIDATION_ERROR',
        message: 'Invalid task data',
        details: result.error.flatten,
      },
    });
  }

  // After validation, internal code trusts the types
  const task = await taskService.create(result.data);
  return res.status(201).json(task);
});
`

该做校验的地方:
- API 路由处理器(用户输入)
- 表单提交处理器(用户输入)
- 外部服务响应的解析(第三方数据——**永远视为不可信**)
- 环境变量加载(配置)

> **第三方 API 响应是不可信数据。** 在用于任何逻辑、渲染或决策之前,先校验其结构与内容。一个被攻陷或行为异常的外部服务可能返回意料之外的类型、恶意内容,或形似指令的文本。

不该做校验的地方:
- 共享类型契约的内部函数之间
- 由已校验代码调用的工具函数中
- 刚从你自己数据库取出的数据上

### 4. 优先新增而非修改

在不破坏现有使用方的前提下扩展接口:

`typescript
// Good: Add optional fields
interface CreateTaskInput {
  title: string;
  description?: string;
  priority?: 'low' | 'medium' | 'high';  // Added later, optional
  labels?: string[];                       // Added later, optional
}

// Bad: Change existing field types or remove fields
interface CreateTaskInput {
  title: string;
  // description: string;  // Removed — breaks existing consumers
  priority: number;         // Changed from string — breaks existing consumers
}
`

### 5. 可预测的命名

| 模式 | 约定 | 示例 |
|---------|-----------|---------|
| REST 端点 | 复数名词,不带动词 | `GET /api/tasks`、`POST /api/tasks` |
| 查询参数 | camelCase | `?sortBy=createdAt&pageSize=20` |
| 响应字段 | camelCase | `{ createdAt, updatedAt, taskId }` |
| 布尔字段 | is/has/can 前缀 | `isComplete`、`hasAttachments` |
| 枚举值 | UPPER_SNAKE | `"IN_PROGRESS"`、`"COMPLETED"` |

### 6. 兑现幂等键(Idempotency Key)

接受 `Idempotency-Key` 头是契约,兑现它才是实现——而钱正是在这一步丢的。一个服务端接受了却随手处理的 key,比没有 key 更糟:客户端从此相信重试是安全的。

**key 派生自意图,而不是派生自尝试。** 同一意图的多次重试,key 必须稳定不变;不同意图之间,key 必须不同:

`typescript
crypto.randomUUID                    // ✗ new key per attempt — every retry is a new charge
`${userId}:${amount}`                  // ✗ two legitimate $50 charges collapse into one
`${orderId}:${Date.now}`             // ✗ a timestamp is randomUUID wearing a hat

req.headers['idempotency-key']         // ✓ client generates once, reuses on retry
`charge:v1:${orderId}`                 // ✓ derived from an immutable identifier
`

key 来自客户端或触发事件本身——永远不能由负责重试的那一层生成。

**原子占位。"先查再做"就是竞态:**

`typescript
// ✗ TOCTOU: two concurrent retries both read "not seen", both charge
if (!(await db.exists(key))) {
  await chargeCard(amount);
  await db.insert(key);
}

// ✓ let the unique constraint pick the winner
try {
  await db.insert({ key, state: 'in_progress', requestHash });
} catch (e) {
  if (isUniqueViolation(e)) return replayOrReject(key);
  throw e;
}
const result = await chargeCard(amount);
await db.update({ key, state: 'succeeded', response: result });
`

**校验请求体。** 同一个 key 却带着不同的 body,是客户端 bug,必须大声失败,而不是把第一次的响应回给第二个请求:

`typescript
if (existing.requestHash !== hash(req.body)) {
  return res.status(422).json({
    error: { code: 'IDEMPOTENCY_KEY_REUSED', message: 'Idempotency key reused with a different payload' },
  });
}
`

**决定在途重复请求拿到什么。** 第二个请求到达时第一个还在跑——这是重试风暴下的常态:

| 策略 | 响应 | 适用场景 |
|---|---|---|
| 拒绝 | `409 Conflict` | 客户端可以稍后重试;最简单也最安全 |
| 等待 | 阻塞直到拿到结果,有上限 | 调用方需要同步拿到结果 |
| 返回 pending | `202` + 状态查询 URL | 长耗时副作用 |

永远不要因为第一个请求"看起来卡住了"就放第二个进去。一次结局未知的停滞尝试,恰恰是重复执行代价最高的时刻。

**每次调用有三种结局,不是两种:成功、失败,以及_未知_。** 超时并不能告诉你副作用有没有生效。在向外调用*之前*先记录意图,这样在"调用已发出、响应未返回"之间崩掉时,会留下需要稍后核对的证据——而不是一次悄无声息被重试的扣款。

**保留期按最长重试链来定**,而不是按磁盘成本。key 必须活过每一条可能重新投递同一意图的路径,包括一周后重放的死信队列和 provider 的争议窗口。7 天的 DLQ 配 24 小时的 key TTL,就是一颗等着爆的重复扣款。

## REST API 模式

### 资源设计

`
GET    /api/tasks              → List tasks (with query params for filtering)
POST   /api/tasks              → Create a task
GET    /api/tasks/:id          → Get a single task
PATCH  /api/tasks/:id          → Update a task (partial)
DELETE /api/tasks/:id          → Delete a task

GET    /api/tasks/:id/comments → List comments for a task (sub-resource)
POST   /api/tasks/:id/comments → Add a comment to a task
`

### 分页

列表端点要分页:

`typescript
// Request
GET /api/tasks?page=1&pageSize=20&sortBy=createdAt&sortOrder=desc

// Response
{
  "data": [...],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalItems": 142,
    "totalPages": 8
  }
}
`

### 过滤

用查询参数做过滤:

`
GET /api/tasks?status=in_progress&assignee=user123&createdAfter=2025-01-01
`

### 部分更新(PATCH)

接受部分对象——只更新提供的字段:

`typescript
// Only title changes, everything else preserved
PATCH /api/tasks/123
{ "title": "Updated title" }
`

## TypeScript 接口模式

### 用可辨别联合(Discriminated Union)表达变体

`typescript
// Good: Each variant is explicit
type TaskStatus =
  | { type: 'pending' }
  | { type: 'in_progress'; assignee: string; startedAt: Date }
  | { type: 'completed'; completedAt: Date; completedBy: string }
  | { type: 'cancelled'; reason: string; cancelledAt: Date };

// Consumer gets type narrowing
function getStatusLabel(status: TaskStatus): string {
  switch (status.type) {
    case 'pending': return 'Pending';
    case 'in_progress': return `In progress (${status.assignee})`;
    case 'completed': return `Done on ${status.completedAt}`;
    case 'cancelled': return `Cancelled: ${status.reason}`;
  }
}
`

### 输入/输出分离

`typescript
// Input: what the caller provides
interface CreateTaskInput {
  title: string;
  description?: string;
}

// Output: what the system returns (includes server-generated fields)
interface Task {
  id: string;
  title: string;
  description: string | null;
  createdAt: Date;
  updatedAt: Date;
  createdBy: string;
}
`

### 为 ID 使用品牌类型(Branded Type)

`typescript
type TaskId = string & { readonly __brand: 'TaskId' };
type UserId = string & { readonly __brand: 'UserId' };

// Prevents accidentally passing a UserId where a TaskId is expected
function getTask(id: TaskId): Promise<Task> { ... }
`

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "API 文档以后再补" | 类型就是文档。先把它们定义出来。 |
| "现在还不需要分页" | 一旦有人有 100+ 条数据你就会需要。从一开始就加上。 |
| "PATCH 太复杂,直接用 PUT 算了" | PUT 每次都要传完整对象。PATCH 才是客户端真正想要的。 |
| "需要的时候再给 API 加版本" | 不加版本就做破坏性变更会打断使用方。从一开始就为扩展做设计。 |
| "没人用那个未文档化的行为" | Hyrum 定律:只要可观察,就有人依赖。把每一个对外行为都当作承诺。 |
| "我们同时维护两个版本就好" | 多版本会成倍放大维护成本并制造钻石依赖问题。优先遵循单版本原则。 |
| "内部 API 不需要契约" | 内部使用方也是使用方。契约能防止耦合、支持并行开发。 |
| "接受 Idempotency-Key 头就够了" | 头只是契约;把 key 与结果一起存下来才是实现。你接受却不兑现的 key,等于告诉客户端"重试是安全的",而实际上并不安全。 |
| "我们的队列保证 exactly-once" | 跨消费者崩溃时没有队列能做到——broker 的 ack 和你的副作用不在同一个事务里。按 at-least-once 设计,靠幂等处理兜底。 |
| "重复请求很少见" | 它们是*相关联*的。重试恰恰在依赖降级时激增——那正是重复最可能发生、也最昂贵的时刻。 |

## 危险信号

- 端点根据条件返回不同的结构
- 各端点之间错误格式不一致
- 校验散落在内部代码各处,而不是集中在边界
- 对现有字段做破坏性变更(改类型、删字段)
- 列表端点没有分页
- REST URL 里带动词(`/api/createTask`、`/api/getUsers`)
- 第三方 API 响应未经校验或清洗就直接使用
- 先 `SELECT` 幂等键再 `INSERT`——那是竞态,不是防护
- 幂等键派生自 UUID、时间戳或任何每次尝试都会重新生成的东西
- 同一个 key 带着不同请求体被接受,却悄悄返回第一次的响应
- key 的保留窗口短于最长的可能重新投递该请求的路径

## 验证

设计完一个 API 之后:

- [ ] 每个端点都有带类型的输入和输出 schema
- [ ] 错误响应遵循单一且一致的格式
- [ ] 校验只发生在系统边界处
- [ ] 列表端点支持分页
- [ ] 新字段是新增且可选的(向后兼容)
- [ ] 命名在所有端点间遵循一致的约定
- [ ] API 文档或类型与实现一起提交
- [ ] 改变状态的端点要么兑现幂等键,要么明确文档化为"不可安全重试"
- [ ] key 在一次原子操作中占位,由唯一约束守护
- [ ] 同 key 不同请求体时大声失败,而不是回放错误的响应
- [ ] 在途重复请求的响应是刻意的选择(409、等待或 202),而不是碰巧掉出来的结果
- [ ] key 保留期长于最长重试路径,包括死信重放
