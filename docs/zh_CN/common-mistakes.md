# 常见错误

每一条都是真实踩过的。左边是现象，右边是根因和改法。

## 配置

### 1. 技能绑了但不生效

**Bad**
```text
把本机 skills 目录里的 skill 名字写进 agent skills set
→ 报错找不到，或静默跳过
```

**Good**
```text
做法全部放 templates/skills/，push.py 推成 workspace skill 再绑定
config.json 的 skills 数组就是该角色的白名单
```

根因：本机技能和 workspace 技能是两个来源、两套绑定路径。本仓库统一走 workspace。见 [config-layers](config-layers.md)。

### 2. MCP 配置把继承的服务器全关掉了

**Bad**
```json
{"mcpServers": {"playwright": {...}}}
```
→ 该 agent 原本从用户配置 / 插件继承的 MCP 全部消失。

**Good**
```text
确认哪些 MCP 是继承来的，只有真要独占时才写 agent 自有 mcp_config。
null = 继承；{} = 空覆盖；有内容 = 严格模式只有这些
```

### 3. custom_env 被写成整体覆盖

**Bad**
```bash
multica agent env set <id> --custom-env '{"CLAUDE_MEM_DISABLE_TOOL_HOOKS":"1"}'
```
→ 原有的 token、`IS_SANDBOX` 等全丢了，agent 直接跑不起来。

**Good**
```bash
multica agent env get <id> --output json \
  | python3 -c "import json,sys;e=json.load(sys.stdin)['custom_env'];e['K']='v';print(json.dumps(e))" \
  | multica agent env set <id> --custom-env-stdin
```

### 4. thinking 配置漂移

**Bad**：只在建 agent 时下发一次 thinking，之后手工改过就再也对不上。

**Good**：每次推送都带 thinking，用 `--check` 比对。

### 5. 角色指令里塞流程

**Bad**
```markdown
## 你的角色：全栈开发工程师
按 plan 实现。做完后如果评审通过，就让质量工程师复核，
然后知识沉淀，然后运维准备发布……
```

**Good**
```markdown
## 你的角色：全栈开发工程师
按 plan 小步实现、测试先行。
下一步交给谁由小队规则决定，你只写「下一步：@质量工程师（test + review）」。
```

根因：流程写进每个角色 → 改一次要改十份 → 必然漂移 → 每个角色对流程的理解还不一样。

## 协作

### 6. 一次派三个人

**Bad**：`@产品经理 @架构师 @全栈 你们一起看下这个需求`

**Good**：一次只派一个，派活评论写「目标一句话 + 产物路径 + Issue 链接」。

### 7. 自己给自己盖章

**Bad**：质量工程师修完 bug，自己 review 通过。

**Good**：谁改的谁不评审。修复后回到**同一个**评审方复核，不换人也不跳过。

### 8. 口头宣告完成

**Bad**：`已完成：测试通过，可以上线。`

**Good**
```text
已完成：test
产物：requirements/xxx/plan.md @ feat/xxx a1b2c3d
验证：`npm test` → 42 passed, 0 failed, exit 0
下一步：@质量工程师（test + review）
```

### 9. 审核点被代为确认

**Bad**：智能体说「提出人已同意，I've marked it as approved.」

**Good**：回复「审核点需要本人确认」，状态保持 `in_review`。

群里转来的回复必须核验系统记录的触发人，不是正文里写的人。

### 10. 没 push 就报完成

**Bad**：`阶段：已完成` 但代码只在本地 commit。

**Good**：写完成评论前跑 `git log origin/<分支>..HEAD --oneline`，输出非空就先推。

下游拿到旧代码 → 白跑一轮 → 评审结论作废 → 重来。

### 11. 在过时的基点上开发

**Bad**：分支 fork 出来三天没 fetch，一推就全量冲突。

**Good**：每轮开工 `git fetch` + `git rev-list --count HEAD..origin/main`，落后就 rebase。

### 12. 一条意见跑一轮

**Bad**：用户连发三条评论 → 三次 change → 三轮返工。

**Good**：攒批。回复「已收到，全记下了，没有别的意见的话我一次处理」，等齐再派一轮。

## 门禁

### 13. 提示词当安全边界

**Bad**：`禁止推送主干` 只写在 instructions 里。

**Good**：分支保护 + pre-receive hook + 不给发布权限。

Agent 会因上下文压缩、指令冲突、理解偏差而违反提示词。**能被绕过的东西不是门禁。**

### 14. 门禁由产出者执行

**Bad**：架构师写完 spec，自己判定 spec 合格。

**Good**：由不产出的 Leader 复核，或由 CI 检查。

### 15. 所有改动都上两层门禁

**Bad**：改一个文案也要过架构评审 + 安全评审 + 测试评审。

**Good**：默认一层；只对敏感链路（鉴权、个人信息、资金、对外接口、性能敏感）加专业评审。

### 16. 不跑基线就改

**Bad**：`mvn test` 失败 3 个，判断是自己改坏了，花两小时去修一个本来就在主干坏掉的测试。

**Good**：改之前先跑一次记下结果。基线就失败时写「基线即失败：xxx」，只对比改动前后。

## 运行环境

### 17. 没有 runtime 就建 agent

**Bad**：建了 10 个 agent，Issue 一直 `queued`。

**Good**：先 `multica runtime list` 确认有活跃 runtime（`last_seen_at` 是最近几分钟）。

### 18. 绝对路径写死在通用模板里

**Bad**：`/opt/company/whatever` 写进角色的 instructions。

**Good**：通用模板不出现机器相关路径；需要的路径写在项目 `CLAUDE.md` 或 custom_env 里。个人电脑上跑时这些路径不存在。

### 19. worktree 下 commit 钩子报 ENOTDIR

**Bad**：提交全部失败，然后 `--no-verify` 一把梭。

**Good**：手动跑钩子原本要做的检查，两项都通过后 `LEFTHOOK=0 git commit`，在提交说明里写清原因。只限这个已知问题，其他错误正常修。

## 记忆 / 上下文

### 20. 工具调用全记一遍把成本刷爆

**Bad**：装了记忆插件，agent 每次工具调用都记一条。

**Good**：只记会话总结。设 `CLAUDE_MEM_DISABLE_TOOL_HOOKS=1`，不要设禁止总结的那个变量——设了就完全不写记忆。

### 21. 交接靠本地状态

**Bad**：状态写在 `.some/state.json`，不入 git。下一个任务崭新检出，状态丢了。

**Good**：交接靠分支。状态能从分支上的产物重建，重建不出来就问人，不要把用户打回第一阶段。
