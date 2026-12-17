# 给在这个仓库里干活的 Agent

这个仓库是**配置仓库**，不是业务仓库。绝大部分任务应该是「改配置」，不是「写功能」。

## 改动前

1. **先确认改哪一层**。读 [docs/zh_CN/where-to-put-things.md](docs/zh_CN/where-to-put-things.md)，用三个问题判断：对谁成立、一次性的还是每次都成立、违反了会不会造成实际损失。
2. **技能名先核实存在**。在 `config.json` 里加技能之前，确认它在 workspace 技能库里（`multica skill list`）或运行时里有。写一个不存在的名字不会报错，只会被静默跳过。
3. **不要把机器相关的东西写进 `templates/`**：绝对路径、内网地址、token、个人姓名、业务领域词。这些属于项目 `CLAUDE.md` 或 custom_env。
4. **不要在这里写业务流程的具体做法**。做法属于 skill；这里只写「谁在什么时候派给谁」。

## 改动时

- 改 `common.md` 前先想：这条规则是不是**所有**角色都成立？不是就走 `agents/<slug>.md`。
- 改 `squad.md` 的流程时，同步检查 `config.json` 的 `squad.members` 和 `agents` 是否还对得上。
- 加角色 / 删角色必须同时改三处：`config.json` 的 agents、`config.json` 的 squad.members、`squad.md` 的派活位置。
- 保持风格：中文、短句、具体。不写「应该尽量」「建议考虑」这种没有边界的措辞。

## 改动后

```bash
cd scripts/multica-sync
python3 push.py --workspace <slug> --dry-run   # 至少跑这个
```

- `--dry-run` 输出里出现「技能不存在」就要处理：要么改技能名，要么删掉这个技能引用。
- 提交前用 `python3 -c "import json;json.load(open('templates/zh_CN/config.json'))"` 校验 JSON。
- 文档里如果引用了某个文件或命令，确认它存在、能跑。

## 不要做

- 不要提交任何凭据、token、内部地址。
- 不要往 `templates/` 里写「某公司 / 某业务」的内容——这个仓库是通用的。
- 不要为了让某个案例跑通而扩大改动范围；改配置聚焦这次的需求。
- 不要删除 `--dry-run` / `--check` 这两个安全阀。
