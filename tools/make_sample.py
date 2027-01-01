#!/usr/bin/env python3
"""生成 skill/examples/sample-vault：一个完全虚构的账号，走完整条流程。改示例就改这里，再运行一次。"""
import json, shutil
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "skill/examples/sample-vault"
ACC = OUT / "accounts/ahe"


def put(rel, data):
    p = ACC / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"schema": 1, **({"id": p.stem} if p.stem != "account" else {}), **data}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def note(i, title, body, date, metrics, comments):
    put(f"notes/{i}.json", {"type": "image", "title": title, "body": body, "publishedAt": date, "tags": ["一人食", "租房做饭"], "url": "",
        "metrics": dict(zip(("likes", "collects", "comments", "shares"), metrics)), **({"imageText": TEXT[i]} if i in TEXT else {}),
        "comments": [{"id": f"c{k}", "text": t, "likes": l, "role": r} for k, (t, l, r) in enumerate(comments, 1)]})


TEXT = {"rice": {"01.jpg": "下班二十分钟"}, "fail": {"01.jpg": "这周翻车 ×3"}, "five": {"01.jpg": "最后只留这五样"}, "noodle": {"01.jpg": "方便面加料排名"}, "egg": {"01.jpg": "6 分钟　8 分钟　10 分钟"}}
for sub in ("notes", "reports", "readers", "panels", "topics", "drafts", "suggestions"):   # media/ 里的照片是用 AI 生成的虚构照片，不能重新算出来，留着别删
    shutil.rmtree(ACC / sub, ignore_errors=True)
ACC.mkdir(parents=True, exist_ok=True)
(OUT / "config.json").write_text('{"schema": 1, "current": "ahe"}\n', encoding="utf-8")
put("account.json", {"id": "ahe", "name": "阿禾的小锅（虚构示例）", "followers": 2360, "likesAndCollects": 11860, "positioning": "租房党的一人食，一口锅能做完", "importedAt": "2026-01-10T10:00:00"})

note("egg", "水煮蛋我煮坏过十几个，现在只看时间", "冷水下锅，水开开始算。\n\n六分钟，黄会流出来。八分钟，软的，但是不流。十分钟，能带去公司，不会弄脏包。\n\n煮完马上过凉水。我以前嫌麻烦不过，壳能剥掉半个蛋。",
     "2025-10-19T18:40:00", (450, 620, 31, 88), [("壳能剥掉半个蛋哈哈哈", 27, "reader"), ("冰箱拿出来直接煮吗", 13, "reader"), ("八分钟党来了", 4, "reader")])
note("congee", "感冒那天，我只煮了一锅白粥", "米放少了，煮成了米汤。\n\n也没力气重来，就着半块腐乳喝完了。\n\n睡了一觉，醒来锅还在灶上，没人洗。有点难过，也有点好笑。",
     "2025-10-26T22:15:00", (280, 51, 26, 9), [("快点好起来", 6, "reader"), ("最后一句懂的", 9, "reader")])
note("five", "搬了三次家，厨房最后只留下这五样", "第一次搬家，我有一个装不下的纸箱，全是厨房的。\n\n第三次只剩五样：一口小锅，一把刀，一块砧板，一把木铲，一只碗。\n\n空气炸锅送人了。不是不好用，是我一个人，洗它的时间比吃的时间长。\n\n碗只留一只，是因为有两只我就会攒着不洗。",
     "2025-11-09T20:30:00", (760, 890, 41, 167), [("有两只就会攒着不洗，被说中了", 38, "reader"), ("刀是什么刀呀", 7, "reader"), ("砧板怎么才不发霉", 5, "reader")])
note("market", "晚上八点的菜市场，什么都在打折", "下班去菜市场，其实是捡漏。\n\n八点以后，青菜三块钱一大把，豆腐半价。摊主想收摊，我想省钱，我们都很着急。\n\n缺点是没得挑。昨天只剩莲藕，我就吃了莲藕。",
     "2025-11-16T21:10:00", (530, 260, 29, 58), [("我们都很着急哈哈", 24, "reader"), ("我家这边七点就收了", 6, "reader")])
note("noodle", "方便面里加什么，我排了个顺序", "排第一的是鸡蛋，不用争。关火前三十秒打进去，筷子别动，黄还是流的。\n\n第二是隔夜的青菜，反正不吃明天也要扔。\n\n第三是芝士片。我承认是为了拍照才买的，但是真的会把汤变稠。\n\n火腿肠我放在最后，它只是让我觉得这顿不算凑合。",
     "2025-11-23T19:50:00", (980, 610, 74, 133), [("火腿肠排最后我不同意", 52, "reader"), ("隔夜青菜那条太真实了", 18, "reader"), ("三十秒蛋能熟吗", 9, "reader")])
