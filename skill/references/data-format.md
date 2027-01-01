# 数据格式（schema 1）

```
<VAULT>/
  config.json                    {"schema":1,"current":"ahe"}
  accounts/<账号>/
    account.json                 账号概况
    notes/<id>.json              一篇已发布的笔记
    media/<笔记id>/01.jpg …      图片，按页顺序
    reports/<id>.json            一份诊断报告
    readers/<id>.json            一位模拟读者
    panels/<id>.json             一次试读，或一次评论区预览
    topics/<id>.json             一个选题
    drafts/<id>.json             一份稿件（标题和正文只有用户能改）
    suggestions/<id>.json        你对稿件的一条建议
  .trash/                        删除的东西
```

- `id` 就是文件名，只用字母、数字、`-`、`_`，最长 64 个字符。新文件用「日期-短名」，如 `20260102-xiaoguo`。
- 时间写 `2026-01-02T15:04:05`。每个文件都带 `"schema": 1` 和 `"created"`。
- 谁写哪些：笔记、报告、试读由你写，网页只读；读者、选题、稿件、建议的状态，用户会在网页上改。

**引用**都长这样，`quote` 逐字截取，评论要带 `commentId`：

```json
{"noteId": "rice", "quote": "原文里的一句"}
{"noteId": "rice", "commentId": "c12", "quote": "评论里的一句"}
```

## account.json

```json
{"schema":1,"id":"ahe","name":"阿禾的小锅","followers":2360,"likesAndCollects":9120,"positioning":"用户自己写的定位","importedAt":"…"}
```

## notes/<id>.json

```json
{"schema":1,"id":"rice","title":"标题","body":"正文全文","publishedAt":"2026-01-02T15:04:05","tags":["留学"],"url":"",
 "type":"image","metrics":{"likes":563,"collects":170,"comments":22,"shares":94},"metricsAt":"…",
 "imageText":{"02.jpg":"图上的字，原样抄下"},
 "comments":[{"id":"c1","text":"评论原文","likes":3,"role":"reader"}]}
```

- `type`：`image` 或 `video`。图片按页放在 `media/<笔记id>/`，`01` 是封面；视频只有封面。
- 不知道的指标写 `null`，不要写 0。重新导入时，旧数字自动收进 `metricsHistory`。
- `role`：`author` 是作者自己的回复，`reader` 确定不是作者，`unknown` 分不清。
- 评论通常只是一部分，`metrics.comments` 才是总数。

## reports/<id>.json

```json
{"schema":1,"id":"20260102-zhenduan","created":"…","title":"最近 10 篇复盘",
 "scope":{"label":"最近 10 篇","noteIds":["…"]},
 "summary":{"text":"你主要写……","evidence":[引用]},
 "keywords":["留学决策","AI 求职"],
 "directions":[{"text":"题材：这些作品持续回答的具体问题","evidence":[引用, 引用]}],
 "strengths":[{"text":"在《……》里，你……，让读者……","evidence":[引用]}],
 "titles":[{"noteId":"…","parts":[{"text":"原标题片段","role":"点明人群"}]}],
 "expressions":[{"kind":"开头","technique":"怎么写的、起什么作用","application":"适合用在哪类内容","examples":[引用]}],
 "covers":[{"noteIds":["…","…"],"seen":"画面里有什么","effect":"让人一眼知道什么、为什么想点开"}],
 "structure":{"noteId":"…","scope":"全文","overview":"一句话说清组织关系","units":[{"label":"引入","reading":"这一段在做什么","quote":"段首原句"}]},
 "feedback":[{"theme":"想知道怎么投递","kind":"提问","quotes":[带 commentId 的引用]}],
 "next":[{"noteId":"…","quote":"原作里值得延续的一句","basis":"原作做到了什么","action":"下次写……时，可以……，让读者……"}],
 "limits":"哪些图没看到、评论只有一部分之类，一句话"}
```

`feedback.kind`：提问、困惑、认可、补充、不同意见。高低表现对照由网页按 `scope.noteIds` 自动算，不用写。

