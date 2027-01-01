#!/usr/bin/env python3
"""小红书创作助手的本地小服务：只在网页和数据目录之间搬文件，不含产品逻辑，不调用任何模型。
结构沿用「经历库」的 serve.py。产品逻辑在网页和 AI 工具里（见 SKILL.md）。

    python3 serve.py --vault ~/xhs-creator --ensure    # AI 用这条：已在运行打印 RUNNING <地址>，否则后台启动并打印 STARTED <地址>
    python3 serve.py --vault ~/xhs-creator --restart   # 更新代码后重启
    python3 serve.py --vault ~/xhs-creator --stop      # 停止

  GET    /                       app/index.html（带写入口令）
  GET    /vault/<path>           数据目录里的文件；文件夹返回列表
  GET    /bundle/<账号>          这个账号的全部 JSON，一次取回；?rev=<上次的 rev> 没变化时只返回 {"same":true}
  PUT    /vault/<path>.json      写 JSON（只限网页该写的几类；X-Base 对不上当前版本时返回 409，不覆盖）
  DELETE /vault/<path>.json      移到 .trash/，不真删
  POST   /shutdown               停止服务（--stop 和 --restart 用）
只监听 127.0.0.1，检查 Host；写入需要 X-Token。只用标准库，Python 3.9 以上。
"""
import argparse, hashlib, json, mimetypes, os, re, secrets, signal, socket, subprocess, sys, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock, Thread
from urllib.parse import parse_qs, unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import history  # noqa: E402

SIGNATURE = "X-Xhs-Creator"
KINDS = ("notes", "reports", "readers", "panels", "topics", "drafts", "suggestions")
SAFE = r"[A-Za-z0-9_-]{1,64}"
# 网页能写的：当前账号、账号定位、读者收录、选题、稿件、建议的采用状态。笔记、报告、试读由 AI 写，网页只读。
WRITABLE = re.compile(rf"config\.json|accounts/{SAFE}/account\.json|accounts/{SAFE}/(readers|topics|drafts|suggestions)/{SAFE}\.json")
DELETABLE = re.compile(rf"accounts/{SAFE}/(reports|readers|panels|topics|drafts|suggestions)/{SAFE}\.json")
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "connect-src 'self'; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'self'")
MAX_BODY = 4 * 1024 * 1024
LOCK, SEEN = Lock(), {}   # SEEN：留底时记住每个文件的修改时间


def args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default=os.environ.get("XHS_CREATOR_VAULT", "~/xhs-creator"))
    ap.add_argument("--port", type=int, default=None, help="优先端口（默认沿用上次，否则 8790）")
    ap.add_argument("--ensure", action="store_true")
    ap.add_argument("--restart", action="store_true")
    ap.add_argument("--stop", action="store_true")
    return ap.parse_args()


def read_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{secrets.token_hex(3)}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def version(path):
    try:
        return hashlib.sha1(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return ""


def running_url(vault):
    """只有我们自己的服务、而且开着同一个数据目录，才算在运行。"""
    url = (read_json(vault / ".runtime.json") or {}).get("url")
    if not url:
        return None
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(url + "health", timeout=2) as r:
            return url if r.headers.get(SIGNATURE) and json.loads(r.read())["vault"] == str(vault) else None
    except Exception:
        return None


def ours(pid):
    try:
        out = subprocess.run(["ps", "-p", str(int(pid)), "-o", "command="], capture_output=True, text=True).stdout
        return "serve.py" in out
    except (OSError, ValueError, TypeError):
        return False


def stop(vault):
    url = running_url(vault)
    if not url:
        return False
    try:   # 让服务自己退出：Mac、Linux、Windows 都一样
        req = urllib.request.Request(url + "shutdown", method="POST", headers={"X-Token": stable_token(vault)})
        urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3).read()
    except Exception:   # 1.0 的服务还不认识 /shutdown
        pid = (read_json(vault / ".runtime.json") or {}).get("pid")
        if ours(pid):
            os.kill(int(pid), signal.SIGTERM)
    for _ in range(25):
        time.sleep(0.2)
        if not running_url(vault):
            return True
    return False


