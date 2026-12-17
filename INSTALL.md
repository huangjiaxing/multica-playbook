# AI 安装指南

> **这份文档是写给 AI 的。** 用户把它交给运行在 Multica 机器上的 coding agent（Claude Code / Codex 等），由 AI 按步骤完成安装。
> 人想手工安装，看 [docs/zh_CN/setup.md](docs/zh_CN/setup.md)。

## 给执行这份文档的 AI

你的任务：把本仓库的小队配置（11 个角色、1 个小队、39 个技能）推送到用户指定的 Multica workspace，并验证生效。

规则：

- 按顺序执行，每步都有**验证点**。验证不通过就停下，把命令和输出原样告诉用户，不要跳步。
- 标了 **【停下确认】** 的地方必须等用户明确回复再继续。这些步骤会写线上配置。
- 不要改 `templates/` 下的文件来「让安装通过」。不要往任何文件里写 token、密码、内网地址。
- 只用本文列出的命令。拿不准某个 `multica` 子命令的参数时，先跑 `multica <命令> --help`。
- 全程用中文向用户汇报。

## 第 1 步：检查环境

```bash
multica version
multica workspace list --output json
multica daemon status
python3 --version
git --version
```

**验证点**：

| 检查 | 通过标准 | 不通过时 |
|---|---|---|
| `multica version` | 有版本号输出 | 请用户先装 Multica CLI，停下 |
| `workspace list` | 能列出至少一个 workspace | 未登录：请用户在终端执行 `multica login`（或 `multica setup`），完成后重跑 |
| `daemon status` | daemon 在运行 | 执行 `multica daemon start`，再查一次 |
| `python3` | 3.8 及以上 | 请用户安装 Python 3，停下 |

## 第 2 步：拿到仓库

当前目录已经是本仓库（存在 `scripts/multica-sync/push.py`）就跳过。否则：

```bash
git clone <用户给你的仓库地址> multica-playbook
cd multica-playbook
```

用户没给地址，就问用户要，不要自己猜。

**验证点**：`python3 scripts/multica-sync/check.py` 最后一行是 `全部通过`。

## 第 3 步：选 workspace 和 runtime

1. 从第 1 步的 `workspace list` 结果里列出所有 workspace（名称 + slug + id）。只有一个时也要列出来。下文 `<slug>` 给 `push.py` 用，`<workspace_id>`（UUID）给 `multica` 命令用。
2. 查 runtime：

   ```bash
   multica --workspace-id <workspace_id> runtime list --output json
   ```

   runtime 名称形如 `Claude (主机名)`，一台机器上每个 coding agent 各有一个。用 `hostname` 对照，找出属于**这台机器**、且 `last_seen_at` 在最近几分钟的 runtime。有多个时让用户选用哪个 coding agent，记下它的 `id`。一个都找不到时停下：说明 daemon 没有连到这个 workspace，请用户检查。

**【停下确认】** 问用户：「推送到 workspace `<slug>`，新建的 agent 用 runtime `<id>`（<机器名>），可以吗？」

## 第 4 步：预演（只读，不写任何东西）

```bash
cd scripts/multica-sync
python3 push.py --workspace <slug> --runtime <runtime_id> --dry-run
```

把输出整理成摘要告诉用户：

- 会**新建**哪些 agent / skill / 小队，会**更新**哪些。
- 已有同名 agent 会被**覆盖** description、instructions、技能绑定和 MCP 配置——这一点必须明确告诉用户。
- 输出里有「技能不存在」或任何报错：停下，原样转告，不要继续。

**【停下确认】** 问用户：「以上变更确认执行吗？」

## 第 5 步：推送

```bash
python3 push.py --workspace <slug> --runtime <runtime_id>
```

**验证点**：命令退出码为 0，没有 `FAIL` / `Traceback`。

## 第 6 步：核对

```bash
python3 push.py --workspace <slug> --check
multica --workspace-id <workspace_id> agent list --output json
multica --workspace-id <workspace_id> squad list --output json
```

**验证点**：

1. `--check` 没有报告漂移或缺失。
2. agent 列表里有 `templates/zh_CN/config.json` 中 `agents` 的全部角色名。
3. 小队存在，成员数和 `config.json` 的 `squad.members` 一致。

可选：机器上以前装过同名技能时，跑 `python3 verify.py` 看有没有本机技能遮盖 workspace 版本。**只汇报结果，不要删除用户本机的任何技能目录。**

## 第 7 步：交还给用户

安装到这里结束。以下两件事需要用户自己决定，AI 只给出建议，不要代做：

1. **建项目并挂业务仓库**：在 Multica 界面建项目，挂上要开发的仓库。命令行方式是 `multica --workspace-id <workspace_id> project create --title <名称> --repo <仓库 URL>`，执行前要用户给出名称和仓库地址并确认。
2. **跑第一个需求**：建议从一个「B 小改动」开始，用 [issue 模板](templates/zh_CN/issue-template.md) 建 Issue 并分配给小队，观察要点见 [setup.md 第 4 步](docs/zh_CN/setup.md#第-4-步跑一个真实需求)。

最后给用户一份汇报，包含：

- workspace、runtime；
- 新建 / 更新的 agent、skill、小队数量；
- `--check` 的结论；
- 遇到的问题和处理方式（没有就写「无」）。
