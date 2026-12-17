# 优化模式(Optimization Patterns)

`performance-optimization` skill 第 3 步所列反模式的修法示例。skill 正文写规则和识别特征;本文件给一种具体实现。第 2 步定位出瓶颈后,只打开你需要的那一节——不是让你从头读到尾。

> **技术栈中立:** 示例后端用 Prisma/Node、前端用 React。用于 Java 服务时对应 MyBatis/JPA 的等价写法,各节里已注明 MySQL / HikariCP / Caffeine 等对应物。

检查清单、测量命令、TTFB 诊断以及缓存读写策略见 `ref-performance-checklist`。

## N+1 查询(后端)

`typescript
// BAD: N+1 — one query per task for the owner
const tasks = await db.tasks.findMany;
for (const task of tasks) {
  task.owner = await db.users.findUnique({ where: { id: task.ownerId } });
}

// GOOD: Single query with join/include
const tasks = await db.tasks.findMany({
  include: { owner: true },
});
`

## 无界数据拉取

`typescript
// BAD: Fetching all records
const allTasks = await db.tasks.findMany;

// GOOD: Paginated with limits
const tasks = await db.tasks.findMany({
  take: 20,
  skip: (page - 1) * 20,
  orderBy: { createdAt: 'desc' },
});
`

## 忽略了索引的查询

「加个索引」是猜测,查询计划才是测量:

`sql
EXPLAIN ANALYZE
SELECT id, title FROM tasks
WHERE owner_id = 42 ORDER BY created_at DESC LIMIT 20;
`

> **MySQL 对应:** 用 `EXPLAIN` 看执行计划,MySQL 8.0.18+ 可用 `EXPLAIN ANALYZE` 拿到实际执行耗时与行数。下文的 `Seq Scan` 对应 MySQL 里 `type: ALL` 的全表扫描,`Sort` 节点对应 `Extra` 列里的 `Using filesort`。

输出里有三样东西决定怎么修:

| 你看到的 | 含义 |
|---|---|
| 大表上出现 `Seq Scan`,而你以为会走索引 | 这个谓词没有可用的索引 |
| 估算的 `rows=` 与实际相差一个数量级 | 统计信息过期;优化器在用错误的信息做选择 |
| 扫描节点之上多了一个 `Sort` 节点 | 索引覆盖了过滤条件,但没覆盖 `ORDER BY` |

按**查询的形状**建索引,而不是孤立地给某一列建。复合索引里等值列在前,范围或排序列在后:

`sql
CREATE INDEX idx_tasks_owner_created ON tasks (owner_id, created_at DESC);
`

**索引帮不上忙的情形:**

| 情形 | 原因 |
|---|---|
| 低选择性,且查的是占主导的那个值(`status` 列 95% 是 `active`,而你正按 `active` 过滤) | 顺序扫描确实更便宜;优化器会忽略索引。按稀有值过滤则是相反的情形,部分索引(partial index)很适合 |
| 前置通配符(`LIKE '%term'`) | B-tree 没有前缀就无法定位;需要 trigram 或全文索引 |
| 对列施加函数(`WHERE lower(email) = ?`) | 普通列索引用不上;改为给表达式建索引(MySQL 8.0.13+ 支持函数索引,或用生成列) |
| 写多的表 | 每个索引都是对每次 `INSERT`/`UPDATE` 的征税;要测写入成本,不只看读取收益 |

改完再跑一次 `EXPLAIN ANALYZE`。没有改变执行计划的索引就该回退(第 4 步),而且它并不免费:每次写入仍要为它付出代价。

## 连接池耗尽

特征很鲜明:**所有**接口同时变慢,慢的时间花在等连接而非执行查询上,而数据库端显示的会话大多空闲。

`typescript
// BAD: a pool per request or per module — under serverless this multiplies
// by instance count and exhausts the database's connection limit
// GOOD: one pool per process, sized against the database's ceiling
const pool = new Pool({
  max: 10,                        // instances × max must stay under max_connections
  idleTimeoutMillis: 30_000,
  connectionTimeoutMillis: 5_000, // fail fast instead of queueing forever
});
`

> **Java/MySQL 对应:** HikariCP 里分别是 `maximumPoolSize`、`idleTimeout`、`connectionTimeout`(默认 30s,建议调低以快速失败)。数据库侧上限看 `SHOW VARIABLES LIKE 'max_connections'`,用 `SHOW PROCESSLIST` 确认会话是否大多处于 `Sleep`——若是,瓶颈在等连接而不在执行。

**更大不等于更快。** 连接池大过数据库能并发执行的数量,只是把队列从你的应用挪到了数据库,而那里更难看见。当实例数无界(serverless、自动扩缩容)时,修法是用复用连接的代理(pgbouncer、RDS Proxy;MySQL 可用 ProxySQL),而不是调高 `max`。

## 缺少图片优化(前端)

