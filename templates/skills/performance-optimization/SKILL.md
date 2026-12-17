---
name: performance-optimization
description: |
  优化前端、后端、查询和数据库各环节的应用性能。当存在性能要求、怀疑出现性能劣化、Core Web Vitals 或加载时间需要改善、需要修复 N+1 查询模式,或分析(profiling)暴露出瓶颈时使用。

  触发条件:当用户提到以下意图时激活——
  - "页面太慢 / 加载慢" / "接口耗时高 / 响应慢"
  - "帮我优化性能" / "排查性能瓶颈"
  - "Core Web Vitals 分数低 / LCP 太高"
  - "怀疑有 N+1 查询" / "这次改动是不是变慢了"
---

# Performance Optimization(性能优化)

## 概述

先测量,再优化。没有测量的性能工作就是猜——而猜会导致过早优化,徒增复杂度却没改善真正要紧的东西。先做性能剖析(profile),找出真正的瓶颈,修复它,再测一次。只优化测量证明确实要紧的部分。

## 何时使用

- 规格里有性能要求(加载时间预算、响应时间 SLA)
- 用户或监控上报了慢的表现
- Core Web Vitals 分数低于阈值
- 你怀疑某次改动引入了劣化
- 构建处理大数据集或高流量的功能

**何时不该用:** 在没有问题证据之前不要优化。过早优化带来的复杂度,代价比它换来的性能更高。

> **技术栈中立:** 下文前端示例(Core Web Vitals、React)偏 Web,后端示例用 Prisma/Node。N+1、缓存、无界拉取、索引缺失等问题语言无关——用于 Java 服务时对应 MyBatis/JPA 的等价写法,性能指标看服务端 TP99/QPS/资源水位。先测量再优化的流程不变。

## Core Web Vitals 目标

| 指标 | Good | Needs Improvement | Poor |
|--------|------|-------------------|------|
| **LCP**(Largest Contentful Paint) | ≤ 2.5s | ≤ 4.0s | > 4.0s |
| **INP**(Interaction to Next Paint) | ≤ 200ms | ≤ 500ms | > 500ms |
| **CLS**(Cumulative Layout Shift) | ≤ 0.1 | ≤ 0.25 | > 0.25 |

## 优化工作流

`
1. MEASURE  → 用真实数据建立基线
2. IDENTIFY → 找出真正的瓶颈(而非臆测)
3. FIX      → 针对具体瓶颈处理
4. VERIFY   → 再测一次;保留或回退
5. GUARD    → 加监控或测试防止劣化回退
`

### 第 1 步:测量

两种互补的方式——都要用:

- **合成监测(Synthetic,Lighthouse、DevTools Performance 面板):** 受控条件、可复现。最适合 CI 劣化检测和隔离定位具体问题。
- **真实用户监测(RUM,web-vitals 库、CrUX):** 真实条件下的真实用户数据。用来验证某次修复是否真的改善了用户体验。

**前端:**
`javascript
// Synthetic: Lighthouse in Chrome DevTools (or CI)
// Chrome DevTools → Performance tab → Record
// Chrome DevTools MCP → Performance trace

// RUM: Web Vitals library in code
import { onLCP, onINP, onCLS } from 'web-vitals';

onLCP(console.log);
onINP(console.log);
onCLS(console.log);
`

**后端:**
`javascript
// Response time logging
// Application Performance Monitoring (APM)
// Database query logging with timing

// Simple timing
console.time('db-query');
const result = await db.query(...);
console.timeEnd('db-query');
`

### 从哪里开始测量

用症状来决定先测什么:

`
What is slow?
├── First page load
│   ├── Large bundle? --> Measure bundle size, check code splitting
│   ├── Slow server response? --> Measure TTFB in DevTools Network waterfall
│   │   ├── DNS long? --> Add dns-prefetch / preconnect for known origins
│   │   ├── TCP/TLS long? --> Enable HTTP/2, check edge deployment, keep-alive
│   │   └── Waiting (server) long? --> Profile backend, check queries and caching
│   └── Render-blocking resources? --> Check network waterfall for CSS/JS blocking
├── Interaction feels sluggish
│   ├── UI freezes on click? --> Profile main thread, look for long tasks (>50ms)
│   ├── Form input lag? --> Check re-renders, controlled component overhead
│   └── Animation jank? --> Check layout thrashing, forced reflows
├── Page after navigation
│   ├── Data loading? --> Measure API response times, check for waterfalls
│   └── Client rendering? --> Profile component render time, check for N+1 fetches
└── Backend / API
    ├── Single endpoint slow? --> Profile database queries, check indexes
    ├── All endpoints slow? --> Check connection pool, memory, CPU
    └── Intermittent slowness? --> Check for lock contention, GC pauses, external deps
`