note("rice", "一口小锅，下班二十分钟吃上热饭", "先说结论：不是我会做饭，是我懒得洗第二个锅。\n\n米提前泡上，肉切片用生抽抓一下。水开下米，肉铺在上面，盖盖子，二十分钟。这二十分钟我一般去洗澡。\n\n我试过把青菜一起放，会黄。后来改成关火再放，闷两分钟刚好。\n\n如果你今天也很累，就别想着荤素搭配了，先吃上热的。",
     "2025-12-02T20:10:00", (1240, 980, 46, 210), [("水和米的比例是多少呀", 12, "reader"), ("锅是多大的，一个人够吗", 8, "reader"), ("1:1.2，我用的18厘米", 20, "author"), ("最后一句看哭了", 31, "reader"), ("马克", 0, "reader")])
note("bento", "带饭第一周，我只做对了一件事", "那件事是：前一天晚上多做一份，不是早上起来做。\n\n周二我试过早起，切菜切到迟到。\n\n微波炉热过的青菜会变黄，所以盒子里我只放耐热的：土豆、胡萝卜、肉。\n\n同事问我是不是在减肥。不是，是楼下涨价了。",
     "2025-12-08T20:00:00", (690, 540, 37, 102), [("是楼下涨价了，笑死", 41, "reader"), ("饭热了会不会硬", 11, "reader"), ("切菜切到迟到，是我", 8, "reader")])
note("fail", "这周翻车三次，记一下为什么", "周一，豆腐碎成渣。因为我没等它定型就去翻。\n\n周三，番茄炒蛋一股腥味。蛋下早了，油还没热。\n\n周五最离谱，把糖当成盐。这个没有为什么。\n\n写下来不是想教谁，是我发现自己每次翻车都怪菜谱，其实多半是没等。",
     "2025-12-14T21:30:00", (860, 240, 58, 96), [("糖当盐哈哈哈哈哈", 44, "reader"), ("没等这两个字说到我了", 19, "reader"), ("豆腐可以先用盐水泡一下", 6, "reader")])
note("fridge", "合租冰箱只有一层归我，我是这么放的", "一层能放下五天的菜，前提是别按菜放，按哪天吃放。\n\n最左边是明天的，切好了，直接下锅。最右边是周五的，都是不怕放的：土豆、洋葱、鸡蛋。\n\n叶子菜只买两天的。我以前买一大把，最后都是扔。",
     "2025-12-22T19:05:00", (640, 720, 33, 150), [("按哪天吃放，学到了", 15, "reader"), ("室友偷吃怎么办", 22, "reader"), ("肉放哪", 3, "reader")])
note("newyear", "一个人的跨年饭", "没做什么特别的，煮了一锅白菜豆腐。\n\n窗外有人放烟花，锅里咕嘟咕嘟的，我觉得挺好。",
     "2026-01-01T00:20:00", (310, 42, 21, 12), [("新年快乐", 5, "reader"), ("挺好的", 2, "reader")])