`html
<!-- BAD: No dimensions, no format optimization -->
<img src="/hero.jpg" />

<!-- GOOD: Hero / LCP image — art direction + resolution switching, high priority -->
<!--
  Two techniques combined:
  - Art direction (media): different crop/composition per breakpoint
  - Resolution switching (srcset + sizes): right file size per screen density
-->
<picture>
  <!-- Mobile: portrait crop (8:10) -->
  <source
    media="(max-width: 767px)"
    srcset="/hero-mobile-400.avif 400w, /hero-mobile-800.avif 800w"
    sizes="100vw"
    width="800"
    height="1000"
    type="image/avif"
  />
  <source
    media="(max-width: 767px)"
    srcset="/hero-mobile-400.webp 400w, /hero-mobile-800.webp 800w"
    sizes="100vw"
    width="800"
    height="1000"
    type="image/webp"
  />
  <!-- Desktop: landscape crop (2:1) -->
  <source
    srcset="/hero-800.avif 800w, /hero-1200.avif 1200w, /hero-1600.avif 1600w"
    sizes="(max-width: 1200px) 100vw, 1200px"
    width="1200"
    height="600"
    type="image/avif"
  />
  <source
    srcset="/hero-800.webp 800w, /hero-1200.webp 1200w, /hero-1600.webp 1600w"
    sizes="(max-width: 1200px) 100vw, 1200px"
    width="1200"
    height="600"
    type="image/webp"
  />
  <img
    src="/hero-desktop.jpg"
    width="1200"
    height="600"
    fetchpriority="high"
    alt="Hero image description"
  />
</picture>

<!-- GOOD: Below-the-fold image — lazy loaded + async decoding -->
<img
  src="/content.webp"
  width="800"
  height="400"
  loading="lazy"
  decoding="async"
  alt="Content image description"
/>
`

## 不必要的重渲染(React)

`tsx
// BAD: Creates new object on every render, causing children to re-render
function TaskList {
  return <TaskFilters options={{ sortBy: 'date', order: 'desc' }} />;
}

// GOOD: Stable reference
const DEFAULT_OPTIONS = { sortBy: 'date', order: 'desc' } as const;
function TaskList {
  return <TaskFilters options={DEFAULT_OPTIONS} />;
}

// Use React.memo for expensive components
const TaskItem = React.memo(function TaskItem({ task }: Props) {
  return <div>{/* expensive render */}</div>;
});

// Use useMemo for expensive computations
function TaskStats({ tasks }: Props) {
  const stats = useMemo( => calculateStats(tasks), [tasks]);
  return <div>{stats.completed} / {stats.total}</div>;
}
`

## 打包体积过大

`typescript
// Modern bundlers (Vite, webpack 5+) handle named imports with tree-shaking automatically,
// provided the dependency ships ESM and is marked `sideEffects: false` in package.json.
// Profile before changing import styles — the real gains come from splitting and lazy loading.

// GOOD: Dynamic import for heavy, rarely-used features
const ChartLibrary = lazy( => import('./ChartLibrary'));

// GOOD: Route-level code splitting wrapped in Suspense
const SettingsPage = lazy( => import('./pages/Settings'));

function App {
  return (
    <Suspense fallback={<Spinner />}>
      <SettingsPage />
    </Suspense>
  );
}
`

## 缺少缓存(后端)

缓存那些生产代价高、且读的频率远高于变更频率的东西。给一条本来就快的查询加缓存,换来的是多一跳网络、一个过期(staleness)bug 和一套要维护的淘汰策略,而回报是零。

**有意识地选层:**

| 层级 | 可见范围 | 适用场景 | 代价 |
|---|---|---|---|
| 进程内(`Map`、LRU;Java 里如 Caffeine / Guava Cache) | 单个实例 | 数据小、热、可以接受各实例各自过期 | 每个实例各自漂移;失效只能触达一个实例 |
| 共享(Redis、Memcached) | 所有实例 | 各实例必须一致,或值的重算代价高 | 多一跳网络,多一个要运维和监控的服务 |
| CDN / 边缘 | 所有人,按 URL | 响应公开且对给定 key 完全相同 | 失效是最难的部分;假定你无法快速召回一个错误的响应 |

`typescript
// Cache frequently-read, rarely-changed data
const CACHE_TTL = 5 * 60 * 1000; // 5 minutes
let cachedConfig: AppConfig | null = null;
let cacheExpiry = 0;

async function getAppConfig: Promise<AppConfig> {
  if (cachedConfig && Date.now < cacheExpiry) {
    return cachedConfig;
  }
  cachedConfig = await db.config.findFirst;
  cacheExpiry = Date.now + CACHE_TTL;
  return cachedConfig;
}

// HTTP caching headers for static assets
app.use('/static', express.static('public', {
  maxAge: '1y',           // Cache for 1 year
  immutable: true,        // Never revalidate (use content hashing in filenames)
}));

// Cache-Control for API responses
res.set('Cache-Control', 'public, max-age=300'); // 5 minutes
`

**key 的设计决定正确性。** 每一个会改变响应的输入都属于 key:租户、locale、权限、feature flag。漏掉了查看者的 key,就是一个用户的数据被端给另一个用户的方式——而且它是以「性能优化」的名义上线的。

**只选一种失效策略,而不是三种:**

| 策略 | 取舍 |
|---|---|
| TTL | 最简单。你接受最多 TTL 时长的过期,所以要把可接受的窗口明确写出来 |
| 基于事件或 tag | 写入即新鲜,但写方现在得知道缓存的拓扑 |
| 带版本的 key(`user:42:profile:v7`) | 永不失效,只是不再读旧 key。占内存直到被淘汰 |

**防住雪崩(stampede)。** 一个热 key 过期,所有并发请求同时未命中,源头一次性吃下全部负载——缓存就这样从防止故障变成了制造故障。做法是在单个请求重算期间先返回旧值(`stale-while-revalidate`),或把并发的未命中合并到同一个在途 promise 后面,让 N 个等待者只触发一次重算(Java 进程内缓存里 Caffeine 的 `get(key, loader)` / Guava `LoadingCache` 自带这种合并)。

**不要缓存:** 任何过期即为正确性 bug 的数据(余额、权限、结算时的库存),或 key 不能标识用户的按用户数据。请求合并、写策略、负缓存与缓存清单见 `ref-performance-checklist` 的「缓存策略」一节。
