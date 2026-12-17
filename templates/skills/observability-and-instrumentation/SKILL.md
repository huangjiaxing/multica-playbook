---
name: observability-and-instrumentation
description: |
  为代码埋点,让生产环境的行为可见、可诊断。当添加日志、指标(metrics)、链路追踪(tracing)或告警时使用。当发布任何运行在生产环境、且你需要证据证明它工作正常的功能时使用。当报告了生产问题、但你无法从现有数据判断发生了什么时使用。

  触发条件:当用户提到以下意图时激活——
  - "加点日志" / "加监控 / 指标" / "接入链路追踪" / "配告警"
  - "线上出问题了但看不出发生了什么" / "排查起来没数据"
  - "这个功能要上线,得能观测它"
  - 新增服务、接口、定时任务或外部集成时
---

# 可观测性与埋点(Observability and Instrumentation)

## 概述

无法观测的代码,就是无法运维的代码。可观测性是指从外部、借助代码发出的遥测数据(telemetry),回答"系统正在做什么、为什么"的能力。埋点不是上线后的附加项——它和功能一起写,就像测试一样。如果一个功能发布时没有遥测数据,那么第一个用户报告的 bug 就会变成考古,而不是一次查询。

## 何时使用

- 构建任何将运行在生产环境的功能
- 新增服务、接口、后台任务或外部集成
- 一次生产事故诊断耗时太久("我们看不出发生了什么")
- 建立或评审告警规则
- 评审一个引入了 I/O、重试、队列或跨服务调用的 PR

**不适用于:**
- 诊断此刻正在发生的故障——用 `debugging-and-error-recovery`(调试与错误恢复)skill(可观测性正是让那个 skill 下次跑得快的东西)
- 剖析并优化已测得的慢——用 `performance-optimization`(性能优化)skill
- 上线日的监控清单与回滚触发条件——见 `ref-observability-checklist`;本 skill 覆盖的是喂给它们的埋点

## 流程

### 1. 埋点之前先定义"正常"

没有问题的遥测数据只是噪声。在添加任何埋点之前,先写下 on-call 工程师会对这个功能问的 2–4 个问题:

`
FEATURE: checkout payment retry
QUESTIONS ON-CALL WILL ASK:
1. What fraction of payments succeed on first attempt vs after retry?
2. When a payment fails permanently, why? (provider error? timeout? validation?)
3. Is the payment provider slower than usual?
→ Every signal below must help answer one of these.
`

如果你说不出这些问题,你就还没准备好埋点——你会把什么都记下来,却什么也学不到。

### 2. 为每个问题选对信号

| 信号 | 回答什么 | 成本特征 | 示例 |
|---|---|---|---|
| **结构化日志** | "在这个具体的场景里发生了什么?" | 按事件计;随流量增长 | 带 provider 错误码的 `payment_failed` |
| **指标(Metric)** | "在聚合层面,多频繁 / 多快?" | 每条序列固定;查询廉价 | provider 调用的 p99 延迟 |
| **链路追踪(Trace)** | "跨服务时,时间花在哪了?" | 按请求计;通常采样 | 一次慢速结账,按每一跳拆解 |

经验法则:指标告诉你**有**问题,链路追踪告诉你问题在**哪**,日志告诉你**为什么**。

### 3. 结构化日志

记录事件,而不是散文。每一条日志行都是一个 JSON 对象,带一个稳定的事件名和机器可读的字段:

`typescript
// BAD: string interpolation — unqueryable, inconsistent
logger.info(`Payment ${id} failed for user ${userId} after ${n} retries`);

// GOOD: stable event name + structured fields
logger.warn({
  event: 'payment_failed',
  paymentId: id,
  provider: 'stripe',
  errorCode: err.code,
  attempt: n,
}, 'payment failed');
`

**日志级别——一致地使用它们:**

| 级别 | 含义 | on-call 动作 |
|---|---|---|
| `error` | 不变量被破坏;可能需要有人处理 | 调查 |
| `warn` | 降级但已处理(重试成功、用了降级方案) | 关注趋势 |
| `info` | 重要业务事件(下单、任务完成) | 无 |
| `debug` | 诊断细节 | 生产环境默认关闭 |

**关联 ID(Correlation ID)是强制的。** 在系统边界处生成(或接收)一个请求 ID,并把它附加到每一条日志行、每一个 span 和每一个对外调用上。没有它,你无法从交错的日志中重建出单个请求:

`typescript
// Express: child logger per request, ID propagated downstream
app.use((req, res, next) => {
  req.id = req.headers['x-request-id'] ?? crypto.randomUUID;
  req.log = logger.child({ requestId: req.id });
  res.setHeader('x-request-id', req.id);
  next;
});
`

