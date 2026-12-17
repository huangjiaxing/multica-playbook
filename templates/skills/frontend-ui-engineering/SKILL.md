---
name: frontend-ui-engineering
description: |
  构建生产级、可访问(accessible)、响应式的面向用户界面。当构建或修改界面和页面、创建组件、实现布局、满足 WCAG 无障碍要求、管理状态,或当产出需要看起来和用起来是生产级质量而非 AI 生成感时使用。

  触发条件:当用户提到以下意图时激活——
  - "写个组件 / 页面" / "做个前端界面" / "实现这个 UI"
  - "做响应式布局" / "适配移动端"
  - "加无障碍 / 满足 WCAG / a11y"
  - "状态怎么管 / state 管理"
  - "别做成一股 AI 味 / 要生产级质感"
---

# Frontend UI Engineering(前端 UI 工程)

## 概述

构建可访问、高性能、视觉精致的生产级用户界面。目标是让 UI 看起来像出自一线公司里懂设计的工程师之手,而不是 AI 生成的。这意味着真正遵循设计系统、恰当的无障碍处理、经过思考的交互模式,以及没有那种千篇一律的"AI 审美"。

## 何时使用

- 构建新的 UI 组件或页面
- 修改现有的面向用户界面
- 实现响应式布局
- 添加交互或状态管理
- 修复视觉或 UX 问题

## 用项目已有的工具验证

