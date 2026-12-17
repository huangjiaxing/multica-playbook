#!/usr/bin/env python3
"""把 templates/zh_CN 下的配置推到 Multica workspace。

只依赖 Python 3.9+ 标准库和已登录的 `multica` CLI（它自己读凭据，脚本不碰 token）。
所有操作按 **name** 幂等：已存在的更新、缺失的创建，重跑不会产生重复。

用法（在 scripts/multica-sync 目录下）：
    python3 push.py --workspace <workspace-slug> --dry-run    # 先看要做什么
    python3 push.py --workspace <workspace-slug>              # 执行
    python3 push.py --workspace <workspace-slug> --check      # 核对线上与源文件是否一致

    --only lead,product     只处理指定角色（连同 squad 一起跳过时用 --no-squad）
    --no-squad              只推 agents，不建 / 不改小队
    --runtime <runtime-id>  创建 agent 用的 runtime；不传则沿用已存在 agent 的 runtime
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATES = HERE.parent.parent / "templates" / "zh_CN"
CONFIG = TEMPLATES / "config.json"


def resolve_workspace(ref):
    """--workspace 接受 slug 或 UUID，CLI 只认 UUID，这里统一转一次。"""
    if len(ref) == 36 and ref.count("-") == 4:
        return ref
    for ws in as_list(json.loads(mc("workspace", "list", "--output", "json")), "workspaces"):
        if ref in (ws.get("slug"), ws.get("id"), ws.get("name")):
            return ws["id"]
    raise RuntimeError(f"找不到 workspace：{ref}（用 multica workspace list 看可用的）")


def mc(*args, stdin=None, workspace=None):
    cmd = ["multica"]
    if workspace:
        cmd += ["--workspace-id", workspace]
    cmd += list(args)
    out = subprocess.run(cmd, input=stdin, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"multica {' '.join(args)} 失败：\n{out.stderr.strip() or out.stdout.strip()}")
    return out.stdout


def mc_json(*args, workspace=None):
    raw = mc(*args, "--output", "json", workspace=workspace).strip()
    return json.loads(raw) if raw else None


def as_list(value, *keys):
    """CLI 有时返回裸数组，有时包在 {"items": [...]} 之类的键里，两种都接住。"""
    if isinstance(value, list):
        return value
    if isinstance(value, dict):
        for k in keys + ("items", "data", "results"):
            if isinstance(value.get(k), list):
                return value[k]
        raise RuntimeError(f"看不懂的返回结构，键：{list(value)}")
    return []


def load_config():
    cfg = json.loads(CONFIG.read_text())
    common = (TEMPLATES / "common.md").read_text()
    squad = cfg.get("squad")
    if squad:
        squad = {**squad, "instructions": (TEMPLATES / squad["instructions_file"]).read_text()}
    return cfg, common, squad


def build_instructions(slug, common):
    role = (TEMPLATES / "agents" / f"{slug}.md").read_text()
    return f"{role.rstrip()}\n\n{common.lstrip()}"


def index_agents(ws):
    """连归档的一起取：agent list 默认隐藏归档的 agent，但 create 的名称冲突检测
    仍然算上它们。只看默认列表会在已有归档同名 agent 的工作区里卡在
    "an agent named X already exists" 上——那是最容易踩的一次性故障。"""
    return {a["name"]: a for a in
            as_list(mc_json("agent", "list", "--include-archived", workspace=ws), "agents")}


def index_skills(ws):
    return {s["name"]: s["id"] for s in as_list(mc_json("skill", "list", workspace=ws), "skills")}


def ensure_skills(skills_dir, existing, dry):
    """把 templates/skills/<name>/ 下的每个目录推成 workspace skill。

    SKILL.md 的正文走 skill create/update；同目录的其它文件（references、脚本）
    用 skill files upsert 逐个写。按 name 幂等。
    """
    if not skills_dir.is_dir():
        return existing
    ids = dict(existing)
    for d in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        skill_md = d / "SKILL.md"
        if not skill_md.is_file():
            continue
        text = skill_md.read_text()
        # Multica 的技能名是 frontmatter 里的 name；没有就退回目录名
        m = re.search(r"^name:\s*(\S+)\s*$", text, re.M)
        name = m.group(1) if m else d.name
        desc_m = re.search(r"^description:\s*\|?\s*\n((?:\s+.*\n)+)", text, re.M)
        desc = (" ".join(l.strip() for l in desc_m.group(1).splitlines() if l.strip())
                if desc_m else f"{name} skill")
        body = re.sub(r"^---\n.*?\n---\n?", "", text, count=1, flags=re.S).lstrip()

        extras = [f for f in sorted(d.rglob("*"))
                  if f.is_file() and f.name != "SKILL.md"]

        if dry:
            print(f"  {'更新' if name in ids else '创建'} skill {name}"
                  f"（{len(body)} 字，{len(extras)} 个附属文件）")
            ids[name] = name
            continue

        if name in ids:
            skill_id = ids[name]
            mc("skill", "update", skill_id, "--name", name, "--description", desc,
               "--content", body, workspace=WS)
            print(f"  更新 skill {name} {skill_id[:8]}")
        else:
            skill_id = mc_json("skill", "create", "--name", name, "--description", desc,
                               "--content", body, workspace=WS)["id"]
            print(f"  创建 skill {name} {skill_id[:8]}")

        for extra in extras:
            rel = extra.relative_to(d).as_posix()
            try:
                content = extra.read_text()
            except UnicodeDecodeError:
                print(f"    跳过非文本文件 {rel}")
                continue
            mc("skill", "files", "upsert", skill_id, "--path", rel,
               "--content", content, workspace=WS)
        ids[name] = skill_id
    return ids


def ensure_agent(slug, spec, common, agents, skills, runtime, dry):
    name = spec["name"]
    instructions = build_instructions(slug, common)
    # skills 只取 workspace 技能库；runtime_skills 是运行环境自带的，默认可用，不在这里绑定
    skill_ids = []
    missing = []
    for key in spec.get("skills", []):
        if key in skills:
            skill_ids.append(skills[key])
        else:
            missing.append(key)

    starters = json.dumps(spec.get("starters", []), ensure_ascii=False)
    existing = agents.get(name)
    if existing:
        action = "update"
        agent_id = existing["id"]
        fmt = ["agent", "update", agent_id,
               "--description", spec["description"],
               "--instructions", instructions,
               "--thinking-level", spec["thinking"],
               "--max-concurrent-tasks", str(spec["max_concurrent_tasks"]),
               "--conversation-starters", starters]
    else:
        action = "create"
        agent_id = None
        fmt = ["agent", "create",
               "--name", name,
               "--runtime-id", runtime,
               "--visibility", "workspace",
               "--description", spec["description"],
               "--instructions", instructions,
               "--thinking-level", spec["thinking"],
               "--max-concurrent-tasks", str(spec["max_concurrent_tasks"]),
               "--conversation-starters", starters]

    if dry:
        verb = "更新" if action == "update" else "创建"
        warn = f"  [workspace 技能不存在：{', '.join(missing)}]" if missing else ""
        note = f"，运行时技能 {len(spec.get('runtime_skills', []))} 个（不绑定）" if spec.get("runtime_skills") else ""
        print(f"  {verb} agent {name}（{len(instructions)} 字，绑定 {len(skill_ids)} 个技能{note}）{warn}")
        return agent_id, missing

    if action == "create":
        agent_id = mc_json(*fmt, workspace=WS)["id"]
        print(f"  创建 agent {name} {agent_id[:8]}")
    else:
        # 同名 agent 可能是归档状态：update 只改字段，不会取消归档，
        # 而归档的 agent 不出现在 agent list 里、也跑不了任务。
        if existing.get("archived_at") or existing.get("is_archived"):
            mc("agent", "restore", agent_id, workspace=WS)
            print(f"  恢复归档 agent {name} {agent_id[:8]}")
        mc(*fmt, workspace=WS)
        print(f"  更新 agent {name} {agent_id[:8]}")

    # 头像接口只收图片文件，emoji 在创建后由人在界面设置，脚本不管。

    if skill_ids:
        mc("agent", "skills", "set", agent_id, "--skill-ids", ",".join(skill_ids), workspace=WS)
    return agent_id, missing


def ensure_mcp_servers(declared, dry):
    """把 config.json 里声明的 MCP 服务器加进 workspace 库。

    MCP 配置是只写的（读回来只有名字和传输方式），所以已存在的只报告、不覆盖。
    要改一个已存在的服务器配置，得先在界面上删掉或用 workspace mcp update。
    """
    servers = {k: v for k, v in (declared or {}).items() if not k.startswith("_")}
    if not servers:
        return {}
    existing = {s["name"]: s["id"] for s in as_list(mc_json("workspace", "mcp", "list", workspace=WS), "servers")}
    ids = {}
    for name, cfg in servers.items():
        cfg = {k: v for k, v in cfg.items() if not k.startswith("_")}
        if name in existing:
            ids[name] = existing[name]
            if dry:
                print(f"  已存在 mcp {name}（不覆盖配置）")
            continue
        if dry:
            print(f"  添加 mcp {name}（{cfg.get('command') or cfg.get('url') or '?'}）")
            ids[name] = name
            continue
        out = mc("workspace", "mcp", "add", name, "--server-config-stdin",
                 stdin=json.dumps(cfg), workspace=WS)
        ids[name] = json.loads(out).get("id") if out.strip().startswith("{") else name
        print(f"  添加 mcp {name}")
    return ids


def write_agent_mcp_config(agent_id, wanted, declared, dry, agent_name):
    """把 agent 的 mcp_config 写成显式声明，实现 MCP 隔离。

    只往 workspace 库分配是不够的：agent 的 mcp_config 为 null 时 daemon 原样
    放行，agent 会继承**运行机器**的用户级 MCP 和插件 MCP。实测过——一个没配
    任何 MCP 的 agent 仍能看到 knowledge / codegraph / claude-mem 三组工具。

    写成 {"mcpServers": {...}} 会触发 --strict-mcp-config：只保留这里写的，
    继承的插件 MCP 全部丢弃。wanted 为空时写 {"mcpServers": {}}，即「什么都不给」。
    """
    declared = {k: v for k, v in (declared or {}).items() if not k.startswith("_")}
    servers = {}
    for name in wanted or []:
        cfg = {k: v for k, v in (declared.get(name) or {}).items() if not k.startswith("_")}
        if cfg:
            servers[name] = cfg
        else:
            print(f"    警告：{name} 没有在 mcp_servers 里声明，跳过")
    payload = json.dumps({"mcpServers": servers}, ensure_ascii=False)
    if dry:
        shown = ", ".join(servers) if servers else "（空，严格隔离）"
        print(f"    写 mcp_config {shown} → {agent_name}")
        return
    mc("agent", "update", agent_id, "--mcp-config-stdin", workspace=WS, stdin=payload)
    print(f"    写 mcp_config {', '.join(servers) or '（空，严格隔离）'} → {agent_name}")


def ensure_squad(squad, agents, dry):
    """agents 以 slug 为键（lead / product …），值里带 id 和 name。"""
    name = squad["name"]
    existing = {s["name"]: s for s in as_list(mc_json("squad", "list", workspace=WS), "squads")}
    leader_id = agents[squad["leader"]]["id"] if not dry else squad["leader"]
    if name in existing:
        squad_id = existing[name]["id"]
        if dry:
            print(f"  更新小队 {name}（{len(squad['members'])} 名成员）")
            return
        mc("squad", "update", squad_id,
           "--leader", leader_id,
           "--instructions", squad["instructions"],
           "--handoff-mode", squad["handoff_mode"], workspace=WS)
        print(f"  更新小队 {name} {squad_id[:8]}")
    else:
        if dry:
            print(f"  创建小队 {name}（{len(squad['members'])} 名成员）")
            return
        squad_id = mc_json("squad", "create", "--name", name,
                           "--description", f"{name}：路由与门禁规则见小队说明",
                           "--leader", leader_id, workspace=WS)["id"]
        print(f"  创建小队 {name} {squad_id[:8]}")
        # squad create 不接受 instructions，必须紧接着 update 一次，否则小队说明是空的
        mc("squad", "update", squad_id, "--instructions", squad["instructions"],
           "--handoff-mode", squad["handoff_mode"], workspace=WS)

    current = {m.get("member_id") or m.get("agent_id") for m in as_list(mc_json("squad", "member", "list", squad_id, workspace=WS))}
    for member in squad["members"]:
        agent = agents.get(member["agent"])
        if not agent or agent["id"] in current:
            continue
        mc("squad", "member", "add", squad_id, "--member-id", agent["id"],
           "--role", member["role"], "--type", "agent", workspace=WS)
        print(f"    加入成员 {agent['name']}（{member['role']}）")
    print(f"  小队 {name} 成员共 {len(squad['members'])} 名，leader={squad['leader']}")


def pick_runtime(cfg, agents, override):
    if override:
        return override
    for a in agents.values():
        if a.get("runtime_id"):
            print(f"沿用已有 agent 的 runtime：{a['runtime_id']}")
            return a["runtime_id"]
    runtimes = as_list(mc_json("runtime", "list", workspace=WS), "runtimes")
    if not runtimes:
        raise RuntimeError("workspace 里没有可用 runtime，请先在 Multica 上装一个运行环境，或用 --runtime 指定")
    return runtimes[0]["id"]


def run_check(cfg, common, squad, agents, dry):
    """核对线上指令与源文件是否一致，用于升级 / 改配置后的自检。"""
    drift = 0
    for slug, spec in cfg["agents"].items():
        want = build_instructions(slug, common)
        got = agents.get(spec["name"])
        if not got:
            print(f"  缺失 agent：{spec['name']}")
            drift += 1
            continue
        detail = mc_json("agent", "get", got["id"], workspace=WS)
        have = (detail.get("instructions") or "").rstrip()
        if have == want.rstrip():
            print(f"  OK   {spec['name']}")
        else:
            print(f"  漂移 {spec['name']}：线上 {len(have)} 字 / 源 {len(want)} 字")
            drift += 1
    if squad:
        detail = next((s for s in as_list(mc_json("squad", "list", workspace=WS), "squads")
                       if s["name"] == squad["name"]), None)
        if not detail:
            print(f"  缺失小队：{squad['name']}")
            drift += 1
        else:
            have = (mc_json("squad", "get", detail["id"], workspace=WS).get("instructions") or "").rstrip()
            if have == squad["instructions"].rstrip():
                print(f"  OK   小队 {squad['name']}")
            else:
                print(f"  漂移 小队 {squad['name']}：线上 {len(have)} 字 / 源 {len(squad['instructions'])} 字")
                drift += 1
    return drift


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True, help="workspace slug 或 UUID")
    ap.add_argument("--runtime", help="创建 agent 用的 runtime_id")
    ap.add_argument("--only", help="只处理这些角色，逗号分隔")
    ap.add_argument("--no-squad", action="store_true", help="不建 / 不改小队")
    ap.add_argument("--no-skills", action="store_true", help="不推送 templates/skills")
    ap.add_argument("--no-mcp", action="store_true", help="不下发 mcp_servers")
    ap.add_argument("--dry-run", action="store_true", help="只打印将要执行的操作")
    ap.add_argument("--check", action="store_true", help="核对线上与源文件是否一致")
    args = ap.parse_args()

    global WS
    WS = resolve_workspace(args.workspace)
    cfg, common, squad = load_config()
    if args.only:
        keep = {k.strip() for k in args.only.split(",") if k.strip()}
        cfg["agents"] = {k: v for k, v in cfg["agents"].items() if k in keep}
        if squad:
            squad = {**squad, "members": [m for m in squad["members"] if m["agent"] in keep]}
    if args.no_squad:
        squad = None

    agents = index_agents(WS)
    if args.check:
        drift = run_check(cfg, common, squad, agents, args.dry_run)
        print(f"核对完成，{drift} 处不一致" if drift else "核对完成，全部一致")
        return 1 if drift else 0

    skills = index_skills(WS)
    skills_dir = TEMPLATES.parent / "skills"
    if not args.no_skills:
        print(f"skill（{len(list(skills_dir.glob('*/SKILL.md'))) if skills_dir.is_dir() else 0} 个）：")
        skills = ensure_skills(skills_dir, skills, args.dry_run)

    mcp_ids = {}
    if not args.no_mcp and cfg.get("mcp_servers"):
        print("mcp 服务器：")
        mcp_ids = ensure_mcp_servers(cfg.get("mcp_servers"), args.dry_run)

    runtime = None
    if not args.dry_run and any(spec["name"] not in agents for spec in cfg["agents"].values()):
        runtime = pick_runtime(cfg, agents, args.runtime)

    print(f"agent（{len(cfg['agents'])} 个）：")
    ids = {}  # slug -> {id, name}
    warn_all = set()
    for slug, spec in cfg["agents"].items():
        agent_id, missing = ensure_agent(slug, spec, common, agents, skills, runtime, args.dry_run)
        warn_all.update(missing)
        if agent_id:
            ids[slug] = {"id": agent_id, "name": spec["name"]}
            # 无条件写：mcp 为空也要写成 {} 触发严格模式，否则会继承机器上的 MCP
            write_agent_mcp_config(agent_id, spec.get("mcp"), cfg.get("mcp_servers"),
                                   args.dry_run, spec["name"])

    if squad:
        print(f"小队：")
        ensure_squad(squad, ids, args.dry_run)

    if warn_all:
        print(f"\n注意：以下 workspace 技能不存在，已跳过绑定：{', '.join(sorted(warn_all))}")
        print("检查 config.json 里的名字是否与 templates/skills/ 下的目录名一致；"
              "新增技能后先跑 import_skills.py 或手工放进 templates/skills/。")
    if args.dry_run:
        print("\n这是 dry-run，没有写入任何东西。")


if __name__ == "__main__":
    WS = None
    sys.exit(main() or 0)
