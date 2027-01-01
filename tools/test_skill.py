#!/usr/bin/env python3
"""技能的自动测试：只用标准库和虚构示例，不联网，不碰 ~/xhs-creator。   python3 tools/test_skill.py"""
import json, re, shutil, subprocess, sys, tempfile, unittest, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "skill/scripts"
sys.path.insert(0, str(SCRIPTS))
import history  # noqa: E402


def run(script, *args):
    return subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], capture_output=True, text=True)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()).resolve()
        self.vault = self.tmp / "数据 目录"   # 路径里有中文和空格也要能用
        shutil.copytree(ROOT / "skill/examples/sample-vault", self.vault)
        self.acc = self.vault / "accounts/ahe"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def edit(self, rel, fn):
        p = self.acc / rel
        d = json.loads(p.read_text(encoding="utf-8"))
        fn(d)
        p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        return run("check.py", "--vault", self.vault, p)


class Check(Base):
    def test_sample_is_clean(self):
        r = run("check.py", "--vault", self.vault)
        self.assertEqual((r.returncode, "FAIL" in r.stdout, "CHECK" in r.stdout), (0, False, False), r.stdout)

    def bad(self, rel, fn, words):
        r = self.edit(rel, fn)
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn(words, r.stdout)

    def test_quotes_must_be_verbatim(self):
        rep = "reports/20260110-sample.json"
        self.bad(rep, lambda d: d["summary"]["evidence"][0].update(quote="其实我不会做饭"), "里没有这句")

    def test_unknown_note(self):
        self.bad("reports/20260110-sample.json", lambda d: d["strengths"][0]["evidence"][0].update(noteId="nope"), "没有这篇笔记")

    def test_out_of_scope(self):
        self.bad("reports/20260110-sample.json", lambda d: d["scope"].update(noteIds=["fail", "fridge", "newyear"]), "范围之外")

    def test_author_comment_is_not_feedback(self):
        self.bad("reports/20260110-sample.json", lambda d: d["feedback"][0]["quotes"].append({"noteId": "rice", "commentId": "c3", "quote": "1:1.2"}), "作者自己的评论")

    def test_direction_needs_two_notes(self):
        self.bad("reports/20260110-sample.json", lambda d: d["directions"][0]["evidence"].pop(), "两篇不同的笔记")

    def test_title_parts_in_order(self):
        self.bad("reports/20260110-sample.json", lambda d: d["titles"][0]["parts"].reverse(), "按原标题的顺序")

    def test_panel(self):
        p = "panels/20260110-friday.json"
        self.bad(p, lambda d: d["reactions"].pop(), "没有结果")
        self.assertEqual(self.edit(p, lambda d: d.update(failed=["kanrenao"])).returncode, 0)
        self.bad(p, lambda d: d["reactions"][0].update(action="skip"), "只有 action 是 comment")

    def test_selection_must_match_current_draft(self):
        self.edit("drafts/friday.json", lambda d: d.update(body="改过了"))
        r = run("check.py", "--vault", self.vault, self.acc / "suggestions/friday-potato.json")
        self.assertIn("出现了 0 次", r.stdout)

    def test_new_numbers_are_flagged(self):
        r = self.edit("suggestions/friday-potato.json", lambda d: d.update(body="土豆煮 25 分钟再放洋葱。"))
        self.assertEqual(r.returncode, 0)
        self.assertRegex(r.stdout, r"CHECK.*25")
        r = self.edit("suggestions/friday-potato.json", lambda d: d.update(facts=["我一般煮 25 分钟"]))
        self.assertNotIn("CHECK ", r.stdout)

    def test_quoted_speech_in_a_draft_must_match_its_source(self):
        s, src = "suggestions/friday-potato.json", [{"noteId": "rice", "commentId": "c1", "quote": "水和米的比例是多少呀"}]
        r = self.edit(s, lambda d: d.update(sources=src, body="有人问我“水和米的比例是多少呀”，"))
        self.assertNotIn("CHECK ", r.stdout)
        r = self.edit(s, lambda d: d.update(body="有人问我“水和米到底要放多少才对”，"))
        self.assertIn("引号里这句和出处对不上", r.stdout)

    def test_voice_that_forces_questions_is_flagged(self):
        r = self.edit("readers/wenliang.json", lambda d: d.update(voice="先问一个具体问题"))
        self.assertEqual(r.returncode, 0)
        self.assertIn("CHECK", r.stdout)

    def test_broken_json(self):
        (self.acc / "reports/x.json").write_text("{", encoding="utf-8")
        r = run("check.py", "--vault", self.vault)
        self.assertIn("不是有效的 JSON", r.stdout)


