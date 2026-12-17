# 四层配置详解

「配了没生效」几乎都是层放错了。这一篇把每一层讲清楚，以及它在本仓库里由谁负责下发。

## 1. 指令的四个位置

```text
Issue      = 我们在做什么？     ← 一次性的，SKILL 里不写
Project    = 我们应该知道什么？ ← 每个项目不同，不通用
Agent      = 我的职责是什么？   ← templates/agents/<slug>.md
Squad      = 谁该做什么？       ← templates/squad.md
Skill      = 我该怎么做？       ← workspace 或 runtime 里的 SKILL.md
CI / 分支保护 = 什么必须真的通过？← 平台配置
```

### Agent 指令 vs Squad 说明

这是最常混淆的一对。

| | Agent 指令 | Squad 说明 |
|---|---|---|
| 注入给谁 | 那个 Agent 自己 | **只有 Leader** |
| 写什么 | 我的职责、边界、交付物 | 全局路由、分诊、审核点、状态规则 |
| 不该写什么 | 派活规则、其他角色的职责 | 某个角色的具体做法 |
| 为什么 | 每个角色都知道自己的边界，就不需要互相猜 | 路由只有一份，改一处全局生效 |

**判断方法**：这句话是不是**只对一个角色成立**？是 → agent 指令；对所有角色成立 → `common.md`；是「谁派给谁」→ squad 说明。

### common.md 放什么

所有角色共享的、跟具体职责无关的约定：

- 生命周期与阶段触发（先读命令文件，再加载 skill）
- 「只做自己的阶段」
- 在哪个仓库工作、CodeGraph 优先
- 交接靠 git 分支（fetch、rebase、push 验证）
- 回复格式三行、直接交接 vs 交回 Leader
- git 安全边界、凭据纪律
- 质量证据要求、基线对比
- worktree 下 commit 钩子 ENOTDIR 的处理
- 多轮交互、运行环境差异

这些内容如果写进每个 `agents/*.md`，改一次要改十份，而且必然漂移。

## 2. 技能：本仓库不再依赖本机

Multica 里技能有两个来源，这个区别曾经是最大的坑：

```text
workspace 技能库（服务端）              运行时技能（机器本地）
multica skill create / list             编码 agent 的本地 skills 目录
agent skills set <id> --skill-ids…      它装的插件
        ↓                                      ↓
   必须显式绑定                          默认全部可用
```

**本仓库的做法：全部走 workspace 技能库。**

`templates/skills/` 下有 39 个技能，`push.py` 先创建 / 更新它们，再绑给对应角色。所以：

- 新机器上不需要预装任何 skill，也不需要去翻编码 agent 的本地目录。
- 换 coding agent（Claude Code / Codex / 其它）时做法不变——它读到的是 workspace 下发的技能。
- 技能随仓库版本化，能 diff、能回滚。

### 想收窄某个角色的技能

`config.json` 里每个角色有一个 `skills` 数组，**这就是白名单**：只绑这些，其余不绑。改完 `push.py` 一次即可。

不需要再去动运行时的 `disabled_runtime_skills`——那是另一套账，和 workspace 技能不联动，维护成本高且容易漂移。

### 下发是怎么落到机器上的（实测）

daemon 在任务开始前把绑定的技能**实体化**到任务工作目录：

| provider | 落点 |
|---|---|
| Claude Code | `<workdir>/.claude/skills/<name>/SKILL.md` |
| Codex | 任务独立的 `CODEX_HOME/skills/` |
| Copilot | `<workdir>/.github/skills/` |
| CodeBuddy | `<workdir>/.codebuddy/skills/` |

所以「新机器装什么 coding agent」都能拿到同一套做法，不需要预装。

### 两个 provider 的实测结果（2026-12-09）

在测试工作区真实跑了两个任务，让 agent 报告它读到的原文：

| provider | 落点 | 读到的内容 | 结论 |
|---|---|---|---|
| Codex | `CODEX_HOME/skills/<name>/SKILL.md` | `spec-driven-development` 里是「需求单 ID」（workspace 版），本机 user-level 目录里没有 `ref-writing-style` 但也能读到 | **workspace 版优先生效** |
| Claude Code（干净机器） | `<workdir>/.claude/skills/<name>/SKILL.md` | 同 Codex | 生效 |
| Claude Code（已装旧版） | 同上，但加载落在 user-level 目录 | 读到旧版措辞（本机旧版） | **被本机旧版遮盖** |

Codex 的优先级由 daemon 保证：`seedUserCodexSkills` 会跳过与 workspace 技能同名的 user skill，让 workspace 版占位；如果 user skill 目录已被链接占住，workspace 版写到 `<name>-multica` 兄弟目录，不覆盖任何东西。

