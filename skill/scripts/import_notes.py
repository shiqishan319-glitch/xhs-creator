#!/usr/bin/env python3
"""把笔记读进数据目录。重复导入会更新指标和正文，不会清掉已有的评论和图片，也不碰报告、读者、稿件。

    python3 import_notes.py --vault <VAULT> --from <导入包文件夹或 .json> [--account ahe]
    python3 import_notes.py --vault <VAULT> --add <笔记.json> --account ahe     # AI 从截图或粘贴的文字整理出的笔记

--from 认的格式：xhs-creator-profile/v1（MediaCrawler 导出包，或同格式的创作者档案）。
--add 的格式：一篇笔记或笔记列表，字段见 references/data-format.md。
"""
import argparse, re, shutil, sys, time
from pathlib import Path
from vaultio import SAFE, load, save

PICS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


def number(v):
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return int(v) if v >= 0 else None
    m = re.fullmatch(r"\s*([\d,]+(?:\.\d+)?)\s*(万|w|W)?\+?\s*", str(v))
    return int(float(m[1].replace(",", "")) * (10000 if m[2] else 1)) if m else None


def day(v):
    if isinstance(v, (int, float)) and v > 0:
        return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(v / 1000 if v > 1e11 else v))
    return v if isinstance(v, str) else ""


def safe_id(v, fallback):
    s = re.sub(r"[^A-Za-z0-9_-]+", "-", str(v or "")).strip("-")[:64]
    return s or fallback


TOPIC = re.compile(r"#([^#\[\]\n]{1,40})\[话题\]#")


def split_topics(body):
    """正文末尾的 #话题[话题]# 挪到 tags，正文只留人写的字。"""
    return re.sub(r"[ \t]+\n", "\n", TOPIC.sub("", body or "")).strip(), TOPIC.findall(body or "")


def from_profile_note(n):
    m, who = n.get("metrics") or {}, n.get("authorHash")
    body, topics = split_topics(n.get("desc"))
    comments = []
    for i, c in enumerate(n.get("comments") or []):
        role = "unknown" if not who or not c.get("authorHash") else "author" if c["authorHash"] == who else "reader"
        comments.append({"id": safe_id(c.get("commentId"), f"c{i + 1}"), "text": c.get("content") or "",
                         "likes": number(c.get("likeCount")) or 0, "role": role})
    return {"id": safe_id(n.get("noteId"), ""), "type": "video" if n.get("type") == "video" else "image", "title": n.get("title") or "", "body": body,
            "publishedAt": day(n.get("publishedAt")), "tags": list(dict.fromkeys([*(n.get("tags") or []), *topics])), "url": (n.get("noteUrl") or "").split("?")[0],
            "metrics": {k: number(m.get(s)) for k, s in (("likes", "liked"), ("collects", "collected"), ("comments", "comments"), ("shares", "shares"))},
            "comments": comments}


def remember_metrics(old, new):
    """互动数变了，就把旧的连同日期收进 metricsHistory，以后能看出涨了多少。"""
    before, after = old.get("metrics") or {}, {**(old.get("metrics") or {}), **{a: b for a, b in (new.get("metrics") or {}).items() if b is not None}}
    if before == after or not any(v is not None for v in before.values()):
        return old.get("metricsHistory") or []
    return [*(old.get("metricsHistory") or []), {"at": old.get("metricsAt") or "", "metrics": before}]


def merge(old, new):
    """新的盖旧的；但新数据里空着的字段，保留旧值。评论按 id 合并，不会变少。"""
    out = dict(old)
    for k, v in new.items():
        if k == "metrics":
            out[k] = {**(old.get(k) or {}), **{a: b for a, b in (v or {}).items() if b is not None}}
        elif k == "comments":
            have = {c["id"]: c for c in old.get(k) or []}
            for c in v or []:
                prev = have.get(c["id"], {})
                role = prev.get("role") if c.get("role") in (None, "unknown") and prev else c.get("role")
                have[c["id"]] = {**prev, **c, "role": role or "unknown"}
            out[k] = list(have.values())
        elif v not in (None, "", [], {}):
            out[k] = v
        else:
            out.setdefault(k, v)
    return out


def store(root, note):
    if not SAFE.fullmatch(note.get("id") or ""):
        sys.exit(f"BAD_ID 笔记缺少可用的 id：{note.get('title', '')}")
    for i, c in enumerate(note.get("comments") or []):
        c.setdefault("id", f"c{i + 1}")
        c.setdefault("role", "unknown")
    f = root / "notes" / f"{note['id']}.json"
    known = f.is_file()
    note.setdefault("metricsAt", time.strftime("%Y-%m-%dT%H:%M:%S"))
    if known:
        old = load(f)
        past = remember_metrics(old, note)
        note = {**merge(old, note), **({"metricsHistory": past} if past else {})}
    else:
        note = {"schema": 1, **note}
    save(f, note)
    return known


