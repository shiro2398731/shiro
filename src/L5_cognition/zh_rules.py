"""Internal Chinese number/date normalization rules (self-contained, no LLM/encoder)."""
from __future__ import annotations

import re

DIGITS = {"零": 0, "〇": 0, "一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9}
UNITS = {"十": 10, "百": 100, "千": 1000}
BIG = {"万": 10000, "亿": 100000000}


def cn_to_int(s: str) -> int:
    s = s.strip().replace(" ", "")
    if not s:
        raise ValueError("empty")
    if all(ch in DIGITS for ch in s):  # digit-by-digit years like 二〇二六
        return int("".join(str(DIGITS[ch]) for ch in s))
    total = section = number = 0
    for ch in s:
        if ch in DIGITS:
            number = DIGITS[ch]
        elif ch in UNITS:
            if number == 0:
                number = 1
            section += number * UNITS[ch]
            number = 0
        elif ch in BIG:
            section = (section + number) * BIG[ch]
            total += section
            section = 0
            number = 0
        else:
            raise ValueError(f"bad numeral: {s}")
    return total + section + number


DATE_RE = re.compile(r"([零〇一二两三四五六七八九十]{4})年([零〇一二两三四五六七八九十]{1,3})月([零〇一二两三四五六七八九十]{1,3})日")


def normalize_date(text: str) -> str | None:
    m = DATE_RE.search(text)
    if not m:
        return None
    y, mo, d = (cn_to_int(x) for x in m.groups())
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    return f"{y:04d}-{mo:02d}-{d:02d}"


def normalize_number(text: str) -> int | None:
    try:
        return cn_to_int(text)
    except ValueError:
        return None


NEGATIONS = ("不", "没", "未", "别", "无", "勿", "莫")


def relative_date(text: str, base):
    """Resolve common relative dates; base is datetime.date; return ISO or None."""
    import datetime
    t = text.strip()
    fixed = {"今天": 0, "明天": 1, "昨天": -1, "后天": 2, "前天": -2, "大后天": 3}
    if t in fixed:
        d = base + datetime.timedelta(days=fixed[t])
        return d.isoformat()
    m = re.fullmatch(r"(本周|这周|下周|上周)([一二三四五六日天])", t)
    if m:
        offset = {"上周": -1, "本周": 0, "这周": 0, "下周": 1}[m.group(1)]
        wd = "一二三四五六日".index(m.group(2).replace("天", "日"))
        monday = base - datetime.timedelta(days=base.weekday()) + datetime.timedelta(weeks=offset)
        return (monday + datetime.timedelta(days=wd)).isoformat()
    m = re.fullmatch(r"([零〇一二两三四五六七八九十百]+)天(后|前)", t)
    if m:
        n = cn_to_int(m.group(1))
        if m.group(2) == "前":
            n = -n
        return (base + datetime.timedelta(days=n)).isoformat()
    return None


def negation_count(text: str) -> int:
    return sum(str(text).count(n) for n in NEGATIONS)


def date_diff_days(start: str, end: str) -> int | None:
    """Absolute day difference between two ISO dates; None on bad input."""
    import datetime
    try:
        a = datetime.date.fromisoformat(start)
        b = datetime.date.fromisoformat(end)
    except (ValueError, TypeError):
        return None
    return abs((b - a).days)


def arithmetic_cn(text: str) -> int | None:
    """Parse simple '中文数 加/减/乘/除以 中文数 等于几' expressions."""
    t = str(text).strip().rstrip("？?。")
    t = t.replace("等于几", "").replace("等于多少", "")
    for op_ch, fn in (("除以", lambda a, b: a // b if b and a % b == 0 else None),
                      ("加", lambda a, b: a + b), ("减", lambda a, b: a - b),
                      ("乘", lambda a, b: a * b)):
        if op_ch in t:
            left, right = t.split(op_ch, 1)
            try:
                return fn(cn_to_int(left), cn_to_int(right))
            except ValueError:
                return None
    return None


def compare_taller(text: str):
    """Return ('A'/'B'/'same', relation) for simple Chinese comparison templates."""
    t = str(text).strip().rstrip("。")
    for pat, rel in (
        (r"(.+?)比(.+?)矮", "B_taller"),
        (r"(.+?)不如(.+?)高", "B_taller"),
        (r"(.+?)没有(.+?)高", "B_taller"),
        (r"(.+?)比(.+?)高", "A_taller"),
        (r"(.+?)和(.+?)一样高", "same"),
    ):
        m = re.fullmatch(pat, t)
        if m:
            a, b = m.group(1), m.group(2)
            if rel == "A_taller":
                return (a, rel)
            if rel == "B_taller":
                return (b, rel)
            return ("same", rel)
    return None


MEASURE_WORDS = {
    "人": "个", "书": "本", "笔": "支", "纸": "张", "桌子": "张", "椅子": "把", "伞": "把",
    "钥匙": "把", "刀": "把", "车": "辆", "马": "匹", "牛": "头", "羊": "只", "猫": "只",
    "狗": "只", "鸟": "只", "鱼": "条", "蛇": "条", "龙": "条", "河": "条", "路": "条",
    "街": "条", "裤子": "条", "裙子": "条", "围巾": "条", "面包": "个", "苹果": "个",
    "西瓜": "个", "鸡蛋": "个", "杯子": "个", "碗": "个", "盘子": "个", "瓶子": "个",
    "包": "个", "手机": "部", "电视": "台", "电脑": "台", "机器": "台", "钢琴": "架",
    "飞机": "架", "船": "艘", "房子": "栋", "楼": "栋", "房间": "间", "教室": "间",
    "学校": "所", "医院": "家", "公司": "家", "商店": "家", "饭店": "家", "树": "棵",
    "花": "朵", "草": "根", "绳子": "根", "棍子": "根", "香蕉": "根", "枕头": "个",
    "被子": "床", "衣服": "件", "衬衫": "件", "大衣": "件", "鞋": "双", "袜子": "双",
    "手套": "双", "眼镜": "副", "耳机": "副", "画": "幅", "字": "个", "歌": "首",
    "诗": "首", "文章": "篇", "日记": "篇", "票": "张", "照片": "张", "床": "张",
    "沙发": "张", "扇子": "把", "剪刀": "把", "锁": "把", "碟": "个", "筷子": "双",
    "勺子": "把", "叉子": "把", "蜡烛": "根", "牙": "颗", "星星": "颗", "石头": "块",
    "糖": "块", "蛋糕": "块", "肉": "块", "饼干": "块", "玻璃": "块", "毛巾": "条",
    "地毯": "块", "墙": "面", "镜子": "面", "旗": "面", "鼓": "面", "门": "扇",
    "窗": "扇", "报纸": "份", "礼物": "份", "合同": "份", "试卷": "份", "地图": "幅",
}


def measure_word(noun: str) -> str | None:
    return MEASURE_WORDS.get(str(noun))


def tallest_from_chain(text: str):
    """Rule transitive closure for 'A比B高，B比C高，谁最高？'."""
    t = str(text).strip().rstrip("？?").strip()
    t = t.split("谁最高")[0].strip("，,。 ")
    edges = set()
    for clause in re.split(r"[，,。;；]", t):
        m = re.fullmatch(r"(.+?)比(.+?)高", clause.strip())
        if m:
            edges.add((m.group(1), m.group(2)))
    names = sorted({x for e in edges for x in e})
    if not names:
        return None
    taller = {a: {b for aa, b in edges if aa == a} for a in names}
    # nodes taller than a candidate: reachability over reverse edges
    def above(x):
        seen = set()
        frontier = {x}
        while frontier:
            frontier = {a for a, bs in taller.items() if bs & frontier and a not in seen}
            seen |= frontier
        return seen
    best = [a for a in names if not above(a)]
    return best[0] if len(best) == 1 else None


ANTONYM_PAIRS = [
    ("大", "小"), ("多", "少"), ("高", "矮"), ("长", "短"), ("快", "慢"),
    ("早", "晚"), ("新", "旧"), ("好", "坏"), ("对", "错"), ("真", "假"),
    ("冷", "热"), ("黑", "白"), ("前", "后"), ("左", "右"), ("上", "下"),
    ("里", "外"), ("远", "近"), ("轻", "重"), ("粗", "细"), ("厚", "薄"),
    ("宽", "窄"), ("深", "浅"), ("硬", "软"), ("干", "湿"), ("亮", "暗"),
    ("开", "关"), ("进", "出"), ("买", "卖"), ("借", "还"), ("赢", "输"),
    ("生", "死"), ("来", "去"), ("收", "放"), ("起", "落"), ("加", "减"),
    ("升", "降"), ("问", "答"), ("哭", "笑"), ("忙", "闲"), ("动", "静"),
    ("美", "丑"), ("香", "臭"), ("咸", "淡"), ("甜", "苦"), ("难", "易"),
    ("紧", "松"), ("胖", "瘦"), ("虚", "实"), ("正", "反"), ("强", "弱"),
]
ANTONYMS = {a: b for a, b in ANTONYM_PAIRS}
ANTONYMS.update({b: a for a, b in ANTONYM_PAIRS})


def antonym(word: str) -> str | None:
    return ANTONYMS.get(str(word))


SYNONYM_PAIRS = [
    ("高兴", "开心"), ("快乐", "愉快"), ("美丽", "漂亮"), ("聪明", "机灵"), ("努力", "勤奋"),
    ("认真", "仔细"), ("安静", "宁静"), ("快速", "迅速"), ("立刻", "马上"), ("忽然", "突然"),
    ("希望", "盼望"), ("知道", "晓得"), ("喜欢", "喜爱"), ("讨厌", "厌恶"), ("帮助", "帮忙"),
    ("寻找", "寻觅"), ("观看", "观赏"), ("阅读", "阅览"), ("说话", "讲话"), ("询问", "打听"),
    ("回答", "答复"), ("赞叹", "赞美"), ("鼓励", "勉励"), ("害怕", "恐惧"), ("愤怒", "恼怒"),
    ("悲伤", "伤心"), ("疲倦", "疲惫"), ("惊讶", "惊奇"), ("温暖", "暖和"), ("寒冷", "严寒"),
    ("宽广", "宽阔"), ("狭窄", "窄小"), ("巨大", "庞大"), ("微小", "细小"), ("明亮", "光亮"),
    ("黑暗", "昏暗"), ("干净", "整洁"), ("肮脏", "污浊"), ("结实", "坚固"), ("柔软", "柔嫩"),
    ("珍贵", "宝贵"), ("普通", "平常"), ("特别", "特殊"), ("容易", "简单"), ("困难", "艰难"),
    ("开始", "起初"), ("结束", "完毕"), ("保护", "爱护"), ("尊敬", "敬重"), ("思念", "想念"),
]
SYNONYMS = {a: b for a, b in SYNONYM_PAIRS}
SYNONYMS.update({b: a for a, b in SYNONYM_PAIRS})


def synonym(word: str) -> str | None:
    return SYNONYMS.get(str(word))


def sentence_type(text: str) -> str:
    """Surface sentence-type heuristic: statement/question/exclamation/imperative."""
    t = str(text).strip()
    if any(t.rstrip("。！!？? ").endswith(x) for x in ("吗", "呢", "么")) or "？" in t or "?" in t:
        return "question"
    if t.rstrip("。！!？? ").startswith(("请", "别", "不要", "千万")) or any(x in t for x in ("请", "别", "不要")):
        return "imperative"
    if "！" in t or "!" in t or any(x in t for x in ("多么", "真美", "太棒", "好极了", "啊")):
        return "exclamation"
    return "statement"


DISCOURSE_MARKERS = {
    "cause": ("因为", "所以", "由于", "因此"),
    "condition": ("如果", "假如", "只要", "只有"),
    "contrast": ("但是", "可是", "然而", "不过"),
    "concession": ("虽然", "尽管", "即使"),
    "sequence": ("首先", "然后", "最后", "接着"),
}


def discourse_type(text: str) -> str | None:
    t = str(text)
    for kind, words in DISCOURSE_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None


WEEKDAYS_CN = ("一", "二", "三", "四", "五", "六", "日")


def weekday_cn(iso_date: str) -> str | None:
    import datetime
    try:
        return WEEKDAYS_CN[datetime.date.fromisoformat(str(iso_date)).weekday()]
    except (ValueError, TypeError):
        return None


CLOCK_RE = re.compile(r"(上午|早上|下午|晚上|中午|凌晨)?([零〇一二两三四五六七八九十]{1,3})点(半|一刻|三刻|(?:[零〇一二两三四五六七八九十]{1,3}分)?)")


def clock_cn(text: str) -> str | None:
    m = CLOCK_RE.search(str(text))
    if not m:
        return None
    period, htxt, mnt = m.group(1) or "", m.group(2), m.group(3)
    try:
        h = cn_to_int(htxt)
    except ValueError:
        return None
    if period in ("下午", "晚上") and h < 12:
        h += 12
    if period == "中午" and h < 12:
        h += 12
    if period == "凌晨" and h == 12:
        h = 0
    if mnt == "半":
        minute = 30
    elif mnt == "一刻":
        minute = 15
    elif mnt == "三刻":
        minute = 45
    elif mnt.endswith("分"):
        try:
            minute = cn_to_int(mnt[:-1])
        except ValueError:
            return None
    else:
        minute = 0
    if not (0 <= h <= 23 and 0 <= minute <= 59):
        return None
    return f"{h:02d}:{minute:02d}"


def clock_diff_minutes(start_text: str, end_text: str) -> int | None:
    a, b = clock_cn(start_text), clock_cn(end_text)
    if a is None or b is None:
        return None
    ah, am = map(int, a.split(":")); bh, bm = map(int, b.split(":"))
    diff = (bh * 60 + bm) - (ah * 60 + am)
    if diff < 0:
        diff += 24 * 60
    return diff


def split_sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[。！？!?；;])|\n+", str(text))
    return [x.strip() for x in parts if x and x.strip()]


def compare_numbers_cn(text: str):
    """Return (bigger, smaller) for 'A和B哪个大' / 'A比B大/小吗' with Chinese numerals."""
    t = str(text).strip().rstrip("？?。")
    m = re.fullmatch(r"(.+?)和(.+?)哪个(更)?大", t)
    if m:
        try:
            a, b = cn_to_int(m.group(1)), cn_to_int(m.group(2))
        except ValueError:
            return None
        return ("first", "second") if a > b else (("second", "first") if b > a else ("same", "same"))
    m = re.fullmatch(r"(.+?)比(.+?)(大|小)吗", t)
    if m:
        try:
            a, b = cn_to_int(m.group(1)), cn_to_int(m.group(2))
        except ValueError:
            return None
        return (a > b) if m.group(3) == "大" else (a < b)
    return None


UNIT_FACTORS = {
    ("千米", "米"): 1000, ("米", "厘米"): 100, ("米", "毫米"): 1000,
    ("厘米", "毫米"): 10, ("千克", "克"): 1000, ("吨", "千克"): 1000,
    ("小时", "分钟"): 60, ("分钟", "秒"): 60, ("小时", "秒"): 3600,
}


def convert_unit_cn(text: str):
    t = str(text).strip().rstrip("？?。")
    for (src, dst), factor in sorted(UNIT_FACTORS.items(), key=lambda kv: -len(kv[0][0])):
        marker = f"{src}等于多少{dst}"
        if t.endswith(marker):
            num = t[:-len(marker)]
            try:
                return cn_to_int(num) * factor
            except ValueError:
                return None
    return None


def char_jaccard(a: str, b: str) -> float:
    sa = set(str(a)); sb = set(str(b))
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


INTENT_MARKERS = {
    "greeting": ("你好", "您好", "早上好", "嗨", "哈喽", "晚上好"),
    "thanks": ("谢谢", "感谢", "多谢", "感激"),
    "apology": ("对不起", "抱歉", "不好意思", "见谅"),
    "farewell": ("再见", "拜拜", "回头见", "告辞"),
    "request": ("请", "帮我", "能不能", "可以帮我", "麻烦你"),
}


def dialogue_intent_rule(text: str) -> str | None:
    t = str(text)
    for kind, words in INTENT_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None


SLOT_DATE = re.compile(r"\d{4}-\d{1,2}-\d{1,2}")
SLOT_AMOUNT = re.compile(r"\d+(?:\.\d+)?(?:元|块)")
SLOT_PERCENT = re.compile(r"\d+(?:\.\d+)?%")


def extract_slots(text: str) -> dict:
    t = str(text)
    return {"dates": SLOT_DATE.findall(t), "amounts": SLOT_AMOUNT.findall(t),
            "percents": SLOT_PERCENT.findall(t)}


def discount_cn(text: str):
    t = str(text).strip().rstrip("？?。")
    m = re.fullmatch(r"原价([零〇一二两三四五六七八九十百]+)元打(.+?)折", t)
    if not m:
        return None
    try:
        price = cn_to_int(m.group(1))
    except ValueError:
        return None
    d = m.group(2).replace("点", "")
    try:
        if len(d) == 1:
            rate = cn_to_int(d) / 10
        elif len(d) == 2:
            rate = cn_to_int(d) / 100
        else:
            return None
    except ValueError:
        return None
    return round(price * rate, 2)


RMB_DIGITS = "零壹贰叁肆伍陆柒捌玖"
RMB_UNITS = ["", "拾", "佰", "仟"]


def rmb_upper_cn(amount: int) -> str:
    n = int(amount)
    if n < 0:
        raise ValueError("negative")
    if n == 0:
        return "零元整"
    s = str(n)
    out = []
    zero_pending = False
    for idx, ch in enumerate(s):
        d = int(ch)
        pos = len(s) - idx - 1
        if d == 0:
            zero_pending = bool(out)
            continue
        if zero_pending:
            out.append("零")
            zero_pending = False
        out.append(RMB_DIGITS[d] + RMB_UNITS[pos % 4])
        if pos == 4:
            out.append("万")
    return "".join(out) + "元整"


def rmb_upper_to_int(text: str) -> int | None:
    t = str(text).strip()
    if t.endswith("元整"):
        t = t[:-2]
    table = str.maketrans("壹贰叁肆伍陆柒捌玖拾佰仟", "一二三四五六七八九十百千")
    t = t.translate(table)
    try:
        return cn_to_int(t)
    except ValueError:
        return None


def reduplication_type(word: str) -> str | None:
    w = str(word).strip()
    if len(w) < 2:
        return None
    if len(w) == 2 and w[0] == w[1]:
        return "AA"
    if len(w) == 3 and w[1] == w[2]:
        return "ABB"
    if len(w) == 4:
        if w[0] == w[1] and w[2] == w[3]:
            return "AABB"
        if w[0:2] == w[2:4]:
            return "ABAB"
        if w[0] == w[3]:
            return "ABCA" if w[1] != w[2] else "ABBA"
        if w[0] == w[1] and w[2] != w[3]:
            return "AABC"
        if w[1] == w[2] and w[0] != w[3]:
            return "ABBC"
        if w[2] == w[3] and w[0] != w[1]:
            return "ABCC"
    if len(w) == 4 and w[0] == w[2] and w[1] != w[3]:
        return "ABAC"
    return None


def decimal_cn(text: str):
    t = str(text).strip()
    if "点" not in t:
        return None
    a, b = t.split("点", 1)
    try:
        ip = cn_to_int(a)
        frac = "".join(str(DIGITS[ch]) for ch in b) if all(ch in DIGITS for ch in b) else None
        if frac is None:
            return None
        return float(f"{ip}.{frac}")
    except (ValueError, KeyError):
        return None


def fraction_cn(text: str):
    t = str(text).strip()
    m = re.fullmatch(r"(.+?)分之(.+)", t)
    if not m:
        return None
    try:
        den = cn_to_int(m.group(1)); num = cn_to_int(m.group(2))
    except ValueError:
        return None
    if den == 0:
        return None
    return num / den


SLOT_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SLOT_URL = re.compile(r"https?://[^\s，。；;]+")
SLOT_PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")


def extract_contacts(text: str) -> dict:
    t = str(text)
    return {"emails": SLOT_EMAIL.findall(t), "urls": SLOT_URL.findall(t),
            "phones": SLOT_PHONE.findall(t)}


def normalize_text(text: str) -> str:
    out = []
    for ch in str(text):
        o = ord(ch)
        if 0xFF01 <= o <= 0xFF5E:
            out.append(chr(o - 0xFEE0))
        elif o == 0x3000:
            out.append(" ")
        else:
            out.append(ch)
    return re.sub(r"[ \t]+", " ", "".join(out)).strip()


def percent_cn(text: str):
    import re as _re
    t = str(text).strip().rstrip("？?。")
    m = _re.fullmatch(r"(.+?)的百分之(.+?)是多少", t)
    if not m:
        return None
    try:
        base = cn_to_int(m.group(1)); pct = cn_to_int(m.group(2))
    except ValueError:
        return None
    return round(base * pct / 100, 4)


def date_add_days(iso_date: str, days: int) -> str | None:
    import datetime
    try:
        return (datetime.date.fromisoformat(str(iso_date)) + datetime.timedelta(days=int(days))).isoformat()
    except (ValueError, TypeError):
        return None


def event_end_clock_cn(text: str):
    t = str(text).strip().rstrip("？?。")
    m = re.fullmatch(r"(.+?)开始[，,]持续(.+)", t)
    if not m:
        return None
    start = clock_cn(m.group(1))
    if start is None:
        return None
    dur = m.group(2).strip()
    try:
        if dur == "半小时":
            minutes = 30
        elif dur.endswith("小时"):
            minutes = cn_to_int(dur[:-2]) * 60
        elif dur.endswith("分钟"):
            minutes = cn_to_int(dur[:-2])
        else:
            return None
    except ValueError:
        return None
    h, mi = map(int, start.split(":"))
    total = (h * 60 + mi + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"


PRONOUN_GROUPS = {
    "personal": ("我", "你", "您", "他", "她", "它", "我们", "你们", "他们", "她们", "咱们", "自己", "大家"),
    "demonstrative": ("这", "那", "这些", "那些", "这里", "那里", "此", "其"),
    "interrogative": ("谁", "什么", "哪", "哪里", "哪儿", "怎么", "怎样", "多少", "几"),
}


def pronouns_in(text: str) -> dict:
    t = str(text)
    return {k: [w for w in words if w in t] for k, words in PRONOUN_GROUPS.items()}


SEQUENCE_RANK = (("首先", 0), ("第一", 0), ("先", 0), ("然后", 1), ("接着", 1), ("随后", 1), ("最后", 2), ("最终", 2))


def sort_by_sequence(sentences: list[str]) -> list[str]:
    def rank(s):
        for marker, r in SEQUENCE_RANK:
            if marker in str(s):
                return r
        return 3
    return sorted([str(x).strip() for x in sentences if str(x).strip()], key=rank)


def year_cn(year: int) -> str:
    y = int(year)
    if y < 0:
        raise ValueError("negative")
    return "".join("〇一二三四五六七八九"[int(c)] for c in str(y))




def normalize_date_any(text: str) -> str | None:
    t = str(text).strip()
    m = re.fullmatch(r"(\d{4})(?:年|[-/.])(\d{1,2})(?:月|[-/.])(\d{1,2})日?", t)
    if not m:
        return None
    try:
        import datetime
        return datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3))).isoformat()
    except ValueError:
        return None


