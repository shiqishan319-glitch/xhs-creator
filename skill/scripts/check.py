#!/usr/bin/env python3
"""写完报告、读者、试读、建议之后跑一遍：引文是不是原文里真有的，编号对不对得上。

    python3 check.py --vault <VAULT> [--account <id>] [<文件> …]     # 不写文件就查这个账号的全部

  FAIL   必须改：引文对不上原文、引用了不存在的笔记、缺必填项
  CHECK  要你自己再看一眼：比如建议里出现了原稿和参考里都没有的数字
只能查出「原文里有没有」，查不出解读得对不对。
"""
import argparse, json, re, sys
from pathlib import Path
from vaultio import SAFE, account_dir, images, notes

FAILS, CHECKS = [], []


def norm(s):
    """只放过空白和引号写法的差别，别的一个字都不能改。"""
    return re.sub(r"\s+", "", str(s or "")).translate(str.maketrans("“”‘’「」『』", "\"\"''\"\"\"\""))


class File:
    def __init__(self, path, root, rows):
        self.path, self.root, self.rows = Path(path), root, rows
        self.label = f"{self.path.parent.name}/{self.path.name}"
        try:
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            self.data = None
            self.fail("", f"不是有效的 JSON：{e}")
            return
        if not isinstance(self.data, dict):
            self.data = None
            self.fail("", "最外层要是一个对象")
        elif not SAFE.fullmatch(self.path.stem):
            self.fail("", "文件名只能用字母、数字、- 和 _")

    def fail(self, where, why):
        FAILS.append(f"{self.label} {where}：{why}" if where else f"{self.label}：{why}")

    def note(self, where, why):
        CHECKS.append(f"{self.label} {where}：{why}")

    def need(self, *keys):
        for k in keys:
            if self.data.get(k) in (None, "", [], {}):
                self.fail(k, "没有填")

    def items(self, key):
        v = self.data.get(key) or []
        if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
            self.fail(key, "要是对象的列表")
            return []
        return v

    def source(self, where, ref):
        """一条引用 {noteId, commentId?, quote}：在那篇的标题、正文、图片文字或那条评论里能逐字找到。"""
        n = self.rows.get((ref or {}).get("noteId"))
        if not n:
            return self.fail(where, f"没有这篇笔记：{(ref or {}).get('noteId')}")
        quote = norm(ref.get("quote"))
        if ref.get("commentId"):
            c = next((c for c in n.get("comments") or [] if c.get("id") == ref["commentId"]), None)
            if not c:
                return self.fail(where, f"《{n.get('title')}》没有这条评论：{ref['commentId']}")
            if c.get("role") == "author":
                self.fail(where, "引用的是作者自己的评论，不能当作读者反馈")
            if not quote or quote not in norm(c.get("text")):
                self.fail(where, f"评论原文里没有这句：{ref.get('quote')}")
        elif quote and not any(quote in norm(t) for t in (n.get("title"), n.get("body"), *(n.get("imageText") or {}).values())):
            self.fail(where, f"《{n.get('title')}》里没有这句：{ref.get('quote')}")

    def refs(self, where, refs, required=True):
        if not isinstance(refs, list) or (required and not refs):
            return self.fail(where, "至少要有一条依据")
        for r in refs:
            self.source(where, r)