**当多个入口写同一份日志时,标出入口。** 关联 ID 标识的是一次运行;它不说明是哪条代码路径发起的。同一个任务被调度器触发、被重放接口触发、被手动 CLI 触发,在同一个日志汇里产出的行无法区分,归因只能靠排除法——交叉翻调度器历史、进程表、发布日志——而这个推理成立的前提,是那些外部记录恰好还在。在运行开始处、紧挨着关联 ID 打上入口标记,并以同样的方式一起传播:

`typescript
// One helper for every entry point: the run's own logger carries both fields.
// `entryPoint`, not `source` — ECS reserves `source.*` for network fields.
export const runLog = (entryPoint: 'scheduler' | 'replay_endpoint' | 'cli', runId: string) =>
  logger.child({ entryPoint, requestId: runId });

// scheduler tick        -> runLog('scheduler', crypto.randomUUID)
// POST /jobs/:id/replay -> runLog('replay_endpoint', req.id)
// CLI invocation        -> runLog('cli', process.env.RUN_ID ?? crypto.randomUUID)
`

**永远不要记录密钥、token、密码或完整 PII。** 这是 `security-and-hardening`(安全与加固)skill 里的硬性规则——遥测管道是经典的数据泄露路径。用白名单挑字段;不要记录整个请求体。

### 4. 指标(Metrics)

对于请求驱动的服务,在每个接口和每个外部依赖上埋 **RED**:**R**ate(请求数/秒)、**E**rrors(失败率)、**D**uration(延迟直方图,不是平均值)。对于资源(队列、连接池、主机),用 **USE**:**U**tilization(利用率)、**S**aturation(饱和度)、**E**rrors(错误)。

和链路追踪一样,厂商中立的路径是 OpenTelemetry metrics API(与第 5 步相同的 SDK 和上下文)。下面的例子用了 Prometheus 的 `prom-client`——这是一个常见的后端选择,不是唯一的;无论用哪个,RED/USE 和基数(cardinality)规则都相同。

`typescript
import { Histogram } from 'prom-client';

const httpDuration = new Histogram({
  name: 'http_request_duration_seconds',
  help: 'HTTP request duration',
  labelNames: ['method', 'route', 'status_class'],  // '2xx', not '200'
  buckets: [0.05, 0.1, 0.25, 0.5, 1, 2.5, 5],
});
`

**基数(Cardinality)是失效模式。** 每一个唯一的标签组合都是一条独立的时间序列。标签必须来自小而固定的集合(路由模板、状态类别、provider 名)。永远不要把用户 ID、原始 URL、错误消息或其他无界的值用作标签——那些属于日志和链路追踪。

`
OK as label:    route="/api/tasks/:id"   status_class="5xx"   provider="stripe"
NEVER a label:  user_id, email, request_id, full URL, error message text
`

永远不追踪平均值,永远追踪百分位:平均值会掩盖那 1% 正经历糟糕体验的用户。使用直方图,读取 p50/p95/p99。

### 5. 分布式链路追踪

使用 OpenTelemetry——它是厂商中立的标准,而且自动埋点(auto-instrumentation)能以近乎零代码的方式覆盖 HTTP、gRPC 和常见的 DB 客户端:

`typescript
// tracing.ts — must be imported before anything else
import { NodeSDK } from '@opentelemetry/sdk-node';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';

const sdk = new NodeSDK({
  serviceName: 'checkout-service',
  instrumentations: [getNodeAutoInstrumentations],
});
sdk.start;
`

只在有意义的内部工作单元周围(例如 `applyDiscounts`、`chargeProvider`)添加手动 span,并附上 on-call 会用来过滤的属性。在每一个异步边界上传播上下文——HTTP 头、队列消息元数据——否则链路会在断口处终止。默认按低采样率做 head-based 采样;如果你的后端支持 tail sampling,保留 100% 的错误。

### 6. 告警

针对**用户能感受到的症状**告警,而不是针对原因:

`
SYMPTOM (page-worthy):           CAUSE (dashboard, not a page):
error rate > 1% for 5 min        CPU at 85%
p99 latency > 2s                 one pod restarted
queue age > 10 min               disk at 70%
`

基于原因的告警会在没出问题时触发,又会漏掉你没预料到的故障。基于症状的告警恰好在用户受到伤害时触发,无论原因是什么。

你创建的每个告警都遵循这些规则:

1. **它必须是可行动的。** 如果响应是"忽略它,它会自愈",就删掉这个告警。
2. **它链接到一份 runbook**——哪怕只有三行:它意味着什么、第一条要跑的查询、升级路径。
3. **它有一个阈值和持续时间**,由 SLO 或历史数据来支撑,而不是靠猜。
4. 只用两个严重级别:**page**(影响用户,立即处理)和 **ticket**(降级,本周处理)。第三个层级会变成噪声,训练人们无视一切。

