# 在你的 AI 工具里用

任何能读写本机文件、运行命令的 AI 工具都行。需要 Python 3.9 以上，不需要 API 密钥，不需要安装依赖。

直接说一句就能开始：

> 读 <这个文件夹>/SKILL.md，打开小红书创作助手。

想以后随口一说就能用，把 `skill` 文件夹链接到工具的技能目录：

| 工具 | 技能目录 |
|---|---|
| Claude Code | `~/.claude/skills/xhs-creator` |
| Codex | `~/.agents/skills/xhs-creator` |
| 其他 | 看工具的技能设置 |

```bash
ln -s "/path/to/skill" ~/.claude/skills/xhs-creator
```

程序在技能目录，数据在 `~/xhs-creator`，互不影响。换工具时指给它同一个数据目录就能接着用。