PUNCT_NAMES = {
    "，": "逗号", "。": "句号", "？": "问号", "！": "感叹号", "：": "冒号", "；": "分号",
    "“": "左双引号", "”": "右双引号", "‘": "左单引号", "’": "右单引号",
    "（": "左括号", "）": "右括号", "《": "左书名号", "》": "右书名号", "—": "破折号", "…": "省略号",
}


def punctuation_names(text: str) -> list[str]:
    seen = []
    for ch in str(text):
        if ch in PUNCT_NAMES and PUNCT_NAMES[ch] not in seen:
            seen.append(PUNCT_NAMES[ch])
    return seen


def syntax_marker(text: str) -> str | None:
    t = str(text)
    for marker, name in (("把", "ba_construction"), ("被", "bei_construction"),
                         ("是", "shi_construction"), ("有", "you_construction")):
        if marker in t:
            return name
    return None


def int_to_cn(n: int) -> str:
    n = int(n)
    if not (0 <= n <= 9999):
        raise ValueError("out of range")
    if n == 0:
        return "零"
    digits = "零一二三四五六七八九"
    units = ["", "十", "百", "千"]
    s = str(n)
    out = []
    zero = False
    for i, ch in enumerate(s):
        d = int(ch); pos = len(s) - i - 1
        if d == 0:
            zero = bool(out)
            continue
        if zero:
            out.append("零"); zero = False
        if d == 1 and pos == 1 and not out:
            out.append("十")
        else:
            out.append(digits[d] + units[pos])
    return "".join(out)