#### 编写 Runbook

上面的规则 2 要求每个告警都链接到一份 runbook。runbook 的职责是让读者不用思考就能回答三个问题:正在发生什么、第一步查什么、查不出来找谁。存放在 `docs/runbooks/` 下,按告警命名。

**最小可用 runbook(三行):**

`markdown
# Runbook: High Error Rate on /api/tasks
**Means:** DB connection pool likely exhausted, or a bad deploy.
**First check:** `SELECT count(*) FROM pg_stat_activity WHERE backend_type = 'client backend';`
  — if count > pool limit, see Step 2. (Swap in the equivalent for your database.)
**Escalate to:** #db-oncall or engineering on-call rotation.
`

(MySQL 下 First check 换成 `SHOW PROCESSLIST` 或 `SHOW STATUS LIKE 'Threads_connected'`,与连接池上限对比即可。)

**何时扩展到三行以上:** 只有当第一步检查不足以做出判断时才加步骤。一份覆盖三种最常见原因的五步 runbook,胜过一份覆盖所有边缘情况、却只会被人扫一眼的二十步文档。

**保持 runbook 是新的。** 把更新 runbook 作为关闭每一次用到它的事故的一部分——过时的 runbook 制造虚假的信心。如果某一步错了或缺了,在把事故标记为已解决之前先修好它。

### 7. 验证遥测数据本身

埋点也是代码;它可能出错。在宣布工作完成之前,触发这些路径,看实际输出:

- 在 staging 强制触发一个错误 → 用 `requestId` 在日志里找到它,确认字段是结构化的(不是 `[object Object]`)
- 发送测试流量 → 确认指标序列出现,带着预期的标签和合理的值
- 在追踪 UI 里跨服务跟踪一个请求 → 没有断裂的 span
- 把每个新告警各触发一次(临时调低阈值)→ 确认它送达正确的频道,且 runbook 链接可用

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "等它跑通了我再加日志" | "之后"会变成"第一次事故之后",而那正是发现自己两眼一抹黑代价最高的时刻。边构建边埋点。 |
| "日志越多 = 可观测性越强" | 无结构的噪声让事故变慢,而不是变快。三个可查询的事件胜过三百行散文。 |
| "现在用 console.log 就行" | 无结构的输出无法过滤、关联或告警。结构化的 logger 只多花五分钟,一次性的。 |
| "出问题的时候看看大盘就行了" | 没有预设问题就搭起来的大盘,会向你展示除了答案以外的一切。从 on-call 的问题出发。 |
| "把重要的东西都告警上,以后再调" | 一个吵闹的 pager 会训练人们无视它。调优永远不会发生;而漏掉的那次真正的 page 会发生。 |
| "用用户 ID 作指标标签能让调试更容易" | 它也会让你的指标后端崩掉。高基数的查找属于日志和链路追踪。 |
| "我们才两个服务,链路追踪是过度设计" | 两个服务就已经意味着日志回答不了的跨服务延迟问题。自动埋点让成本微不足道。 |

## 危险信号

- 一个带重试、队列或外部调用的功能 PR,却零新增遥测
- 用字符串插值拼出来的日志行,而不是结构化字段
- 没有关联/请求 ID——每条日志行都是孤儿
- 同一条日志流被调度器、webhook 和手动运行共同写入,却没有字段说明这一行是谁产生的
- 指标用用户 ID、原始 URL 或错误消息文本打标签(基数炸弹)
- 延迟被当作平均值追踪,没有百分位
- 每天都触发、被确认(ack)后却无动作的告警
- 对原因(CPU、内存)告警去 page 人,而面向用户的错误率却无人监控
- 密钥、token 或完整请求体出现在日志里
- "在我机器上能跑"是一个生产功能健康的唯一证据

## 验证

为一个功能埋点之后,确认:

- [ ] 这个功能的 on-call 问题被写了下来,且每个信号都映射到其中一个
- [ ] 所有日志输出都是结构化的(JSON),带稳定的事件名,且每行都有关联 ID
- [ ] 每个由多个入口写入的日志汇都带有入口字段,在运行开始处设置并随关联 ID 一起传播,而不是在下游推断
- [ ] 任何日志行里都没有密钥、token 或未脱敏的 PII(抽查实际输出)
- [ ] 每个新接口和每个外部依赖都有 RED 指标,且标签集有界
- [ ] 延迟是直方图;p95/p99 可查询
- [ ] 单个请求能在追踪 UI 里端到端跟踪,没有断裂的 span
- [ ] 每个新告警都是基于症状的,有 runbook 链接,并被测试触发过一次
- [ ] 在 staging 制造的一次故障,仅凭遥测数据就被定位,无需阅读源码

想要这份清单的速览版(含上线前的埋点关卡),见 `ref-observability-checklist`。
