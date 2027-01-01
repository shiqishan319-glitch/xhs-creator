# 小红书创作助手：开发入口

要用它，读 [skill/SKILL.md](skill/SKILL.md)。要改它，先读[设计说明](docs/设计说明.md)。

- **不调模型 API。** 需要模型的事写成提示词，由 AI 工具做。网页按钮只复制一句话。
- **提示词要短，写判断标准。** 格式放 `references/data-format.md`，能机器查的放 `check.py`。加一条之前，先想能不能删一条。
- **稿件标题和正文只有用户能改**，AI 只写建议。
- `skill/scripts/` 只用标准库，兼容 Python 3.9。网页是单文件，没有构建步骤，笔记和评论一律转义后再显示。
- **真实账号的数据在 `~/xhs-creator`，永远不进仓库。** 示例、测试、截图、提交说明都只用虚构内容，不写真人昵称和链接。改示例就改 `tools/make_sample.py` 再运行。
- 示例账号的照片是用 Codex 生成的（虚构，封面上的字是后加的），放在示例的 `media/` 里，`make_sample.py` 不会重新生成，别删。
- 配色各管一件事：红是主按钮和选中，黄是建议，蓝是依据和原话，红绿只表示互动高低。细节要到位，不要改素。

## 检查

```bash
python3 tools/test_skill.py
python3 skill/scripts/check.py --vault skill/examples/sample-vault
```

改了 `skill/` 里的东西，提交前把 `skill/VERSION` 加一，复制安装的人靠它发现更新。

改了网页，用示例副本在浏览器里走一遍，看 375、700、1280 三个宽度。推送前先问用户。
