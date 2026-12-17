---
name: ref-performance-checklist
description: |
  共享规范：performance-checklist。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-performance-checklist` skill 引用。

# 性能清单

Web 应用性能的速查清单。配合 `performance-optimization` skill 使用。

## 目录

- [性能清单](#性能清单)
  - [目录](#目录)
  - [Core Web Vitals 目标值](#core-web-vitals-目标值)
  - [TTFB 诊断](#ttfb-诊断)
  - [前端清单](#前端清单)
    - [图片](#图片)
    - [JavaScript](#javascript)
    - [CSS](#css)
    - [字体](#字体)
    - [网络](#网络)
    - [渲染](#渲染)
  - [后端清单](#后端清单)
    - [数据库](#数据库)
      - [查询计划](#查询计划)
      - [索引策略](#索引策略)
      - [连接池](#连接池)
    - [API](#api)
    - [基础设施](#基础设施)
  - [缓存策略](#缓存策略)
    - [读写模式](#读写模式)
    - [负缓存](#负缓存)
    - [请求合并与雪崩防护](#请求合并与雪崩防护)
    - [缓存清单](#缓存清单)
  - [测量命令](#测量命令)
    - [INP 现场数据与 DevTools 工作流](#inp-现场数据与-devtools-工作流)
  - [常见反模式](#常见反模式)

## Core Web Vitals 目标值

| 指标 | Good | Needs Work | Poor |
|--------|------|------------|------|
| LCP (Largest Contentful Paint) | ≤ 2.5s | ≤ 4.0s | > 4.0s |
| INP (Interaction to Next Paint) | ≤ 200ms | ≤ 500ms | > 500ms |
| CLS (Cumulative Layout Shift) | ≤ 0.1 | ≤ 0.25 | > 0.25 |

## TTFB 诊断

当 TTFB 慢(> 800ms)时,在 DevTools 的 Network 瀑布图中逐项检查:

- [ ] **DNS 解析**慢 → 为已知源添加 `<link rel="dns-prefetch">` 或 `<link rel="preconnect">`
- [ ] **TCP/TLS 握手**慢 → 启用 HTTP/2,考虑边缘部署,确认 keep-alive
- [ ] **服务端处理**慢 → 剖析后端,检查慢查询,加缓存

## 前端清单

### 图片
- [ ] 图片使用现代格式(WebP、AVIF)
- [ ] 图片按响应式尺寸提供(`srcset` 和 `sizes`)
- [ ] 图片和 `<source>` 元素有明确的 `width` 和 `height`(在艺术指导 art direction 场景下防止 CLS)
- [ ] 折叠线以下的图片使用 `loading="lazy"` 和 `decoding="async"`
- [ ] 英雄图/LCP 图使用 `fetchpriority="high"` 且不做懒加载

### JavaScript
- [ ] 包体积在 200KB gzip 以内(初始加载)
- [ ] 用动态 `import` 对路由和重型特性做代码分割
- [ ] 启用 tree shaking(确认依赖发布 ESM 并标记 `sideEffects: false`)
- [ ] `<head>` 中无阻塞 JavaScript(用 `defer` 或 `async`)
- [ ] 重型计算下放到 Web Worker(如适用)
- [ ] 对以相同 props 重渲染的昂贵组件使用 `React.memo`
- [ ] `useMemo` / `useCallback` 只用在剖析显示有收益的地方
- [ ] 长任务(> 50ms)被拆开以保持主线程可用——INP 的主要抓手
- [ ] 在长循环内部使用 `yieldToMain` 模式,让输入事件能在分块之间运行
- [ ] 在可用处使用现代调度 API:`scheduler.yield`(首选)、带优先级的 `scheduler.postTask`、`isInputPending`(仅在需要时让出)
- [ ] 用 `requestIdleCallback` 处理可延后的非紧急工作(埋点上报、预取、预热)
- [ ] 非关键工作移出事件处理器(如埋点、日志),以免拖慢对交互的响应
- [ ] 第三方脚本用 `async` / `defer` 加载,审计其体积,重型的(聊天挂件、嵌入)用外观(facade)包裹

### CSS
- [ ] 关键 CSS 内联或预加载
- [ ] 非关键样式不阻塞渲染
- [ ] 生产环境无 CSS-in-JS 运行时开销(使用抽取 extraction)

### 字体
- [ ] 限制在 2–3 个字体族,每族 2–3 个字重(每多一个字重就多一个请求)
- [ ] 仅用 WOFF2 格式(最小、通用支持——跳过 WOFF/TTF/EOT)
- [ ] 尽可能自托管(第三方字体 CDN 会增加 DNS + TCP + TLS 往返)
- [ ] LCP 关键字体做预加载:`<link rel="preload" as="font" type="font/woff2" crossorigin>`
- [ ] `font-display: swap`(非关键字体用 `optional`),避免 FOIT 阻塞渲染
- [ ] 通过 `unicode-range` 子集化,只发送每个页面需要的字形
- [ ] 需要多个字重/字型时考虑可变字体(一个文件替代多个)
- [ ] 用 `size-adjust`、`ascent-override`、`descent-override` 调整回退字体的度量,减少字体切换时的 CLS
- [ ] 在使用任何自定义字体之前,先考虑系统字体栈

### 网络
- [ ] 静态资源用长 `max-age` + 内容哈希做缓存
- [ ] 在适当处缓存 API 响应(`Cache-Control`)
- [ ] 启用 HTTP/2 或 HTTP/3
- [ ] 为已知源做预连接(`<link rel="preconnect">`)
- [ ] 对关键的非图片资源使用 `fetchpriority`(如关键的 `<link rel="preload">`、折叠线以上的 `<script>`)——不只用在 `<img>` 上
- [ ] 无不必要的重定向

### 渲染
- [ ] 无布局抖动(强制同步布局)
- [ ] 动画使用 `transform` 和 `opacity`(GPU 加速)
- [ ] 长列表使用虚拟化(如 `react-window`)
- [ ] 无不必要的整页重渲染
- [ ] 屏外区块使用 `content-visibility: auto` 配合 `contain-intrinsic-size`,跳过非可见区域的布局/绘制
- [ ] HTML 响应上无 `unload` 事件处理器、无 `Cache-Control: no-store`——保留前进/后退缓存(bfcache)资格

## 后端清单

### 数据库
- [ ] 无 N+1 查询模式(用预加载 / join)
- [ ] 查询有合适的索引
- [ ] 列表接口分页(绝不 `SELECT * FROM table`)
- [ ] 配置了连接池
- [ ] 启用慢查询日志

#### 查询计划
- [ ] 在修复**之前**就抓取了 `EXPLAIN ANALYZE`(MySQL 用 `EXPLAIN`,8.0.18+ 可用 `EXPLAIN ANALYZE`),而不只是之后——它就是基线
- [ ] 弄清了大表上 `Seq Scan`(MySQL 里 `type: ALL`)的原因:索引缺失、不可用,还是确实不值得
- [ ] 估算与实际 `rows=` 在一个数量级以内(否则先刷新统计信息——MySQL 用 `ANALYZE TABLE`——再动索引)
- [ ] 没有本可由复合索引吸收掉的 `Sort` 节点(MySQL 里 `Using filesort`)
- [ ] 改动后重新核对了执行计划——没有改变计划的索引要回退

#### 索引策略
- [ ] 复合索引列顺序是等值列在前,范围/排序列在后
- [ ] 索引覆盖查询的形状(过滤 + 排序),而不只是孤立的某一列
- [ ] 热点读路径考虑了覆盖索引(index-only scan 免去回表)
- [ ] 不为低选择性列*的主导值*建索引;部分索引仍能服务稀有值查询(`WHERE status = 'failed'`;MySQL 没有部分索引,可用生成列或调整查询形状替代)
- [ ] 查询对列施加函数时(`lower(email)`)使用表达式索引(MySQL 8.0.13+ 函数索引)
- [ ] 前置通配符搜索用全文或 trigram 索引,而不是 B-tree
- [ ] 写多的表测过写入成本(每个索引都对每次 `INSERT`/`UPDATE` 征税)
- [ ] 删掉了未使用和重复的索引(它们消耗写入却毫无收益;MySQL 可查 `sys.schema_unused_indexes`)

#### 连接池
- [ ] 每个进程一个连接池,而不是每个请求或每个模块一个
- [ ] `实例数 × 池上限` 保持在数据库 `max_connections` 之下
- [ ] 设置了 `connectionTimeoutMillis`(HikariCP 为 `connectionTimeout`),让耗尽时快速失败而不是无限排队
- [ ] 扩容前先诊断了耗尽原因:找出是什么占着连接(长事务、漏掉的 `await`、泄漏的 client)
- [ ] serverless / 自动扩缩容前置了复用连接的代理(pgbouncer、RDS Proxy;MySQL 可用 ProxySQL),而不是更大的池

### API
- [ ] 响应时间 < 200ms(p95)
- [ ] 请求处理器中无同步重型计算
- [ ] 用批量操作替代逐个调用的循环
- [ ] 响应压缩(gzip/brotli)
- [ ] 合适的缓存(内存、Redis、CDN)

### 基础设施
- [ ] 静态资源走 CDN
- [ ] 服务器靠近用户(或边缘部署)
- [ ] 配置了水平扩展(如需要)
- [ ] 有供负载均衡器用的健康检查端点

## 缓存策略

决策材料(选哪一层、用哪种失效策略、什么永远不该缓存)在 `performance-optimization` skill 里。本节覆盖读写模式与清单。

### 读写模式

| 模式 | 工作方式 | 适用场景 | 注意 |
|---|---|---|---|
| **Cache-aside**(惰性) | 应用先查缓存,未命中则读源并回填 | 默认选择;读多,能容忍首次冷命中 | 每次未命中都打到源,所以需要雪崩防护 |
| **Read-through** | 缓存层自己在未命中时加载 | 想把加载路径集中在一处,而不是散在每个调用点 | 掩盖了源的时延;慢的源看起来像慢的缓存 |
| **Write-through** | 写同步落到缓存和源 | 写之后读绝不能看到旧值 | 每次写都多了缓存的时延 |
| **Write-behind**(write-back) | 写先落缓存,源异步更新 | 写多,且源是瓶颈 | 缓存在刷回前挂掉就有丢数据窗口。需要你能站得住的持久性保证 |

### 负缓存

结果的*不存在*也要缓存。一个每次查都未命中的 key(循环里探测一个不存在的用户 ID、一个 404 的资源)会把每个请求都送到源——那是一个只保护正常路径的缓存。

- 存一个显式的「不存在」哨兵值,TTL 比正向条目**更短**
- 负缓存 TTL 要短到新建的记录能及时出现
- 绝不让源的*错误*变成负缓存条目,否则一分钟的故障会变成很多分钟

### 请求合并与雪崩防护

一次重算,N 个等待者。防止一个热 key 过期时把全部并发负载一次性交给源:

`typescript
const inFlight = new Map<string, Promise<unknown>>;

