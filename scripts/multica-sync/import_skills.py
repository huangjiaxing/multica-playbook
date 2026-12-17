#!/usr/bin/env python3
"""把本机的 skill / 命令 / 共享 reference 导入成本仓库的 Multica workspace skill。

为什么需要它：`~/.claude/commands/*.md` 只有 Claude Code 认，`~/.claude/skills` 是本机路径。
Multica 没有「命令」这个概念，跨 coding agent 唯一的载体就是 workspace skill。
所以命令正文并进对应 skill，本机路径改写成 skill 名，全部落进 templates/skills/。

用法（在 scripts/multica-sync 目录下）：
    SKILLS_SRC=/path/to/workflow/skills python3 import_skills.py
    python3 import_skills.py --skills <dir> [--refs <dir>] [--commands <dir>]
    python3 import_skills.py --dry-run            # 只报会写哪些文件

导入完跑 `python3 check.py` 确认没有残留的公司内容和本机路径。
"""
import argparse
import os
import pathlib
import re
import shutil
import sys

from check import load_local_rules

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE.parent.parent / "templates" / "skills"

# slash 命令 → 目标 skill。命令正文会追加到该 skill 的 SKILL.md 末尾。
COMMAND_TARGET = {
    "spec": "spec-driven-development",
    "spec-rd": "spec-rd",
    "spec-fe": "spec-fe",
    "plan": "planning-and-task-breakdown",
    "build": "incremental-implementation",
    "test": "test-driven-development",
    "review": "code-review-and-quality",
    "code-simplify": "code-simplification",
    "change": "requirement-change",
    "status": "requirement-status",
    "archive": "requirement-archive",
    "harvest": "knowledge-harvest",
    "constraints": "constraint-driven-development",
}

# 共享 reference → 独立 skill。名字加 ref- 前缀，避免和普通 skill 混。
SHARED_REF_PREFIX = "ref-"

# 顺序重要：先改长路径，再改短路径
REWRITES = [
    # 共享 reference：../../references/x.md 与 ../../../references/x.md 都归一成 skill 名。
    # 先处理被反引号包裹的（连反引号一起吃），再处理裸的，避免出现 `` 这种错配。
    (re.compile(r"`(?:\.\./)+references/([a-z0-9-]+)\.md(?:#[\w一-鿿-]+)?`"),
     lambda m: f"`{SHARED_REF_PREFIX}{m.group(1)}`"),
    (re.compile(r"(?:\.\./)+references/([a-z0-9-]+)\.md(?:#[\w一-鿿-]+)?"),
     lambda m: f"`{SHARED_REF_PREFIX}{m.group(1)}`"),
    # 本机安装路径
    (re.compile(r"~/\.claude/(?:skills|commands|references|agents)/[^\s`]*"), ""),
    (re.compile(r"`\.claude/agents/`"), "`编码 agent 的 agents 目录`"),
    (re.compile(r"`\.claude/skills/`"), "`编码 agent 的 skills 目录`"),
    # 编码 agent 的设置文件
    (re.compile(r"`~/\.claude/settings\.json`"), "`编码 agent 的设置文件`"),
    (re.compile(r"~/\.claude/settings\.json"), "编码 agent 的设置文件"),
    # slash 命令 → skill 名。带反引号的形式连结尾反引号一起吃，避免配对错位。
    *[(re.compile(r"`/" + c + r"`"), f"`{t}` skill")
      for c, t in sorted(COMMAND_TARGET.items(), key=lambda kv: -len(kv[0]))],
    # 负向前瞻：只要后面不是字母/连字符（避免 /spec 吃掉 /spec-fe）、也不是 .md 文件路径，就改写。
    *[(re.compile(r"/" + c + r"(?![a-z0-9-])(?!\.md)"), t)
      for c, t in sorted(COMMAND_TARGET.items(), key=lambda kv: -len(kv[0]))],
    # 参数占位符
    # 阶段命令正文被并进 skill 后，$ARGUMENTS 是渲染残骸，不是有效指令：
    # 直接从所在分句里删掉，别留占位符让 agent 误读。
    (re.compile(r"`\$ARGUMENTS`\s*可作为[^。]*。"), "需求名或标题取本条指令里给的名称。"),
    (re.compile(r"`\$ARGUMENTS`也可作为[^。]*。"), "需求名或标题取本条指令里给的名称。"),
    (re.compile(r"若\s*`\$ARGUMENTS`\s*"), "若"),
    (re.compile(r"`\$ARGUMENTS`"), ""),
    (re.compile(r"\$ARGUMENTS"), ""),
]

