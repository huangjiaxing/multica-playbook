# Multica Playbook

**一套拿来就能用的小队配置：11 个角色、一条从需求到上线的路由、四层配置分层。**
面向 [Multica](https://github.com/multica-ai/multica) 的 Agent · Squad · Skill · Issue 实战模板。

## 让 AI 帮你装（推荐）

在已经装好 Multica daemon 的机器上，打开任意一个 coding agent（Claude Code / Codex 等），对它说：

> 读取 `<本仓库地址>/INSTALL.md`，按里面的步骤把这套配置装到我的 Multica workspace。

AI 会检查环境、让你选 workspace 和 runtime、先预演再推送、最后核对结果。写线上配置前它会停下来等你确认。仓库已经 clone 到本地时，直接说「读取 INSTALL.md 并按步骤安装」即可。

AI 执行的步骤全部写在 [INSTALL.md](INSTALL.md)，可以先读一遍再交给它。

## 手动安装

```bash
git clone https://<你的 git 服务器>/<你的账号>/multica-playbook.git
cd multica-playbook/scripts/multica-sync
python3 push.py --workspace <你的 workspace slug> --dry-run   # 先看要建什么
python3 push.py --workspace <你的 workspace slug>             # 建好整套
python3 push.py --workspace <你的 workspace slug> --check     # 核对线上与源文件一致
```

不装脚本也行：`templates/zh_CN/` 下的每个文件都能手工复制粘贴，五个步骤见 [docs/zh_CN/setup.md](docs/zh_CN/setup.md)。

---

## 这个仓库解决什么问题

多数团队在 Multica 上落地时会反复踩同一组坑：

1. **不知道一段指令该放哪**——Agent 指令、Squad 说明、Skill、Issue 里都塞一点，最后互相打架。
2. **技能绑了但不生效**——技能名写进 workspace 技能库的绑定列表，但技能本身没推上去，或者写的是运行环境里才有的名字，跑起来静默跳过。这是最常见的故障。
3. **智能体自己给自己盖章**——没有独立门禁，也没有人工确认点，Agent 说「已完成」就真的当成完成了。
4. **配置散落在界面里**——改一次手工点一次，换个人接手就不知道线上是什么状态，回滚不了。
5. **交接收不到人**——产物留在某个任务的临时目录，下一个角色拿到的是旧代码。

本仓库给出一份**经过真实任务迭代**的默认配置，并把配置做成**文件 + 一个幂等脚本**，让上面五件事都不需要重新发明。

## 配置分层（先理解这一张表，其余都好办）

Multica 里「指令」和「技能」都分好几层，放错层是绝大部分「配了没反应」的根因。

| 层 | 管什么 | 放在哪 | 谁改 | 本仓库怎么处理 |
|---|---|---|---|---|
| **Issue** | 这次要做什么 | Issue 描述 / 评论 | 提出人 | 用 [issue 模板](templates/zh_CN/issue-template.md) |
| **项目（Project）** | 这个项目有哪些背景、仓库 | Multica 项目设置 | 管理员 | 每项目一份，不通用 |
| **Agent** | 你的职责是什么、边界在哪 | `templates/zh_CN/agents/<slug>.md` + `common.md` | 本仓库 | 脚本推送 |
| **Squad** | 谁该做什么、怎么交接 | `templates/zh_CN/squad.md` | 本仓库 | 脚本推送，只注入 Leader |
| **Workspace skill** | 怎么做某类工作（团队共享） | `templates/skills/`，39 个 | 本仓库 | push.py 直接创建 / 更新 |
| **Runtime skill** | 运行环境本机 / 插件自带的技能 | 编码 agent 的本地目录 | 运行环境 | 与团队做法无关，不再依赖 |
| **MCP** | 能调哪些外部工具 | `config.json` 的 `mcp_servers` + 角色 `mcp` | 本仓库 | push.py 写进 agent 的 `mcp_config`，按角色白名单 |
| **CI / 分支保护** | 什么必须真的通过 | 你的 CI 和 GitLab | 平台 | 不在本仓库，见 [门禁与证据](docs/zh_CN/gates-and-evidence.md) |

**一句话记住**：*Instructions 是引导，不是安全边界。* 必须被遵守的规则要落到 LLM 之外的地方——测试、lint、构建、CI、分支保护、人工审批。

## 角色与职责

| 角色 | 该做 | 不该做 |
|---|---|---|
| 研发负责人（Leader） | 分诊、编排、守审核点、推进状态 | 亲自实现 / 自己评审 / 给自己盖章 |
| 产品经理 | 判断需求类型、写 PRD、建需求单 | 改代码、定技术方案 |
| 技术架构师 | spec / plan / 变更吸收、定约束 | 大量写代码 |
| 全栈开发工程师 | 小步实现、测试先行、调试、提交 | 改需求、自审自放行、执行上线 |
| 质量工程师 | 补测试、Prove-It 修 bug、五维评审 | 改需求、替开发修代码 |
| 性能安全审计 | 安全 / 性能专项审计，只读 | 改代码、改需求 |
| 知识沉淀工程师 | harvest 萃取教训、archive 归档 | 改业务代码 |
| 运维发布工程师 | 发布准备、CI/CD、上线后验证、故障分诊 | 按发布按钮（人执行） |
| 知识问答专家 | 业务 / 技术咨询，结论带出处 | 写 PRD / spec / 代码 |
| 产研小秘书 | IM 群入口：接消息、建 Issue、转咨询 | 分诊、回答专业问题 |
| 老司机 | 单人快反：一个人走完 PRD → spec → build → 评审 → 发布准备，人工确认合并成最少几次 | 未经点名把活派给别人、自审代替人审 |

11 个角色里 **9 个进小队**，`secretary` 是渠道入口，`solo`（老司机）是小队之外的快反通道（什么时候用见 [adapt-and-scale](docs/zh_CN/adapt-and-scale.md#快反通道老司机)），`product`/`lead`/`consult` 可按团队情况裁掉。裁剪见 [adapt-and-scale](docs/zh_CN/adapt-and-scale.md)。

## 完整流程

八条分诊路径（A 新需求 / B 小改动 / C 缺陷 / D 线上故障 / E 业务咨询 / F 技术咨询 / G 维护 / H 问题排查），细节在 [squad.md](templates/zh_CN/squad.md)。主干：

```mermaid
graph LR
    IN["需求 / 缺陷 / 故障 / 咨询"] --> T{"研发负责人分诊"}
    T -->|A 新需求| PM["产品经理 写 PRD"]
    T -->|B 小改动| PM
    T -->|C 缺陷| ARCH
    T -->|D 故障| OPS["运维发布 止血方案"]
    T -->|E/F 咨询| CONSULT["知识问答专家"]
    PM --> G0{"① PRD 确认 A 还有 ①b 线下评审"}
    G0 --> REQ["建需求单"]
    REQ --> ARCH["技术架构师 spec / plan"]
    ARCH --> G1{"★ spec / plan 确认"}
    G1 --> DEV["全栈开发 build"]
    DEV --> QA["质量工程师 test + review"]
    QA --> AUD{"敏感链路?"}
    AUD -->|是| AUDIT["性能安全审计"]
    AUD -->|否| G2
    AUDIT --> G2{"② 代码审核"}
    G2 --> KNOW["知识沉淀 harvest → archive"]
    KNOW --> OPS2["发布准备 release.md"]
    OPS2 --> G3{"③ 通知上线"}
    G3 --> HUMAN["人工上线"]
    HUMAN --> VERIFY["上线后验证"]
```

**门禁原则**：每个 ★ / ① 都是**人工节点**，确认前不往下派；② 只认审核人本人（群里转来的要核验系统记录的触发人）；评审结论必须附实际执行的命令与输出，不接受「已完成」的口头声明。

## 仓库结构

```text
README.md
INSTALL.md                 ⭐ AI 安装指南：交给 coding agent 按步骤执行
AGENTS.md                  给在这个仓库里干活的 Agent 看的约定
LICENSE / CONTRIBUTING.md / SECURITY.md
templates/
├── zh_CN/
│   ├── config.json        ⭐ 配置源：角色、技能绑定、小队成员、并发、thinking
│   ├── common.md          ⭐ 所有角色共享的团队约定（交接、分支、证据、凭据）
│   ├── squad.md           ⭐ 小队路由规则（分诊 / 流程 / 审核点 / 状态 / IM 同步）
│   ├── agents/<slug>.md   11 个角色的职责说明
│   ├── issue-template.md  Issue 模板
│   └── autopilots.json    定时任务示例（周报 / 巡检 / 依赖检查）
└── skills/                ⭐ 39 个技能（30 个工作流 + 9 个共享规范），随配置下发
scripts/multica-sync/
├── push.py                ⭐ 幂等推送：skill → agent → 小队，--dry-run / --check
├── check.py               离线自检：引用完整性 + 通用性扫描
├── verify.py              实机自检：本机旧版技能是否遮盖 workspace 版本
└── import_skills.py       从能力源头重新导入技能（含路径改写）
docs/zh_CN/
├── setup.md               五步落地
├── FLOW.md                交付物驱动的流程与门禁
├── config-layers.md       四层配置详解（技能全部走 workspace）
├── gates-and-evidence.md  门禁与证据要求
├── where-to-put-things.md 指令放哪速查
├── common-mistakes.md     Bad → Good
└── adapt-and-scale.md     裁剪、扩展、试点推广
```

## 五步落地

完整步骤（含每步的验证点）见 [docs/zh_CN/setup.md](docs/zh_CN/setup.md)。最小路径：

1. **装运行环境**：在机器上装好 Multica daemon 和任意一个 coding agent（Claude Code / Codex / Copilot 等），让 workspace 里能看到一个 runtime。没有 runtime 任务会一直 `queued`。
2. **不用准备技能**：39 个技能已经放在 `templates/skills/` 里，`push.py` 会先把它们推成 workspace skill，再绑到对应角色。你不需要在任何机器上装 skill——做法全部跟着配置走。
3. **推送配置**：`python3 push.py --workspace <slug> --dry-run` 看一遍，去掉 `--dry-run` 执行。老机器可以跑 `python3 verify.py` 看看有没有同名技能遮盖（只诊断，不用清理）。
4. **建项目与仓库资源**：在 Multica 建项目，挂上业务仓库；Issue 才会自动检出代码。
5. **跑一个真实需求**：从 B 小改动开始（路径最短），走完 ① → ② → ③ 全流程，再按团队情况调分诊表和审核点。

## 原则

1. 角色职责保持狭窄，一个角色只做一件事。
2. 路由逻辑只写一份（`squad.md`），不要复制进每个 Agent。
3. 由 Leader 统一编排，成员之间的直接交接只在「确定的线性下一步」发生。
4. 完成者不得审批自己的工作。
5. 用证据代替「做完了」的口头声明。
6. 不用自然语言指令做硬性约束——放到 CI、分支保护、人工审批里。
7. 先把简单流程跑通，再加角色。
8. 临时故障重试，方向错误就重开。
9. 在不可逆的边界保留人类审批（上线、合并主干、写生产配置、发外部消息）。
10. 配置进仓库，能 diff、能回滚、能交接。

## 配置为什么做成文件

因为**配置属于交付物**。手工点击产生的是「只能问当事人」的状态：

- 改坏了没法回滚，没人知道上周是谁调了什么。
- 换人接手要从界面上一个个读回来。
- 多环境（测试 / 生产 workspace）没法保证一致。

本仓库的做法是：`templates/zh_CN/` 是唯一事实源，`push.py` 是唯一的写入口，`--check` 用来发现线上漂移。改配置 = 改文件 + 推一次 + 提交。

## License

MIT，见 [LICENSE](LICENSE)。
