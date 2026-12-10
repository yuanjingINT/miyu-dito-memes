#!/usr/bin/env python3
# Display name: Dito memes
# 显示名称：DITO 表情包
# Description: Find stickers in the local DITO meme library (about 1700 images with Chinese descriptions and mood tags) by mood or keyword. Returns paths and ready-to-paste embeds, and attaches the top matches so you can look at them. Use when a sticker or 表情包 would fit, or when asked to 斗图 / 来个表情.
# 描述：按情绪或关键词在本地 DITO 表情库里找表情，交回可以直接发出去的图片路径，也能把前几张附给你看。
# Timeout: 20
# Clicall: yes
# Venues: local
# Parameters:
# {
#   "type": "object",
#   "properties": {
#     "query": {"type": "string", "description": "关键词，按描述、标签、情绪、来源匹配，例如 猫、蛋糕、白眼、假笑；可留空"},
#     "emotion": {"type": "string", "description": "只看某一种情绪，例如 无语、开心、搞笑、生气、疑惑、委屈、装酷、难过"},
#     "limit": {"type": "integer", "description": "最多交回几张，1-20，默认 6"},
#     "attach": {"type": "integer", "description": "把前几张图附给你看（最多 4 张），默认 4；只要路径时写 0"},
#     "action": {"type": "string", "enum": ["search", "random", "stats"], "description": "search（默认）按条件找；random 随手来一张，尽量不和最近发过的重复；stats 看库里有哪些情绪"},
#     "format": {"type": "string", "enum": ["md", "json"], "description": "md（默认）给人看；json 给 miyu call 里的代码用"}
#   }
# }
"""DITO meme library for Miyu.

The library is a clone of https://github.com/yuanjingINT/dito-memes: memes.json
(one record per sticker: id, file, emotion, tags, desc, source, addedAt),
originals at the top level, animated WebP previews in mids/, static tiles in
thumbs/. Only reads it, except the "recently sent" list in MIYU_STATE_DIR.
"""
import json
import os
import random
import re
import shutil
import sys
from pathlib import Path

ALIASES = {
    "angry": "生气", "mad": "生气",
    "sad": "难过", "cry": "难过", "crying": "难过",
    "happy": "开心", "smile": "开心", "joy": "开心",
    "confused": "疑惑", "question": "疑惑", "confusion": "疑惑",
    "speechless": "无语", "blank": "无语", "wtf": "无语", "dumb": "无语",
    "funny": "搞笑", "lol": "搞笑", "meme": "搞笑",
    "shy": "害羞", "blush": "害羞",
    "scared": "害怕", "fear": "害怕",
    "surprised": "惊讶", "shock": "惊讶",
    "cool": "装酷", "smug": "装酷",
    "helpless": "无奈", "sigh": "无奈",
    "wronged": "委屈", "aggrieved": "委屈",
    "disdain": "鄙视", "despise": "鄙视",
    "agree": "认可", "ok": "认可",
    "cute": "可爱", "kawaii": "可爱",
    "疑问": "疑惑",
}

SYNONYMS = {
    "上班": ["打工", "加班", "摸鱼", "牛马", "工作", "打卡"],
    "打工": ["上班", "加班", "摸鱼", "牛马", "工作", "工资"],
    "累": ["疲惫", "躺平", "摆烂", "困", "累"],
    "穷": ["没钱", "工资", "吃土", "穷"],
    "学习": ["作业", "考试", "上课", "数学", "学习"],
    "游戏": ["打游戏", "王者", "原神", "游戏"],
    "睡觉": ["睡", "困", "晚安", "熬夜"],
    "吃": ["吃饭", "饿", "美食", "吃"],
    "喜欢": ["爱心", "表白", "喜欢", "爱你"],
    "猫": ["猫", "猫猫", "猫咪"],
    "狗": ["狗", "狗狗", "修狗"],
}

MAX_ATTACH = 4
RECENT_KEEP = 40


def fail(message):
    print(message)
    raise SystemExit(1)


def expand(value):
    return Path(os.path.expandvars(os.path.expanduser(str(value).strip())))


def settings():
    raw = os.environ.get("MIYU_SETTINGS_JSON")
    if not raw:
        return {}
    try:
        value = json.loads(raw)
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


def find_library():
    candidates = []
    configured = settings().get("library")
    if configured:
        candidates.append(configured)
    if os.environ.get("DITO_MEMES_DIR"):
        candidates.append(os.environ["DITO_MEMES_DIR"])
    candidates += ["~/dito-memes-site", "./dito-memes-site"]
    for candidate in candidates:
        root = expand(candidate)
        if (root / "memes.json").is_file():
            return root
    fail(
        "找不到 DITO 表情库（memes.json）。在设置 → 软件包 → DITO 表情包 里填上库的目录，"
        "或者先克隆一份：\n"
        "  git clone https://gh-proxy.org/https://github.com/yuanjingINT/dito-memes.git ~/dito-memes-site"
    )