# 整行删除：工作流观测字段，通用环境里没有对应物
DROP_LINES = [re.compile(r"workflow_name|workflow_version")]

# 能力源头特有的改写（公司名、内部系统、状态目录名）放在本地文件，不进仓库。
# 格式见 check.py 顶部说明；本地规则先于通用规则执行。
LOCAL = load_local_rules()
REWRITES = [(re.compile(p), r) for p, r in LOCAL.get("rewrites", [])] + REWRITES
DROP_LINES += [re.compile(p) for p in LOCAL.get("drop_lines", [])]


CLEANUPS = [
    # 整段路径被删掉后，可能留下一对空反引号
    (re.compile(r"`\s*`"), ""),
    (re.compile(r"\s*(?:最后)?执行\s*\(存在才执行[^)]*\)"), ""),
    (re.compile(r"python3\s+tech_design\s+\w+"), ""),
    # 删完上面那些之后可能留下 ), 或 ,。 这类双标点
    (re.compile(r"\),\s*。"), ")。"),
    (re.compile(r",\s*。"), "。"),
    (re.compile(r"\(\s*\)"), ""),
    (re.compile(r"python3\s*\(\)"), ""),
    (re.compile(r"`{3,}"), "`"),
    (re.compile(r"[ \t]+\n"), "\n"),
]


def sanitize(text):
    for pat, repl in REWRITES:
        text = pat.sub(repl, text) if callable(repl) else pat.sub(repl, text)
    for pat, repl in CLEANUPS:
        text = pat.sub(repl, text)
    out = []
    for line in text.splitlines():
        if any(p.search(line) for p in DROP_LINES):
            continue
        out.append(line)
    text = "\n".join(out)
    # 连续空行压成两行
    return re.sub(r"\n{3,}", "\n\n", text).rstrip() + "\n"


def split_frontmatter(text):
    """返回 (frontmatter 字典片段, 正文)。没有 frontmatter 时字典为 None。"""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return None, text
    return m.group(1), m.group(2)


def read_frontmatter_desc(fm):
    """从 SKILL.md frontmatter 里取 description（单行或块标量都接住）。"""
    if not fm:
        return ""
    m = re.search(r"^description:\s*\|?\s*\n((?:\s+.*\n)+)", fm + "\n", re.M)
    if m:
        return " ".join(l.strip() for l in m.group(1).splitlines() if l.strip())
    m = re.search(r"^description:\s*(.+)$", fm, re.M)
    return m.group(1).strip() if m else ""


