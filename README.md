# DITO 表情包

给 Miyu 的一件脚本工具 `dito_meme` 和一个技能 `dito-stickers`：在本地 DITO 表情库里按情绪、关键词找表情，把候选图附给模型看，挑中以后直接在回复里用 `![](…)` 发出去。

表情库是本机 `~/dito-memes-site`（[yuanjingINT/dito-memes](https://github.com/yuanjingINT/dito-memes)）：1682 张，`memes.json` 里每条有情绪、标签、一句描述、来源群。原图、`mids/`（压缩过的动图 WebP，用来发）、`thumbs/`（缩略图）都在库里，这个包只读它，不复制、不修改。

## 装法

从仓库装（目录名要保持 `dito-memes`，包的编号就是它）：

```sh
git clone https://github.com/yuanjingINT/miyu-dito-memes.git dito-memes
miyu pkg info    ./dito-memes    # 先看一眼会加哪些脚本
miyu pkg install ./dito-memes
```

直连 GitHub 慢的时候，在地址前加 `https://gh-proxy.org/`。

或者装打好的包文件（在 [Releases](https://github.com/yuanjingINT/miyu-dito-memes/releases) 里下 `.miyu`）：

```sh
miyu pkg install ./dito-memes-0.1.0.miyu
```

表情库本身是另一个仓库，1.5 GB，要单独克隆：

```sh
git clone https://gh-proxy.org/https://github.com/yuanjingINT/dito-memes.git ~/dito-memes-site
```

库不在默认位置时，在「设置 → 软件包 → DITO 表情包 → 表情库目录」里改。

## 用起来

- 直接说：「来个无语的表情」「找张猫的表情包」「发个上班的表情」。
- 斜杠命令：`/meme 无语`、`/meme 猫 生气`。
- 自己调工具：

```text
dito_meme {"emotion": "无语", "query": "猫", "limit": 6, "attach": 4}
dito_meme {"action": "random"}     # 随手一张，避开最近发过的
dito_meme {"action": "stats"}      # 有哪些情绪、各多少张
```

参数：`query` 关键词（描述、标签、情绪、来源都匹配，支持 angry/无语 这种英文别名）、`emotion` 情绪、`limit` 1–20、`attach` 附几张给模型看（最多 4，写 0 只要路径）、`action` = `search`（默认）/`random`/`stats`、`format` = `md`/`json`。带 `Clicall: yes`，所以也能在 `miyu call dito_meme --emotion 无语` 这种脚本里批量用。

## 发的图是哪一张

回复里发的是 `mids/<id>.webp`：最长边不超过 800 像素，动图保留动画（原始 GIF 里的帧都在），一般在 100 KB 上下，比原图（有的 6 MB）轻得多。想看原图就用结果里的「原图」路径。

## 范围

- 只在 `local` 会话（终端、网页、桌面语音）里出现：群里、QQ 私聊里发不了这种内嵌图片。
- 工具只读表情库；唯一会写的是 `MIYU_STATE_DIR` 里的 `recent.json`，记「最近发过的」，给 `random` 去重。
- 这个包只带脚本、技能、命令模板，没有常驻程序，不用批准任何能力。