function loadOnce<T>(key: string, fetcher:  => Promise<T>): Promise<T> {
  const existing = inFlight.get(key) as Promise<T> | undefined;
  if (existing) return existing;
  const p = fetcher.finally( => inFlight.delete(key));
  inFlight.set(key, p);
  return p;
}
`

对共享缓存,同样的思路需要一把分布式锁,或者用 `stale-while-revalidate` 让等待者拿旧值而不是阻塞。(Java 进程内缓存里 Caffeine `get(key, mappingFunction)` / Guava `LoadingCache` 自带这种合并;Redis 场景可用 `SET NX` 做互斥重算。)

### 缓存清单
- [ ] 被缓存的调用先被测量证明确实昂贵(缓存一个快调用只多一跳,毫无收益)
- [ ] 读写比例能支撑这个缓存(重读的频率远高于写入)
- [ ] 缓存 key 包含响应所依赖的每一个输入:租户、查看者、locale、权限、feature flag
- [ ] 没有按用户数据缓存在不能标识用户的 key 下
- [ ] 只选了一种失效策略(TTL、事件/tag 或带版本的 key),不是无意中的混用
- [ ] 可接受的过期窗口被写了下来,而不是由随手敲的 TTL 隐含
- [ ] 热 key 有雪崩防护(合并、锁或 `stale-while-revalidate`)
- [ ] 负结果用更短的 TTL 缓存;源的错误从不缓存
- [ ] 设了淘汰策略和内存上限(无界缓存就是内存泄漏)
- [ ] 监控了命中率——没人测量的缓存是一个假设,而低命中率是纯开销
- [ ] 没有缓存任何过期即为正确性 bug 的东西(余额、权限、结算时的库存)

## 测量命令

### INP 现场数据与 DevTools 工作流

1. **先看现场数据** —— 在优化前,查 [CrUX Vis](https://developer.chrome.com/docs/crux/vis) 或你的 RUM 工具里的真实用户 INP
2. **定位慢交互** —— 打开 DevTools → Performance 面板 → 边交互边录制;找由点击/按键触发的长任务
3. **在中端 Android 上测试** —— INP 问题往往只在较慢硬件上暴露;用真机或 DevTools CPU 节流(4×–6× 降速)

`bash
# Lighthouse CLI
npx lighthouse http://localhost:3000 --output json --output-path ./report.json