class Import(Base):
    def package(self, notes):
        d = self.tmp / "pkg"
        (d / "covers").mkdir(parents=True, exist_ok=True)
        (d / "covers/a.jpg").write_bytes(b"\xff\xd8pic")
        (d / "profile.json").write_text(json.dumps({"schemaVersion": "xhs-creator-profile/v1", "creator": {"displayName": "Demo", "followers": "1.2万"}, "notes": notes}), encoding="utf-8")
        return d

    def test_import_then_reimport_keeps_what_you_have(self):
        n = {"noteId": "n1", "title": "标题", "desc": "正文 #留学[话题]# #a b[话题]#", "publishedAt": 1760000000000, "authorHash": "me", "metrics": {"liked": "1.5万", "collected": 3},
             "noteUrl": "https://example.com/n1?xsec_token=secret", "cover": {"relativePath": "covers/a.jpg"},
             "comments": [{"commentId": "c1", "content": "好", "likeCount": 2, "authorHash": "other"}, {"commentId": "c2", "content": "谢谢", "authorHash": "me"}]}
        self.assertIn("新增 1 篇，更新 0 篇，图片 1 张", run("import_notes.py", "--vault", self.vault, "--from", self.package([n])).stdout)
        self.assertTrue((self.vault / "accounts/demo/reports").is_dir())
        f = self.vault / "accounts/demo/notes/n1.json"
        a = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual((a["body"], a["tags"]), ("正文", ["留学", "a b"]))
        self.assertEqual((a["metrics"]["likes"], [c["role"] for c in a["comments"]], a["url"]), (15000, ["reader", "author"], "https://example.com/n1"))
        out = run("import_notes.py", "--vault", self.vault, "--from", self.package([{**n, "desc": "", "comments": [], "metrics": {"liked": 16000}}])).stdout
        self.assertIn("新增 0 篇，更新 1 篇，图片 0 张", out)
        b = json.loads(f.read_text(encoding="utf-8"))
        self.assertEqual((b["body"], len(b["comments"]), b["metrics"]["likes"], b["metrics"]["collects"]), ("正文", 2, 16000, 3))
        self.assertEqual(json.loads((self.vault / "config.json").read_text())["current"], "ahe")   # 导入不会悄悄切走当前账号

    def test_path_escape_in_package(self):
        (self.tmp / "secret.jpg").write_bytes(b"x")
        run("import_notes.py", "--vault", self.vault, "--from", self.package([{"noteId": "n2", "title": "t", "cover": {"relativePath": "../secret.jpg"}}]))
        self.assertFalse((self.vault / "accounts/demo/media/n2").exists())

    def test_add_from_screenshot(self):
        pic = self.tmp / "shot.png"
        pic.write_bytes(b"png")
        j = self.tmp / "n.json"
        j.write_text(json.dumps({"id": "shot-1", "title": "截图", "body": "", "metrics": {"likes": None}, "imageFiles": [str(pic)], "comments": [{"text": "好看"}]}), encoding="utf-8")
        self.assertIn("新增 1 篇", run("import_notes.py", "--vault", self.vault, "--add", j, "--account", "ahe").stdout)
        n = json.loads((self.acc / "notes/shot-1.json").read_text(encoding="utf-8"))
        self.assertNotIn("imageFiles", n)
        self.assertEqual((n["comments"][0]["id"], n["comments"][0]["role"]), ("c1", "unknown"))
        self.assertTrue((self.acc / "media/shot-1/01.png").is_file())