**新机器不会遇到遮盖**：user-level 目录是空的，只有 project-level 那份。

判别方式：看 skill 加载时返回的 `Base directory`——落在 user-level 目录就是被遮盖了，落在 `<workdir>/.claude/skills/` 才是对的。

老机器上可以跑一次自检，看清楚有没有被遮盖（**只诊断，不要据此删本机技能**）：

```bash
python3 verify.py                        # 查 $HOME/.claude/skills
python3 verify.py --dir $HOME/.codex/skills  # 查别的 user-level 目录
```

> 另一个相关行为：daemon 写入时如果发现 workdir 里已有同 slug 的目录（上一轮 agent 自己建的），会另开一个 `<name>-multica` 目录，不会覆盖任何东西。

### 干净环境下的执行级验证（实测）

不只靠推理。用一个空配置目录，相当于新装了一台机器：

```bash
mkdir -p /tmp/emptysim/cfg /tmp/emptysim/proj/.claude/skills/spec-driven-development
cp templates/skills/spec-driven-development/SKILL.md \
   /tmp/emptysim/proj/.claude/skills/spec-driven-development/

cd /tmp/emptysim/proj
CLAUDE_CONFIG_DIR=/tmp/emptysim/cfg claude -p "列出你能看到的所有 skill 名称"
```

结果：

| 观察 | 结果 |
|---|---|
| `spec-driven-development` | 从 **project-level** 加载到了（user-level 是空的） |
| 内容版本 | 读到的是仓库改写后的措辞、没有改写前的旧措辞 → **workspace 版** |
| 额外出现的 13 个技能 | `dataviz` / `init` / `security-review` 等，是 Claude Code **CLI 自带**的内置技能，随安装包走，不属于用户目录 |
| MCP | `--strict-mcp-config` + `{"mcpServers": {}}` → **零 MCP** |

这验证了三件事：技能从下发目录加载、内容就是仓库里那份、干净环境下不会冒出本机工具。

### 加一个新技能

1. 在 `templates/skills/<name>/SKILL.md` 写好（frontmatter 的 `name` 必须等于目录名）。
2. 需要附属文件（references、脚本）时放同目录，`push.py` 会用 `skill files upsert` 一起推。
3. 在 `config.json` 里把 `<name>` 加进需要的角色。
4. `check.py` 会校验「引用的技能都存在、目录名和 frontmatter 一致」，不一致直接报错。

### 从能力源头重新导入

如果你维护着一套工作流仓库（skill 源），改完跑：

```bash
python3 import_skills.py          # 从源目录重新生成 templates/skills/
python3 check.py                  # 确认没有残留的公司内容与本机路径
python3 push.py --workspace <slug>
```

`import_skills.py` 会顺带做两件事：把 slash 命令正文并进对应 skill、把所有本机路径改写成技能名引用。

## 3. MCP：随配置声明，脚本下发

MCP 有两层，合并时 **agent 自己的同名条目优先**：

| 层 | 存哪 | 怎么配 |
|---|---|---|
| workspace MCP 库 | 服务端，按 agent 分配 | `workspace mcp add` + `agent mcp add` |
| agent 自有 `mcp_config` | agent 记录本身 | `agent update --mcp-config-stdin` |

**本仓库用第一层**：在 `config.json` 的 `mcp_servers` 里声明服务器，在需要的角色的 `mcp` 数组里引用，`push.py` 负责添加到 workspace 库并分配给 agent。这样 MCP 也进仓库、能 review、换机器不用重配。

```json
"mcp_servers": {
  "playwright": {"command": "npx", "args": ["-y", "@playwright/mcp@latest", "--headless"]}
},
"agents": {
  "qa": {"mcp": ["playwright"]}
}
```

### 每个 agent 都要显式写 `mcp`（哪怕是 `[]`）

`mcp_config` 为 `null` 时 daemon 原样放行，agent 直接继承运行机器的用户级 MCP。写了（哪怕是 `{"mcpServers": {}}`）才会追加 `--strict-mcp-config`：

```go
// server/pkg/agent/claude.go
if hasManagedMcpConfig(opts.McpConfig) {   // 非 null 即 true，空对象也算
    args = append(args, "--strict-mcp-config")
}
```

所以 `push.py` 对每个 agent **无条件**写 `mcp_config`，`mcp: []` 写成 `{"mcpServers": {}}`。

### 但插件提供的 MCP 不受严格模式管（实测）

在测试工作区验证过，同一个 workspace 里两个 agent 的工具前缀完全不同：