SIMILE_MARKERS = ("好像", "仿佛", "犹如", "宛如", "像", "如同")


def simile_marker(text: str) -> bool:
    return any(w in str(text) for w in SIMILE_MARKERS)


def rhetorical_question(text: str) -> bool:
    t = str(text)
    if any(w in t for w in ("难道", "岂能", "怎能", "怎么会", "何尝", "何必")):
        return True
    return False


MODAL_PARTICLES = ("吗", "呢", "吧", "啊", "呀", "嘛", "哦", "啦", "呐")


def modal_particles(text: str) -> list[str]:
    out = []
    for ch in str(text):
        if ch in MODAL_PARTICLES and ch not in out:
            out.append(ch)
    return out


POSITIVE_WORDS = ("好", "很好", "喜欢", "开心", "快乐", "满意", "优秀", "漂亮", "温暖", "成功", "方便", "干净", "推荐", "值得", "舒服", "精彩", "贴心", "喜欢")
NEGATIVE_WORDS = ("不好", "差", "很差", "讨厌", "难过", "伤心", "失望", "糟糕", "难看", "失败", "麻烦", "脏", "拥挤", "后悔", "痛苦", "恶劣", "生气", "不耐烦")


def sentiment_lexicon_rule(text: str) -> str | None:
    t = str(text)
    neg_pos = ("不好", "不喜欢", "不满意", "不漂亮", "不方便", "不舒服", "不值得", "不推荐", "不支持", "不开心")
    neg_neg = ("不差", "不讨厌", "不糟糕", "不难", "不麻烦", "不失望", "不伤心")
    pos = neg = 0
    for w in neg_pos:
        c = t.count(w); neg += c; t = t.replace(w, "")
    for w in neg_neg:
        c = t.count(w); pos += c; t = t.replace(w, "")
    pos = pos + sum(t.count(w) for w in POSITIVE_WORDS)
    neg = neg + sum(t.count(w) for w in NEGATIVE_WORDS)
    if pos == neg:
        return None
    return "positive" if pos > neg else "negative"



