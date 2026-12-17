---
name: ref-accessibility-checklist
description: |
  共享规范：accessibility-checklist。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-accessibility-checklist` skill 引用。

# 无障碍(Accessibility)清单

WCAG 2.2 AA 合规的速查参考。构建界面时配合 `frontend-ui-engineering` skill 使用。

## 目录

- [核心检查项](#核心检查项)
- [常见 HTML 模式](#常见-html-模式)
- [测试工具](#测试工具)
- [速查:ARIA Live 区域](#速查aria-live-区域)
- [常见反模式](#常见反模式)

## 核心检查项

### 键盘导航
- [ ] 所有交互元素都可通过 Tab 键聚焦
- [ ] 聚焦顺序遵循视觉/逻辑顺序
- [ ] 聚焦可见(聚焦元素带轮廓/焦点环)
- [ ] 自定义控件有键盘支持(Enter 激活,Escape 关闭)
- [ ] 无键盘陷阱(用户始终能用 Tab 离开某个组件)
- [ ] 页面顶部有跳至内容(skip-to-content)链接——(至少)在键盘聚焦时可见
- [ ] 模态框打开时锁定焦点,关闭时把焦点归还

### 屏幕阅读器
- [ ] 所有图片有 `alt` 文本(装饰性图片用 `alt=""`)
- [ ] 所有表单输入有关联标签(`<label>` 或 `aria-label`)
- [ ] 按钮和链接有描述性文本(不是 "Click here")
- [ ] 纯图标按钮有 `aria-label`
- [ ] 页面有且仅有一个 `<h1>`,标题层级不跳级
- [ ] 动态内容变化会被播报(`aria-live` 区域)
- [ ] 表格的 `<th>` 表头带 scope

### 视觉
- [ ] 文本对比度:正常文本 ≥ 4.5:1;大号文本 ≥ 3:1(至少 18pt / 24 CSS px,粗体时至少 14pt / 约 18.67 CSS px)。不达标的对比度不得四舍五入凑到阈值。
- [ ] UI 组件相对背景对比度 ≥ 3:1
- [ ] 颜色不是传达信息的唯一手段
- [ ] 文本可缩放到 200% 而不破坏布局
- [ ] 无每秒闪烁超过 3 次的内容

### 表单
- [ ] 每个输入都有可见标签
- [ ] 必填字段有标示(不仅靠颜色)
- [ ] 错误信息具体,且与对应字段关联
- [ ] 错误状态不仅靠颜色体现(图标、文本、边框)
- [ ] 表单提交错误做了汇总且可聚焦
- [ ] 已知字段使用 autocomplete(例如 `type="email" autocomplete="email"`)

### 内容
- [ ] 声明了语言(`<html lang="en">`)
- [ ] 页面有描述性的 `<title>`
- [ ] 链接与周围文本可区分(不仅靠颜色)
- [ ] 触控目标满足 24x24 CSS px(SC 2.5.8,AA 级),含其间距与例外规则;44x44 CSS px 是增强的 AAA 级目标(SC 2.5.5)
- [ ] 有意义的空状态(不是空白屏)

## 常见 HTML 模式

### 按钮 vs. 链接

`html
<!-- Use <button> for actions -->
<button onClick={handleDelete}>Delete Task</button>

<!-- Use <a> for navigation -->
<a href="/tasks/123">View Task</a>

<!-- NEVER use div/span as buttons -->
<div onClick={handleDelete}>Delete</div>  <!-- BAD -->
`

### 表单标签

`html
<!-- Explicit label association -->
<label for="email">Email address</label>
<input id="email" type="email" required />

<!-- Implicit wrapping -->
<label>
  Email address
  <input type="email" required />
</label>

<!-- Hidden label (visible label preferred) -->
<input type="search" aria-label="Search tasks" />
`

### ARIA 角色

`html
<!-- Navigation -->
<nav aria-label="Main navigation">...</nav>
<nav aria-label="Footer links">...</nav>

<!-- Status messages -->
<div role="status" aria-live="polite">Task saved</div>

<!-- Alert messages -->
<div role="alert">Error: Title is required</div>

<!-- Modal dialogs -->
<dialog aria-modal="true" aria-labelledby="dialog-title">
  <h2 id="dialog-title">Confirm Delete</h2>
  ...
</dialog>

<!-- Loading states -->
<div role="status" aria-busy="true" aria-label="Loading tasks">
  <Spinner />
</div>
`

### 无障碍列表

`html
<ul role="list" aria-label="Tasks">
  <li>
    <input type="checkbox" id="task-1" aria-label="Complete: Buy groceries" />
    <label for="task-1">Buy groceries</label>
  </li>
</ul>
`

## 测试工具

`bash
# Automated audit (versions pinned for repeatable browser-driver behavior)
npx --yes @axe-core/cli@4.13.0 http://localhost:3000 --exit
npx --yes pa11y@9.1.1 http://localhost:3000

# In browser
# Chrome DevTools → Lighthouse → Accessibility
# Chrome DevTools → Elements → Accessibility tree

# Screen reader testing
# macOS: VoiceOver (Cmd + F5)
# Windows: NVDA (free) or JAWS
# Linux: Orca
`

## 速查:ARIA Live 区域

| 取值 | 行为 | 用于 |
|-------|----------|---------|
| `aria-live="polite"` | 在下一次停顿时播报 | 状态更新、保存确认 |
| `aria-live="assertive"` | 立即播报 | 错误、时效性告警 |
| `role="status"` | 等同于 `polite` | 状态消息 |
| `role="alert"` | 等同于 `assertive` | 错误消息 |

## 常见反模式

| 反模式 | 问题 | 修复 |
|---|---|---|
| 用 `div` 当按钮 | 不可聚焦,无键盘支持 | 用 `<button>` |
| 缺少 `alt` 文本 | 图片对屏幕阅读器不可见 | 添加描述性 `alt` |
| 仅靠颜色的状态 | 色盲用户看不见 | 添加图标、文本或纹样 |
| 自动播放媒体 | 令人迷惑,无法停止 | 添加控件,不要自动播放 |
| 无 ARIA 的自定义下拉 | 键盘/屏幕阅读器无法使用 | 用原生 `<select>` 或正确的 ARIA listbox |
| 移除焦点轮廓 | 用户看不到自己在哪 | 给轮廓加样式,不要移除 |
| 空链接/空按钮 | 播报为 "Link" 却无描述 | 添加文本或 `aria-label` |
| `tabindex > 0` | 破坏自然 tab 顺序 | 只用 `tabindex="0"` 或 `-1` |
