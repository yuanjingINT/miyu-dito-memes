#!/usr/bin/env python3
# Display name: Dito memes
# 显示名称：DITO 表情包
# Description: Find stickers in the local DITO meme library (about 1700 images with Chinese descriptions and mood tags) by mood, keyword, or recent conversation context; returns paths and embeds and attaches the top matches. When the library is missing it downloads it once (about 320 MB) from GitHub, through an accelerator when the machine looks like it is in mainland China. Use when a sticker or 表情包 would fit, or when asked to 斗图 / 来个表情.
# 描述：按情绪、关键词或最近对话上下文在本地 DITO 表情库里找表情，交回可以直接发出去的图片路径，也能把前几张附给你看；库里没有时第一次会自动下载（约 320 MB，国内自动走加速镜像）。
# Timeout: 900
# Clicall: yes
# Venues: local
# Parameters:
# {
#   "type": "object",
#   "properties": {
#     "query": {"type": "string", "description": "关键词，按描述、标签、情绪、来源匹配，例如 猫、蛋糕、白眼、假笑；可留空"},
#     "context": {"type": "string", "description": "最近对话原文（可多行）；action=context 时从这里抽情绪和关键词选图，优先于单独的 query/emotion"},
#     "emotion": {"type": "string", "description": "只看某一种情绪，例如 无语、开心、搞笑、生气、疑惑、委屈、装酷、难过"},
#     "limit": {"type": "integer", "description": "最多交回几张，1-20，默认 6"},
#     "attach": {"type": "integer", "description": "把前几张图附给你看（最多 4 张），默认 4；只要路径时写 0"},
#     "action": {"type": "string", "enum": ["search", "context", "random", "stats", "setup", "update"], "description": "search（默认）按条件找；context 结合最近对话上下文选图；random 随手来一张，尽量不和最近发过的重复；stats 看库里有哪些情绪；setup 下载/检查表情库（约 320 MB）；update 从 GitHub 拉取新的表情"},
#     "mirror": {"type": "string", "enum": ["auto", "proxy", "direct"], "description": "下载走哪条线路：auto（默认）按 IP 判断，国内走加速镜像；proxy 强制镜像；direct 直连"},
#     "format": {"type": "string", "enum": ["md", "json"], "description": "md（默认）给人看；json 给 miyu call 里的代码用"}
#   }
# }
"""DITO meme library for Miyu.

The library is a clone of https://github.com/yuanjingINT/dito-memes: memes.json
(one record per sticker: id, file, emotion, tags, desc, source, addedAt),
originals at the top level, animated WebP previews in mids/, static tiles in
thumbs/. Only memes.json and mids/ are needed here, so the first download is a
blobless clone plus a path checkout (about 320 MB) rather than the full 1.5 GB.

Which host it fetches from: with mirror=auto it asks a couple of geo-IP
services; mainland China goes through a GitHub accelerator (gh-proxy.org and
friends), everywhere else goes direct, and a failed route falls back to the
other. Besides the library it only writes the "recently sent" list into
MIYU_STATE_DIR.
"""
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