class Storage(Base):
    def add(self, **note):
        j = self.tmp / "n.json"
        j.write_text(json.dumps({"title": "", "body": "", "metrics": {}, **note}), encoding="utf-8")
        return run("import_notes.py", "--vault", self.vault, "--add", j, "--account", "ahe")

    def test_new_picture_never_replaces_an_old_one(self):
        pics = []
        for c in "abc":
            p = self.tmp / f"{c}.png"
            p.write_bytes(c.encode() * 9)
            pics.append(str(p))
        d = self.acc / "media/rice"
        for old in d.iterdir():
            old.unlink()
        (d / "01.svg").write_text("<svg/>", encoding="utf-8")
        self.add(id="rice", imageFiles=pics[:2])
        (d / "01.svg").unlink()
        self.add(id="rice", imageFiles=pics[2:])
        self.assertEqual({p.name: p.read_bytes()[:1] for p in d.iterdir()}, {"02.png": b"a", "03.png": b"b", "04.png": b"c"})

    def test_old_numbers_are_kept(self):
        self.add(id="fail", metrics={"likes": 2000})
        self.add(id="fail", metrics={"likes": 2000})   # 没变就不重复记
        self.add(id="fail", metrics={"likes": None})
        n = json.loads((self.acc / "notes/fail.json").read_text(encoding="utf-8"))
        self.assertEqual((n["metrics"]["likes"], [h["metrics"]["likes"] for h in n["metricsHistory"]], n["metrics"]["collects"]), (2000, [860], 240))

    def test_history_keeps_and_restores(self):
        rel = "accounts/ahe/reports/20260110-sample.json"
        f = self.vault / rel
        good = f.read_bytes()
        history.snapshot(self.vault)
        f.write_text("{", encoding="utf-8")                     # AI 写坏了：坏的不留
        history.snapshot(self.vault)
        self.assertEqual(len(history.copies(self.vault, rel)), 1)
        self.assertIn("RESTORED", run("history.py", "--vault", self.vault, rel, "--restore", "1").stdout)
        self.assertEqual(f.read_bytes(), good)
        for i in range(25):
            f.write_text(json.dumps({"title": str(i)}), encoding="utf-8")
            history.keep(self.vault, rel, now=2e9 + i)
        self.assertEqual(len(history.copies(self.vault, rel)), history.KEEP)
        for bad in ("../x.json", "accounts/ahe/../../x.json", "config.json"):
            self.assertNotEqual(run("history.py", "--vault", self.vault, bad).returncode, 0)

    def test_drafts_are_not_copied_on_every_keystroke(self):
        rel, seen = "accounts/ahe/drafts/friday.json", {}
        history.snapshot(self.vault, seen)
        for i in range(5):
            (self.vault / rel).write_text(json.dumps({"title": str(i)}), encoding="utf-8")
            history.snapshot(self.vault, seen)
        self.assertEqual(len(history.copies(self.vault, rel)), 1)

    def test_video_is_marked(self):
        d = self.tmp / "v.json"
        d.write_text(json.dumps({"creator": {"displayName": "V"}, "source": {"importedAt": "2026-10-01T00:00:00+00:00"}, "notes": [{"noteId": "v1", "type": "video", "title": "t", "metrics": {"liked": 1}}]}), encoding="utf-8")
        run("import_notes.py", "--vault", self.vault, "--from", d)
        n = json.loads((self.vault / "accounts/v/notes/v1.json").read_text(encoding="utf-8"))
        self.assertEqual((n["type"], n["metricsAt"]), ("video", "2026-10-01T00:00:00"))
        self.assertIn("没有视频内容", run("notes.py", "--vault", self.vault, "--account", "v", "--show", "v1").stdout)


class Pictures(Base):
    def test_covers_need_pictures(self):
        rep = "reports/20260110-sample.json"
        shutil.rmtree(self.acc / "media/rice")
        r = self.edit(rep, lambda d: None)
        self.assertIn("没有导入图片", r.stdout)

    def test_trigger_image_must_exist(self):
        p = "panels/20260110-friday.json"
        on = lambda img: self.edit(p, lambda d: (d["target"].update(noteId="rice"), d["reactions"][0].update(triggerImage=img)))  # noqa: E731
        self.assertEqual(on("01.jpg").returncode, 0)
        self.assertIn("没有这张图", on("09.jpg").stdout)

    def test_visual_suggestion(self):
        s = "suggestions/friday-visual.json"
        self.assertIn("要写是第几页", self.edit(s, lambda d: d["visual"][0].pop("show") and None).stdout)
        self.assertIn("没有写内容", self.edit(s, lambda d: d.update(visual=[])).stdout)


