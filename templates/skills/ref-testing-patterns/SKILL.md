---
name: ref-testing-patterns
description: |
  共享规范：testing-patterns。被其他 skill 引用，按名字加载即可。
---

> 本文件是跨 skill 共享的规范，被其它 skill 用 `ref-testing-patterns` skill 引用。

# 测试模式参考(JavaScript/TypeScript)

JavaScript/TypeScript 测试模式速查——Jest、React Testing Library、Supertest 与 Playwright——用来演示 `test-driven-development` skill 中的通用原则。原则(Arrange-Act-Assert、命名、mock 纪律、反模式)适用于任何生态;这里展示的语法与工具是 JS/TS 专用的。在其它技术栈(如 Java 的 JUnit 5 + Mockito)中,用仓库自身的测试框架与命令遵循同一套原则即可。

## 目录

- [测试结构(Arrange-Act-Assert)](#测试结构arrange-act-assert)
- [测试命名约定](#测试命名约定)
- [常见断言](#常见断言)
- [Mock 模式](#mock-模式)
- [React/组件测试](#react组件测试)
- [API / 集成测试](#api--集成测试)
- [E2E 测试(Playwright)](#e2e-测试playwright)
- [测试反模式](#测试反模式)

## 测试结构(Arrange-Act-Assert)

`typescript
it('describes expected behavior',  => {
  // Arrange: Set up test data and preconditions
  const input = { title: 'Test Task', priority: 'high' };

  // Act: Perform the action being tested
  const result = createTask(input);

  // Assert: Verify the outcome
  expect(result.title).toBe('Test Task');
  expect(result.priority).toBe('high');
  expect(result.status).toBe('pending');
});
`

## 测试命名约定

`typescript
// Pattern: [unit] [expected behavior] [condition]
describe('TaskService.createTask',  => {
  it('creates a task with default pending status',  => {});
  it('throws ValidationError when title is empty',  => {});
  it('trims whitespace from title',  => {});
  it('generates a unique ID for each task',  => {});
});
`

## 常见断言

`typescript
// Equality
expect(result).toBe(expected);           // Strict equality (===)
expect(result).toEqual(expected);        // Deep equality (objects/arrays)
expect(result).toStrictEqual(expected);  // Deep equality + type matching

// Truthiness
expect(result).toBeTruthy;
expect(result).toBeFalsy;
expect(result).toBeNull;
expect(result).toBeDefined;
expect(result).toBeUndefined;

// Numbers
expect(result).toBeGreaterThan(5);
expect(result).toBeLessThanOrEqual(10);
expect(result).toBeCloseTo(0.3, 5);      // Floating point

// Strings
expect(result).toMatch(/pattern/);
expect(result).toContain('substring');

// Arrays / Objects
expect(array).toContain(item);
expect(array).toHaveLength(3);
expect(object).toHaveProperty('key', 'value');

// Errors
expect( => fn).toThrow;
expect( => fn).toThrow(ValidationError);
expect( => fn).toThrow('specific message');

// Async
await expect(asyncFn).resolves.toBe(value);
await expect(asyncFn).rejects.toThrow(Error);
`

## Mock 模式

### Mock 函数

`typescript
const mockFn = jest.fn;
mockFn.mockReturnValue(42);
mockFn.mockResolvedValue({ data: 'test' });
mockFn.mockImplementation((x) => x * 2);

expect(mockFn).toHaveBeenCalled;
expect(mockFn).toHaveBeenCalledWith('arg1', 'arg2');
expect(mockFn).toHaveBeenCalledTimes(3);
`

### Mock 模块

`typescript
// Mock an entire module
jest.mock('./database',  => ({
  query: jest.fn.mockResolvedValue([{ id: 1, title: 'Test' }]),
}));

// Mock specific exports
jest.mock('./utils',  => ({
  ...jest.requireActual('./utils'),
  generateId: jest.fn.mockReturnValue('test-id'),
}));
`

### 只在边界处 Mock

`
Mock these:                    Don't mock these:
├── Database calls             ├── Internal utility functions
├── HTTP requests              ├── Business logic
├── File system operations     ├── Data transformations
├── External API calls         ├── Validation functions
└── Time/Date (when needed)    └── Pure functions
`

## React/组件测试

`tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

describe('TaskForm',  => {
  it('submits the form with entered data', async  => {
    const onSubmit = jest.fn;
    render(<TaskForm onSubmit={onSubmit} />);

    // Find elements by accessible role/label (not test IDs)
    await screen.findByRole('textbox', { name: /title/i });
    fireEvent.change(screen.getByRole('textbox', { name: /title/i }), {
      target: { value: 'New Task' },
    });
    fireEvent.click(screen.getByRole('button', { name: /create/i }));

    await waitFor( => {
      expect(onSubmit).toHaveBeenCalledWith({ title: 'New Task' });
    });
  });

  it('shows validation error for empty title', async  => {
    render(<TaskForm onSubmit={jest.fn} />);

    fireEvent.click(screen.getByRole('button', { name: /create/i }));

    expect(await screen.findByText(/title is required/i)).toBeInTheDocument;
  });
});
`

## API / 集成测试

`typescript
import request from 'supertest';
import { app } from '../src/app';

describe('POST /api/tasks',  => {
  it('creates a task and returns 201', async  => {
    const response = await request(app)
      .post('/api/tasks')
      .send({ title: 'Test Task' })
      .set('Authorization', `Bearer ${testToken}`)
      .expect(201);

    expect(response.body).toMatchObject({
      id: expect.any(String),
      title: 'Test Task',
      status: 'pending',
    });
  });

  it('returns 422 for invalid input', async  => {
    const response = await request(app)
      .post('/api/tasks')
      .send({ title: '' })
      .set('Authorization', `Bearer ${testToken}`)
      .expect(422);

    expect(response.body.error.code).toBe('VALIDATION_ERROR');
  });

  it('returns 401 without authentication', async  => {
    await request(app)
      .post('/api/tasks')
      .send({ title: 'Test' })
      .expect(401);
  });
});
`

## E2E 测试(Playwright)

`typescript
import { test, expect } from '@playwrighttest-driven-development';

test('user can create and complete a task', async ({ page }) => {
  // Navigate and authenticate
  await page.goto('/');
  await page.getByRole('textbox', { name: /email/i }).fill('test@example.com');
  await page.getByLabel(/password/i).fill('testpass123');
  await page.getByRole('button', { name: /log in/i }).click;

  // Create a task
  await page.getByRole('button', { name: /new task/i }).click;
  await page.getByRole('textbox', { name: /title/i }).fill('Buy groceries');
  await page.getByRole('button', { name: /create/i }).click;

  // Verify task appears
  // listitem has no accessible name from its content, so filter by text
  const task = page.getByRole('listitem').filter({ hasText: /buy groceries/i });
  await expect(task).toBeVisible;

  // Complete the task
  await task.getByRole('checkbox', { name: /complete buy groceries/i }).check;
  await expect(task).toHaveCSS('text-decoration-line', 'line-through');
});
`

## 测试反模式

| 反模式 | 问题 | 更好的做法 |
|---|---|---|
| 测试实现细节 | 重构时就崩 | 测试输入/输出 |
| 到处用快照 | 没人看快照 diff | 断言具体的值 |
| 共享可变状态 | 测试互相污染 | 每个测试各自 setup/teardown |
| 测试第三方代码 | 浪费时间,不是你的 bug | Mock 掉边界 |
| 跳过测试以通过 CI | 掩盖真实 bug | 修好或删掉那个测试 |
| 长期使用 `test.skip` | 死代码 | 移除或修好它 |
| 断言过于宽泛 | 抓不到回归 | 断言要具体 |
| 无异步错误处理 | 错误被吞、假通过 | 异步测试始终 `await` |