# Review blacklist (manual per-image review, 2026-12-13):
# flagged explicit / borderline stickers are filtered out
# so the tool never returns them. Ids are source-library ids.
BLACKLIST = {
    "079f94992e59", "0b03bb7b16b5", "0d6e567ab264", "0df63aca5527", "0eb02c3f9be5", "129f7d04d07b", "14aead86d63f", "15228141f516", "156f0949e2b4", "15b5fd443b46", "15ca1578f652", "172a7a0b6462", "1819b476805e", "1ca552db1d6a", "1daf914fa668", "1f83eaf0eef8", "20147fbdb000", "232af83acffe", "2340f55ea0c8", "23bbbf09caa1", "2515fb761b83", "270a9f34a8e9", "273180dbc01f", "29ba075c2a04", "2a3cae1b6228", "2c89e38e3584", "2f4cd7542a29", "2f4d3ab658c3", "3087b3b11605", "308bf06da3dd", "31113e35f783", "32e899f39fc7", "36df08533f4e", "3860f259f13f", "38cd9ad52816", "3958ec061415", "3a3d1383b2c0", "3b54470fb5b9", "3b8e60f818cd", "3e511eae9183", "3fa85813e789", "40e49b58ccca", "41681775a0bf", "44a244e5ee7a", "480047809552", "4a31de8a903c", "4c8d2c612bed", "4da0e635dc47", "4df175ab3237", "4e31fc84a74e", "501f661d6873", "50ea7e4cc7bb", "537acf64b566", "53a696431d70", "54f7cbd3a3bc", "578e9060910d", "583c3d7ce6c2", "59202880e554", "5ae46f0eb679", "5b392af0a897", "5c04b5da3214", "5d38c049bdb7", "5d87affcb597", "5f7ddc944581", "63fab9d40111", "644df800c5b1", "65ea177ddf38", "6617ef17efb8", "67a9de6ca3e4", "69f398ab6169", "6a43f53d05be", "6b2eb6eaecb1", "6b3e15e1d741", "6e4752c1dc25", "6f6a8b1347a8", "71ce1453e8d2", "7612f120860b", "76a33ed1612c", "77e843fdd0d7", "77f28bcaa5c6", "787ea71c176a", "78873641cc3a", "7a83b5878987", "7e0bba427ff8", "7e539af15159", "828ce41bf2d4", "835f84e60fa8", "8578f1bc0a6c", "85e151c4a84a", "86b39d5a5dcf", "86d69d1d4fb8", "8703e8e7fb66", "870b5e767583", "8944ede9ae66", "8d1b7c366f8b", "8d59ca6cb3f2", "90e63628ad64", "91a368d3aa1b", "921f5c32ae63", "9495ce715df9", "9624d1efef7d", "963100bc2a56", "96deac8ac038", "974927148de4", "97772e4decf4", "980493e6570d", "9d6c39ddc310", "9f3d5c38c988", "9fc69911bca6", "a3d965bc42a6", "a54b118ca16b", "a5e48208b0ce", "a6508dabdfff", "a7a4df66c67e", "a7abdd6def33", "a85d4e950d17", "acde93fecad9", "adc615e7b4cf", "ae56c4d9cbd1", "ae58be1e6edc", "af2a3ec9b635", "b0fcedbf6312", "b1939c541f4b", "b339113138b6", "b4a56f58cbf9", "b4a6242646df", "b4b7368cb7db", "b4cc5aba1716", "b64303f0f403", "b8a97d5f7ddc", "baaa01f0728f", "bbff88bbba16", "bcf92eeb877d", "bed5b64d629a", "bf9b0f867d17", "c00244afbf9b", "c4a046e4ab0e", "c4b4a92c9bfa", "c561069bfb44", "c809b7928a38", "c90b2486459c", "ca9ab769a740", "cb402cc25d22", "cbfe4c76f3a9", "cc67f2b98578", "cc8249e33a89", "ce0d7cb2a31b", "ce230afab9cd", "ce2f72e815bf", "ce63a8d1a8a4", "d09e425c7a84", "d1ea4551bb63", "d33838c2982a", "d469107998b2", "d5275432d412", "d5af59ad68ed", "d5dd1e415341", "d6946195ad28", "d7a87d616357", "d7cdefc36c05", "d889560d7b7d", "daac26a1df56", "dbd0e52487b0", "dd05bbaa9ed4", "dd081716b436", "de237ccdb34d", "e1ad4fbebf85", "e1bde42dc9bb", "e293e34030b7", "e52a98fc0759", "e5c23cb915bd", "e61418d39d69", "e63698997d94", "e7533edfb47b", "e76cd6f3766d", "eba33ca7cf0b", "ed1c20bcd961", "eeef0d68c544", "ef124419e0a0", "ef43902990b1", "efd1f0b830b3", "f0a6bbec2364", "f1340021d466", "f1349ba834c9", "f2133837f1fc", "f2f84cdca47d", "f30a562c2bbe", "f39c5e731902", "f3b1da0235b3", "f4be864c7ef2", "f55367a1c5d7", "f56cb63c7b08", "f68c47ee898a", "f88fb403d605", "f962482293a1", "f9ab71730f10", "ffca813d55b5", "ffdbcfb46615"
}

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


REPO = "https://github.com/yuanjingINT/dito-memes.git"
RAW_MEMES = "https://raw.githubusercontent.com/yuanjingINT/dito-memes/main/memes.json"
MIRRORS = ("https://gh-proxy.org/", "https://ghproxy.net/", "https://githubproxy.cc/")
EXPECTED_MB = 320
CLONE_TIMEOUT = 420