def report(f):
    f.need("title", "scope", "summary", "strengths", "next")
    ids = (f.data.get("scope") or {}).get("noteIds") or []
    for i in ids:
        if i not in f.rows:
            f.fail("scope", f"没有这篇笔记：{i}")
    used = []

    def refs(where, rs, required=True):
        f.refs(where, rs, required)
        used.extend((where, r.get("noteId")) for r in rs or [] if isinstance(r, dict))
    if isinstance(f.data.get("summary"), dict):
        refs("summary", f.data["summary"].get("evidence"))
    for key in ("directions", "strengths"):
        for i, x in enumerate(f.items(key), 1):
            refs(f"{key}[{i}]", x.get("evidence"))
            if key == "directions" and len({r.get("noteId") for r in x.get("evidence") or []}) < 2:
                f.fail(f"directions[{i}]", "内容方向至少要两篇不同的笔记支撑；只有一篇就写进优势")
    for i, x in enumerate(f.items("expressions"), 1):
        refs(f"expressions[{i}]", x.get("examples"))
    for i, x in enumerate(f.items("titles"), 1):
        n, at = f.rows.get(x.get("noteId")), 0
        used.append((f"titles[{i}]", x.get("noteId")))
        if not n:
            f.fail(f"titles[{i}]", f"没有这篇笔记：{x.get('noteId')}")
            continue
        for part in x.get("parts") or []:
            pos = (n.get("title") or "").find(part.get("text") or "\0", at)
            if pos < 0:
                f.fail(f"titles[{i}]", f"标题片段要按原标题的顺序逐字截取：{part.get('text')}")
                break
            at = pos + len(part["text"])
    for i, x in enumerate(f.items("covers"), 1):
        if not x.get("seen") or not x.get("effect") or not x.get("noteIds"):
            f.fail(f"covers[{i}]", "要有 noteIds、seen 和 effect")
        for n in x.get("noteIds") or []:
            used.append((f"covers[{i}]", n))
            if n not in f.rows:
                f.fail(f"covers[{i}]", f"没有这篇笔记：{n}")
            elif not images(f.root, n):
                f.fail(f"covers[{i}]", f"《{f.rows[n].get('title')}》没有导入图片，说不了封面")
    s = f.data.get("structure")
    if s:
        used.append(("structure", s.get("noteId")))
        for i, u in enumerate(s.get("units") or [], 1):
            f.source(f"structure.units[{i}]", {"noteId": s.get("noteId"), "quote": u.get("quote")})
    for i, x in enumerate(f.items("feedback"), 1):
        refs(f"feedback[{i}]", x.get("quotes"))
        if any(not r.get("commentId") for r in x.get("quotes") or []):
            f.fail(f"feedback[{i}]", "读者反馈要引用评论，带上 commentId")
    for i, x in enumerate(f.items("next"), 1):
        refs(f"next[{i}]", [x])
        if not x.get("action"):
            f.fail(f"next[{i}]", "没有写 action")
    for where, i in used:
        if ids and i in f.rows and i not in ids:
            f.fail(where, f"引用了这次范围之外的笔记：《{f.rows[i].get('title')}》")


def reader(f):
    f.need("name", "profile", "concern", "voice")
    if f.data.get("status") not in ("candidate", "active", "archived"):
        f.fail("status", "只能是 candidate、active 或 archived；新写的一律 candidate，由用户收录")
    f.refs("evidence", f.data.get("evidence"))
    if re.search(r"追问|先问|提问|询问", f.data.get("voice") or ""):
        f.note("voice", "写了提问这个动作，试读时这位会每次都提问。voice 只写语气和长短")


def panel(f):
    f.need("title", "kind", "target")
    d = f.data
    if d.get("kind") not in ("account", "note", "draft", "preview"):
        f.fail("kind", "只能是 account、note、draft 或 preview")
    target = d.get("target") or {}
    for i in [target.get("noteId")] if target.get("noteId") else target.get("noteIds") or []:
        if i not in f.rows:
            f.fail("target", f"没有这篇笔记：{i}")
    if d.get("kind") == "preview":
        for i, c in enumerate(f.items("comments"), 1):
            if not c.get("text") or not c.get("tag"):
                f.fail(f"comments[{i}]", "要有 tag 和 text")
        return f.need("comments")
    f.need("readers", "reactions")
    names = {r.get("id") for r in f.items("readers")}
    for r in names:
        if not (f.root / "readers" / f"{r}.json").is_file():
            f.note("readers", f"读者 {r} 不在读者库里")
    seen = [r.get("readerId") for r in f.items("reactions")]
    for i in sorted(names - set(seen) - set(d.get("failed") or [])):
        f.fail("reactions", f"{i} 没有结果；没读成就写进 failed，不要替他编")
    text = norm(target.get("title")) + "\n" + norm(target.get("body"))
    if d.get("kind") == "account":
        text = "\n".join(norm(f.rows[i].get("title")) + norm(f.rows[i].get("body")) for i in target.get("noteIds") or [] if i in f.rows)
    for i, r in enumerate(f.items("reactions"), 1):
        if r.get("readerId") not in names:
            f.fail(f"reactions[{i}]", f"不在本次名单里：{r.get('readerId')}")
        if r.get("action") not in ("comment", "no_comment", "skip"):
            f.fail(f"reactions[{i}]", "action 只能是 comment、no_comment 或 skip")
        if (r.get("action") == "comment") != bool((r.get("quote") or "").strip()):
            f.fail(f"reactions[{i}]", "只有 action 是 comment 才写 quote")
        if r.get("trigger") and norm(r["trigger"]) not in text:
            f.fail(f"reactions[{i}]", f"触发他的这句不在被试读的文字里：{r['trigger']}")
        if r.get("triggerImage") and r["triggerImage"] not in {p.name for n in [target.get("noteId")] if n for p in images(f.root, n)}:
            f.fail(f"reactions[{i}]", f"没有这张图：{r['triggerImage']}")
    for key in ("replies", "interview"):
        for i, r in enumerate(f.items(key), 1):
            if r.get("from") not in names | {"author"} or not r.get("text"):
                f.fail(f"{key}[{i}]", "from 要是本次读者的 id 或 author，text 不能空")
    if seen and all(r.get("action") == "comment" and "?" in (r.get("quote") or "").replace("？", "?") for r in f.items("reactions")) and len(seen) > 2:
        f.note("reactions", "所有人都在提问。真实读者多数不提问，回头看看是不是写成审稿人了")


