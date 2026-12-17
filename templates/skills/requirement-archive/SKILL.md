---
name: requirement-archive
description: |
  需求通过 code-review-and-quality 审查后、部署之前，把需求文件夹冻结归档到 docs/history/<日期>-<slug>/，产出完整快照并清空工作区。归档前应先跑 knowledge-harvest 做知识沉淀(提取 ADR + 萃取教训);本 skill 只负责冻结与移动,不再自己提取知识。

  触发条件：当用户提到以下意图时激活——
  - "归档这个需求" / "把这次需求存档" / "冻结 spec 和计划"
  - "这个需求评审通过了，收尾一下" / "整理归档"
  - "把这次需求的 spec / plan / todo 存档到 history" / "需求做完了,存档"

  不适用：需求尚未通过 code-review-and-quality 审查的进行中工作，不要归档;想提取知识/ADR 用 knowledge-harvest(归档只做冻结)。
---

# 需求归档（Requirement Archive）

## 概述

把需求产物冻结、移动到按日期命名的 history 文件夹,并清空工作区。

本流程在 `code-review-and-quality` skill（审查）通过、确认改动没问题之后、部署之前运行。**归档前应先跑 `knowledge-harvest` skill** 做知识沉淀(提取 ADR + 萃取教训)——那是复盘的最佳时机。本 skill 专注于"冻结与移动",不再自己提取知识:知识沉淀已抽离成独立的 `knowledge-harvest` skill。

## 何时使用

- 需求已通过 `code-review-and-quality` skill 审查(建议已跑过 `knowledge-harvest` skill)、准备部署,需要冻结存档需求目录
- 想清空工作区，让下一个需求从干净状态起步

**何时不用：** 需求尚未通过 `code-review-and-quality` skill 审查的进行中工作，不要归档。想提取 ADR / 萃取教训,用 `knowledge-harvest` skill(本 skill 不做知识提取)。

> **产物路径约定：** 本流程遵循 `ref-requirement-workspace`。先读 `requirements/.state.json` 定位当前需求目录 `<dir>`（默认 `requirements/<slug>/`）——**归档的对象就是这整个文件夹**。因为中间产物从一开始就集中在需求目录里,归档只是把整个文件夹移动到 `docs/history/`,不需要再从项目根目录逐个收集散落文件。兜底根目录模式（`dir` 为 `.`）下才回到"逐个移动 SPEC.md / tasks/plan.md / tasks/todo.md"的老逻辑。

## 前置检查（任一不满足则中止）

1. **有活跃需求且其目录存在。** 读 `requirements/.state.json`;若没有活跃需求,或需求目录里没有 `spec.md`："没有可归档的需求 —— 无需操作。"
2. **确认需求已达可归档状态。** 向用户确认一次："这个需求是否已通过 code-review-and-quality 审查、可以归档了？[Y/n]" 若否，停止。不要归档进行中的工作。
3. **提醒先做知识沉淀。** `knowledge-harvest` skill 不落任何状态,本 skill 判断不出它跑过没有,所以**无论如何都提示一次**:"归档会冻结需求目录。建议先跑 `knowledge-harvest` skill 提取 ADR 并萃取本次教训(趁记忆新鲜),再归档。要现在跑吗?[Y/跳过]" 用户选择跑则先转 `knowledge-harvest` skill;选择跳过则继续归档。这是建议,不是强制门禁。

## 第 1 步 —— 确定 slug

需求目录名已经是 slug（来自 `requirements/.state.json` 的 `slug` 字段,`spec-driven-development` skill 第 0 步创建时定的）。直接沿用它。

若是兜底根目录模式（没有需求目录）,则读取根目录 `SPEC.md` 的标题（第一行 `# Spec: ...`）转成 kebab-case slug：转小写、空格和下划线替换为 `-`、去掉除 `-` 外的非字母数字字符（中文可用拼音）、截断到 40 字符。

在第 2 步的确认块里把 slug 展示给用户，不要单独询问。

## 第 2 步 —— 展示归档计划并确认

> 知识沉淀(ADR + 教训萃取)不在本步骤,应在归档前通过 `knowledge-harvest` skill 完成(见前置检查第 3 条)。本步骤只确认"冻结与移动"这件事。

呈现单一确认块：