### 第 2 步:定位瓶颈

按类别列出的常见瓶颈:

**前端:**

| 症状 | 可能原因 | 排查方式 |
|---------|-------------|---------------|
| LCP 慢 | 大图、渲染阻塞资源、服务端慢 | 检查网络瀑布流、图片尺寸 |
| CLS 高 | 图片没设尺寸、内容晚加载、字体抖动 | 检查布局偏移归因 |
| INP 差 | 主线程上有重 JavaScript、大量 DOM 更新 | 检查 Performance trace 里的 long task |
| 首次加载慢 | 打包体积大、网络请求多 | 检查打包体积、代码拆分 |

**后端:**

| 症状 | 可能原因 | 排查方式 |
|---------|-------------|---------------|
| API 响应慢 | N+1 查询、缺索引、未优化的查询 | 检查数据库查询日志 |
| 内存增长 | 引用泄漏、无界缓存、大响应体 | 堆快照分析 |
| CPU 尖刺 | 同步的重计算、正则回溯 | CPU 剖析 |
| 高时延 | 缺缓存、重复计算、网络跳数多 | 沿调用栈追踪请求 |

### 第 3 步:修复瓶颈

只修第 2 步定位出的那一处,别的不动。下面是常见嫌疑;每条给出规则和识别特征,并链接到 [references/optimization-patterns.md](references/optimization-patterns.md) 里的修法示例。走到对应代码时再打开那一节,不要提前通读。

**后端**