def http_text(url, timeout=4, limit=8192):
    request = urllib.request.Request(url, headers={"User-Agent": "miyu-dito-memes/0.1"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read(limit).decode("utf-8", "replace")


def detect_country():
    """Country of this machine's public IP, or None. Two JSON services, then a
    Chinese text one; whichever answers first wins."""
    try:
        code = json.loads(http_text("https://api.ip.sb/geoip")).get("country_code")
        if code:
            return str(code).upper()
    except Exception:
        pass
    try:
        code = json.loads(http_text("https://ipinfo.io/json")).get("country")
        if code:
            return str(code).upper()
    except Exception:
        pass
    try:
        text = http_text("https://myip.ipip.net")
        if "中国" in text:
            return "CN"
        if text.strip():
            return "OTHER"
    except Exception:
        pass
    return None


def direct_speed():
    """Bytes per second from raw.githubusercontent.com, or None if it fails."""
    try:
        request = urllib.request.Request(RAW_MEMES, headers={"User-Agent": "miyu-dito-memes/0.1"})
        started = time.monotonic()
        with urllib.request.urlopen(request, timeout=8) as response:
            data = response.read(512 * 1024)
        seconds = max(0.05, time.monotonic() - started)
        if len(data) < 1000:
            return None
        return len(data) / seconds
    except Exception:
        return None


def mirror_order(preference):
    """Routes to try: "" is direct, the rest are accelerator prefixes."""
    if preference == "proxy":
        return list(MIRRORS)
    if preference == "direct":
        return [""]
    country = detect_country()
    if country == "CN":
        return list(MIRRORS) + [""]
    speed = direct_speed()
    # Slow direct is worse than useless: 320 MB at 100 KB/s takes an hour.
    if speed is None or speed < 300_000:
        return list(MIRRORS) + [""]
    return [""] + list(MIRRORS)


def dir_bytes(path):
    total = 0
    for root, _, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def git(args, cwd=None, timeout=CLONE_TIMEOUT, watch=None):
    """Run git quietly; while it runs, watch(path) is polled for progress."""
    command = ["git", "-c", "http.lowSpeedLimit=1024", "-c", "http.lowSpeedTime=90"] + args
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GIT_ASKPASS="/bin/true", LC_ALL="C")
    started = time.monotonic()
    last = -1
    with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as errors:
        try:
            process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.DEVNULL,
                                       stderr=errors, text=True, env=env)
        except FileNotFoundError:
            return False, "git 没有安装"
        while process.poll() is None:
            if watch:
                megabytes = watch() // (5 * 1024 * 1024)
                if megabytes > last:
                    last = megabytes
                    print("miyu-progress: 已下载 {} MB / 约 {} MB".format(
                        megabytes * 5, EXPECTED_MB), file=sys.stderr, flush=True)
            if time.monotonic() - started > timeout:
                process.kill()
                process.wait()
                return False, "超时（{:d} 秒）".format(timeout)
            time.sleep(1.2)
        errors.seek(0)
        message = errors.read().strip()
    return process.returncode == 0, message[-1200:]