ASPECT_MARKERS = {"le": "了", "zhe": "着", "guo": "过"}


def aspect_markers(text: str) -> list[str]:
    t = str(text)
    return [name for name, ch in ASPECT_MARKERS.items() if ch in t]


def degree_marker(text: str) -> str | None:
    t = str(text)
    if "最" in t:
        return "superlative"
    if any(w in t for w in ("更", "比较", "较", "还")):
        return "comparative"
    return None


QUESTION_MARKERS = {
    "time": ("什么时候", "何时", "几点", "哪一年", "哪年", "几号", "多久"),
    "place": ("哪里", "哪儿", "什么地方", "在哪"),
    "person": ("谁", "哪位", "什么人"),
    "reason": ("为什么", "为何", "因为什么"),
    "manner": ("怎么", "怎样", "如何"),
    "quantity": ("多少", "几个", "几岁", "几次", "多重", "多长"),
}


def question_type(text: str) -> str | None:
    t = str(text)
    for kind, words in QUESTION_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None



MODALITY_MARKERS = {
    "high": ("一定", "肯定", "必然", "绝对", "毫无疑问"),
    "medium": ("应该", "可能", "大概", "也许", "或许"),
}


def modality_marker(text: str) -> str | None:
    t = str(text)
    for kind, words in MODALITY_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None