def free_port(start):
    for port in range(start, start + 50):
        with socket.socket() as c:
            c.settimeout(0.3)
            if c.connect_ex(("127.0.0.1", port)) == 0:
                continue
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    sys.exit(f"NO_FREE_PORT {start}-{start + 49}")


def stable_token(vault):
    """重启后沿用同一个口令，已经打开的网页可以继续保存。"""
    f = vault / ".token"
    try:
        t = f.read_text().strip()
        if len(t) >= 16:
            return t
    except OSError:
        pass
    t = secrets.token_urlsafe(16)
    f.write_text(t)
    f.chmod(0o600)
    return t


def bundle(vault, account, known=""):
    root = vault / "accounts" / account
    files = [root / "account.json"]
    for kind in KINDS:
        files += sorted((root / kind).glob("*.json")) if (root / kind).is_dir() else []
    stamp = []
    for f in files:
        try:
            st = f.stat()
            stamp.append(f"{f.relative_to(root)}:{st.st_mtime_ns}:{st.st_size}")
        except OSError:
            pass
    rev = hashlib.sha1("|".join(stamp).encode()).hexdigest()[:16]
    if rev == known:
        return {"same": True, "rev": rev}
    with LOCK:
        history.snapshot(vault, SEEN)
    out = {"rev": rev, "account": read_json(root / "account.json", {}), "versions": {}, "broken": []}
    for kind in KINDS:
        out[kind] = []
    for f in files[1:]:
        data = read_json(f)
        rel = f"{f.parent.name}/{f.name}"
        if not isinstance(data, dict):   # AI 写到一半或写坏了：告诉网页，不让整页白屏
            out["broken"].append(rel)
            continue
        out[f.parent.name].append({**data, "id": f.stem})
        out["versions"][rel] = version(f)
    media = root / "media"
    out["media"] = {d.name: sorted(p.name for p in d.iterdir() if p.is_file() and not p.name.startswith("."))
                    for d in sorted(media.iterdir()) if d.is_dir()} if media.is_dir() else {}
    return out