def download_library(target, preference):
    if target.exists() and any(target.iterdir()):
        fail("{} 不是空的，但没有 memes.json。清空它，或者在设置里换一个「表情库目录」。".format(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".part")
    last = ""
    for prefix in mirror_order(preference):
        shutil.rmtree(temporary, ignore_errors=True)
        where = "GitHub 直连" if not prefix else prefix
        print("miyu-progress: 从{}下载表情库，约 {} MB，第一次要等一会儿".format(where, EXPECTED_MB),
              file=sys.stderr, flush=True)
        url = prefix + REPO
        ok, error = git(["clone", "--quiet", "--depth", "1", "--filter=blob:none",
                         "--no-checkout", url, str(temporary)], watch=lambda: dir_bytes(temporary))
        if not ok:
            # Older git or a mirror without partial clone: plain shallow clone.
            shutil.rmtree(temporary, ignore_errors=True)
            ok, error = git(["clone", "--quiet", "--depth", "1", url, str(temporary)],
                            watch=lambda: dir_bytes(temporary))
        if ok:
            ok, error = git(["sparse-checkout", "set", "--no-cone", "memes.json", "mids"],
                            cwd=str(temporary), timeout=120,
                            watch=lambda: dir_bytes(temporary))
        if ok:
            ok, error = git(["checkout", "--quiet"], cwd=str(temporary),
                            watch=lambda: dir_bytes(temporary))
        if not ok:
            last = error or "下载失败"
            continue
        if not (temporary / "memes.json").is_file():
            last = "下载完没有 memes.json"
            continue
        shutil.move(str(temporary), str(target))
        return target
    shutil.rmtree(temporary, ignore_errors=True)
    fail("表情库没有下载成功：{}\n可以手动下载：\n"
         "  git clone --depth 1 --filter=blob:none --no-checkout {} {}\n"
         "  cd {} && git sparse-checkout set --no-cone memes.json mids && git checkout".format(
             last, REPO, target, target))


def find_library(download=True, preference="auto"):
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
    if not download or not settings().get("download", True):
        return None
    target = expand(configured or "~/dito-memes-site")
    print("miyu-progress: 还没下载过 DITO 表情库，先下到 {}".format(target),
          file=sys.stderr, flush=True)
    return download_library(target, preference)


def load_items(root):
    text = (root / "memes.json").read_text(encoding="utf-8-sig")
    items = json.loads(text)
    if not isinstance(items, list):
        fail("memes.json 格式不对：应该是一个列表。")
    return [item for item in items
            if isinstance(item, dict) and item.get("id")
            and item.get("id") not in BLACKLIST]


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



EMOTION_WORDS = {
    "生气": ["生气", "气死", "恼火", "愤怒", "火大", "气炸", "忍不了"],
    "难过": ["难过", "伤心", "哭", "崩溃", "心碎", "难受", "emo", "抑郁"],
    "委屈": ["委屈", "冤", "不公平", "被欺负", "好委屈"],
    "无语": ["无语", "离谱", "服了", "无力吐槽", "没话说", "醉了"],
    "开心": ["开心", "高兴", "太好了", "好耶", "哈哈", "成功了", "顺利"],
    "搞笑": ["搞笑", "笑死", "好笑", "乐", "整活", "哈哈哈", "梗"],
    "无奈": ["无奈", "唉", "哎", "叹气", "没办法", "算了", "随缘"],
    "疑惑": ["为什么", "咋", "怎么会", "啥意思", "不懂", "疑问", "??", "？？"],
    "惊讶": ["卧槽", "我靠", "居然", "竟然", "天啊", "震惊", "？！"],
    "装酷": ["装酷", "帅", "嚣张", "得意", "拽", "牛逼"],
    "害怕": ["怕", "害怕", "恐怖", "吓人", "慌", "紧张"],
    "害羞": ["害羞", "脸红", "不好意思", "羞", "脸热"],
    "可爱": ["可爱", "萌", "好喜欢", "太萌了"],
    "认可": ["对对对", "没错", "同意", "确实", "说得对", "可以"],
    "鄙视": ["鄙视", "瞧不起", "看不起", "切", "呵呵"],
}

CONTEXT_TOPICS = {
    "猫": ["猫", "猫猫", "猫咪", "橘猫", "猫娘"],
    "狗": ["狗", "狗狗", "修狗"],
    "猪": ["猪", "小猪", "pig"],
    "上班": ["上班", "打工", "加班", "工作", "摸鱼", "牛马"],
    "学习": ["学习", "作业", "考试", "上课", "数学题", "复习", "挂了", "挂科", "考砸"],
    "游戏": ["游戏", "打游戏", "开黑", "上分", "王者", "原神", "抽卡"],
    "睡觉": ["睡觉", "困了", "晚安", "熬夜", "起床"],
    "吃": ["吃饭", "吃货", "饿了", "晚饭", "午饭", "早饭", "美食", "蛋糕"],
    "累": ["累", "疲惫", "摆烂", "躺平"],
    "穷": ["没钱", "穷", "工资", "花钱", "贵"],
    "电脑": ["电脑", "代码", "程序", "bug", "服务器", "手机"],
    "AI": ["AI", "人工智能", "大模型", "chatgpt", "deepseek"],
    "开心": ["开心", "高兴", "好耶"],
    "喜欢": ["喜欢", "爱了", "好爱"],
}


def infer_context(text):
    """Local (no network, no model call) reading of a conversation snippet.

    Returns (emotion, terms): the strongest emotion word that appears and a
    few topic terms present in the text. Explicit query/emotion arguments
    still win in the caller; this is only the fallback when they are absent.
    """
    low = (text or "").lower()
    best_emotion, best_hits = "", 0
    for emotion, words in EMOTION_WORDS.items():
        hits = sum(low.count(word.lower()) for word in words)
        if emotion == "困惑":
            hits += low.count("困惑")
        if hits > best_hits:
            best_emotion, best_hits = emotion, hits
    if best_emotion == "疑惑" and "?" in low:
        best_hits += low.count("?")
    topics = []
    for topic, words in CONTEXT_TOPICS.items():
        if any(word.lower() in low for word in words):
            topics.append(topic)
    # a bare emotion word in the text should also count as its own topic,
    # so "开心" finds happy stickers even when no subject was named
    if best_emotion and best_emotion not in topics:
        topics.append(best_emotion)
    # fall back to plain two-char Chinese words the user typed, minus stopwords
    if not topics or (len(topics) == 1 and best_emotion and topics[0] == best_emotion):
        stop = {"我", "你", "他", "她", "这个", "那个", "就是", "然后", "因为", "所以", "但是", "真的", "今天", "什么", "怎么", "可以", "没有", "我们"}
        for token in re.findall(r"[\u4e00-\u9fff]{3,4}", text or ""):
            for piece in (token, token[:2]):
                if piece not in stop and len(piece) >= 2:
                    topics.append(piece)
                    break
            if len(topics) >= 4:
                break
    return best_emotion, topics[:4]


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
    print("用法：dito_meme {\"emotion\": \"无语\"}、{\"query\": \"猫\"}，或 {\"action\": \"context\", \"context\": \"最近对话原文\"} 结合上下文选图；random 随手来一张。")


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
    context = str(args.get("context") or "")
    fmt = args.get("format") or "md"
    mirror = args.get("mirror") or settings().get("mirror") or "auto"
    try:
        limit = max(1, min(int(args.get("limit", 6)), 20))
    except (TypeError, ValueError):
        limit = 6
    try:
        attach_count = max(0, min(int(args.get("attach", MAX_ATTACH)), MAX_ATTACH))
    except (TypeError, ValueError):
        attach_count = MAX_ATTACH

    root = find_library(download=action in ("search", "context", "random", "setup", "update"),
                        preference=mirror)
    if root is None:
        fail("还没有 DITO 表情库。运行 dito_meme {\"action\": \"setup\"} 下载（约 320 MB），"
             "或者在设置 → 软件包 → DITO 表情包 里填一个已有的库目录。")
    items = load_items(root)

    if action == "setup":
        size = sum((root / "mids" / (item["id"] + ".webp")).stat().st_size
                   for item in items
                   if (root / "mids" / (item["id"] + ".webp")).is_file())
        print("DITO 表情库已就绪：{} 张，{}（{}，动图预览 {}）".format(
            len(items), root, human_size(size), human_size(size)))
        return

    if action == "update":
        if not (root / ".git").exists():
            fail("{} 不是 git 仓库，没法从 GitHub 更新；可以删掉它再用 action=setup 重新下载。".format(root))
        print("miyu-progress: 正在从 GitHub 拉取新的表情…", file=sys.stderr, flush=True)
        ok, error = git(["pull", "--quiet", "--ff-only"], cwd=str(root),
                        watch=lambda: dir_bytes(root))
        if not ok:
            fail("更新失败：{}\n稍后再试，或者删掉 {} 重新 setup。".format(error, root))
        items = load_items(root)
        print("已更新：{} 张（{}）".format(len(items), root))
        return

    if action == "stats":
        show_stats(root, items, fmt)
        return

    # Context mode: read the recent conversation locally (emotion + topics)
    # when the caller did not give an explicit query/emotion. An explicit
    # query/emotion always wins over anything inferred from the context.
    context_note = ""
    if action == "context":
        if not context.strip():
            fail("action=context 需要 context 参数：把最近几句对话原文贴进来。")
        inferred_emotion, inferred_terms = infer_context(context)
        if not emotion and inferred_emotion:
            emotion = inferred_emotion
        if not query and inferred_terms:
            query = " ".join(inferred_terms)
        bits = []
        if inferred_emotion:
            bits.append("情绪 {}".format(inferred_emotion))
        if inferred_terms:
            bits.append("话题 {}".format("、".join(inferred_terms)))
        context_note = "结合上下文判断：" + ("，".join(bits) if bits else "没抽到明确情绪/话题，按最近入库排序") + "。"
        action = "search"  # fall through to the normal ranked search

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
            hint = "。换个词、贴一段 context，或用 action=stats 看库里有哪些情绪" if (query or emotion) else ""
            fail("没有匹配的表情" + hint + "。")
        chosen = pool[:count]
        matched = matched

    attached = attach(root, chosen, attach_count)

    if fmt == "json":
        print(json.dumps(as_json(root, len(items), matched, chosen, attached), ensure_ascii=False))
        return

    title = "DITO 表情库：{} 张（{}）".format(len(items), root)
    if context_note:
        title += "；" + context_note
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