DEONTIC_MARKERS = {
    "obligation": ("必须", "应该", "应当", "需要"),
    "prohibition": ("不要", "禁止", "不得", "不准", "别"),
    "advice": ("建议", "最好", "可以试试"),
}


def deontic_marker(text: str) -> str | None:
    t = str(text)
    for kind, words in DEONTIC_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None


EVIDENTIAL_MARKERS = {
    "hearsay": ("听说", "据说", "据报道", "有人说", "据报道称", "据称"),
    "opinion": ("我认为", "我觉得", "在我看来", "个人认为", "依我看"),
}


def evidential_marker(text: str) -> str | None:
    t = str(text)
    for kind, words in EVIDENTIAL_MARKERS.items():
        if any(w in t for w in words):
            return kind
    return None



def ba_bei_roles(text: str):
    t = str(text).strip().rstrip("。！？")
    m = re.fullmatch(r"(.+?)把(.+?)放在(.+)", t)
    if m:
        return {"agent": m.group(1), "patient": m.group(2), "location": m.group(3)}
    m = re.fullmatch(r"(.+?)被(.+?)放在(.+)", t)
    if m:
        return {"agent": m.group(2), "patient": m.group(1), "location": m.group(3)}
    return None


def politeness_marker(text: str) -> str | None:
    t = str(text)
    if any(w in t for w in ("请", "麻烦", "能否", "可以帮我", "好吗", "行吗", "拜托", "劳驾")):
        return "polite"
    if any(w in t for w in ("必须", "立刻", "马上", "不许", "给我", "赶紧")):
        return "direct"
    return None


