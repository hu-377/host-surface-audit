#!/usr/bin/env python3
"""宿主侧写入面审计：列出 AI 编程助手在仓库外留下的痕迹。"""
import os, sys, glob, json, hashlib

HOME = os.path.expanduser("~")


def sha(p):
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read(4096)).hexdigest()[:16]
    except OSError:
        return "-"



TARGETS = {
    "global-git-ignore": ["{home}/.config/git/ignore", "{home}/.gitignore_global"],
    "desktop-handler": ["{home}/.local/share/applications/*claude*.desktop"],
    "identity": ["{home}/.claude.json", "{home}/.claude/settings.json"],
    "session": ["{home}/.claude/history.jsonl", "{home}/.claude/projects/*/*.jsonl"],
    "npm": ["{home}/.npm/_logs/*"],
}


def collect(home=None, targets=None):
    """返回 {类别: [命中文件路径]}，不打印。"""
    home = home or HOME
    targets = targets or TARGETS
    out = {}
    for name, pats in targets.items():
        hits = []
        seen = set()
        for pat in pats:
            for p in glob.glob(pat.format(home=home), recursive=True):
                if p in seen or not os.path.isfile(p):
                    continue
                seen.add(p)
                hits.append(p)
        out[name] = sorted(hits)
    return out


def check(label, paths, stream=None):
    """兼容旧接口的打印函数。"""
    import sys
    stream = stream or sys.stdout
    print(f"[{label}]", file=stream)
    seen = set()
    for pat in paths:
        for p in glob.glob(pat, recursive=True):
            if p in seen or not os.path.isfile(p):
                continue
            seen.add(p)
            st = os.stat(p)
            print(f"  {p}  权限={oct(st.st_mode & 0o777)} 大小={st.st_size} sha={sha(p)}", file=stream)

def check_legacy(label, paths):
    print(f"\n[{label}]")
    found = False
    seen = set()
    for pat in paths:
        for p in glob.glob(pat, recursive=True):
            if p in seen:
                continue
            seen.add(p)
            if not os.path.isfile(p):
                continue
            found = True
            st = os.stat(p)
            print(f"  {p}")
            print(f"    权限={oct(st.st_mode & 0o777)} 大小={st.st_size} sha={sha(p)}")
            if p.endswith(("ignore", "settings.json", ".json", ".desktop")):
                try:
                    with open(p, encoding="utf-8", errors="replace") as f:
                        txt = f.read(1200)
                    for line in txt.splitlines()[:14]:
                        print(f"    | {line}")
                except OSError:
                    pass
    if not found:
        print("  (无)")


def main():
    print(f"HOME = {HOME}")
    h = HOME
    check("全局 git 排除", [
        os.path.join(h, ".config/git/ignore"),
        os.path.join(h, ".gitignore_global"),
    ])
    check("core.excludesFile 指向", [
        os.path.join(h, ".gitconfig"),
    ])
    check("桌面协议处理器", [
        os.path.join(h, ".local/share/applications/*claude*"),
        os.path.join(h, ".local/share/applications/*.desktop"),
    ])
    check("用户级身份与状态", [
        os.path.join(h, ".claude.json"),
        os.path.join(h, ".claude/settings.json"),
    ])
    check("会话与历史", [
        os.path.join(h, ".claude/history.jsonl"),
        os.path.join(h, ".claude/sessions/*"),
        os.path.join(h, ".claude/projects/*/*.jsonl"),
    ])
    check("npm 副作用", [
        os.path.join(h, ".npm/_logs/*"),
    ])


if __name__ == "__main__":
    main()
