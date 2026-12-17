# 贡献

## 改配置

1. 先读 [docs/zh_CN/where-to-put-things.md](docs/zh_CN/where-to-put-things.md)，确认改哪一层。
2. 改 `templates/zh_CN/` 下的文件。
3. `python3 -c "import json;json.load(open('templates/zh_CN/config.json'))"` 校验 JSON。
4. `cd scripts/multica-sync && python3 push.py --workspace <你的测试 workspace> --dry-run`，确认没有「技能不存在」告警。
5. 提交。说明里写清：改了什么、为什么、影响哪些角色。

## 改流程

`squad.md` 是唯一的路由事实源。改它的时候同步检查 `config.json` 里的 `squad.members` 和 `agents` 是否还对得上。

## 通用性红线

这个仓库是**通用**的，不服务任何一个具体公司：

- 不出现真实的公司名、内网地址、内部系统名、业务领域词。
- 不出现绝对路径（`/opt/...`、`/home/...`、macOS 用户目录）。
- 你自己的公司名、内部系统名写进 `scripts/multica-sync/local_rules.json`（不进仓库），`check.py` 会一起扫，格式见 `check.py` 顶部说明。
- 不出现任何凭据、token、证书路径。
- 不出现个人姓名和邮箱（模板里用 `<名字>（<邮箱>）` 占位）。

需要这些内容时，写进使用方的项目 `CLAUDE.md` 或 custom_env，不进 `templates/`。

## 提交信息

```
<type>: <一句话>

<为什么改>

Co-Authored-By: <操作人> <邮箱>
```

type 用 `feat` / `fix` / `docs` / `refactor`。
