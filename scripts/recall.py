#!/usr/bin/env python3
"""fav-recall 检索脚本：在一个 Markdown 学习库 / 笔记库里找和当前任务相关的笔记。

只用 Python 标准库，不需要向量数据库，不联网，不改任何文件。

用法：
  python recall.py <学习库文件夹> 关键词1 关键词2 ... [--top 8] [--json]
  python recall.py <学习库文件夹> --overview          # 列出所有笔记的标题、标签和一句话

关键词由 AI 根据任务生成：中英文同义词、缩写都放进去（例如 具身 VLA 机器人 embodied）。
"""
import argparse
import json
import os
import re
import sys

SKIP_FILES = {"readme.md", "索引.md", "index.md", "首页.md"}
SKIP_DIRS = {".git", ".obsidian", ".trash", "node_modules", "_模板", "templates"}

# 不同笔记库对同一栏的叫法不同，这里列常见写法
CRITIQUE_KEYS = ("批判", "存疑", "注意", "局限", "critique", "caveat")
RELATION_KEYS = ("和我的关系", "与我相关", "对我有用", "我的看法", "relevance")
ONELINER_KEYS = ("一句话", "摘要", "总结", "tl;dr", "summary")


def read_text(path):
    for enc in ("utf-8-sig", "gb18030"):
        try:
            with open(path, encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    return ""


def parse_note(path):
    text = read_text(path)
    front = {}
    body = text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                front[k.strip()] = v.strip()
        body = text[m.end():]

    title = os.path.splitext(os.path.basename(path))[0]
    tm = re.search(r"^#\s+(.+)$", body, re.M)
    if tm:
        title = tm.group(1).strip()

    sections = {}
    current = "_开头"
    buf = []
    for line in body.splitlines():
        hm = re.match(r"^#{2,4}\s+(.+)$", line)
        if hm:
            sections[current] = "\n".join(buf).strip()
            current, buf = hm.group(1).strip(), []
        else:
            buf.append(line)
    sections[current] = "\n".join(buf).strip()

    def find_section(keys):
        for name, content in sections.items():
            if any(k.lower() in name.lower() for k in keys):
                return content
        return ""

    oneliner = ""
    om = re.search(r"\*\*(?:一句话|摘要|TL;DR)\*\*[:：]\s*(.+)", body, re.I)
    if om:
        oneliner = om.group(1).strip()
    if not oneliner:
        oneliner = find_section(ONELINER_KEYS)
    if not oneliner:
        for para in sections.get("_开头", "").split("\n\n"):
            p = para.strip()
            if p and not p.startswith("#"):
                oneliner = re.sub(r"^>\s*", "", p)
                break

    return {
        "path": path,
        "title": title,
        "front": front,
        "tags": " ".join(front.get(k, "") for k in ("主题", "tags", "标签", "平台", "类型")),
        "attitude": front.get("态度", front.get("我的态度", "")),
        "oneliner": oneliner,
        "critique": find_section(CRITIQUE_KEYS),
        "relation": find_section(RELATION_KEYS),
        "headings": " ".join(sections.keys()),
        "body": body,
    }


def iter_notes(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.lower().endswith(".md") and fn.lower() not in SKIP_FILES:
                yield os.path.join(dirpath, fn)


def count(text, kw):
    return text.lower().count(kw.lower()) if text and kw else 0


def score_note(note, keywords):
    total, matched = 0.0, []
    filename = os.path.basename(note["path"])
    for kw in keywords:
        s = (
            6 * min(count(note["title"] + " " + filename, kw), 2)
            + 4 * min(count(note["tags"], kw), 2)
            + 3 * min(count(note["oneliner"], kw), 2)
            + 2 * min(count(note["headings"], kw), 3)
            + 1 * min(count(note["body"], kw), 8)
        )
        if s:
            matched.append(kw)
            total += s
    if not matched:
        return 0.0, []
    coverage = len(matched) / len(keywords)
    return round(total * (0.5 + 0.5 * coverage), 1), matched


def snippets(body, keywords, limit=4, width=160):
    out = []
    for line in body.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if any(kw.lower() in s.lower() for kw in keywords):
            out.append(s if len(s) <= width else s[:width] + "…")
            if len(out) >= limit:
                break
    return out


def clip(text, n):
    text = re.sub(r"\n{2,}", "\n", (text or "").strip())
    return text if len(text) <= n else text[:n] + "…"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="在 Markdown 学习库里找和任务相关的笔记")
    ap.add_argument("library")
    ap.add_argument("keywords", nargs="*")
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--overview", action="store_true", help="列出全部笔记的标题、标签、一句话")
    args = ap.parse_args()

    root = os.path.abspath(args.library)
    if not os.path.isdir(root):
        sys.exit(f"找不到文件夹：{root}")
    notes = [parse_note(p) for p in iter_notes(root)]

    if args.overview or not args.keywords:
        print(f"# 学习库概览：共 {len(notes)} 篇（{root}）\n")
        for n in sorted(notes, key=lambda x: x["path"]):
            rel = os.path.relpath(n["path"], root).replace(os.sep, "/")
            tags = n["front"].get("主题", n["front"].get("tags", ""))
            print(f"- {rel} | {tags} | {clip(n['oneliner'], 80)}")
        return

    results = []
    for n in notes:
        s, matched = score_note(n, args.keywords)
        if s > 0:
            results.append((s, matched, n))
    results.sort(key=lambda x: -x[0])
    results = results[: args.top]

    rows = []
    for s, matched, n in results:
        rows.append({
            "score": s,
            "matched": matched,
            "path": os.path.relpath(n["path"], root).replace(os.sep, "/"),
            "title": n["title"],
            "type": n["front"].get("类型", ""),
            "attitude": n["attitude"],
            "oneliner": clip(n["oneliner"], 200),
            "critique": clip(n["critique"], 400),
            "relation": clip(n["relation"], 300),
            "snippets": snippets(n["body"], matched),
        })

    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    if not rows:
        print("没有找到相关笔记。")
        return
    print(f"# 命中 {len(rows)} 篇（按相关度排序，分数只是关键词命中，最终由你判断）\n")
    for r in rows:
        print(f"## {r['title']}  [分数 {r['score']}，命中：{'、'.join(r['matched'])}]")
        print(f"文件：{r['path']}　类型：{r['type'] or '-'}　态度：{r['attitude'] or '-'}")
        if r["oneliner"]:
            print(f"一句话：{r['oneliner']}")
        if r["snippets"]:
            print("命中原文：")
            for sn in r["snippets"]:
                print(f"  · {sn}")
        if r["critique"]:
            print(f"批判看：{r['critique']}")
        if r["relation"]:
            print(f"和我的关系：{r['relation']}")
        print()


if __name__ == "__main__":
    main()