class Serve(Base):
    def setUp(self):
        super().setUp()
        out = run("serve.py", "--vault", self.vault, "--ensure", "--port", "9340").stdout.split()
        self.assertEqual(out[0], "STARTED")
        self.url = out[1]
        self.token = re.search(r'xhs-token" content="([^"]+)', self.call("GET", "")[1])[1]

    def tearDown(self):
        run("serve.py", "--vault", self.vault, "--stop")
        super().tearDown()

    def call(self, method, path, data=None, **headers):
        req = urllib.request.Request(self.url + path, method=method, data=None if data is None else json.dumps(data).encode(), headers=headers)
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=5) as r:
                return r.status, r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_all(self):
        self.assertTrue(run("serve.py", "--vault", self.vault, "--ensure").stdout.startswith("RUNNING"))
        b = json.loads(self.call("GET", "bundle/ahe")[1])
        self.assertEqual((len(b["notes"]), b["media"]["rice"]), (10, ["01.jpg", "02.jpg"]))
        self.assertEqual(json.loads(self.call("GET", "bundle/ahe?rev=" + b["rev"])[1])["same"], True)
        T, draft = {"X-Token": self.token}, "vault/accounts/ahe/drafts/friday.json"
        d = next(x for x in b["drafts"] if x["id"] == "friday")
        self.assertEqual(self.call("POST", "shutdown", {})[0], 403)                                     # 没有口令停不了服务
        self.assertTrue(list((self.vault / ".history/accounts/ahe/drafts/friday.json").glob("*.json")))   # 启动时已经留底
        self.assertEqual(self.call("GET", "vault/.history/accounts/ahe/drafts/friday.json")[0], 404)
        self.assertEqual(self.call("PUT", draft, d)[0], 403)                                            # 没有口令
        self.assertEqual(self.call("PUT", draft, d, **T, Origin="http://evil.example")[0], 403)         # 别的网站
        self.assertEqual(self.call("GET", "bundle/ahe", Host="evil.example")[0], 403)
        v = b["versions"]["drafts/friday.json"]
        code, out = self.call("PUT", draft, {**d, "title": "新标题"}, **T, **{"X-Base": v})
        self.assertEqual(code, 200)
        code, out = self.call("PUT", draft, {**d, "title": "旧页面"}, **T, **{"X-Base": v})              # 拿旧版本来存：不覆盖
        self.assertEqual((code, json.loads(out)["current"]["title"]), (409, "新标题"))
        for path in ("vault/accounts/ahe/notes/rice.json", "vault/accounts/ahe/reports/20260110-sample.json", "vault/accounts/ahe/panels/x.json", "vault/.token", "vault/../x.json", "vault/%2e%2e/x.json"):
            self.assertIn(self.call("PUT", path, {"a": 1}, **T)[0], (403, 404), path)
        for path in ("vault/.token", "vault/.runtime.json", "vault/%2e%2e/%2e%2e/etc/passwd", "../scripts/serve.py", "vault//etc/passwd"):
            self.assertIn(self.call("GET", path)[0], (403, 404), path)
        self.assertEqual(self.call("DELETE", draft, **T)[0], 200)
        self.assertEqual(len(list((self.vault / ".trash").glob("*friday.json"))), 1)
        self.assertEqual(self.call("DELETE", "vault/accounts/ahe/notes/rice.json", **T)[0], 404)          # 网页删不了笔记
        (self.acc / "reports/half.json").write_text("{", encoding="utf-8")                               # AI 写到一半
        self.assertEqual(json.loads(self.call("GET", "bundle/ahe")[1])["broken"], ["reports/half.json"])


if __name__ == "__main__":
    unittest.main()