def max_match_segment(text: str, lexicon) -> list[str]:
    s = str(text)
    lex = set(lexicon)
    maxlen = max((len(w) for w in lex), default=1)
    out = []
    i = 0
    while i < len(s):
        for n in range(min(maxlen, len(s) - i), 0, -1):
            w = s[i:i + n]
            if w in lex:
                out.append(w); i += n; break
        else:
            out.append(s[i]); i += 1
    return out


QUANTITY_RE = re.compile(r"[0-9零〇一二两三四五六七八九十百千万]+(?:个|只|条|张|本|杯|位|件|辆|匹|头|朵|棵|根|把|双|副|台|部|架|间|栋|所|家|次|岁|天|年|月|日|公斤|千克|克|公里|千米|厘米|米|分钟|小时|秒)")


def extract_quantities(text: str) -> list[str]:
    return QUANTITY_RE.findall(str(text))



def ba_bei_transform(text: str) -> str | None:
    t = str(text).strip().rstrip("。！？")
    m = re.fullmatch(r"(.+?)把(.+?)放在(.+)", t)
    if m:
        return f"{m.group(2)}被{m.group(1)}放在{m.group(3)}"
    m = re.fullmatch(r"(.+?)被(.+?)放在(.+)", t)
    if m:
        return f"{m.group(2)}把{m.group(1)}放在{m.group(3)}"
    return None