def make_handler(vault, app, token, hosts):
    class Handler(BaseHTTPRequestHandler):
        def send(self, code, body=b"", ctype="application/json; charset=utf-8", headers=()):
            if not isinstance(body, bytes):
                body = json.dumps(body, ensure_ascii=False).encode("utf-8")
            try:
                self.send_response(code)
                for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"),
                             ("X-Content-Type-Options", "nosniff"), (SIGNATURE, "1"), *headers):
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def guard(self, write=False):
            if self.headers.get("Host") not in hosts:
                self.send(403, {"error": "bad host"}); return False
            if write and (self.headers.get("X-Token") != token
                          or self.headers.get("Origin") not in (None, *(f"http://{h}" for h in hosts))):
                self.send(403, {"error": "bad token"}); return False
            return True

        def target(self):
            """/vault/<rel> → 数据目录里的真实路径；想跳出去、想看点开头的文件，一律 None。"""
            rel = unquote(urlsplit(self.path).path)[len("/vault/"):].rstrip("/")
            if any(p.startswith(".") or p == "" for p in rel.split("/") if rel) or "\\" in rel or "\0" in rel:
                return None, rel
            p = (vault / rel).resolve()
            return (p if p == vault or vault in p.parents else None), rel

        def do_GET(self):
            if not self.guard():
                return
            parts = urlsplit(self.path)
            if parts.path == "/health":
                return self.send(200, {"vault": str(vault)})
            if parts.path.startswith("/bundle/"):
                account = unquote(parts.path[len("/bundle/"):])
                if not re.fullmatch(SAFE, account) or not (vault / "accounts" / account).is_dir():
                    return self.send(404, {"error": "no such account"})
                return self.send(200, bundle(vault, account, (parse_qs(parts.query).get("rev") or [""])[0]))
            if parts.path.startswith("/vault/"):
                p, _ = self.target()
                if p and p.is_dir():
                    return self.send(200, [{"name": c.name, "dir": c.is_dir()} for c in sorted(p.iterdir()) if not c.name.startswith(".")])
                if p and p.is_file():
                    return self.send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream",
                                     (("Content-Security-Policy", "default-src 'none'; img-src 'self'"),))
                return self.send(404, {"error": "not found"})
            f = (app / (parts.path.lstrip("/") or "index.html")).resolve()
            if app not in f.parents or not f.is_file():
                return self.send(404, {"error": "not found"})
            body = f.read_bytes()
            if f.name == "index.html":
                body = body.replace(b"</head>", f'<meta name="xhs-token" content="{token}"></head>'.encode(), 1)
            self.send(200, body, mimetypes.guess_type(f.name)[0] or "application/octet-stream",
                      (("Content-Security-Policy", CSP),) if f.suffix == ".html" else ())

        def do_PUT(self):
            if not self.guard(write=True):
                return
            p, rel = self.target()
            if not p or not WRITABLE.fullmatch(rel):
                return self.send(403, {"error": "not writable"})
            try:
                size = int(self.headers.get("Content-Length") or 0)
                if not 0 < size <= MAX_BODY:
                    return self.send(400, {"error": "invalid size"})
                data = json.loads(self.rfile.read(size))
                if not isinstance(data, dict):
                    raise ValueError
            except ValueError:
                return self.send(400, {"error": "body must be a JSON object"})
            with LOCK:
                base = self.headers.get("X-Base")
                if base is not None and base != version(p):
                    return self.send(409, {"error": "changed", "current": read_json(p), "version": version(p)})
                write_json(p, data)
                return self.send(200, {"ok": True, "version": version(p)})

        def do_POST(self):
            if not self.guard(write=True):
                return
            if urlsplit(self.path).path != "/shutdown":
                return self.send(404, {"error": "not found"})
            self.send(200, {"ok": True})
            Thread(target=self.server.shutdown, daemon=True).start()

        def do_DELETE(self):
            if not self.guard(write=True):
                return
            p, rel = self.target()
            if not p or not DELETABLE.fullmatch(rel) or not p.is_file():
                return self.send(404, {"error": "not found"})
            trash = vault / ".trash"
            trash.mkdir(exist_ok=True)
            os.replace(p, trash / f"{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}-{p.parent.name}-{p.name}")
            self.send(200, {"ok": True})

        def log_message(self, *a):
            pass
    return Handler


def main():
    a = args()
    vault, app = Path(a.vault).expanduser().resolve(), Path(__file__).resolve().parent.parent / "app"
    if a.stop:
        print("STOPPED" if stop(vault) else "NOT_RUNNING")
        return
    if not (vault / "config.json").is_file():
        sys.exit(f"NO_VAULT {vault}（先按 recipes/01-启动.md 新建）")
    if a.restart:
        stop(vault)
    if a.ensure or a.restart:
        history.snapshot(vault)   # AI 每次动手前都会跑 --ensure，正好把改之前的样子留下来
        url = running_url(vault)
        if url:
            print("RUNNING", url)
            return
        with open(vault / ".serve.log", "ab") as log:
            cmd = [sys.executable, os.path.abspath(__file__), "--vault", str(vault)] + (["--port", str(a.port)] if a.port else [])
            detach = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000208}
            subprocess.Popen(cmd, stdout=log, stderr=log, stdin=subprocess.DEVNULL, close_fds=True, **detach)
        for _ in range(100):
            time.sleep(0.2)
            url = running_url(vault)
            if url:
                print("STARTED", url)
                return
        sys.exit(f"FAILED 看日志：{vault / '.serve.log'}")
    port = free_port(a.port or (read_json(vault / ".runtime.json") or {}).get("port") or 8790)
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(vault, app.resolve(), stable_token(vault), hosts))
    write_json(vault / ".runtime.json", {"url": f"http://127.0.0.1:{port}/", "port": port, "pid": os.getpid()})
    print(f"http://127.0.0.1:{port}/  数据目录：{vault}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
