#!/usr/bin/env python3
"""给 AI 读笔记用：先列目录，再挑几篇读全文。

    python3 notes.py --vault <VAULT>                       # 目录：每篇一行（互动、评论数、图片数）
    python3 notes.py --vault <VAULT> --sort top --limit 10
    python3 notes.py --vault <VAULT> --show <id> [<id>…]   # 全文、读者评论（已去掉作者自己的）、图片路径
"""
import argparse
from vaultio import account_dir, images, notes, score

ap = argparse.ArgumentParser()
ap.add_argument("--vault", default="~/xhs-creator")
ap.add_argument("--account")
ap.add_argument("--sort", choices=["new", "top"], default="new")
ap.add_argument("--limit", type=int, default=0)
ap.add_argument("--show", nargs="+", metavar="ID")
a = ap.parse_args()
root = account_dir(a.vault, a.account)
rows = notes(root)

if a.show:
    for i in a.show:
        n = rows.get(i)
        if not n:
            print(f"NO_NOTE {i}"); continue
        m = n.get("metrics") or {}
        print(f"=== {i} ===\n标题：{n.get('title', '')}\n发布：{(n.get('publishedAt') or '未知')[:10]}  赞 {m.get('likes', '—')} 藏 {m.get('collects', '—')} 评 {m.get('comments', '—')} 转 {m.get('shares', '—')}")
        past = [h for h in n.get("metricsHistory") or [] if (h.get("metrics") or {}).get("likes") is not None]
        if past:
            print("以前的赞：" + "，".join(f"{(h.get('at') or '更早')[:10]} {h['metrics']['likes']}" for h in past))
        if n.get("type") == "video":
            print("这是视频，只有封面和文字，没有视频内容")
        print(f"正文：\n{n.get('body') or '（没有正文）'}")
        pics = images(root, i)
        if pics:
            print(f"图片（{len(pics)} 张，第一张是封面，直接打开看）：")
            for p in pics:
                print(f"  {p}")
        for name, text in (n.get("imageText") or {}).items():
            print(f"{name} 上的字：{text}")
        readers = [c for c in n.get("comments") or [] if c.get("role") != "author" and (c.get("text") or "").strip()]
        print(f"读者评论（已导入 {len(readers)} 条，不是全部）：")
        for c in readers:
            print(f"  [{c['id']}] {c['text']}" + (f"（赞 {c['likes']}）" if c.get("likes") else ""))
        print()
else:
    items = list(rows.values())
    if a.sort == "top":
        items.sort(key=score, reverse=True)
    items = items[:a.limit] if a.limit else items
    print(f"{root.name}：共 {len(rows)} 篇，下面 {len(items)} 篇。互动 = 赞+藏+评+转")
    for n in items:
        readers = sum(1 for c in n.get("comments") or [] if c.get("role") != "author")
        print(f"{n['id']}  {(n.get('publishedAt') or '未知日期')[:10]}  互动 {score(n):>5}  正文 {len(n.get('body') or ''):>4} 字  评论 {readers:>2}  {'视频' if n.get('type') == 'video' else '图 ' + str(len(images(root, n['id'])))}  {n.get('title', '')}")