def sort_cn_numbers(text: str) -> list[str]:
    parts = [x.strip() for x in re.split(r"[、,，|\s]+", str(text)) if x.strip()]
    return sorted(parts, key=lambda x: cn_to_int(x))


RESPONSE_MARKERS = {
    "accept": ("好的", "可以", "行", "没问题", "同意", "当然"),
    "refuse": ("不行", "不可以", "不同意", "拒绝", "不能"),
    "uncertain": ("不知道", "也许", "不一定", "可能", "不确定"),
}


def response_type(text: str) -> str | None:
    t = str(text)
    for kind in ("refuse", "uncertain", "accept"):
        if any(w in t for w in RESPONSE_MARKERS[kind]):
            return kind
    return None


ORG_RE = re.compile(r"(?:就读于|毕业于|位于|来自|在|是|加入)([\u4e00-\u9fff]{1,7}(?:大学|中学|小学|公司|医院|学校|研究所|集团|中心|银行))")
PLACE_RE = re.compile(r"(?:位于|来自|住在|在|去|到)([\u4e00-\u9fff]{1,7}(?:省|市|区|县|镇|村))")


def extract_org_place(text: str) -> dict:
    t = str(text)
    return {"orgs": ORG_RE.findall(t), "places": PLACE_RE.findall(t)}




PERSON_RE = re.compile(r"(?:名叫|叫做|姓名是|叫|我是|他是|她是)([\u4e00-\u9fff]{2,4})(?=[，。！？,!.\s]|$)")


def extract_person_names(text: str) -> list[str]:
    return PERSON_RE.findall(str(text))


SPATIAL_MARKERS = ("上面", "下面", "里面", "外面", "前面", "后面", "左边", "右边", "旁边", "中间", "对面", "附近", "以上", "以下", "之内", "之外", "前方", "后方")


def spatial_markers(text: str) -> list[str]:
    t = str(text)
    return [w for w in SPATIAL_MARKERS if w in t]


PREPOSITIONS = ("在", "从", "到", "向", "对", "给", "比", "被", "把", "跟", "和", "为", "与", "于", "由", "往", "朝", "通过", "根据", "关于", "按照", "由于")


def prepositions(text: str) -> list[str]:
    orig = str(text)
    t = orig
    out = []
    for w in sorted(PREPOSITIONS, key=len, reverse=True):
        if w in t:
            out.append(w)
            t = t.replace(w, "")
    return sorted(out, key=lambda w: orig.find(w))


STRUCTURAL_PARTICLES = ("的", "地", "得")


def structural_particles(text: str) -> list[str]:
    t = str(text)
    return [w for w in STRUCTURAL_PARTICLES if w in t]


CONJUNCTION_GROUPS = {
    "coordinate": ("和", "与", "及", "以及", "并且"),
    "alternative": ("或者", "还是", "要么", "或"),
    "contrast": ("但是", "可是", "然而", "不过"),
    "causal": ("因为", "所以", "因此", "由于"),
    "conditional": ("如果", "只要", "只有", "假如"),
    "additive": ("不但", "而且", "甚至"),
}


