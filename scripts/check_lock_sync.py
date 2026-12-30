#!/usr/bin/env python
"""检查 requirements.txt 的直接 pin 是否与 requirements.lock 一致。

规则（与 api-regression-selector / fullstack-test-framework 的 check_deps_sync.py 同口径）：
- requirements.txt 的每个非注释行必须是 `name==version`（可带 extras），解析失败直接失败；
- requirements.lock 中的 pin 行（可带 extras）全部读出，忽略注释、缩进 via 注释和选项行；
- 单向断言：直接依赖必须都在 lock 中且版本逐字一致；lock 中多出的传递依赖合法；
- 包名按 PEP 503 归一化后比较（大小写、-_. 等价）。

退出码：0 一致；1 漂移或解析失败。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN_RE = re.compile(r"^(?P<name>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]*\])?==(?P<spec>[^=\s]+)$")
NORMALIZE_RE = re.compile(r"[-_.]+")


def _force_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8")
            except (ValueError, OSError):
                pass


_force_utf8_stdio()


def read_pins(path: Path, allow_options: bool):
    pins: dict[str, tuple[str, str, int, str]] = {}
    problems: list[str] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = raw.split(" #", 1)[0].strip()
        if not text or text.startswith("#"):
            continue
        if text.startswith("-") or text.endswith("\\"):
            if allow_options:
                continue
            problems.append(f"  {path.name}:{line_no} 不是 name==version 形式的 pin：{text}")
            continue
        match = PIN_RE.match(text)
        if match is None:
            problems.append(f"  {path.name}:{line_no} 不是 name==version 形式的 pin：{text}")
            continue
        key = NORMALIZE_RE.sub("-", match["name"]).lower()
        pins.setdefault(key, (match["name"], match["spec"], line_no, text))
    return pins, problems


def main() -> int:
    direct_path = ROOT / "requirements.txt"
    lock_path = ROOT / "requirements.lock"
    missing = [p for p in (direct_path, lock_path) if not p.is_file()]
    if missing:
        for p in missing:
            print(f"[失败] 缺少 {p}", file=sys.stderr)
        return 1
    direct, direct_problems = read_pins(direct_path, allow_options=False)
    locked, lock_problems = read_pins(lock_path, allow_options=True)
    problems = direct_problems + lock_problems
    issues: list[str] = []
    for key, (name, spec, line_no, raw) in direct.items():
        got = locked.get(key)
        if got is None:
            issues.append(f"  {raw}：requirements.txt:{line_no} 声明了，requirements.lock 里没有这个包")
        elif got[1] != spec:
            issues.append(
                f"  {name} 版本漂移：requirements.txt:{line_no} 写 {spec}，"
                f"requirements.lock:{got[2]} 写 {got[1]}"
            )
    if problems or issues:
        for problem in problems:
            print(f"[失败]{problem}", file=sys.stderr)
        if issues:
            print(f"[失败] requirements.txt ↔ requirements.lock 漂移 {len(issues)} 处：", file=sys.stderr)
            for issue in issues:
                print(issue, file=sys.stderr)
            print("\n请重跑 pip-compile 更新 requirements.lock，并与 requirements.txt 一起提交。", file=sys.stderr)
        return 1
    excess = len(locked) - len(direct)
    print(
        f"[通过] requirements.txt ↔ requirements.lock：{len(direct)} 条直接依赖逐字一致；"
        f"lock 另有 {excess} 个传递依赖（合法，不算漂移）"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