| agent | `mcp_config` | 看到的 playwright 前缀 |
|---|---|---|
| 全栈开发（配了 playwright） | `{"mcpServers": {"playwright": ...}}` | `mcp__playwright__` ← 我们配的 |
| 技术架构师（配了 `[]`） | `{"mcpServers": {}}` | `mcp__plugin_playwright_playwright__` ← 机器上装的插件 |

也就是说：**我们自己配的 MCP 是严格隔离的，但运行机器上装的 Claude Code 插件自带的 MCP 照样会出现**，前缀带 `plugin_`。daemon 日志确认两个参数确实都传了：

```
args="[... --strict-mcp-config ... --mcp-config <redacted>]"
```

这是 Claude Code 的既有行为（插件 MCP 走另一条通道），不是配置能控制的。

**在干净环境里实测过，零 MCP**：把 `CLAUDE_CONFIG_DIR` 指向一个空目录（等价于新装机器），再用 `--strict-mcp-config` + `{"mcpServers": {}}` 启动：

```
CLAUDE_CONFIG_DIR=/tmp/emptysim/cfg claude -p "列出你看到的 MCP 前缀" \
  --strict-mcp-config --mcp-config /tmp/emptysim/mcp.json
→ 没有
```

所以「开箱一致」在 MCP 这一层成立：新机器的 user-level 目录是空的，没有插件 MCP 可继承。

### 一个必须知道的限制

**MCP 配置是只写的**：读回来只有名字和传输方式，拿不到 url / command / env。所以 `push.py` 对已存在的服务器**只做分配、不覆盖配置**。要改一个已存在的服务器，先在界面上删掉，或用 `workspace mcp update`。

### 第二个坑：`mcp_config` 的三种语义

如果绕开 workspace 库、直接写 agent 的 `mcp_config`：

- `null` → 继承用户级 MCP（编码 agent 的全局配置）+ 插件提供的 + 项目里的。
- `{}`（空对象）→ 受管覆盖，传 `--strict-mcp-config`，**插件提供的 MCP 被丢弃**。
- 有内容 → 只有这些，同样严格模式。

所以「我只想要 playwright 一个 MCP」这个看似无害的需求，实际会把该 agent 继承来的其它 MCP 一起关掉。**改 MCP 前先想清楚哪些是继承来的。**

### 凭据

MCP 条目经常带 token。`config.json` 里**不放真实凭据**，用占位或留空；落地时用 `--server-config-stdin` 手工写入，避免进出 shell 历史和 `ps`。

## 4. custom_env

`agent env set --custom-env-stdin`，**写入是整体覆盖**，不是合并。正确姿势：

```bash
multica agent env get <id> --output json \
  | python3 -c "import json,sys;e=json.load(sys.stdin)['custom_env'];e['NEW_KEY']='v';print(json.dumps(e))" \
  | multica agent env set <id> --custom-env-stdin
```

两个常见必须加的变量：

| 变量 | 值 | 为什么 |
|---|---|---|
| `CLAUDE_MEM_DISABLE_TOOL_HOOKS` | `1` | 装了记忆插件时，不逐条记录工具调用，只记会话总结。不加会刷爆 token |
| `NODE_EXTRA_CA_CERTS` | 公司 CA 证书路径 | 内网 HTTPS 自签证书，Node 工具链要信任它 |

**跨机器的坑**：这些值跟运行环境绑定。agent 在团队服务器上跑，路径就写服务器路径；在成员电脑上跑就要换。所以 `push.py` 故意不覆盖 custom_env——它是环境相关的，不能进通用模板。

## 5. 并发与 thinking

| 字段 | 建议 | 理由 |
|---|---|---|
| `max_concurrent_tasks` | 普通角色 4，审计 / 知识沉淀 2，渠道入口 8 | 同一角色并发太高会同时改同一份检出 |
| `thinking` | 编排和执行 `medium`，咨询 `high`，渠道入口 `low` | 编排要判断分诊；执行要读代码；入口只是转发 |

thinking 只在**创建时**下发过一次之后就会漂移——手工改过就再也对不上源文件。所以 `push.py` 每次都会带上 `--thinking-level`，`--check` 会比对。

## 6. 一张图总结

```text
                      ┌─ Issue ────────────── 这次做什么
                      ├─ Project ──────────── 这些仓库和背景
   Agent 指令 ────────┤
   （我的职责）        └─ common.md ────────── 团队共同约定
                              │
   Squad 说明 ─────────────────┼─ 只注入 Leader：谁派给谁、审核点、状态
                              │
   Skill ─────────────────────┼─ workspace 库（要绑定）
                              ├─ runtime（默认可用，用禁用清单收窄）
                              │
   MCP ───────────────────────┼─ workspace 库 / agent 自有（同名优先）
                              │
   CI / 分支保护 ──────────────┴─ 真正的硬约束
```