def load_items(root):
    text = (root / "memes.json").read_text(encoding="utf-8-sig")
    items = json.loads(text)
    if not isinstance(items, list):
        fail("memes.json 格式不对：应该是一个列表。")
    return [item for item in items if isinstance(item, dict) and item.get("id")]


def mid_path(root, item):
    path = root / "mids" / (item["id"] + ".webp")
    if path.is_file():
        return path
    original = root / item.get("file", "")
    return original if original.is_file() else None


def original_path(root, item):
    path = root / item.get("file", "")
    return path if path.is_file() else None


def thumb_path(root, item):
    path = root / "thumbs" / (item["id"] + ".webp")
    return path if path.is_file() else None


def normalise_query(query):
    words = [w for w in re.split(r"[\s,，、/|]+", query.strip().lower()) if w]
    return [ALIASES.get(word, word) for word in words]


def haystack(item):
    return " ".join([
        item.get("desc", ""),
        " ".join(item.get("tags") or []),
        item.get("emotion", ""),
        item.get("source", ""),
        item.get("file", ""),
        item["id"],
    ]).lower()


def weight(word, item, emotion, desc, tags, source):
    points = 0
    if word == emotion:
        points += 8
    elif word in emotion:
        points += 2
    for tag in tags:
        if word == tag:
            points += 6
        elif word in tag:
            points += 3
    if word in desc:
        points += 3
    if word in source:
        points += 1
    if word in item["id"]:
        points += 1
    return points


def score(item, terms):
    """Each term keeps its best-matching synonym; terms add up, so a sticker
    that answers several of them ranks first without dropping the rest."""
    emotion = str(item.get("emotion", "")).lower()
    desc = str(item.get("desc", "")).lower()
    tags = [str(tag).lower() for tag in item.get("tags") or []]
    source = str(item.get("source", "")).lower()
    total = 0
    for term in terms:
        best = weight(term, item, emotion, desc, tags, source)
        for variant in SYNONYMS.get(term, []):
            best = max(best, weight(variant, item, emotion, desc, tags, source))
        total += best
    return total


def emotion_ok(item, wanted):
    if not wanted:
        return True
    wanted = wanted.strip().lower()
    emotion = str(item.get("emotion", "")).lower()
    return wanted == emotion or wanted in emotion or emotion in wanted


def choose(items, query, emotion, limit):
    terms = normalise_query(query)
    pool = [item for item in items if emotion_ok(item, emotion)]
    if terms:
        ranked = [(score(item, terms), item) for item in pool]
        ranked = [(points, item) for points, item in ranked if points]
        ranked.sort(key=lambda pair: (-pair[0], -(pair[1].get("addedAt") or 0)))
        pool = [item for _, item in ranked]
    else:
        pool = sorted(pool, key=lambda item: -(item.get("addedAt") or 0))
    return pool, len(pool), min(limit, len(pool))


def recent_state():
    state_dir = os.environ.get("MIYU_STATE_DIR")
    if not state_dir:
        return None, {"recent": []}
    path = Path(state_dir) / "recent.json"
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(state, dict) or not isinstance(state.get("recent"), list):
            raise ValueError
    except (OSError, ValueError):
        state = {"recent": []}
    return path, state


def remember(path, state, item_id):
    recent = [item_id] + [i for i in state.get("recent", []) if i != item_id]
    state["recent"] = recent[:RECENT_KEEP]
    if path is None:
        return
    try:
        path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def attach(root, items, count):
    image_dir = os.environ.get("MIYU_IMAGES_DIR")
    if not image_dir or count <= 0:
        return 0
    Path(image_dir).mkdir(parents=True, exist_ok=True)
    copied = 0
    for index, item in enumerate(items[:count], 1):
        source = mid_path(root, item)
        if source is None:
            continue
        name = "{:02d}_{}_{}.webp".format(index, item.get("emotion", "meme"), item["id"])
        try:
            shutil.copyfile(source, Path(image_dir) / name)
            copied += 1
        except OSError:
            pass
    return copied


def human_size(num):
    if num >= 1024 * 1024:
        return "{:.1f} MB".format(num / 1024 / 1024)
    return "{} KB".format(max(1, round(num / 1024)))