TEN = ["newyear", "fridge", "fail", "bento", "rice", "noodle", "market", "five", "congee", "egg"]
put("reports/20260110-sample.json", {"created": "2026-01-10T10:20:00", "title": "最近 10 篇复盘（示例）", "scope": {"label": "最近 10 篇", "noteIds": TEN},
    "summary": {"text": "你主要写一个人租房怎么吃饭：省事的办法，和做饭时的小失败。你习惯先说自己怎么偷懒、怎么出错，再给办法，读者不用觉得自己做得差，就能照着试。",
                "evidence": [{"noteId": "rice", "quote": "不是我会做饭，是我懒得洗第二个锅"}, {"noteId": "five", "quote": "有两只我就会攒着不洗"}, {"noteId": "fail", "quote": "写下来不是想教谁"}]},
    "keywords": ["一口锅", "合租厨房", "翻车记录", "懒人标准"],
    "directions": [{"text": "租房做饭：条件有限时，怎么用最少的步骤吃上热饭", "evidence": [{"noteId": "rice", "quote": "这二十分钟我一般去洗澡"}, {"noteId": "bento", "quote": "前一天晚上多做一份"}]},
                   {"text": "一个人的厨房：东西怎么放、怎么留，才不会越攒越乱", "evidence": [{"noteId": "fridge", "quote": "一层能放下五天的菜"}, {"noteId": "five", "quote": "第三次只剩五样"}]}],
    "strengths": [{"text": "在《合租冰箱只有一层归我，我是这么放的》里，你把收纳换成「哪天吃」这一个标准，读者听一遍就能用。适合继续写别的合租难题。", "evidence": [{"noteId": "fridge", "quote": "别按菜放，按哪天吃放"}]},
                  {"text": "在《一口小锅，下班二十分钟吃上热饭》里，你把试错的经过留下来了，读者知道青菜为什么要后放，而不是只记一条规则。", "evidence": [{"noteId": "rice", "quote": "我试过把青菜一起放，会黄。后来改成关火再放，闷两分钟刚好。"}]},
                  {"text": "在《搬了三次家，厨房最后只留下这五样》里，留下什么的理由都是你自己的毛病，不是「好物」。读者认出来的是习惯，所以会在评论里认领。", "evidence": [{"noteId": "five", "quote": "碗只留一只，是因为有两只我就会攒着不洗。"}, {"noteId": "five", "commentId": "c1", "quote": "有两只就会攒着不洗，被说中了"}]}],
    "titles": [{"noteId": "rice", "parts": [{"text": "一口小锅", "role": "条件有多简单"}, {"text": "下班二十分钟", "role": "什么时候、要多久"}, {"text": "吃上热饭", "role": "得到什么"}]}],
    "expressions": [{"kind": "句式", "technique": "先否认一个好听的理由，再说真实的那个，语气一下就松了", "application": "开头，或者怕写得像教程的时候", "examples": [{"noteId": "rice", "quote": "不是我会做饭，是我懒得洗第二个锅"}, {"noteId": "bento", "quote": "不是，是楼下涨价了。"}]}],
    "covers": [{"noteIds": ["rice", "noodle", "fail"], "seen": "从上往下拍，一口锅占了大半个画面，台面上的油渍也没擦", "effect": "一眼知道今天煮了什么、煮成什么样。没收拾过的台面和你的文字是一个语气，读者更容易信。"},
               {"noteIds": ["newyear", "congee"], "seen": "光线偏暗，锅只占一小块，周围空着", "effect": "先看到的是心情，不是吃的。这两篇互动最低，不过它们写的就是心情，不一定要改。想让更多人停下来，可以试试把锅拍近一点。"}],
    "structure": {"noteId": "fail", "scope": "全文", "overview": "三次翻车并列，最后才说出共同的原因", "units": [{"label": "两次有原因的", "reading": "每次都是现象加一句原因", "quote": "周一，豆腐碎成渣"}, {"label": "一次没原因的", "reading": "用一句玩笑打断前面的节奏", "quote": "这个没有为什么"}, {"label": "落点", "reading": "从三件小事收到「没等」上", "quote": "其实多半是没等"}]},
    "feedback": [{"theme": "想知道具体的量和时间", "kind": "提问", "quotes": [{"noteId": "rice", "commentId": "c1", "quote": "水和米的比例是多少呀"}, {"noteId": "noodle", "commentId": "c3", "quote": "三十秒蛋能熟吗"}]},
                 {"theme": "在你的毛病里认出自己", "kind": "认可", "quotes": [{"noteId": "fail", "commentId": "c2", "quote": "没等这两个字说到我了"}, {"noteId": "bento", "commentId": "c3", "quote": "切菜切到迟到，是我"}]}],
    "next": [{"noteId": "rice", "quote": "水开下米，肉铺在上面，盖盖子，二十分钟", "basis": "步骤已经短到能一口气看完", "action": "下次写一锅饭时，可以在步骤里直接带上锅的尺寸和水米比例，让读者不用去评论区问。"}],
    "limits": "示例数据，全部虚构，照片由 AI 生成。"})

R = {"wenliang": ("先问用量派", "看到做法先找克数和锅的大小，找不到就先收藏不动手", "想知道照着做会不会出错", "写清楚量和时间的步骤", "客气，爱用语气词", "active", {"noteId": "rice", "commentId": "c1", "quote": "水和米的比例是多少呀"}),
     "leiguo": ("下班瘫倒派", "累的时候只看最后能不能吃上，步骤超过三步就划走", "想知道今晚能不能真的做到", "承认自己懒的人", "很短，常常只发两三个字", "active", {"noteId": "rice", "commentId": "c4", "quote": "最后一句看哭了"}),
     "kanrenao": ("爱看翻车派", "不做饭，但喜欢看别人做饭出错，好笑就点赞", "想轻松一下，顺便觉得自己没那么糟", "自嘲和意外", "爱用哈哈哈，会接梗", "active", {"noteId": "fail", "commentId": "c1", "quote": "糖当盐哈哈哈哈哈"}),
     "heshifu": ("合租磨合派", "每个办法都会先想室友在不在、台面够不够", "想知道和别人共用厨房时行不行", "考虑到别人的安排", "直接，爱举自己家的情况", "candidate", {"noteId": "fridge", "commentId": "c2", "quote": "室友偷吃怎么办"})}
for i, (name, profile, concern, likes, voice, status, ev) in R.items():
    put(f"readers/{i}.json", {"created": "2026-01-10T10:40:00", "name": name, "interests": ["一人食", "租房生活"], "profile": profile, "concern": concern, "likes": likes, "voice": voice, "evidence": [ev], "status": status})