def topic(f):
    f.need("title", "angle", "status")
    f.refs("evidence", f.data.get("evidence") or [], required=False)


def draft(f):
    f.need("title")


def suggestion(f):
    f.need("draft", "target", "why")
    d = f.data
    p = f.root / "drafts" / f"{d.get('draft')}.json"
    if not p.is_file():
        return f.fail("draft", f"没有这份稿件：{d.get('draft')}")
    if d.get("target") not in ("whole", "title", "selection", "visual"):
        f.fail("target", "只能是 whole、title、selection 或 visual")
    for i, v in enumerate(f.items("visual"), 1):
        if not v.get("page") or not v.get("show"):
            f.fail(f"visual[{i}]", "要写是第几页、放什么")
    base = json.loads(p.read_text(encoding="utf-8"))
    if d.get("target") == "selection":
        found = (base.get("body") or "").count(d.get("find") or "\0")
        if found != 1 and d.get("status", "open") == "open":
            f.fail("find", f"要替换的原句在现在的稿子里出现了 {found} 次，必须正好 1 次")
    if not (d.get("visual") if d.get("target") == "visual" else d.get("body") or d.get("title")):
        f.fail("visual" if d.get("target") == "visual" else "body", "没有写内容")
    f.refs("sources", d.get("sources") or [], required=False)
    known = " ".join([base.get("title") or "", base.get("body") or "", base.get("brief") or "", *(d.get("facts") or []),
                      *(" ".join([n.get("title") or "", n.get("body") or "", *(n.get("imageText") or {}).values(), *(c.get("text") or "" for c in n.get("comments") or [])]) for n in (f.rows.get(i) for i in {*(base.get("refs") or []), *(s.get("noteId") for s in d.get("sources") or [])}) if n)])
    fresh = sorted({x for x in re.findall(r"\d+(?:\.\d+)?%?", f"{d.get('title') or ''} {d.get('body') or ''}") if len(x) > 1 and x not in known})
    if fresh:
        f.note("body", f"这些数字在稿件、参考笔记和用户说过的话里都没有：{'、'.join(fresh)}。是用户说的就记进 facts，不是就删掉")
    said = re.findall(r"“([^”]{8,})”|「([^」]{8,})」", d.get("body") or "")   # 引号里的长句是在引别人的话，也要逐字
    for q in ("".join(x) for x in said):
        if norm(q).rstrip("。！？!?…，,") not in norm(known):
            f.note("body", f"引号里这句和出处对不上：{q}。照原文抄，或者去掉引号改成转述")


RULES = {"reports": report, "readers": reader, "panels": panel, "topics": topic, "drafts": draft, "suggestions": suggestion}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default="~/xhs-creator")
    ap.add_argument("--account")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    root = account_dir(a.vault, a.account)
    rows = notes(root)
    paths = [Path(p).expanduser().resolve() for p in a.files] or [p for k in RULES for p in sorted((root / k).glob("*.json"))]
    for p in paths:
        if p.parent.name not in RULES or p.parent.parent != root:
            sys.exit(f"NOT_IN_ACCOUNT {p}（只查 {root} 里的 {'、'.join(RULES)}）")
        f = File(p, root, rows)
        if f.data is not None:
            RULES[p.parent.name](f)
    for x in FAILS:
        print("FAIL ", x)
    for x in CHECKS:
        print("CHECK", x)
    print(f"{'FAILED' if FAILS else 'OK'} 查了 {len(paths)} 个文件，{len(FAILS)} 处必须改，{len(CHECKS)} 处请再看一眼")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