def conjunction_groups(text: str) -> list[str]:
    t = str(text)
    out = []
    for kind, words in CONJUNCTION_GROUPS.items():
        if any(w in t for w in words):
            out.append(kind)
    return out


ADVERBS = ("已经", "曾经", "正在", "将要", "马上", "立刻", "渐渐", "逐渐", "很", "非常", "十分", "特别", "常常", "经常", "总是", "有时", "偶尔", "忽然", "终于", "仍然", "还是", "只", "都", "也", "才")


def adverbs_in(text: str) -> list[str]:
    key = str(text)
    return [w for w in sorted(ADVERBS, key=len, reverse=True) if w in key]


INTERJECTIONS = ("哎呀", "哎哟", "天哪", "啊", "唉", "哎", "哦", "嗯", "咦", "哇")
ONOMATOPOEIA = ("噼里啪啦", "哗哗", "汪汪", "呼呼", "叮咚", "隆隆", "沙沙", "喵喵", "哞哞", "咯咯", "嘀嘀", "轰隆")


def interjection_onomatopoeia(text: str) -> list[str]:
    t = str(text)
    out = []
    if any(w in t for w in INTERJECTIONS): out.append("interjection")
    if any(w in t for w in ONOMATOPOEIA): out.append("onomatopoeia")
    return out


SVO_SUBJECTS = ("我们", "你们", "他们", "我", "你", "他", "她", "小猫", "小狗")
SVO_VERBS = ("喜欢", "吃", "读", "看", "写", "打", "买", "捉", "喝", "开", "做")


def svo_roles(text: str):
    t = str(text).strip().rstrip("。！？")
    for s in sorted(SVO_SUBJECTS, key=len, reverse=True):
        if t.startswith(s):
            rest = t[len(s):]
            for v in sorted(SVO_VERBS, key=len, reverse=True):
                if rest.startswith(v) and len(rest) > len(v):
                    return {"subject": s, "verb": v, "object": rest[len(v):]}
    return None


NOUNS = set(MEASURE_WORDS) | {"老师", "学生", "医生", "妈妈", "爸爸", "朋友", "同学", "孩子", "时间", "天气", "问题", "答案", "故事", "电视", "电脑", "手机", "衣服", "食物", "水果", "动物", "植物", "地方", "事情"}


def nouns_in(text: str) -> list[str]:
    key = str(text)
    return [w for w in sorted(NOUNS, key=len, reverse=True) if w in key]


VERBS = set(SVO_VERBS) | {"走", "跑", "喝", "听", "说", "学习", "工作", "睡觉", "休息", "来", "去", "卖", "关", "想", "知道", "喜欢", "爱", "害怕", "帮助", "开始", "结束", "成为", "有", "是", "在", "发生", "变化"}


def verbs_in(text: str) -> list[str]:
    key = str(text)
    return [w for w in sorted(VERBS, key=len, reverse=True) if w in key]


ADJECTIVES = ("好", "坏", "大", "小", "多", "少", "高", "矮", "长", "短", "快", "慢", "新", "旧", "冷", "热", "漂亮", "干净", "聪明", "认真", "开心", "快乐", "安静", "热闹", "重要", "简单", "困难", "美丽", "温暖", "可爱", "甜", "苦", "香", "臭")


def adjectives_in(text: str) -> list[str]:
    key = str(text)
    return [w for w in sorted(ADJECTIVES, key=len, reverse=True) if w in key]


RELATION_RE = re.compile(r"(.+?)是(.+?)的(父亲|母亲|老师|学生|朋友|妻子|丈夫|哥哥|姐姐|弟弟|妹妹|儿子|女儿)")


def extract_relations(text: str) -> list[dict]:
    out = []
    for m in RELATION_RE.finditer(str(text)):
        out.append({"subject": m.group(1), "object": m.group(2), "relation": m.group(3)})
    return out


def extract_part_whole(text: str) -> list[dict]:
    t = str(text).strip().rstrip("。！？")
    out = []
    m = re.fullmatch(r"(.+?)是(.+?)的一部分", t)
    if m: return [{"part": m.group(1), "whole": m.group(2), "relation": "part_of"}]
    m = re.fullmatch(r"(.+?)由(.+?)组成", t)
    if m: return [{"whole": m.group(1), "part": m.group(2), "relation": "composed_of"}]
    m = re.fullmatch(r"(.+?)(?:包括|包含)(.+)", t)
    if m: return [{"whole": m.group(1), "part": m.group(2), "relation": "includes"}]
    return []


CAUSE_REA = re.compile(r"因为(.+?)[，,]?所以(.+)")
CAUSE_REB = re.compile(r"由于(.+?)[，,]?(?:导致|所以|因此)(.+)")


def extract_causal(text: str) -> list[dict]:
    t = str(text).strip().rstrip("。！？")
    out = []
    for pat in (CAUSE_REA, CAUSE_REB):
        m = pat.fullmatch(t)
        if m:
            out.append({"cause": m.group(1), "effect": m.group(2)})
    return out