跑项目自己的测试、类型检查或 lint 命令。不要只为了检查自己的产出去安装框架、测试运行器或类型检查器;项目里什么都没有时,对照[验证](#验证)清单人工评审代码,并说明哪些检查没能跑。

## 组件架构

### 文件结构

把与一个组件相关的一切放在一起:

`
src/components/
  TaskList/
    TaskList.tsx          # Component implementation
    TaskList.test.tsx     # Tests
    TaskList.stories.tsx  # Storybook stories (if using)
    use-task-list.ts      # Custom hook (if complex state)
    types.ts              # Component-specific types (if needed)
`

### 组件模式

**组合优于配置:**

`tsx
// Good: Composable
<Card>
  <CardHeader>
    <CardTitle>Tasks</CardTitle>
  </CardHeader>
  <CardBody>
    <TaskList tasks={tasks} />
  </CardBody>
</Card>

// Avoid: Over-configured
<Card
  title="Tasks"
  headerVariant="large"
  bodyPadding="md"
  content={<TaskList tasks={tasks} />}
/>
`

**保持组件职责单一:**

`tsx
// Good: Does one thing
export function TaskItem({ task, onToggle, onDelete }: TaskItemProps) {
  return (
    <li className="flex items-center gap-3 p-3">
      <Checkbox checked={task.done} onChange={ => onToggle(task.id)} />
      <span className={task.done ? 'line-through text-muted' : ''}>{task.title}</span>
      <Button variant="ghost" size="sm" onClick={ => onDelete(task.id)}>
        <TrashIcon />
      </Button>
    </li>
  );
}
`

**把数据获取与展示分离:**

`tsx
// Container: handles data
export function TaskListContainer {
  const { tasks, isLoading, error, refetch, toggleTask, deleteTask } = useTasks;

  if (isLoading) return <TaskListSkeleton />;
  if (error) return <ErrorState message="Failed to load tasks" retry={refetch} />;
  if (tasks.length === 0) return <EmptyState message="No tasks yet" />;

  return <TaskList tasks={tasks} onToggle={toggleTask} onDelete={deleteTask} />;
}

// Presentation: handles rendering
export function TaskList({ tasks, onToggle, onDelete }: { tasks: Task[] } & Pick<TaskItemProps, 'onToggle' | 'onDelete'>) {
  return (
    <ul role="list" className="divide-y">
      {tasks.map(task => <TaskItem key={task.id} task={task} onToggle={onToggle} onDelete={onDelete} />)}
    </ul>
  );
}
`

## 状态管理

**选能解决问题的最简单方案:**

`
Local state (useState)           → Component-specific UI state
Lifted state                     → Shared between 2-3 sibling components
Context                          → Theme, auth, locale (read-heavy, write-rare)
URL state (searchParams)         → Filters, pagination, shareable UI state
Server state (React Query, SWR)  → Remote data with caching
Global store (Zustand, Redux)    → Complex client state shared app-wide
`

**避免超过 3 层的 prop 透传(prop drilling)。** 如果你在把 props 穿过一些根本用不到它们的组件,就引入 context 或重构组件树。

## 遵循设计系统

### 参考驱动的 UI 质量

产品需要独特的视觉方向时,先收集证据,再定布局:

1. 在可信的参考库里检索,或使用产品团队提供的参考。
2. 研究两三个相关界面,记下层级、信息密度、导航、控件、响应式行为和交互状态上的取舍。
3. 动手前把这些取舍写成一份简短的设计契约:页面的职责、主操作、必须覆盖的状态、响应式规则、要排除的模式。
4. 用产品自己的组件、token、内容和视觉语言重建有用的结构。绝不照搬别家产品的品牌、专有文案、图片或完整布局。

参考是证据,不是模板。拿不到参考时,写明所做的假设,并对照产品现有设计系统验证结果。

### 避免 AI 审美

AI 生成的 UI 有一眼能认出的套路。全部避开:

| AI 默认套路 | 为什么是问题 | 生产级质量 |
|---|---|---|
| 满屏紫色/靛蓝 | 模型默认用视觉上"安全"的配色,导致每个应用长得都一样 | 用项目真实的配色方案 |
| 过度使用渐变 | 渐变增加视觉噪声,和多数设计系统冲突 | 扁平化,或与设计系统匹配的微妙渐变 |
| 万物圆角(rounded-2xl) | 最大圆角在传递"友好"感,却无视真实设计里圆角半径的层次 | 用设计系统里一致的 border-radius |
| 千篇一律的 hero 区块 | 模板化布局,与真实内容或用户需求毫无关联 | 内容优先的布局 |
| Lorem ipsum 式文案 | 占位文本掩盖了真实内容才会暴露的布局问题(长度、换行、溢出) | 贴近真实的占位内容 |
| 到处超大内边距 | 一律的慷慨 padding 会破坏视觉层次并浪费屏幕空间 | 一致的间距刻度 |
| 套路卡片网格 | 均匀网格是无视信息优先级和浏览模式的布局偷懒 | 目的驱动的布局 |
| 阴影堆砌 | 层叠阴影带来的纵深会与内容争夺注意力,并拖慢低端设备的渲染 | 除非设计系统指定,否则用微妙阴影或不用阴影 |

### 间距与布局

用一致的间距刻度。不要自己造数值:

`css
/* Use the scale: 0.25rem increments (or whatever the project uses) */
/* Good */  padding: 1rem;      /* 16px */
/* Good */  gap: 0.75rem;       /* 12px */
/* Bad */   padding: 13px;      /* Not on any scale */
/* Bad */   margin-top: 2.3rem; /* Not on any scale */
`

### 排版

尊重字体层次:

`
h1 → Page title (one per page)
h2 → Section title
h3 → Subsection title
body → Default text
small → Secondary/helper text
`

不要跳级使用标题。不要把标题样式用在非标题内容上。

### 颜色

- 使用语义化的颜色 token:`text-primary`、`bg-surface`、`border-default`——而非裸的十六进制值
- 确保足够的对比度(常规文本 4.5:1,大号文本 3:1)
- 不要仅靠颜色传达信息(同时用图标、文字或图案)

## 无障碍(WCAG 2.2 AA)

每个组件都必须满足以下标准:

菜单、对话框、标签页(tabs)、listbox 和 combobox,严格按 [WAI-ARIA APG 模式](https://www.w3.org/WAI/ARIA/apg/patterns/) 实现。

### 键盘导航

`tsx
// Every interactive element must be keyboard accessible
<button onClick={handleClick}>Click me</button>        // ✓ Focusable by default
<div onClick={handleClick}>Click me</div>               // ✗ Not focusable
<div role="button" tabIndex={0} onClick={handleClick}    // ✓ But prefer <button>
     onKeyDown={e => {
       if (e.key === 'Enter') handleClick;
       if (e.key === ' ') e.preventDefault;
     }}
     onKeyUp={e => {
       if (e.key === ' ') handleClick;
     }}>
  Click me
</div>
`

### ARIA 标签

`tsx
// Label interactive elements that lack visible text
<button aria-label="Close dialog"><XIcon /></button>

// Label form inputs
<label htmlFor="email">Email</label>
<input id="email" type="email" />

// Or use aria-label when no visible label exists
<input aria-label="Search tasks" type="search" />
`

### 焦点管理

`tsx
// Move focus when content changes
function Dialog({ isOpen, onClose }: DialogProps) {
  const closeRef = useRef<HTMLButtonElement>(null);

  useEffect( => {
    if (isOpen) closeRef.current?.focus;
  }, [isOpen]);

  // Trap focus inside dialog when open
  return (
    <dialog open={isOpen}>
      <button ref={closeRef} onClick={onClose}>Close</button>
      {/* dialog content */}
    </dialog>
  );
}
`

### 有意义的空状态与错误状态

`tsx
// Don't show blank screens
function TaskList({ tasks, onCreateTask }: { tasks: Task[]; onCreateTask:  => void }) {
  if (tasks.length === 0) {
    return (
      <div role="status" className="text-center py-12">
        <TasksEmptyIcon className="mx-auto h-12 w-12 text-muted" />
        <h3 className="mt-2 text-sm font-medium">No tasks</h3>
        <p className="mt-1 text-sm text-muted">Get started by creating a new task.</p>
        <Button className="mt-4" onClick={onCreateTask}>Create Task</Button>
      </div>
    );
  }

  return <ul role="list">...</ul>;
}
`

## 响应式设计

移动端优先设计,再向上扩展:

`tsx
// Tailwind: mobile-first responsive
<div className="
  grid grid-cols-1      /* Mobile: single column */
  sm:grid-cols-2        /* Small: 2 columns */
  lg:grid-cols-3        /* Large: 3 columns */
  gap-4
">
`

在这些断点测试:320px、768px、1024px、1440px。

> **先看项目怎么定「设备」。** 上面是默认做法:同一份布局靠断点在移动 / 桌面之间切换。有些项目(尤其 PC / 移动端共用一套代码的后台)把设备判定交给 UA 或路由(`pc/mobile/` 各一套页面),断点只用于**同一设备内**的微调——这种情况通常写在 CLAUDE.md 或 ADR 里(如「设备由 UA 判断」)。开工前先查,项目有决定就跟项目走,不要用断点切布局去"修正"它。

## 加载与过渡

`tsx
// Skeleton loading (not spinners for content)
function TaskListSkeleton {
  return (
    <div className="space-y-3" role="status" aria-busy="true" aria-label="Loading tasks">
      {Array.from({ length: 3 }).map((_, i) => (
        <div key={i} className="h-12 bg-muted animate-pulse rounded" />
      ))}
    </div>
  );
}

// Optimistic updates for perceived speed
function useToggleTask {
  const queryClient = useQueryClient;

  return useMutation({
    mutationFn: toggleTask,
    onMutate: async (taskId) => {
      await queryClient.cancelQueries({ queryKey: ['tasks'] });
      const previous = queryClient.getQueryData(['tasks']);

      queryClient.setQueryData(['tasks'], (old: Task[]) =>
        old.map(t => t.id === taskId ? { ...t, done: !t.done } : t)
      );

      return { previous };
    },
    onError: (_err, _taskId, context) => {
      queryClient.setQueryData(['tasks'], context?.previous);
    },
  });
}
`

## 参见

详细的无障碍要求和测试工具,见 `ref-accessibility-checklist`。

## 常见的自我合理化

| 自我合理化 | 现实 |
|---|---|
| "无障碍是锦上添花" | 在很多司法辖区它是法律要求,也是工程质量标准。 |
| "以后再做响应式" | 事后改造响应式的难度是一开始就做的 3 倍。 |
| "设计还没定,先不做样式" | 用设计系统的默认值。无样式的 UI 会给评审者留下"坏掉了"的第一印象。 |
| "这只是个原型" | 原型会变成生产代码。把地基打对。 |
| "AI 审美暂时无所谓" | 它传递出低质量的信号。从一开始就用项目真实的设计系统。 |

## 危险信号

- 组件超过 200 行(拆分它)
- 内联样式或随手写的像素值
- 缺少错误状态、加载状态或空状态
- 没有做键盘导航测试
- 用颜色作为状态的唯一指示(红/绿而没有文字或图标)
- 一股"AI 味"(紫色渐变、超大卡片、套路布局)

## 验证

构建完 UI 之后,能用项目自己的工具检查的就跑一遍,其余对照本清单评审。不要只为了验证而加依赖或装工具链;说明哪些检查没能跑。

- [ ] 组件渲染时没有 console 报错
- [ ] 所有交互元素都可通过键盘访问(用 Tab 走一遍页面)
- [ ] 屏幕阅读器能传达页面的内容与结构
- [ ] 响应式:在 320px、768px、1024px、1440px 下都正常
- [ ] 加载、空、错误、成功、无权限等状态在适用时都已处理
- [ ] 遵循项目的设计系统(间距、颜色、排版)
- [ ] 渲染结果通过了一轮针对 UI 的最终收尾检查
- [ ] dev tools 或 axe-core 里没有无障碍告警
