# 五步落地

每一步都给了**验证点**。跳过验证点最容易出现「看起来配好了，跑起来什么都没发生」。

## 第 0 步：前置条件

- 一个能创建 Agent / Squad / Skill / Issue 的 Multica 环境。
- 至少一台装好 Multica daemon 的机器。daemon 负责领任务、在本机起 Claude Code / Codex 跑。
- 这台机器上有任意一个 coding agent（Claude Code / Codex / 其它）。**不需要提前装任何 skill**——做法随配置下发。
- 本机 `multica` CLI 已登录：`multica workspace list` 能列出你的 workspace。

**验证**：`multica runtime list --output json` 能看到至少一个 runtime，`last_seen_at` 是最近几分钟。

> runtime 代表一台机器上的运行环境。没有 runtime，建得出 agent 也跑不起来——任务会一直 `queued`。

## 第 1 步：不用准备技能

39 个技能（30 个工作流技能 + 9 个跨技能共享规范）已经被导入到 `templates/skills/`，`push.py` 会先推送它们，再把需要的绑给对应角色。**你不需要在任何机器上装 skill，也不需要编码 agent 的本地目录里有东西。**

想核对或新增技能时：

```bash
# 本地有哪些（就是 templates/skills/ 下的目录）
ls templates/skills | wc -l

# 目标 workspace 当前有哪些
python3 push.py --workspace <slug> --dry-run     # 会逐个列出「创建 / 更新 skill」
```

**唯一要注意的**：`config.json` 里某个角色引用的技能名，必须和 `templates/skills/` 下的目录名一致。`check.py` 会检查这一点，不一致直接报错，不会静默跳过。

> 新增或更新技能：改 `templates/skills/<name>/SKILL.md`，或在能力源头（比如你的工作流仓库）改了之后跑 `python3 import_skills.py` 重新导入，再 `push.py`。

## 第 1.5 步：老机器上可能存在的技能遮盖（诊断，不用清理）

新机器跳过这步。

如果这台机器原本就装过同名技能（比如你的终端工作流也在用），Claude Code 会优先加载 user-level 那份，把 workspace 下发的版本遮住。跑一次自检只是**看清楚有没有这种情况**：

```bash
cd scripts/multica-sync
python3 verify.py
```

**不要为了这个去删本机技能。** 那些目录是你在终端里干活的依赖，删了会影响别的项目。要验证团队版本，用空配置目录就够了：

```bash
CLAUDE_CONFIG_DIR=/tmp/empty-claude claude ...
```

新机器的 user-level 目录是空的，不存在这个问题。

## 第 2 步：推送配置

```bash
cd scripts/multica-sync
python3 push.py --workspace $W --dry-run     # 看要建什么、改什么、哪些技能不存在
python3 push.py --workspace $W               # 执行
python3 push.py --workspace $W --check       # 核对线上与源文件一致
```

脚本行为：

- 按 **name** 幂等：同名 agent 已存在就更新，不存在才创建；重跑不会产生重复。
- 只写 agent 的 description / instructions / thinking / 并发 / starters，以及小队说明与成员。
- 按 `config.json` 写每个角色的 MCP 配置（没声明的写空，避免继承运行机器的 MCP）。
- **不碰** custom_env、头像、权限——这些含环境相关的值，脚本故意不覆盖。
- `--only lead,product` 只处理指定角色；`--no-squad` 只推 agent。

**验证**：

1. `push.py --check` 输出全部 `OK`。
2. `multica agent list` 里 11 个角色都在（或你裁剪后的数量）。
3. 挑一个角色 `multica agent get <id> --output json`，确认 `instructions` 里有角色段 + 团队通用约定两段（后者以「## 团队通用约定」开头）。
4. 小队 `multica squad get <id>` 的 `instructions` 和 `squad.md` 一致，成员 9 名，leader 是研发负责人。

## 第 3 步：建项目与仓库资源

在 Multica 界面建一个项目，把业务仓库挂上去。

- 任务挂到带仓库资源的项目上时，Agent 的当前工作目录就是仓库，可以直接读写。
- 没挂仓库时，Agent 要用 `multica repo list` + `multica repo checkout <url>` 自己检出，多一步且容易选错仓库。

**验证**：建一个测试 Issue 分配给小队，看研发负责人有没有正确识别出「要改哪个仓库」。识别不出来时它会问你一个问题——这也算通过。

## 第 4 步：跑一个真实需求

**从 B 小改动开始**，路径最短、环节最少：

```
Issue（一句话需求）
 → 研发负责人分诊为 B
 → [用户能感知到 → 产品需求] 产品经理写小规模 PRD → ① PRD 确认
 → 产品经理建需求单
 → 技术架构师建分支 + 轻量 spec → ★ spec 确认 → ★ 计划确认
 → 全栈开发 build
 → 质量工程师 test + review → ② 代码审核
 → 知识沉淀 harvest（按编号确认）→ archive
 → 运维发布准备 release.md → ③ 通知上线
 → 人工上线 → 上线后验证 → 收尾
```

跑完一轮再动分诊表和审核点。**不要一上来就调流程**——你还没有证据说明哪一步是瓶颈。

**验证（这一轮要盯的几件事）**：

| 检查点 | 正常表现 | 异常说明 |
|---|---|---|
| 分诊 | 研发负责人给出类型（A/B/C…）和理由 | 直接开始干活 = `squad.md` 没生效 |
| 派活 | 一条评论只派一个成员，带产物路径和 Issue 链接 | 一次派三个 = 路由规则被写进了 agent 指令 |
| 审核点 | 发评论 + 状态改 `in_review` + 停下等人 | 自己往下走了 = 人工节点没生效 |
| 证据 | 回复里带命令和输出 | 只有「已完成」= 证据规则没生效 |
| 交接 | 下一角色拿到的是分支上的新代码 | 拿到旧代码 = 没 push 就报完成 |
| 收尾 | 有追溯链（需求单 → PRD → 分支 → release.md） | 只有「做完了」 |

## 第 5 步：按团队情况裁剪

跑完一轮你会知道哪几个角色是空的、哪个审核点没人看。裁剪规则见 [adapt-and-scale](adapt-and-scale.md)。常见三种：

- **小团队**：去掉产品经理和知识沉淀工程师，需求直接由研发负责人分诊给架构师；harvest 交给质量工程师附带做。
- **无 IM 群**：整节删掉 `squad.md` 第 6 节，所有沟通回到 Multica。
- **无独立测试环境**：去掉运维发布工程师的 CI/CD 部分，保留发布准备与上线后验证。

## 常见「配了没反应」对照表

| 现象 | 最可能的原因 |
|---|---|
| Agent 完全不动，Issue 一直 queued | 没有可用 runtime，或 daemon 没启动 |
| Agent 会动但不按流程走 | 小队说明没推送成功（`squad get` 里没有路由规则） |
| 角色越界做别人的事 | 角色边界写在了 `common.md` 而不是各自的 `agents/<slug>.md` |
| 技能明明绑了却用不上 | 没跑 push.py（技能没推到 workspace），或 config.json 里的名字和 templates/skills/ 目录名不一致 |
| 每个 Agent 都在重复同样的路由判断 | 路由规则被复制进了 agent 指令，只应存在于 `squad.md` |
| 审核点被智能体自己确认 | 审核规则没写「只认本人」+ 状态没设 `in_review` |