put("topics/leftover.json", {"created": "2026-01-10T11:10:00", "title": "周五晚上，把剩下的都扔进一口锅", "angle": "从只剩土豆、洋葱和鸡蛋的那一天写起，说清哪些能一起煮、哪些要后放，接上冰箱那篇的最后一格。", "why": "冰箱那篇只写了怎么放，还没写周五怎么吃", "need": "作品延伸", "evidence": [{"noteId": "fridge", "quote": "最右边是周五的，都是不怕放的：土豆、洋葱、鸡蛋"}], "ask": ["周五你一般真的会煮成一锅吗"], "status": "idea"})
BODY = "周五的冰箱只剩三样：土豆、洋葱、鸡蛋。\n\n我以前这天一定点外卖。后来发现它们刚好能煮成一锅。\n\n土豆先下，它最慢。洋葱等土豆边角变软再放，不然就化没了。鸡蛋最后，关火再打进去。\n\n味道说不上惊艳，但是碗是热的，锅只有一个。"
put("drafts/friday.json", {"created": "2026-01-10T11:20:00", "title": "周五晚上，把剩下的都扔进一口锅", "body": BODY, "brief": "接着冰箱那篇写周五怎么吃，别写成菜谱", "refs": ["fridge", "rice"], "topicId": "leftover", "status": "writing", "versions": []})
put("panels/20260110-friday.json", {"created": "2026-01-10T11:40:00", "title": "试读：周五晚上，把剩下的都扔进一口锅", "kind": "draft", "target": {"draftId": "friday", "title": "周五晚上，把剩下的都扔进一口锅", "body": BODY}, "questions": [], "independent": True,
    "readers": [{"id": i, "name": R[i][0]} for i in ("wenliang", "leiguo", "kanrenao")],
    "reactions": [{"readerId": "wenliang", "understanding": "剩菜按软硬先后下锅，一锅煮完", "satisfied": ["先后顺序和原因很清楚"], "concerns": ["不知道土豆要煮多久才算边角变软"], "trigger": "洋葱等土豆边角变软再放", "stance": "犹豫", "action": "comment", "quote": "土豆大概要煮几分钟呀，我每次都煮不透"},
                  {"readerId": "leiguo", "understanding": "周五不用点外卖，三样东西一口锅", "satisfied": ["步骤少", "没有让我去买东西"], "concerns": [], "trigger": "但是碗是热的，锅只有一个", "stance": "喜欢", "action": "comment", "quote": "今晚就它了"},
                  {"readerId": "kanrenao", "understanding": "一篇正经的剩菜做法", "satisfied": [], "concerns": [], "trigger": "", "stance": "无感", "action": "no_comment", "quote": ""}],
    "replies": [], "interview": [{"from": "author", "to": "kanrenao", "text": "什么样的你会停下来看？"}, {"from": "kanrenao", "text": "你哪次煮砸了？写那次。"}], "failed": [],
    "conclusion": {"summary": "累的人已经被说服了，最后一句很有用。卡住的地方只有一处：土豆要煮到什么程度。", "suggestions": ["「边角变软」后面补一个你自己的判断办法，比如筷子能不能扎进去。先问用量派因为这里不敢动手。", "想让爱看翻车派停下来，可以写一次真的煮砸的经历。没有就不用加。"], "keep": ["先后顺序后面都跟着原因", "结尾只说碗是热的，没有拔高"], "ideas": [{"title": "点外卖的那些周五，我后来算了一笔", "angle": "把外卖和一锅剩菜放在一起比，只比那天晚上的心情"}]}})
put("suggestions/friday-potato.json", {"created": "2026-01-10T11:50:00", "draft": "friday", "target": "selection", "find": "洋葱等土豆边角变软再放，不然就化没了。", "body": "洋葱等土豆能用筷子扎进去再放，不然就化没了。", "why": "先问用量派不知道「边角变软」是多软，换成一个动手就能判断的办法。你平时不是这么试的话就别用。", "facts": [], "sources": [], "status": "open"})
put("suggestions/friday-visual.json", {"created": "2026-01-10T11:45:00", "draft": "friday", "target": "visual", "visual": [{"page": "封面", "show": "从上往下拍刚煮好的那一锅，土豆、洋葱、鸡蛋都看得见，台面不用收拾", "text": "最后三样"}, {"page": "第 2 页", "show": "冰箱最右边那个角落，冰箱那篇的第 2 张可以接着用", "text": ""}, {"page": "第 3 页", "show": "三样东西按下锅的先后排成一排", "text": "土豆 → 洋葱 → 鸡蛋"}], "why": "照着你互动高的那几张封面：俯拍，一口锅占大半个画面。封面要你煮的时候顺手拍一张。", "facts": [], "sources": [], "status": "open"})
print("OK", OUT)
