---
description: Send a DITO sticker that fits a mood, topic, or the recent conversation
argument-hint: "[情绪、关键词或留空读上下文，例如 无语、猫，或直接不写]"
metadata:
  summary_zh: 按情绪、话题或最近上下文发一张表情
---

从 DITO 表情库里挑一张符合「$ARGUMENTS」的表情发出去。只发图，最多配一句话。没写情绪/话题就用 `action: "context"`，把最近 1-3 句对话原文放进 `context`，让工具结合上下文读情绪和话题再选图。