## readers/<id>.json

```json
{"schema":1,"id":"xianwendaijia","created":"…","name":"先问代价派","interests":["留学","职业发展"],
 "profile":"看到选择题先问要付出什么，说不清代价就不信","concern":"想知道选错了还能不能回头",
 "likes":"有取舍过程的真实经历","voice":"短句，直接，不客套",
 "evidence":[引用],"status":"candidate"}
```

`status`：`candidate` 候选（你新写的一律是这个）、`active` 用户已收录、`archived` 已归档。

## panels/<id>.json

试读：

```json
{"schema":1,"id":"20260102-xiaoguo","created":"…","title":"试读：一口小锅","kind":"note",
 "target":{"noteId":"…","title":"被读的标题","body":"被读的正文，原样存一份"},
 "questions":["用户想重点问的，最多 2 个，可以没有"],
 "independent":true,"sawImages":true,
 "readers":[{"id":"xianwendaijia","name":"先问代价派"}],
 "reactions":[{"readerId":"xianwendaijia","understanding":"他读到了什么","satisfied":["已经被满足的需要"],
   "concerns":["读完仍没解决、影响判断的"],"trigger":"触发他反应的原句","stance":"喜欢","action":"comment","quote":"公开说的话"}],
 "replies":[{"from":"xianwendaijia","to":"ganxiankaikou","text":"回应"}],
 "interview":[{"from":"author","to":"xianwendaijia","text":"作者的追问"},{"from":"xianwendaijia","text":"回答"}],
 "failed":[],
 "conclusion":{"summary":"一句话结论","suggestions":["具体改哪、为什么"],"keep":["值得保留的"],
   "ideas":[{"title":"选题","angle":"切口"}]}}
```

- `kind`：`note` 已发布的笔记（`target.noteId`），`draft` 稿件（`target.draftId`），`account` 整个账号（`target.noteIds`，不用 `body`）。
- `sawImages`：读者是不是连图一起读的。`trigger` 是图不是字的时候，`trigger` 留空，写 `"triggerImage":"01.jpg"`。
- `independent`：每位读者是不是在互相看不到的情况下读的。做不到就如实写 `false`。
- `stance`：喜欢、犹豫、反感、无感、不确定。`action`：`comment` 留言、`no_comment` 读完没说话、`skip` 划走。

评论区预览：`kind` 写 `preview`，不要 `readers`，改成

```json
{"occasion":"经历复盘","comments":[{"tag":"共鸣","reader":"同路人","text":"评论"}]}
```

## topics/<id>.json

```json
{"schema":1,"id":"…","created":"…","title":"标题","angle":"40–70 字，一个具体切口","why":"和已有作品的联系",
 "need":"回应了哪条评论；没有就写「作品延伸」","evidence":[引用],"ask":["起草前要用户确认的事，最多 1 条"],"status":"idea"}
```

`status`：`idea`、`doing`、`done`、`archived`。

## drafts/<id>.json

```json
{"schema":1,"id":"…","created":"…","title":"标题","body":"","brief":"用户对这篇的要求，原话",
 "refs":["参考的笔记 id"],"topicId":"","status":"writing","versions":[],"visual":[]}
```

新建稿件时 `body` 留空，正文走建议。`versions` 和 `visual` 由网页维护，不要动。

## suggestions/<id>.json

```json
{"schema":1,"id":"…","created":"…","draft":"稿件 id","target":"whole","title":"标题","body":"正文",
 "visual":[{"page":"封面","show":"拍什么、放什么","text":"图上写的字，没有就留空"}],
 "why":"60 字以内，说清这一版的取舍","facts":["用户在对话里说过、稿子用到的事实"],"sources":[引用],"status":"open"}
```

- `target`：`whole` 整篇（`title` + `body`，可以带 `visual`）；`visual` 只给配图建议（`visual`）；`title` 只换标题（`title`）；`selection` 换一小段，加 `"find": "稿子里现在的原句"`，`body` 放替换后的文字。
- `status`：`open`、`used`、`dismissed`，由用户在网页上改。