def add_picture(root, note_id, src):
    src = Path(src)
    if src.suffix.lower() not in PICS or not src.is_file():
        return False
    d = root / "media" / note_id
    d.mkdir(parents=True, exist_ok=True)
    if any(p.stat().st_size == src.stat().st_size and p.read_bytes() == src.read_bytes() for p in d.iterdir() if p.is_file()):
        return False
    last = max((int(m[1]) for m in (re.match(r"(\d+)", p.name) for p in d.iterdir()) if m), default=0)   # 接着最大的编号，不按张数算
    shutil.copyfile(src, d / f"{last + 1:02d}{src.suffix.lower()}")
    return True


def ensure_account(vault, account, name, extra=None):
    if not SAFE.fullmatch(account or ""):
        sys.exit("BAD_ACCOUNT 账号代号只能用字母、数字、- 和 _，请用 --account 指定")
    root = vault / "accounts" / account
    for kind in ("notes", "media", "reports", "readers", "panels", "topics", "drafts", "suggestions"):
        (root / kind).mkdir(parents=True, exist_ok=True)   # 先建好，AI 写文件时不用管文件夹在不在
    f = root / "account.json"
    old = load(f) if f.is_file() else {"schema": 1, "id": account, "name": name or account, "positioning": ""}
    save(f, {**old, **{k: v for k, v in (extra or {}).items() if v not in (None, "")}, "importedAt": time.strftime("%Y-%m-%dT%H:%M:%S")})
    config = load(vault / "config.json")
    if not config.get("current"):
        save(vault / "config.json", {**config, "current": account})
    return root


def import_profile(vault, profile, base, account=None):
    if not isinstance(profile.get("notes"), list):
        sys.exit("BAD_FORMAT 没有 notes 列表，不是认识的导入包")
    who = profile.get("creator") or {}
    name = who.get("displayName") or ""
    root = ensure_account(vault, account or safe_id(name.lower(), ""), name,
                          {"followers": number(who.get("followers")), "likesAndCollects": number(who.get("likesAndCollections"))})
    new = updated = pics = 0
    captured = ((profile.get("source") or {}).get("importedAt") or "")[:19]
    for raw in profile["notes"]:
        note = from_profile_note(raw)
        if not note["id"]:
            continue
        if captured:
            note["metricsAt"] = captured
        known = store(root, note)
        new, updated = new + (not known), updated + known
        for item in [raw.get("cover") or {}, *(raw.get("images") or [])]:
            rel = item.get("relativePath") if isinstance(item, dict) else None
            p = (base / rel).resolve() if rel and base else None
            if p and base.resolve() in p.parents:
                pics += add_picture(root, note["id"], p)
    return root, new, updated, pics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default="~/xhs-creator")
    ap.add_argument("--from", dest="src")
    ap.add_argument("--add")
    ap.add_argument("--account")
    ap.add_argument("--name", default="")
    a = ap.parse_args()
    vault = Path(a.vault).expanduser().resolve()
    if not (vault / "config.json").is_file():
        sys.exit(f"NO_VAULT {vault}")
    if a.add:
        root = ensure_account(vault, a.account, a.name)
        data = load(a.add)
        rows = data if isinstance(data, list) else [data]
        known = [store(root, n) for n in rows]
        pics = sum(add_picture(root, n["id"], p) for n in rows for p in n.pop("imageFiles", []))
        for n in rows:   # imageFiles 只是导入时的来源路径，不留在数据里
            f = root / "notes" / f"{n['id']}.json"
            saved = load(f)
            if saved.pop("imageFiles", None) is not None:
                save(f, saved)
        print(f"IMPORTED {root.name} 新增 {len(known) - sum(known)} 篇，更新 {sum(known)} 篇，图片 {pics} 张")
        return
    if not a.src:
        ap.error("需要 --from 或 --add")
    src = Path(a.src).expanduser().resolve()
    if src.is_dir():
        found = [p for p in sorted(src.rglob("*.json")) if isinstance(load(p), dict) and isinstance(load(p).get("notes"), list)]
        if len(found) != 1:
            sys.exit(f"BAD_FORMAT 文件夹里应当正好有一个创作者档案 JSON，找到 {len(found)} 个")
        src = found[0]
    root, new, updated, pics = import_profile(vault, load(src), src.parent, a.account)
    print(f"IMPORTED {root.name} 新增 {new} 篇，更新 {updated} 篇，图片 {pics} 张")


if __name__ == "__main__":
    main()
