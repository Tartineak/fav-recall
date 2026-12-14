# fav-recall：干活时借鉴你的学习库

> 收藏了很多，整理成了笔记，可干活时从来想不起来翻。
> fav-recall 让 AI 助手在你开工时替你翻一遍：有真正相关的就拿出来用，并带上笔记里写的"哪里不靠谱"；没有就不打扰。

**English summary:** A Claude Code / agent skill that makes your AI assistant consult your personal Markdown learning library (e.g. an Obsidian folder of digested bookmarks) before starting real work. It surfaces at most 3 strongly related notes *together with their caveats*, borrows from them with attribution, and treats them strictly as reference — never as rules. Pure Python standard library, no vector DB, no network.

## 它和"收藏转笔记"工具有什么不同

市面上已有不少工具能把抖音、B 站、文章收藏变成笔记。fav-recall 不做这一步，它管的是**下一步：笔记写好以后，怎么在干活时真正用上。**

| | 一般的笔记 / RAG 工具 | fav-recall |
|---|---|---|
| 什么时候出现 | 你想起来去搜时 | 你开工时自动查 |
| 给什么 | 相关片段 | 最多 3 条强相关的，连同"批判看 / 未核实"提醒 |
| 收藏里的做法 | 容易被 AI 当成指令照做 | 明确只供参考，你的规则优先 |
| 私人想法 | 可能被写进对外文件 | 对外产出不带"和我的关系"等私人栏目 |
| 安装 | 常要向量数据库、API 密钥 | 一个 Python 脚本，只用标准库 |

## 效果示例

你说："帮我写 BP 里'未来方向'这一页，讲具身智能数据。"

AI 开工前先给你一个提示框：

```
📚 相关收藏（只供参考，用不用你定）
1. 《具身智能短期内不会出现技术收敛》：VLA 换个机位就失灵、世界模型缺有效数据，
   可以作为"数据是确定性机会"的论据。
   ⚠️ 笔记标注：个人观点、没给数据，部分名词转写不清，不直接引用具体名词。
2. 《大厂后训练实习 JD》：能证明后训练团队真实需要奖励数据、推理数据和评测。
   ⚠️ 一份 JD 只代表一个团队，不能说成整个行业的趋势。
```

然后照常写 BP，借鉴的地方会注明出处。

## 安装

1. 把本文件夹放进你的 skill 目录，例如 Claude Code 的 `~/.claude/skills/fav-recall/`。
2. 需要 Python 3.8 以上，不用装任何依赖。
3. 在你的 `CLAUDE.md`（或 `AGENTS.md`）里加一行，告诉 AI 学习库在哪：
   ```
   学习库：D:\我的笔记\学习库
   ```

其他支持 skill 的 AI 工具（Codex、Cursor 等）可以直接让 AI 读 `SKILL.md` 照做。

## 自己试一下检索脚本

```bash
python scripts/recall.py examples/示例学习库 定价 B2B 企业 订阅
python scripts/recall.py examples/示例学习库 --overview
```

## 笔记要什么格式

什么格式都能读。用了"一句话 / 批判看 / 和我的关系"这几栏时效果最好，见 [references/笔记格式建议.md](references/笔记格式建议.md)。

## 隐私

- 脚本只读本地文件，不联网，不改任何笔记。
- 笔记内容会进入你所用 AI 的对话上下文，和你平时把文件给 AI 看一样。

## 许可证

MIT © 2026 tartine
