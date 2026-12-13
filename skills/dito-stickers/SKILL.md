---
name: dito-stickers
description: "Pick a sticker from the local DITO meme library and send it in the reply. Use when the user asks for a 表情包 / 表情 / meme / 斗图, or when a short chat reply would land better with one; also when they say 来个表情、整点表情、发张图. Not for serious or work contexts."
metadata:
  display_name: DITO stickers
  summary: Choose and send a DITO meme
  display_name_zh: DITO 表情包
  summary_zh: 挑一张 DITO 表情发出去
---

# Sending a DITO sticker

The library lives on this machine (default `~/dito-memes-site`): 1682 stickers, each with an emotion, tags, a one-line description and a source group. The `dito_meme` tool searches it and hands back image paths plus ready-made embeds.

## What to do

1. Turn the mood into a search. Prefer `emotion` (无语、开心、搞笑、无奈、难过、委屈、疑惑、惊讶、装酷、生气、认可、鄙视、害怕、害羞、可爱), add `query` for the subject (猫、猫猫、狗、蛋糕、上班、游戏…). If the user gave no mood, read the last message and pick one.
2. **Context first when the mood is implicit.** When the user did not name an emotion/subject but the last turn(s) carry the feeling (e.g. 他们说「真的无语」「笑死了」「我太难了」), call with `action: "context"` and paste the last 1-3 turns verbatim into `context`. The tool reads the emotion and topics locally (no extra model call) and ranks by them; an explicit `emotion`/`query` you pass still wins over the inferred ones.
3. Call `dito_meme` with `limit` 6 and `attach` 4. Look at the attached images, and pick the one that actually fits the moment — not the first one, and not one whose text contradicts the conversation.
4. Send it on its own line at the end of the reply, using the embed line the tool printed:
   `![](/home/yuanjing/dito-memes-site/mids/xxxx.webp)`
   Absolute paths are fine and do not depend on the workspace.
5. If the tool attached nothing (`attached: 0`, or no images in the directory), the session cannot show images: say so briefly instead of printing a raw path.

## Rules

- One sticker per reply. Two is noise.
- Keep the text short when a sticker is the point: a few words, or nothing at all.
- Do not repeat the last few stickers; `action: "random"` already avoids them, and for search you can glance at the previous turns.
- Read the sticker before sending it: some carry Chinese captions or in-jokes. Skip ones that are slurs, ads, gore or otherwise off for the moment — search again instead.
- Skip stickers in serious contexts (errors, money, health, apologies that need words).
- The tool is local-only (`Venues: local`), so it is unavailable in QQ/Telegram chats; there, just say you cannot send an image here.
- If the library is missing, `dito_meme` downloads it by itself on the first call (about 320 MB, once; the human sees progress). Just tell the user it is downloading the stickers the first time. If that fails, the output carries the manual `git clone` commands — pass them on. `action: "setup"` retries or checks the library, `action: "update"` pulls new stickers.

## Useful calls

```text
dito_meme {"emotion": "无语", "query": "猫", "limit": 6, "attach": 4}
dito_meme {"action": "context", "context": "用户：真的无语了，不想上班；助手：先发个表情缓缓", "limit": 6, "attach": 4}
dito_meme {"action": "random"}
dito_meme {"action": "stats"}          # what emotions exist, how many of each
dito_meme {"action": "setup"}          # download the library if needed
dito_meme {"action": "update"}         # pull new stickers
dito_meme {"query": "上班", "format": "json"}   # for scripts via miyu call
```