def as_json(root, total, matched, items, attached):
    out = {
        "dir": str(root),
        "total": total,
        "matched": matched,
        "attached": attached,
        "items": [],
    }
    for item in items:
        mid = mid_path(root, item)
        original = original_path(root, item)
        thumb = thumb_path(root, item)
        out["items"].append({
            "id": item["id"],
            "emotion": item.get("emotion"),
            "tags": item.get("tags") or [],
            "desc": item.get("desc"),
            "source": item.get("source"),
            "embed": "![]({})".format(mid) if mid else None,
            "mid": str(mid) if mid else None,
            "thumb": str(thumb) if thumb else None,
            "original": str(original) if original else None,
            "bytes": original.stat().st_size if original else None,
        })
    return out


def show_stats(root, items, fmt):
    counts = {}
    for item in items:
        emotion = item.get("emotion") or "未分类"
        counts[emotion] = counts.get(emotion, 0) + 1
    ordered = sorted(counts.items(), key=lambda pair: -pair[1])
    if fmt == "json":
        print(json.dumps({
            "dir": str(root),
            "total": len(items),
            "emotions": [{"emotion": name, "count": count} for name, count in ordered],
        }, ensure_ascii=False))
        return
    print("DITO 表情库：{} 张，{}（{}）".format(len(items), root, human_size(sum(
        p.stat().st_size for p in root.glob("*") if p.is_file() and p.suffix.lower() in
        (".jpg", ".jpeg", ".png", ".gif", ".webp")))))
    print("情绪：" + "，".join("{} {}".format(name, count) for name, count in ordered))
    print("用法：dito_meme {\"emotion\": \"无语\"} 或 {\"query\": \"猫\"}；random 随手来一张。")


def main():
    try:
        args = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        fail("参数不是 JSON。")
    if not isinstance(args, dict):
        fail("参数应该是一个 JSON 对象。")

    action = args.get("action") or "search"
    query = str(args.get("query") or "")
    emotion = str(args.get("emotion") or "")
    fmt = args.get("format") or "md"
    try:
        limit = max(1, min(int(args.get("limit", 6)), 20))
    except (TypeError, ValueError):
        limit = 6
    try:
        attach_count = max(0, min(int(args.get("attach", MAX_ATTACH)), MAX_ATTACH))
    except (TypeError, ValueError):
        attach_count = MAX_ATTACH

    root = find_library()
    items = load_items(root)

    if action == "stats":
        show_stats(root, items, fmt)
        return

    if action == "random":
        pool, matched, _ = choose(items, query, emotion, limit)
        if not pool:
            fail("没有匹配的表情。")
        if normalise_query(query):
            pool = pool[:40]  # only the good hits, not everything sharing one word
        state_path, state = recent_state()
        recent = set(state.get("recent", []))
        fresh = [item for item in pool if item["id"] not in recent]
        pick = random.choice(fresh or pool)
        chosen = [pick]
        remember(state_path, state, pick["id"])
    else:
        pool, matched, count = choose(items, query, emotion, limit)
        if not pool:
            hint = "。换个词，或者用 action=stats 看库里有哪些情绪" if (query or emotion) else ""
            fail("没有匹配的表情" + hint + "。")
        chosen = pool[:count]
        matched = matched

    attached = attach(root, chosen, attach_count)

    if fmt == "json":
        print(json.dumps(as_json(root, len(items), matched, chosen, attached), ensure_ascii=False))
        return

    title = "DITO 表情库：{} 张（{}）".format(len(items), root)
    if query or emotion:
        conditions = []
        if emotion:
            conditions.append("情绪 {}".format(emotion))
        if query:
            conditions.append("关键词 {}".format(query))
        title += "；{}，相关 {} 张，这是 {} 张".format("、".join(conditions), matched, len(chosen))
    elif action == "random":
        title += "；随手来了一张，避开最近发过的"
    else:
        title += "；这是最新入库的 {} 张".format(len(chosen))
    print(title)
    if attached:
        print("已把前 {} 张附给你看（顺序和下面一样）。".format(attached))
    print()

    for index, item in enumerate(chosen, 1):
        mid = mid_path(root, item)
        original = original_path(root, item)
        line = "{}. [{}] {}".format(index, item.get("emotion") or "未分类", item.get("desc") or item["id"])
        print(line)
        meta = " / ".join(item.get("tags") or [])
        if meta:
            print("   {}".format(meta))
        if mid:
            print("   ![]({})".format(mid))
        if original and original != mid:
            print("   原图 {}（{}）".format(original, human_size(original.stat().st_size)))
        print()

    if action == "random":
        print("这条现在已经在「最近发过」里，下次 random 会先挑别的。")


if __name__ == "__main__":
    main()