- **N+1 查询。** 每行一条查询,是最常见的后端瓶颈。在同一条查询里把关联数据取回(join/include;MyBatis 用关联查询或批量 `IN`),而不是在循环里查。[示例](references/optimization-patterns.md#n1-查询后端)。
- **无界数据拉取。** 每个列表接口都要分页,带上限和稳定排序。[示例](references/optimization-patterns.md#无界数据拉取)。
- **忽略了索引的查询。** 「加个索引」是猜测,`EXPLAIN ANALYZE` 才是测量(MySQL 看 `EXPLAIN`,8.0.18+ 可用 `EXPLAIN ANALYZE`)。期望走索引却出现 `Seq Scan`(MySQL `type: ALL`)、`rows=` 估算偏差一个数量级、扫描之上多一个 `Sort` 节点(MySQL `Using filesort`),三者各有不同修法;`rows=` 估算偏差说明统计信息过期,该跑 `ANALYZE`(MySQL `ANALYZE TABLE`)而不是加索引。按查询的形状建索引(等值列在前,范围或排序列在后)。普通索引帮不上忙的情形:按低选择性的主导值查询(查稀有值时用部分索引)、前置通配符(需要 trigram 或全文索引)、对列施加函数(给表达式建索引,如 `WHERE lower(email) = ?`);而且每个索引都是对每次写入的征税。改完重跑执行计划,没改变计划的索引就回退。[示例](references/optimization-patterns.md#忽略了索引的查询)。
- **连接池耗尽。** 特征:**所有**接口同时变慢,时间花在等连接而非执行上,数据库端会话大多空闲。每个进程一个连接池,大小保证 `实例数 × max` 低于数据库连接上限(HikariCP 为 `maximumPoolSize`)。更大不等于更快,只是把队列挪到更难看见的数据库那边。实例数无界(serverless、自动扩缩容)时,用复用连接的代理(pgbouncer、RDS Proxy、ProxySQL),而不是调高 `max`。[示例](references/optimization-patterns.md#连接池耗尽)。
- **缺少缓存。** 只缓存生产代价高、且读远多于改的东西;给本来就快的查询加缓存,换来一跳网络和一个过期 bug,回报是零。有意识地选层(进程内、共享、CDN)。每个会改变响应的输入都属于 key(租户、locale、权限、feature flag):漏掉查看者的 key,就是把一个用户的数据端给另一个用户。只选一种失效策略(TTL、事件或 tag、带版本的 key),并明确写出可接受的过期窗口。热 key 要防雪崩:一个请求重算期间先返回旧值,或把并发未命中合并到同一个在途请求。绝不缓存必须新鲜的数据(余额、权限、结算时的库存)。[示例](references/optimization-patterns.md#缺少缓存后端);请求合并、写策略、负缓存见 `ref-performance-checklist` 的「缓存策略」一节。

**前端**

- **缺少图片优化。** 每张图都声明 `width` 和 `height`(防 CLS)。LCP 图片加 `fetchpriority="high"`,通过 `<picture>` 提供现代格式(AVIF、WebP),用 `srcset`/`sizes` 做分辨率切换;首屏以下的图片加 `loading="lazy"` 和 `decoding="async"`。[示例](references/optimization-patterns.md#缺少图片优化前端)。
- **不必要的重渲染。** 在 render 里创建的对象或函数每次都是新引用,会让接收它的每个子组件重渲染。常量提到组件外;`React.memo` 和 `useMemo` 只留给 profile 证明确实昂贵的地方,滥用本身也有代价。[示例](references/optimization-patterns.md#不必要的重渲染react)。
- **打包体积过大。** 现代打包器会自动 tree-shake ESM 具名导入;真正的收益来自路由级代码分割,以及把笨重、少用的功能放到 `Suspense` 后面懒加载。改导入写法之前先 profile。[示例](references/optimization-patterns.md#打包体积过大)。

### 第 4 步:验证(保留或回退)

在重新测量之前,修复只是一个假设。这一步决定它能不能留下来。

**用与基线相同的方式重测:** 同样的命令、同样的条件、同样的固定预算(墙钟时间、采样数或请求数)。冷缓存下取的基线对比热缓存下取的结果,测的是缓存,不是你的改动。

**一次只改一件事。** 三个优化一起落地只会产出一个数字,你无法归因。如果必须一起发,先各自单独测量。

**要赢过噪声,而不只是均值。** 重复测量,把差值与多次运行之间的方差比较。±5% 方差里的 3% 提升不是提升,只是另一个样本。

然后严格地做决定:

| 结果 vs. 基线 | 动作 |
|---|---|
| 超过阈值,测试全绿 | **保留。** 提交时把前后数字写进 commit message。 |
| 在噪声范围内(没有可测量的变化) | **回退。** |
| 更差 | **回退。** |
| 有改善,但有测试变红 | **回退。** 这是披着胜利外衣的劣化。 |

**「中性」是回退,不是保留。** 这正是团队常跳过的一步:改动已经写好了,扔掉显得浪费,于是它未经测量就落地,代码库不断堆积从未换来任何东西的复杂度。你保留的代码,你要永远维护。让它自己证明值得。

**正确性是指标的前置门槛。** 测试套件保持全绿,*并且*数字要动。靠砍掉产品需要的工作(跳过校验、缓存必须新鲜的数据、删掉一个承担实际作用的 `await`)赢来的「优化」是劣化,不是胜利。

#### 记录每一次尝试,包括被回退的

被回退的工作在 git 历史里不留痕迹,这正是同一个死掉的想法下个季度又被拿出来试一遍的原因。维护一份简短的台账,让被否掉的想法一直保持被否掉:

| 想法 | 基线 → 结果 | 结论 | 原因 |
|---|---|---|---|
| 对行组件做 memo | INP 240ms → 235ms | 回退 | 在噪声内(±15ms)。行不是瓶颈。 |
| 列表虚拟化 | INP 240ms → 90ms | 保留 | trace 里的长任务消失了。 |
| 预连接 API 源 | LCP 2.8s → 2.8s | 回退 | 本来就是同源。 |

放在 PR 描述里的一节或仓库里的 `PERF.md` 都可以。重要的是下一个人(或下一个 agent)在提出实验之前先读它,不要把已经失败过的再跑一遍。

### 第 5 步:防止劣化回退

守护用户真正感受到的那个指标,而不是每一个能拿到的数字。用当初支撑这次修复的同一个 LCP、INP、p95 时延或其它主指标。

当涉及面是面向用户的,用两层互补的守护:

- **合成 CI 门禁:** 用性能预算在合并前捕获可复现的劣化。对有噪声的测量做重复或比较中位数/趋势,不要让正常的运行间方差把门禁变成一个 flaky 检查。
- **现场监控:** 对 RUM 数据里有意义的 p75 变动告警。用带归因的 `web-vitals` 数据定位原因;把 CrUX 的滚动窗口当作确认,而不是即时告警。(后端服务对应 Prometheus/Grafana 上的 TP99、错误率告警。)

任一守护触发时,回到第 1 步,先建立新的基线,再提出下一个修复。

**设定预算并强制执行:**

`
JavaScript bundle: < 200KB gzipped (initial load)
CSS: < 50KB gzipped
Images: < 200KB per image (above the fold)
Fonts: < 100KB total
API response time: < 200ms (p95)
Time to Interactive: < 3.5s on 4G
Lighthouse Performance score: ≥ 90
`

**在 CI 中强制执行:**
`bash
# Bundle size check
npx bundlesize --config bundlesize.config.json

# Lighthouse CI。CLI 包名是 @lhci/cli;npm 上不带 scope 的 `lhci` 不是它
npx --package=@lhci/cli lhci autorun
`

## 参见

详细的性能检查清单、优化命令和反模式参考,见 `ref-performance-checklist`。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "以后再优化" | 性能债会滚雪球。现在就修明显的反模式,微优化可以推后。 |
| "在我机器上很快" | 你的机器不是用户的机器。在有代表性的硬件和网络上做剖析。 |
| "这个优化很显然" | 没测量就不算知道。先剖析。 |
| "用户注意不到 100ms" | 研究表明 100ms 的延迟会影响转化率。用户比你以为的更敏感。 |
| "框架会处理性能" | 框架能规避一些问题,但修不了 N+1 查询或过大的打包体积。 |
| "查询慢,加个索引" | 先读执行计划。索引可能早就存在但用不上,而每个索引都永远向写入征税。 |
| "缓存一下就行" | 缓存一个本来就便宜的调用毫无收益,还多了一个过期 bug。缓存那些昂贵*且*重读远多于写入的东西。 |
| "连接用完了,把池调大" | 连接池大过数据库能服务的数量,只是把队列挪到更不可见的地方。找出是什么占着连接。 |
| "没帮上多少,但也没坏处" | 中性改动就该回退。你要为它永远付维护成本,却什么也没换回来。 |
| "都已经写好了,留着吧" | 沉没成本。测量结果不在乎这个改动花了多久写。 |
| "改善很明显,不用重测" | 那重测就很便宜,还能证明它。未经测量的胜利正是中性复杂度落地的方式。 |

## 危险信号

- 没有剖析数据支撑就做优化
- 数据拉取中存在 N+1 查询模式
- 加索引时没有前后的查询计划来支撑
- 缓存 key 漏掉了响应所依赖的输入(租户、locale、查看者)
- 缓存没有写明过期窗口,也没有失效策略
- 连接池耗尽就调大池子,却没找出是什么占着连接
- 列表接口没有分页
- 图片没有尺寸、懒加载或响应式尺寸
- 打包体积无人审查地增长
- 生产环境没有性能监控
- 到处都是 `React.memo` 和 `useMemo`(滥用和不用一样糟)
- 没有重测数据支撑就保留下来的优化
- 多个优化捆在一次测量里,没有任何单个改动能被归因
- 需要修改、跳过或删除某个测试才成立的「胜利」
- 同一个失败过的优化被再试一次,因为没人记录第一次尝试

## 验证

任何性能相关改动之后:

- [ ] 有优化前后的测量数据(具体数字)
- [ ] 结果用与基线相同的方式重测过(同样的命令、同样的条件)
- [ ] 改善幅度超过了运行间方差,而不只是均值上的差别
- [ ] 没有赢过基线的改动已回退,而不是当作中性保留
- [ ] 保留和回退的尝试都记了台账,死掉的想法不会被再跑一遍
- [ ] 已定位并处理了具体瓶颈
- [ ] Core Web Vitals 处于 "Good" 阈值内
- [ ] 打包体积没有明显增大
- [ ] 新的数据拉取代码里没有 N+1 查询
- [ ] 任何新索引都有前后查询计划支撑,并考虑过写入成本
- [ ] 任何新缓存都写明了 key 依据什么、如何过期
- [ ] 被测量的用户侧指标有合成预算或现场监控,能发现劣化
- [ ] 现有测试仍然通过(优化没有破坏行为)
