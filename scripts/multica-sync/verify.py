#!/usr/bin/env python3
"""在运行任务的机器上检查：本机技能会不会遮盖 workspace 下发的技能。

背景：daemon 把 workspace 技能实体化到 <workdir>/.claude/skills/，但编码 agent
会**先**找到 user-level 的同名技能（如 ~/.claude/skills/<name>）。同名时 user-level
优先，workspace 那份被静默忽略。

实测（2026-12-09）：ref-* 这类本机没有的技能，从 workdir 正确加载；而
spec-driven-development 这类本机也有的，加载到的是本机旧版。

在跑任务的那台机器上执行：
    python3 verify.py                  # 默认查 ~/.claude/skills
    python3 verify.py --dir <path>     # 查别的 user-level 目录（如 ~/.codex/skills）

退出码 0 = 无遮盖，1 = 有遮盖。
"""
import argparse
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
SKILLS = HERE.parent.parent / "templates" / "skills"


def read_body(path):
    """只比正文：frontmatter 会被加载器剥掉，不参与判断。"""
    text = path.read_text()
    return re.sub(r"^---\n.*?\n---\n?", "", text, count=1, flags=re.S).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(pathlib.Path.home() / ".claude/skills"),
                    help="user-level 技能目录（默认 ~/.claude/skills）")
    args = ap.parse_args()

    user_dir = pathlib.Path(args.dir).expanduser()
    if not SKILLS.is_dir():
        sys.exit(f"找不到 {SKILLS}，先跑 import_skills.py")
    if not user_dir.is_dir():
        print(f"{user_dir} 不存在 → 没有遮盖，workspace 技能会被正常加载")
        return 0

    shadowed, same, absent = [], [], 0
    for d in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        target = user_dir / d.name / "SKILL.md"
        if not target.is_file():
            absent += 1
            continue
        try:
            if read_body(target) == read_body(d / "SKILL.md"):
                same.append(d.name)
            else:
                shadowed.append(d.name)
        except (UnicodeDecodeError, OSError):
            shadowed.append(d.name)

    print(f"user-level 目录：{user_dir}")
    print(f"workspace 技能 {len(list(SKILLS.glob('*/SKILL.md')))} 个："
          f"本机无同名 {absent}、内容一致 {len(same)}、**内容不同 {len(shadowed)}**")

    if same:
        print(f"\n内容一致（无影响）：{', '.join(same)}")
    if shadowed:
        print(f"\n会被本机旧版遮盖：{', '.join(shadowed)}")
        print("\n这只是**诊断结果**，不代表要清理本机。可选的处理方式：")
        print("  1. 什么都不做 —— 本机技能是你在终端里工作的依赖，动它会影响别的项目。")
        print("  2. 只在 Multica 任务里验证 team 版本时，用 --dir 指向一个空的配置目录：")
        print("       CLAUDE_CONFIG_DIR=/tmp/empty-claude claude ...")
        print("  3. 确实想让这套机器统一到团队版本时，逐个确认没有别的项目依赖后再删。")
        print("\n新机器没有这些目录，不会发生遮盖。")
        return 1

    print("\n没有遮盖，workspace 技能会被正常加载。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