`
归档计划：

  Slug：        <slug>
  源目录：      requirements/<slug>/
  目标目录：    docs/history/<YYYY-MM-DD>-<slug>/
  移动方式：    整个需求文件夹一次性 git mv（spec.md / plan.md / todo.md 随文件夹走）
  知识沉淀：    <已通过 knowledge-harvest 完成 / 用户选择跳过>
  能力地图：    <无 / 留在原地(epic 还有 N 个模块未归档) / 随本模块一并移到 docs/history/<日期>-<epic-slug>-map.md(最后一个模块)>
  将在 history 文件夹内生成/更新 README.md

应用？[Y / 修改]
`

若用户想用不同 slug（历史文件夹名）,在此接受覆盖。这是本流程唯一的确认点。

## 第 3 步 —— 应用

严格按此顺序：

1. 确定目标 `docs/history/<YYYY-MM-DD>-<slug>/`。若路径已存在，追加 `-2`、`-3`…… 直到唯一。
2. **整个需求文件夹一次性移动**：`git mv requirements/<slug> docs/history/<YYYY-MM-DD>-<slug>`（git 仓库内用 `git mv` 保留历史;非 git 环境用普通 `mv`）。因为 spec.md / plan.md / todo.md 从一开始就在这个文件夹里,一步到位,无需逐个收集。
   - 兜底根目录模式:此时没有需求文件夹,回到逐个 `git mvSPEC.md`、`tasks/plan.md`、`tasks/todo.md` 到目标文件夹的老逻辑。
3. 在目标文件夹生成/更新 `README.md`（若移动进来的文件夹里已有 README.md,合并而非覆盖），内容如下：

`markdown
# <SPEC 标题>

归档日期：<YYYY-MM-DD>
Slug：<slug>

## 产物
- [spec.md](./spec.md)
- [plan.md](./plan.md)
- [todo.md](./todo.md)

## 相关 ADR
（若 `knowledge-harvest` skill 为本需求创建了 ADR,在此列出链接;否则写"无"）
- [../../decisions/<NNN>-<title>.md](../../decisions/<NNN>-<title>.md)

## 归档时的最新提交
<short SHA> <commit subject>
`

4. **更新状态文件**（v2 多需求结构）：把刚归档的需求条目 `phase` 置为 `archived`、`dir` 改为 history 路径(`docs/history/<YYYY-MM-DD>-<slug>`),并把 `active` 清空(设为 null)。**不要自动指向下一个功能点**——切换 active 是用户的决定(通过 `requirement-status` skill 显式切或 `spec-driven-development` skill 新建),归档不替用户做。**不要删掉整个文件**——同一分支下可能还有别的功能点在做。归档后的提示(**若该功能点属于一张还有模块未归档的能力地图,跳过下面两条,由第 5 步统一给出**):
   - 若 `requirements` 里还有未完成(非 archived)的功能点,提示用户:"本分支还有 N 个功能点未完成(列出 slug + phase),要切到哪个继续?或 `spec-driven-development` skill 开新的。"
   - 若全部功能点都已 archived,提示"本工作目录的需求都已归档,可 `spec-driven-development` skill 开始新需求。"

5. **处理能力地图**(仅当该需求条目带 `epic` 字段,或其 slug 出现在某张 `requirements/*-map.md` 里;格式见 `ref-requirement-workspace` 的「能力地图」一节):
   - 若 `requirements/<epic-slug>-map.md` 已不存在(比如已随更早的归档进了 `docs/history/`),跳过本步。
   - 对照地图的 `Module id` 列,用 requirement-workspace「模块状态推导规则」逐个推导(先看 state.json 条目,再用磁盘兜底——`docs/history/*-<slug>/` 存在算已归档、`requirements/<slug>/spec.md` 存在算进行中;同事在别的机器归档的模块本机没有条目,不能只看状态文件)。若地图里**还有**模块未归档,地图**留在原地**;在交还时按 requirement-workspace 对"下一个可开的模块"的定义(按 `Build order`、`Depends on` 全部就绪的第一个未开工模块)给出 `spec-driven-development <模块 id>`,而不是说"工作区已清空"。
   - 若地图里**所有**模块都已归档,把地图一并移走:`git mv requirements/<epic-slug>-map.md docs/history/<YYYY-MM-DD>-<epic-slug>-map.md`,并在本次归档 README 的末尾加一行"能力地图:[../<YYYY-MM-DD>-<epic-slug>-map.md](...)"。这一步在第 2 步的确认块里预先列出(见"能力地图"一行),不再单独询问。

## 第 4 步 —— 交还

`
需求已归档。
  → docs/history/<YYYY-MM-DD>-<slug>/
  工作区已清空。下一个需求：运行 spec-driven-development（写 spec）。
`

有能力地图且 epic 尚未做完时,末尾两行换成:

`
  本模块属于能力地图 <epic-slug>,还有 N 个模块未归档。
  按 Build order 下一个可开:spec-driven-development <模块 id>;或 requirement-status 看全貌。
`

若这个需求用了独立的 git worktree,提示用户:归档提交/合并后可安全移除它——`git worktree remove <path>`(先确认改动已推送/合并)。

不要提交。让用户决定何时提交（这样归档可以和部署落在同一个 PR，或单独提交）。

## 边界

- 移动，绝不删除。源文件最终落在 `docs/history/` 下，不丢任何东西。
- 绝不自动提交。由用户掌控归档产物何时进入版本控制。
- 本 skill 只做冻结与移动,**不提取 ADR、不萃取教训**——那是 `knowledge-harvest` skill 的职责,应在归档前完成。
- 不要往 history 文件夹里写叙事式复盘长文。history 是快照;结构化的知识沉淀在 `knowledge-harvest` skill 产物(ADR / CLAUDE.md)里,不写进 history。
- 若用户未确认 `code-review-and-quality` skill 通过，不要运行。

## 常见的自我合理化

| 借口 | 现实 |
|---|---|
| "复制一份留着就行" | 复制会留下两份 SPEC，下一个需求容易改错那份。归档要移动，工作区必须清空。 |
| "顺手把归档一起提交了" | 归档何时进版本控制由用户决定（可能要和部署落在同一个 PR）。绝不自动提交。 |
| "顺手把 ADR / 教训也一起提取了" | 知识沉淀是 `knowledge-harvest` skill 的职责,已抽离。归档只提醒"要不要先跑 knowledge-harvest",不自己做提取。 |

## 危险信号

- 需求还没通过 `code-review-and-quality` skill 审查就开始归档
- 用复制代替移动，导致工作区残留旧的 SPEC / plan / todo
- 在归档 skill 里自己提取 ADR / 萃取教训(应交给 `knowledge-harvest` skill,归档前完成)
- 归档后自动 git commit

## 验证

> 归档说明（README.md）参考 `ref-writing-style`：只写产物列表和关联 ADR，不写叙事式复盘。

完成归档后，确认：

- [ ] 已确认需求通过 `code-review-and-quality` skill 审查才执行
- [ ] 已提醒先跑 `knowledge-harvest` skill 做知识沉淀(用户跑了或明确选择跳过)
- [ ] 整个需求文件夹 `requirements/<slug>/` 被一次性 `git mv` 到 `docs/history/<日期>-<slug>/`（兜底模式下逐个移动 SPECplanning-and-task-breakdown/todo）
- [ ] `requirements/.state.json` 中该需求 `phase` 置为 archived、`active` 已清空;若还有其他未完成功能点已提示切换(未误删整个状态文件)
- [ ] 若该功能点属于某张能力地图:epic 未完成则地图留在原地并给出下一个模块;全部模块归档则地图已一并移入 `docs/history/`
- [ ] history 文件夹内生成/更新了 README.md
- [ ] 未自动提交,交由用户决定;若用了 worktree 已提示可移除

## 阶段入口：archive（原 slash 命令 requirement-archive）

用户要求做「archive」这一步时，按本节执行。

调用 `requirement-archive` skill。把需求产物冻结、移动到按日期命名的 history 文件夹,清空工作区让下一个需求从干净状态起步。

在 `code-review-and-quality` skill 审查通过、确认改动没问题之后、实际部署/合主干之前运行。

**归档前先做知识沉淀:** 提取 ADR、萃取教训已抽离成独立的 `knowledge-harvest` skill。归档会提醒你"要不要先跑 `knowledge-harvest` skill"——那是复盘的最佳时机。本命令自身只做冻结与移动,不再提取知识。

关键流程(完整规范见 `requirement-archive` skill):

- 前置检查:当前 active 需求目录里有 spec.md;问一次"已通过 code-review-and-quality 审查?";提醒"要不要先跑 knowledge-harvest 做知识沉淀"(可跑可跳过,非强制)。
- 归档对象是当前 `active` 功能点。单次确认后落盘:整个需求文件夹一次性 `git mv requirements/<slug> docs/history/<日期>-<slug>/`(产物随文件夹走,无需逐个收集),生成/更新 README.md 索引;把该需求 `phase` 标为 archived、清空 `active`,保留状态文件里其他功能点。若还有未完成功能点,提示切换。若该功能点属于能力地图:epic 未做完则地图留在原地并给出下一个可开的模块;全部模块归档则把地图一并 `git mv` 到 `docs/history/<日期>-<epic>-map.md`。
- 不自动 commit,由用户决定何时入库。
