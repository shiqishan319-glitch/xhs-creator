#!/usr/bin/env python3
"""自动留底，和找回旧版。报告、读者、试读、稿件、笔记……每个 JSON 改动之后都会留一份，图片不留。

    python3 history.py --vault <VAULT> accounts/<账号>/reports/<id>.json              # 列出旧版
    python3 history.py --vault <VAULT> accounts/<账号>/reports/<id>.json --restore 2  # 恢复第 2 条（现在这版也会先留底）

serve.py 在每次 --ensure 时、以及网页发现文件变了的时候留底，不用手动跑。写坏的 JSON 不留。每个文件最多 20 份。
"""
import argparse, json, os, re, secrets, sys, time
from pathlib import Path

KINDS = ("notes", "reports", "readers", "panels", "topics", "drafts", "suggestions")
KEEP, DRAFT_GAP = 20, 300   # 稿件一边打字一边存，隔 5 分钟才留一份，免得把早的挤掉


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{secrets.token_hex(4)}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def copies(vault, rel):
    d = vault / ".history" / rel
    return sorted((p for p in d.glob("*.json") if not p.name.startswith(".")), reverse=True) if d.is_dir() else []


def keep(vault, rel, now=None, force=False):
    """给一个文件留底。和最近一份一样、或者不是好的 JSON，就不留。"""
    try:
        data = (vault / rel).read_bytes()
        json.loads(data)
    except (OSError, ValueError):
        return False
    old, now = copies(vault, rel), now or time.time()
    if old:
        if old[0].read_bytes() == data:
            return False
        if "/drafts/" in rel and not force and now - old[0].stat().st_mtime < DRAFT_GAP:
            return False
    name = time.strftime("%Y%m%d-%H%M%S", time.localtime(now)) + f"-{int(now * 1000) % 1000:03d}.json"
    write(vault / ".history" / rel / name, data)
    for p in copies(vault, rel)[KEEP:]:
        p.unlink(missing_ok=True)
    return True


def snapshot(vault, seen=None):
    """整个数据目录留一遍。seen 记着上次看到的修改时间，没动过的文件不再读。"""
    seen = {} if seen is None else seen
    count = 0
    for account in sorted((vault / "accounts").glob("*")) if (vault / "accounts").is_dir() else []:
        for f in [account / "account.json", *(p for k in KINDS for p in (account / k).glob("*.json"))]:
            try:
                st = f.stat()
            except OSError:
                continue
            stamp = (st.st_mtime_ns, st.st_size)
            if seen.get(f) == stamp:
                continue
            rel = f.relative_to(vault).as_posix()
            count += keep(vault, rel)
            if "/drafts/" not in rel:   # 稿件可能因为间隔太短没留，下次还要再看
                seen[f] = stamp
    return count


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default="~/xhs-creator")
    ap.add_argument("file")
    ap.add_argument("--restore", type=int, metavar="N")
    a = ap.parse_args()
    vault = Path(a.vault).expanduser().resolve()
    p = Path(a.file).expanduser()
    rel = (p.resolve().relative_to(vault) if p.is_absolute() else p).as_posix()
    if not re.fullmatch(r"accounts/[A-Za-z0-9_-]+/(account|[a-z]+/[A-Za-z0-9_-]+)\.json", rel):
        sys.exit(f"BAD_PATH {rel}")
    old = copies(vault, rel)
    if not old:
        sys.exit(f"NO_HISTORY {rel}")
    if a.restore is None:
        for i, c in enumerate(old, 1):
            d = json.loads(c.read_text(encoding="utf-8"))
            s = c.name
            print(f"{i}  {s[:4]}-{s[4:6]}-{s[6:8]} {s[9:11]}:{s[11:13]}:{s[13:15]}  {c.stat().st_size} 字节  {d.get('title') or d.get('name') or ''}")
        return
    if not 1 <= a.restore <= len(old):
        sys.exit(f"NO_SUCH_COPY 只有 1 到 {len(old)}")
    data = old[a.restore - 1].read_bytes()
    keep(vault, rel, force=True)
    write(vault / rel, data)
    print(f"RESTORED {rel}")


if __name__ == "__main__":
    main()