def import_commands(cmds):
    """命令正文按 COMMAND_TARGET 并进对应 skill。返回 {skill: 追加正文}。"""
    if not cmds.is_dir():
        return {}
    extra = {}
    for path in sorted(cmds.glob("*.md")):
        name = path.stem
        target = COMMAND_TARGET.get(name)
        if not target:
            print(f"  跳过未映射的命令：/{name}")
            continue
        _, body = split_frontmatter(sanitize(path.read_text()))
        extra.setdefault(target, []).append(
            f"\n## 阶段入口：{name}（原 slash 命令 /{name}）\n\n"
            f"用户要求做「{name}」这一步时，按本节执行。\n\n{body.strip()}\n")
    return {k: "\n".join(v) for k, v in extra.items()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills", default=os.environ.get("SKILLS_SRC", ""),
                    help="skill 源目录（或设 SKILLS_SRC 环境变量）；指向你维护工作流技能的那个仓库")
    ap.add_argument("--refs", default=os.environ.get("REFS_SRC", ""),
                    help="共享 reference 源目录（或设 REFS_SRC）；没有就留空")
    ap.add_argument("--commands", default=os.environ.get("COMMANDS_SRC", ""),
                    help="slash 命令源目录（或设 COMMANDS_SRC）；没有就留空")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.skills:
        sys.exit("请用 --skills 或 SKILLS_SRC 指定技能源目录（例如你维护工作流技能的那个仓库的 skills/）")
    skills_dir = pathlib.Path(args.skills).expanduser()
    refs_dir = pathlib.Path(args.refs).expanduser() if args.refs else pathlib.Path("/nonexistent")
    cmd_dir = pathlib.Path(args.commands).expanduser() if args.commands else pathlib.Path("/nonexistent")
    if not skills_dir.is_dir():
        sys.exit(f"找不到 {skills_dir}")

    cmd_bodies = import_commands(cmd_dir)
    if cmd_bodies:
        print(f"命令正文将并入：{', '.join(sorted(cmd_bodies))}")

    written = skipped = 0
    if OUT.exists() and not args.dry_run:
        shutil.rmtree(OUT)

    for skill in sorted(p for p in skills_dir.iterdir() if p.is_dir()):
        skill_md = skill / "SKILL.md"
        if not skill_md.is_file():
            skipped += 1
            continue
        body = sanitize(skill_md.read_text())
        if skill.name in cmd_bodies:
            body = body.rstrip() + "\n" + sanitize(cmd_bodies.pop(skill.name))

        files = {"SKILL.md": body}
        for extra in sorted(skill.rglob("*")):
            if extra.is_file() and extra.name != "SKILL.md":
                rel = extra.relative_to(skill).as_posix()
                try:
                    files[rel] = sanitize(extra.read_text())
                except UnicodeDecodeError:
                    print(f"  跳过非文本文件：{skill.name}/{rel}")

        if args.dry_run:
            print(f"  {skill.name}: {len(files)} 个文件")
            written += 1
            continue
        for rel, content in files.items():
            dst = OUT / skill.name / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(content)
        written += 1

    # 没被命令映射吃掉的（例如命令目标 skill 不存在），单独建
    for target, body in cmd_bodies.items():
        if args.dry_run:
            print(f"  {target}: 仅命令正文（源 skill 不存在）")
            continue
        (OUT / target).mkdir(parents=True, exist_ok=True)
        (OUT / target / "SKILL.md").write_text(
            f"---\nname: {target}\ndescription: |\n  原 slash 命令 /{target} 的阶段说明。\n---\n\n"
            + sanitize(body))
        written += 1
        print(f"  注意：{target} 只有命令正文，源 skill 不存在")

    # 共享 reference 做成 ref-* skill
    if refs_dir.is_dir():
        for ref in sorted(refs_dir.glob("*.md")):
            name = SHARED_REF_PREFIX + ref.stem
            body = sanitize(ref.read_text())
            first = next((l.strip() for l in body.splitlines() if l.strip()), "")
            content = (f"---\nname: {name}\ndescription: |\n  共享规范：{ref.stem}。"
                       f"被其他 skill 引用，按名字加载即可。\n---\n\n"
                       f"> 本文件是跨 skill 共享的规范，被其它 skill 用 "
                       f"`{name}` skill 引用。\n\n{body}")
            if args.dry_run:
                print(f"  {name}: 1 个文件（共享规范）")
                written += 1
                continue
            (OUT / name).mkdir(parents=True, exist_ok=True)
            (OUT / name / "SKILL.md").write_text(content)
            written += 1

    action = "将导入" if args.dry_run else "已导入"
    print(f"\n{action} {written} 个 skill 到 {OUT}（跳过 {skipped} 个没有 SKILL.md 的目录）")
    if not args.dry_run:
        print("下一步：python3 check.py 确认没有残留的公司内容和本机路径")


if __name__ == "__main__":
    main()
