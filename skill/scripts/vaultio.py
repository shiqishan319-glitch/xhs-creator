"""脚本共用：找到账号、读笔记、写 JSON。只用标准库。"""
import json, os, re, secrets, sys
from pathlib import Path

SAFE = re.compile(r"[A-Za-z0-9_-]{1,64}")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(3)}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def account_dir(vault, account=None):
    vault = Path(vault).expanduser().resolve()
    if not (vault / "config.json").is_file():
        sys.exit(f"NO_VAULT {vault}")
    account = account or load(vault / "config.json").get("current") or ""
    root = vault / "accounts" / account
    if not SAFE.fullmatch(account) or not (root / "account.json").is_file():
        have = sorted(p.parent.name for p in (vault / "accounts").glob("*/account.json"))
        sys.exit(f"NO_ACCOUNT {account or '(没有选中账号)'}；现有：{'、'.join(have) or '无'}")
    return root


def notes(root):
    """{noteId: note}，按发布时间从新到旧。"""
    rows = [load(p) for p in sorted((root / "notes").glob("*.json"))]
    rows.sort(key=lambda n: n.get("publishedAt") or "", reverse=True)
    return {n["id"]: n for n in rows}


def score(note):
    m = note.get("metrics") or {}
    return sum(v for v in (m.get(k) for k in ("likes", "collects", "comments", "shares")) if isinstance(v, (int, float)))


def images(root, note_id):
    d = root / "media" / note_id
    return sorted(p for p in d.iterdir() if p.is_file() and not p.name.startswith(".")) if d.is_dir() else []