# Bundle analysis
npx webpack-bundle-analyzer stats.json
# or for Vite:
npx vite-bundle-visualizer

# Check bundle size
npx bundlesize
javascript
// Web Vitals in code
import { onLCP, onINP, onCLS } from 'web-vitals';
onLCP(console.log);
onINP(console.log);
onCLS(console.log);

// INP with interaction-level detail (attribution build). The attribution build
// exports the same names, so alias it when both builds share a module.
import { onINP as onINPWithAttribution } from 'web-vitals/attribution';
onINPWithAttribution(({ value, attribution }) => {
  const { interactionTarget, inputDelay, processingDuration, presentationDelay } = attribution;
  console.log({ value, interactionTarget, inputDelay, processingDuration, presentationDelay });
});
`

## 常见反模式

| 反模式 | 影响 | 修复 |
|---|---|---|
| N+1 查询 | DB 负载线性增长 | 用 join、includes 或批量加载 |
| 无界查询 | 内存耗尽、超时 | 始终分页,加 LIMIT |
| 缺少索引 | 数据增长后读取变慢 | 为筛选/排序列加索引 |
| 不看计划就加索引 | 付了写入成本,读取收益未证实 | 前后都跑 `EXPLAIN ANALYZE`;计划没变就回退 |
| 冗余 / 未使用的索引 | 每次写入都为它们付费 | 审计使用统计,删掉没人读的 |
| 每个请求一个连接池 | 负载下耗尽 `max_connections` | 每个进程一个池;serverless 用代理 |
| 缓存 key 漏了查看者 | 一个用户的数据被端给另一个用户 | 按租户、查看者、locale、权限做 key |
| 无界缓存 | 披着优化外衣的内存泄漏 | 设淘汰策略和内存上限 |
| 热 key 缓存雪崩 | 过期瞬间源吃下全部并发负载 | 合并未命中,或 `stale-while-revalidate` |
| 布局抖动 | 卡顿、掉帧 | 批量读 DOM,再批量写 |
| 未优化的图片 | LCP 慢、浪费带宽 | 用 WebP、响应式尺寸、懒加载 |
| 大包体 | Time to Interactive 慢 | 代码分割、tree shake、审计依赖 |
| 阻塞主线程 | INP 差、UI 无响应 | 用 `scheduler.yield` / `yieldToMain` 拆分长任务,下放到 Web Worker |
| 内存泄漏 | 内存增长、最终崩溃 | 清理监听器、定时器、引用 |
