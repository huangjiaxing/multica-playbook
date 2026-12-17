#!/usr/bin/env python3
"""配置自检：不联网，只校验 templates/ 内部一致性。

推送前跑一遍，能挡住最常见的三类问题：
  1. config.json 里引用了不存在的角色文件
  2. 有角色文件但 config.json 没登记（孤儿文件）
  3. 小队成员指向不存在的角色

另外做一遍通用性扫描：模板里不该出现公司名、内网地址、绝对路径。

公司名、内部系统名这类受限词因人而异，写进本目录下的 local_rules.json（已在
.gitignore，不进仓库）。import_skills.py 也读同一个文件：
    {
      "banned":     ["公司名", "内部系统名"],          # check.py 额外受限词（正则）
      "rewrites":   [["正则", "替换成"]],              # import_skills.py 额外改写
      "drop_lines": ["正则"]                          # import_skills.py 命中即整行删除
    }

用法：python3 scripts/multica-sync/check.py
退出码 0 = 全部通过，1 = 有问题。
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATES = HERE.parent.parent / "templates" / "zh_CN"

LOCAL_RULES = HERE / "local_rules.json"


def load_local_rules():
    return json.loads(LOCAL_RULES.read_text()) if LOCAL_RULES.exists() else {}


# 通用性红线：模板里出现这些说明混进了某台机器 / 某个具体公司的内容
BANNED = re.compile("|".join([r"/opt/", r"/home/", r"/Users/", *load_local_rules().get("banned", [])]))
# 全仓库都不该出现的本机绝对路径（文档里的示例一律用 /tmp 或 <占位符>）
ABS_PATH = re.compile(r"/Users/|/home/[a-z]")
# 指令里不该出现的 slash 命令：Multica 没有命令概念，做法只能通过 skill 名引用
SLASH_CMD = re.compile(
    r"(?<![`\w/])/(?:spec|spec-rd|spec-fe|plan|build|test|review|harvest|archive|"
    r"change|status|constraints|code-simplify)(?![a-z-])")

errors = []


def fail(msg):
    errors.append(msg)
    print(f"  FAIL {msg}")


def ok(msg):
    print(f"  ok   {msg}")


def main():
    print("JSON 合法性：")
    try:
        cfg = json.loads((TEMPLATES / "config.json").read_text())
        ok("config.json")
    except Exception as exc:
        fail(f"config.json 解析失败：{exc}")
        return 1
    try:
        json.loads((TEMPLATES / "autopilots.json").read_text())
        ok("autopilots.json")
    except Exception as exc:
        fail(f"autopilots.json 解析失败：{exc}")

    print("角色文件一致性：")
    agents = cfg.get("agents", {})
    on_disk = {p.stem for p in (TEMPLATES / "agents").glob("*.md")}
    for slug in agents:
        if slug in on_disk:
            ok(f"agents/{slug}.md")
        else:
            fail(f"config.json 引用了 {slug}，但 agents/{slug}.md 不存在")
    for slug in sorted(on_disk - set(agents)):
        fail(f"agents/{slug}.md 存在但 config.json 没有登记")

    print("角色必填字段：")
    required = {"name", "description", "thinking", "max_concurrent_tasks", "starters"}
    for slug, spec in agents.items():
        missing = required - set(spec)
        if missing:
            fail(f"{slug} 缺字段：{sorted(missing)}")
        elif not 1 <= spec["max_concurrent_tasks"] <= 50:
            fail(f"{slug} 的 max_concurrent_tasks={spec['max_concurrent_tasks']} 超出 1-50")
        elif len(spec["starters"]) > 3:
            fail(f"{slug} 的 starters {len(spec['starters'])} 条，上限 3")
        else:
            ok(f"{slug}（{spec['name']}，{len(spec['starters'])} 个 starter）")

    print("技能一致性：")
    skills_root = TEMPLATES.parent / "skills"
    have = {}
    if skills_root.is_dir():
        for d in sorted(p for p in skills_root.iterdir() if p.is_dir()):
            skill_md = d / "SKILL.md"
            if not skill_md.is_file():
                fail(f"skills/{d.name} 没有 SKILL.md")
                continue
            m = re.search(r"^name:\s*(\S+)\s*$", skill_md.read_text(), re.M)
            name = m.group(1) if m else None
            if not name:
                fail(f"skills/{d.name}/SKILL.md 缺 frontmatter name")
            elif name != d.name:
                fail(f"skills/{d.name} 的 frontmatter name={name} 与目录名不一致")
            else:
                have[d.name] = d
        ok(f"{len(have)} 个技能，目录名与 frontmatter name 一致")
    else:
        fail("templates/skills 不存在，跑 import_skills.py")

    missing_skills = sorted({s for spec in agents.values() for s in spec.get("skills", [])} - set(have))
    for name in missing_skills:
        fail(f"config.json 引用了技能 {name}，但 templates/skills/{name} 不存在")
    if not missing_skills:
        ok("config.json 引用的技能全部存在")

    print("小队配置：")
    squad = cfg.get("squad") or {}
    leader = squad.get("leader")
    if leader not in agents:
        fail(f"squad.leader={leader} 不是已登记的角色")
    else:
        ok(f"leader={leader}（{agents[leader]['name']}）")
    for member in squad.get("members", []):
        if member["agent"] not in agents:
            fail(f"小队成员 {member['agent']} 不是已登记的角色")
    member_agents = {m["agent"] for m in squad.get("members", [])}
    if leader and leader not in member_agents:
        fail(f"leader {leader} 不在 members 里")
    ok(f"成员 {len(member_agents)} 名")
    if squad.get("instructions_file"):
        p = TEMPLATES / squad["instructions_file"]
        ok(f"{squad['instructions_file']}（{len(p.read_text())} 字）") if p.exists() else fail(f"{p} 不存在")
    if not (TEMPLATES / "common.md").exists():
        fail("common.md 不存在")

    print("通用性扫描：")
    hits = 0
    # templates/ 整个目录都会被推上线：角色、小队、技能一视同仁
    for path in sorted(TEMPLATES.parent.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".json"}:
            continue
        for no, line in enumerate(path.read_text().splitlines(), 1):
            m = BANNED.search(line)
            if m:
                fail(f"{path.relative_to(TEMPLATES.parent)}:{no} 含受限词「{m.group(0)}」")
                hits += 1
    if not hits:
        ok("templates/ 无公司名、内网地址、绝对路径")

    print("全仓库扫描（指令里不该出现本机路径和 slash 命令）：")
    # 扫描整个仓库的 md/json，不只是 templates/：文档里写「用 /spec」「读 ~/.claude/x」
    # 会让人以为落地还要本机配置。报告类文件（CHANGELOG 等）也在扫描范围内——
    # 保持这个约束没有例外，才不会为了过检查而把说法藏进别的文件。
    ROOT = TEMPLATES.parent.parent
    SKIP_DIRS = {".git", "__pycache__", "node_modules"}
    path_hits = 0
    cmd_hits = 0
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or path.suffix not in {".md", ".json", ".py"}:
            continue
        if SKIP_DIRS & set(path.parts):
            continue
        rel = path.relative_to(ROOT)
        for no, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            if rel.parts[0] == "scripts":
                continue  # 脚本里出现这些词是它自身的匹配规则，不是依赖
            if ABS_PATH.search(line):
                fail(f"{rel}:{no} 写了本机绝对路径")
                path_hits += 1
            if re.search(r"~/\.(?:claude|codex|agents)/", line):
                fail(f"{rel}:{no} 写了本机路径 ~/.xxx/")
                path_hits += 1
            for m in SLASH_CMD.finditer(line):
                # 排除文件路径：requirements/<slug>/spec.md、tasks/plan.md 之类
                if line[m.end():].startswith((".md", "/")):
                    continue
                fail(f"{rel}:{no} 写了 slash 命令 {m.group(0)}")
                cmd_hits += 1
                break
    if not path_hits:
        ok("全仓库无本机绝对路径、~/.claude 之类本机路径依赖")
    if not cmd_hits:
        ok("全仓库无 /spec /build 之类 slash 命令依赖")

    print()
    if errors:
        print(f"{len(errors)} 个问题")
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
