# -*- coding: utf-8 -*-
"""
上册第 2 单元《二 周长与面积》题库生成器
输入：知识点地图.md（A2-1 … A2-23）
输出：questions/questions_unit02.json

结构：每关 13 题 ＝ 基础 4 题（lv=1）＋中等 4 题（lv=2）＋拔高 5 题（lv=3）。
拔高题统一由 g_* 生成器产出；每题答案一律由 Python 计算后写入 JSON 数值。
纪律：每题必须带 hint / hint2 / sol；提示语里不出现任何阿拉伯数字（防泄题）。
"""
import json
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
MAP_FILE = os.path.join(ROOT, "知识点地图.md")
OUT_DIR = os.path.join(ROOT, "questions")
OUT_FILE = os.path.join(OUT_DIR, "questions_unit02.json")

CHAPTER = "二 周长与面积"
CHAPTER_PAGES = "P17–P43"
PER_UNIT = 13
SEED = 20261211

rng = random.Random(SEED)
CN = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]
HINT_DIGITS = []


# ---------------------------------------------------------------- 基础工具
def _mark(d):
    """记录出题来源（调用者函数名 + 调用行号），用于自动标注难度层级。"""
    f = sys._getframe(2)
    d["_src"] = (f.f_code.co_name, f.f_lineno)
    return d


def mk(t, q, a, hint, hint2, sol, opts=None, lv=None):
    d = {"type": t, "q": q, "a": a, "hint": hint, "hint2": hint2, "sol": sol}
    if opts is not None:
        d["opts"] = opts
    if lv is not None:
        d["lv"] = lv
    if re.search(r"\d", hint) or re.search(r"\d", hint2):
        HINT_DIGITS.append((q, hint, hint2))
    return _mark(d)


def mk_choice(q, correct, distractors, hint, hint2, sol, lv=None):
    opts = []
    for d in distractors:
        if d != correct and d not in opts:
            opts.append(d)
    opts.append(correct)
    rng.shuffle(opts)
    idx = opts.index(correct)
    full = sol + "。正确选项是“" + correct + "”，选第" + CN[idx] + "项。"
    d = mk("choice", q, idx, hint, hint2, full, opts, lv=lv)
    f = sys._getframe(1)
    d["_src"] = (f.f_code.co_name, f.f_lineno)
    return d


def parse_map():
    with open(MAP_FILE, encoding="utf-8") as f:
        text = f.read()
    rows = {}
    pat = re.compile(
        r"^\|\s*(A2-\d+)\s*\|\s*([^|]+?)\s*\|\s*(P\d+)\s*\|\s*([^|]*?)\s*\|\s*$", re.M)
    for m in pat.finditer(text):
        rows[m.group(1)] = {"kp": m.group(1), "name": m.group(2),
                            "page": int(m.group(3)[1:]), "core": m.group(4)}
    missing = [f"A2-{i}" for i in range(1, 24) if f"A2-{i}" not in rows]
    if missing:
        raise SystemExit("知识点地图缺少：" + ",".join(missing))
    return rows


def assign_levels(items):
    """难度层级：显式 lv 优先；否则 g_* 产出记 lv=3，其余按调用行号分组
    （第一组 lv=1，其余 lv=2）。"""
    groups = {}
    for it in items:
        name, line = it.pop("_src")
        if "lv" in it:
            continue
        groups.setdefault(name, []).append((line, it))
    for name, lst in groups.items():
        if name.startswith("g_"):
            for _, it in lst:
                it["lv"] = 3
        else:
            lst.sort(key=lambda x: x[0])
            first = lst[0][0]
            for line, it in lst:
                it["lv"] = 1 if line == first else 2
    return items


# ---------------------------------------------------------------- 拔高题型（lv=3）
def g_notch_perim():
    """从长方形一条边的中间剪去缺口，周长变长"""
    a = rng.randint(8, 18)
    b = rng.randint(5, 10)
    c = rng.randint(2, max(2, a - 3))
    d = rng.randint(2, b - 2)
    base = 2 * (a + b)
    ans = base + 2 * d
    return mk("input",
              f"一个长 {a} 厘米、宽 {b} 厘米的长方形，从一条长边的中间剪去一个"
              f"长 {c} 厘米、深 {d} 厘米的缺口，剩下图形的周长是（ ）厘米", ans,
              "剪出缺口以后，边界上多出了两条竖着的边。",
              "先算原来长方形的周长，再加上多出来的那两条边。",
              f"原来周长＝（{a}＋{b}）×2＝{base}（厘米），缺口多出两条 {d} 厘米的边，"
              f"{base}＋{d}＋{d}＝{ans}（厘米）", lv=3)


def g_corner_cut():
    """从长方形一个角剪去一块，周长不变"""
    a = rng.randint(9, 20)
    b = rng.randint(6, 12)
    c = rng.randint(2, a - 3)
    d = rng.randint(2, b - 3)
    ans = 2 * (a + b)
    na, nb = a - c + d, b - d + c
    return mk("input",
              f"一个长 {a} 厘米、宽 {b} 厘米的长方形，从一个角上剪去一个"
              f"长 {c} 厘米、宽 {d} 厘米的小长方形，剩下图形的周长是（ ）厘米", ans,
              "从角上剪掉一块，有两条边变短，新添的两条边正好补回来。",
              "先算原长方形的周长，再想剪掉以后边长怎么变。",
              f"原周长＝（{a}＋{b}）×2＝{ans}（厘米）。剪后长＝{a}－{c}＋{d}＝{na}，"
              f"宽＝{b}－{d}＋{c}＝{nb}，周长＝（{na}＋{nb}）×2＝{ans}（厘米），周长没有变。",
              lv=3)


def g_puzzle_perim():
    """同样多的小正方形拼成大正方形"""
    side = rng.choice([3, 4, 5])
    n = side * side
    a = rng.choice([2, 3, 4, 5])
    ans = 4 * side * a
    return mk("input",
              f"用 {n} 个边长 {a} 厘米的小正方形拼成一个大正方形，"
              f"这个大正方形的周长是（ ）厘米", ans,
              "先想大正方形每边有几个小正方形。",
              "每边的小正方形个数乘以小正方形的边长，就是大正方形的边长。",
              f"每边有 {side} 个小正方形，大正方形边长＝{side}×{a}＝{side * a}（厘米），"
              f"周长＝{side * a}×4＝{ans}（厘米）", lv=3)


def g_puzzle_compare():
    """同样多的小正方形，拼成正方形和拼成长条，周长相差多少"""
    side = rng.choice([3, 4])
    n = side * side
    a = rng.choice([1, 2, 3])
    p_sq = 4 * side * a
    p_strip = 2 * (n * a + a)
    ans = p_strip - p_sq
    return mk("input",
              f"用 {n} 个边长 {a} 厘米的小正方形，拼成一个大正方形和拼成一条长条"
              f"（每排只放一个），两种拼法的周长相差（ ）厘米", ans,
              "分别算出两种拼法的周长，再相减。",
              "拼成正方形时每边的小正方形个数是一样的多。",
              f"拼成正方形：每边 {side} 个，边长 {side * a} 厘米，周长 {p_sq} 厘米；"
              f"拼成长条：长 {n * a} 厘米，宽 {a} 厘米，周长 {p_strip} 厘米；"
              f"相差 {p_strip}－{p_sq}＝{ans}（厘米）", lv=3)


def g_convert_chain():
    """面积单位多步换算"""
    a = rng.randint(2, 9)
    ans = a * 100 * 100
    return mk("input",
              f"{a} 平方米 = （ ）平方厘米", ans,
              "先把平方米换成平方分米，再换成平方厘米。",
              "相邻两个面积单位之间的进率是一百。",
              f"1 平方米＝100 平方分米，1 平方分米＝100 平方厘米，"
              f"所以 {a} 平方米＝{a}×100＝{a * 100} 平方分米＝{a * 100}×100＝{ans} 平方厘米",
              lv=3)


def g_tile_area():
    """铺地砖"""
    a = rng.randint(4, 12)
    b = rng.randint(3, 9)
    area = a * b
    cands = [c for c in (1, 2, 4, 5, 10) if area % c == 0]
    c = rng.choice(cands)
    return mk("input",
              f"一间教室长 {a} 米、宽 {b} 米，要用每块 {c} 平方米的地砖铺满，"
              f"至少需要（ ）块地砖", area // c,
              "先算出教室的面积，再看一块地砖能铺多大。",
              "用总面积除以每块地砖的面积。",
              f"教室面积＝{a}×{b}＝{area}（平方米），{area}÷{c}＝{area // c}（块）", lv=3)


def g_spray_area():
    """洒水车绕花坛洒水"""
    a = rng.randint(6, 14)
    b = rng.randint(5, 11)
    w = rng.choice([2, 3])
    outer = (a + 2 * w) * (b + 2 * w)
    ans = outer - a * b
    return mk("input",
              f"一个长方形花坛长 {a} 米、宽 {b} 米，洒水车沿着花坛四周洒水，"
              f"洒水带宽是 {w} 米，洒到的面积是（ ）平方米", ans,
              "洒水带在花坛四周都多出一段，要算出整个大长方形再减去花坛。",
              "先想洒水带外面的长方形有多大，再减去花坛本身。",
              f"外面的大长方形长 {a + 2 * w} 米、宽 {b + 2 * w} 米，"
              f"面积＝{a + 2 * w}×{b + 2 * w}＝{outer}（平方米），"
              f"花坛面积＝{a}×{b}＝{a * b}（平方米），"
              f"{outer}－{a * b}＝{ans}（平方米）", lv=3)


def g_reverse_perim():
    """已知长方形周长和宽，求长"""
    b = rng.randint(4, 15)
    a = b + rng.randint(1, 20)
    p = 2 * (a + b)
    return mk("input",
              f"一个长方形的周长是 {p} 厘米，宽是 {b} 厘米，长是（ ）厘米", a,
              "周长的一半就是一条长加一条宽。",
              "先算出一条长加一条宽是多少，再减去宽。",
              f"长＋宽＝{p}÷2＝{p // 2}（厘米），长＝{p // 2}－{b}＝{a}（厘米）", lv=3)


def g_reverse_sq_perim():
    """已知正方形周长，求边长"""
    a = rng.randint(3, 25)
    p = 4 * a
    return mk("input",
              f"一个正方形的周长是 {p} 厘米，边长是（ ）厘米", a,
              "正方形的周长是边长的几倍。",
              "周长除以正方形的边数就是边长。",
              f"边长＝{p}÷4＝{a}（厘米）", lv=3)


def g_reverse_area():
    """已知长方形面积和长，求宽"""
    a = rng.randint(3, 15)
    b = rng.randint(3, 12)
    s = a * b
    return mk("input",
              f"一个长方形的面积是 {s} 平方厘米，长是 {a} 厘米，宽是（ ）厘米", b,
              "面积除以长就得到宽。",
              "用面积去除以一条边。",
              f"宽＝{s}÷{a}＝{b}（厘米）", lv=3)


def g_reverse_sq_area():
    """已知正方形面积，求边长"""
    a = rng.randint(3, 15)
    s = a * a
    return mk("input",
              f"一个正方形的面积是 {s} 平方厘米，边长是（ ）厘米", a,
              "正方形的面积等于边长乘边长。",
              "想一想哪两个相同的数相乘正好是这个面积。",
              f"因为 {a}×{a}＝{s}，所以边长是 {a} 厘米", lv=3)


def g_estimate_area():
    """估测面积"""
    a = rng.choice([8, 10, 12, 15, 20])
    b = rng.choice([4, 5, 6, 8, 10])
    return mk("input",
              f"一块长方形菜地长大约 {a} 米、宽大约 {b} 米，"
              f"它的面积大约是（ ）平方米", a * b,
              "估测时把长和宽看成整十数再计算。",
              "先估长和宽大约是多少，再把它们相乘。",
              f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=3)


def g_two_shapes_perim():
    """两个长方形的周长相差多少"""
    a1, b1 = rng.randint(4, 15), rng.randint(3, 12)
    a2, b2 = rng.randint(4, 15), rng.randint(3, 12)
    p1, p2 = 2 * (a1 + b1), 2 * (a2 + b2)
    if p1 == p2:
        return g_two_shapes_perim()
    return mk("input",
              f"一个长方形长 {a1} 厘米、宽 {b1} 厘米，另一个长方形长 {a2} 厘米、"
              f"宽 {b2} 厘米，它们的周长相差（ ）厘米", abs(p1 - p2),
              "先分别算出两个长方形的周长，再比较。",
              "两个长方形的周长都是长加宽再乘二。",
              f"第一个周长＝（{a1}＋{b1}）×2＝{p1}（厘米），"
              f"第二个周长＝（{a2}＋{b2}×2）＝{p2}（厘米），"
              f"相差 {abs(p1 - p2)}（厘米）", lv=3)


def g_two_shapes_area():
    """两个长方形的面积相差多少"""
    a1, b1 = rng.randint(4, 15), rng.randint(3, 12)
    a2, b2 = rng.randint(4, 15), rng.randint(3, 12)
    s1, s2 = a1 * b1, a2 * b2
    if s1 == s2:
        return g_two_shapes_area()
    return mk("input",
              f"一个长方形长 {a1} 厘米、宽 {b1} 厘米，另一个长方形长 {a2} 厘米、"
              f"宽 {b2} 厘米，它们的面积相差（ ）平方厘米", abs(s1 - s2),
              "先分别算出两个长方形的面积，再比较。",
              "两个长方形的面积都是长乘宽。",
              f"第一个面积＝{a1}×{b1}＝{s1}（平方厘米），"
              f"第二个面积＝{a2}×{b2}＝{s2}（平方厘米），"
              f"相差 {abs(s1 - s2)}（平方厘米）", lv=3)


def g_frame_area():
    """花坛四周留出小路，求中间的面积"""
    a = rng.randint(9, 17)
    b = rng.randint(8, 15)
    t = rng.choice([1, 2])
    if a - 2 * t < 3 or b - 2 * t < 3:
        return g_frame_area()
    ans = (a - 2 * t) * (b - 2 * t)
    return mk("input",
              f"一个长方形花坛长 {a} 米、宽 {b} 米，四周留出一样宽的小路，"
              f"小路的宽是 {t} 米，花坛的面积是（ ）平方米", ans,
              "小路在四周各占去一段，先算出里面的长和宽。",
              "长和宽各减去两边小路占的宽度，就是里面的长和宽。",
              f"里面的长＝{a}－{t}×2＝{a - 2 * t}（米），"
              f"宽＝{b}－{t}×2＝{b - 2 * t}（米），"
              f"面积＝{a - 2 * t}×{b - 2 * t}＝{ans}（平方米）", lv=3)


def g_scale_area():
    """边长扩大几倍，面积扩大几倍"""
    a = rng.randint(2, 8)
    k = rng.choice([2, 3, 4])
    return mk("input",
              f"一个正方形的边长是 {a} 厘米，把边长扩大到原来的 {k} 倍，"
              f"新正方形的面积是（ ）平方厘米", (a * k) ** 2,
              "先算出新的边长，再用新的边长求面积。",
              "边长乘几以后，就要用新的边长连乘两次。",
              f"新边长＝{a}×{k}＝{a * k}（厘米），"
              f"面积＝{a * k}×{a * k}＝{(a * k) ** 2}（平方厘米）", lv=3)


def g_perim_area_order():
    """周长相等的长方形，面积不一定相等"""
    a1 = rng.randint(8, 14)
    b1 = rng.randint(3, 6)
    a2 = a1 - rng.randint(1, 3)
    b2 = a1 + b1 - a2
    if b2 <= 0 or b2 == b1:
        return g_perim_area_order()
    p = 2 * (a1 + b1)
    s1, s2 = a1 * b1, a2 * b2
    if s1 == s2:
        return g_perim_area_order()
    correct = "第二个长方形的面积大" if s2 > s1 else "第一个长方形的面积大"
    return mk_choice(
        f"两个长方形，一个长 {a1} 厘米、宽 {b1} 厘米，另一个长 {a2} 厘米、"
        f"宽 {b2} 厘米，它们的周长都是 {p} 厘米，它们的面积（ ）",
        correct,
        [x for x in ("第一个长方形的面积大", "第二个长方形的面积大",
                     "两个长方形面积一样大") if x != correct],
        "周长一样，再算算两个面积各是多少。",
        "周长相同说明长与宽的和相同，但两者的搭配不一样。",
        f"第一个面积＝{a1}×{b1}＝{s1}（平方厘米），"
        f"第二个面积＝{a2}×{b2}＝{s2}（平方厘米），"
        f"周长都是 {p} 厘米，可是面积{correct}", lv=3)


def g_unit_count():
    """数格子求面积"""
    a = rng.randint(4, 12)
    b = rng.randint(3, 9)
    return mk("input",
              f"一个长方形长 {a} 厘米、宽 {b} 厘米，用边长 1 厘米的小正方形铺满，"
              f"一共需要（ ）个小正方形", a * b,
              "一个小正方形代表一平方厘米。",
              "沿着长摆一摆能摆几个，沿着宽又能摆几个。",
              f"沿长摆 {a} 个，沿宽摆 {b} 个，{a}×{b}＝{a * b}（个）", lv=3)


def g_rope_perim():
    """用绳子量周长"""
    p = rng.randint(12, 45)
    return mk("input",
              f"用一根长 {p} 厘米的绳子绕一个图形一周，绳子没有多余也没有剩下，"
              f"这个图形的周长是（ ）厘米", p,
              "绕一圈用的绳子长度正好就是周长。",
              "把绳子的长度和图形一周的长度联系起来想。",
              f"绳子绕图形一周正好用完，绳长 {p} 厘米，"
              f"所以周长就是 {p} 厘米", lv=3)


def g_perim_after_join():
    """两个长方形拼成一个长方形，周长怎么变"""
    a = rng.randint(5, 12)
    b = rng.randint(4, 9)
    c = rng.randint(5, 12)
    per1, per2 = 2 * (a + b), 2 * (c + b)
    per = 2 * (a + c + b)
    return mk("input",
              f"把一个长 {a} 厘米、宽 {b} 厘米的长方形和一个长 {c} 厘米、"
              f"宽 {b} 厘米的长方形拼在一起，拼成的大长方形周长是（ ）厘米", per,
              "拼起来以后，中间的边藏到里面去了，不能再算周长。",
              "先想拼成后的大长方形长和宽各是多少。",
              f"拼成的长方形长 {a}＋{c}＝{a + c}（厘米），宽 {b} 厘米，"
              f"周长＝（{a + c}＋{b}）×2＝{per}（厘米）；"
              f"两个小长方形的周长和是 {per1}＋{per2}＝{per1 + per2}（厘米），"
              f"比周长大 {per1 + per2 - per}（厘米）", lv=3)


# ---------------------------------------------------------------- 各关题库
def gen_a2_1():
    """周长与面积的含义"""
    out = []
    for i in range(1):
        a = rng.randint(5, 14)
        b = rng.randint(3, 10)
        out.append(mk("input",
                      f"用一根细绳沿着长 {a} 厘米、宽 {b} 厘米的长方形的边围一圈，"
                      f"这根细绳的长度是（ ）厘米", 2 * (a + b),
                      "细绳的长度正好是图形一周的长度。",
                      "长方形有两条长和两条宽，先把长和宽加起来再乘二。",
                      f"周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
        out.append(mk("input",
                      f"一张长 {a} 厘米、宽 {b} 厘米的长方形卡纸，"
                      f"它所占的面积是（ ）平方厘米", a * b,
                      "面积是指图形所占平面的大小。",
                      "长方形的面积用长乘宽来计算。",
                      f"面积＝长×宽＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("下面关于周长的说法，正确的是（ ）",
                         "周长是围成图形一周的长度",
                         ["周长是图形所占平面的大小", "周长表示图形内部能装多少东西",
                          "周长就是图形的面积"],
                         "想一想周长度量的是哪一段长度。",
                         "沿着图形的一周描一遍，量一量这条线的长度。",
                         "周长是围成图形一周的长度", lv=1))
    out.append(mk_choice("下面关于面积的说法，正确的是（ ）",
                         "面积是图形所占平面的大小",
                         ["面积是围成图形一周的长度", "面积就是图形的周长",
                          "面积是图形边线的总长度"],
                         "面积和周长说的是两件不同的事。",
                         "想一想图形铺在桌面上占的地方有多大。",
                         "面积是图形所占平面的大小", lv=1))
    a = rng.randint(6, 12)
    b = rng.randint(4, 9)
    out.append(mk("input",
                  f"教室里的黑板长 {a} 米、宽 {b} 米，在黑板四周钉上一圈花边，"
                  f"需要花边（ ）米", 2 * (a + b),
                  "花边沿着黑板的四条边钉。",
                  "黑板有两条长和两条宽，先把长和宽加起来再乘二。",
                  f"周长＝（{a}＋{b}）×2＝{2 * (a + b)}（米）", lv=2))
    out.append(mk("input",
                  f"一块长方形菜地长 {a} 米、宽 {b} 米，"
                  f"这块菜地的面积是（ ）平方米", a * b,
                  "菜地占的地有多大就是它的面积。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方米）", lv=2))
    p = 2 * (a + b)
    out.append(mk("input",
                  f"一个长方形的周长是 {p} 厘米，长是 {a} 厘米，"
                  f"宽是（ ）厘米", p // 2 - a,
                  "周长的一半就是一条长加一条宽。",
                  "先算出一条长加一条宽是多少，再减去长。",
                  f"长＋宽＝{p}÷2＝{p // 2}（厘米），"
                  f"宽＝{p // 2}－{a}＝{p // 2 - a}（厘米）", lv=2))
    out.append(mk_choice("同一个长方形，它的周长和面积（ ）",
                         "是两个不同的量，不能混在一起说",
                         ["是同一个量，数值是一样的", "周长比面积大",
                          "面积比周长大"],
                         "想一想周长和面积各表示什么。",
                         "周长用长度单位，面积用面积单位。",
                         "周长和面积表示的意义不同，单位也不同，不能混在一起说", lv=2))
    out.append(g_rope_perim())
    out.append(g_unit_count())
    out.append(g_estimate_area())
    out.append(g_perim_area_order())
    out.append(g_two_shapes_perim())
    return out


def gen_a2_2():
    """周长面积的区别"""
    out = []
    for i in range(1):
        a = rng.randint(4, 13)
        b = rng.randint(3, 9)
        out.append(mk("input",
                      f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                      f"它的周长是（ ）厘米", 2 * (a + b),
                      "周长是围成图形一周的长度。",
                      "长方形有两条长和两条宽。",
                      f"周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
        out.append(mk("input",
                      f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                      f"它的面积是（ ）平方厘米", a * b,
                      "面积是图形所占平面的大小。",
                      "长方形面积用长乘宽来计算。",
                      f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("周长和面积的区别是（ ）",
                         "周长说的是边界的长度，面积说的是面的大小",
                         ["周长说的是面的大小，面积说的是边界的长度",
                          "周长和面积是一回事，只是叫法不同",
                          "周长说的是面的大小，面积也是面的大小"],
                         "想一想哪一段被量的是长度。",
                         "量一量图形的一周，再看看图形铺开占多大地方。",
                         "周长说的是边界的长度，面积说的是面的大小", lv=1))
    out.append(mk_choice("一个长方形的周长是 26 厘米，它的面积（ ）",
                         "不能确定，还要知道长和宽各是多少",
                         ["是 26 平方厘米", "比 26 大", "比 26 小"],
                         "周长相等的长方形，面积不一定相等。",
                         "想一想长宽接近时和差得远时，周长有什么不同。",
                         "只有周长不能确定面积，还要知道长和宽", lv=1))
    s = rng.randint(3, 12)
    a = rng.randint(3, 12)
    out.append(mk("input",
                  f"一个长方形的面积是 {s * a} 平方厘米，长是 {a} 厘米，"
                  f"宽是（ ）厘米", s,
                  "面积除以长就得到宽。",
                  "用面积去除以一条边。",
                  f"宽＝{s * a}÷{a}＝{s}（厘米）", lv=2))
    a = rng.randint(5, 12)
    b = rng.randint(3, 8)
    out.append(mk("input",
                  f"把一个长 {a} 厘米、宽 {b} 厘米的长方形剪一刀，"
                  f"分成两个小长方形，这两个小长方形的面积和是（ ）平方厘米", a * b,
                  "剪开只是把图形分开，分开前后占的地方一样多。",
                  "先算原来长方形的面积。",
                  f"原来面积＝{a}×{b}＝{a * b}（平方厘米），剪开后面积不变，"
                  f"还是 {a * b} 平方厘米", lv=2))
    out.append(mk_choice("同样大小的两个长方形，周长相等，它们的面积（ ）",
                         "不一定相等",
                         ["一定相等", "一定不相等", "无法比较"],
                         "周长相等只说明一圈的长短一样。",
                         "想一个又细又长的长方形和一个又粗又短的长方形。",
                         "周长相等的长方形面积可能相等，也可能不相等", lv=2))
    out.append(mk_choice("下面哪个量表示的是面的大小（ ）",
                         "面积",
                         ["周长", "长度", "高度"],
                         "面的大小和一圈的长度是两回事。",
                         "想想我们说“这块地有多大”时用的是什么量。",
                         "面积表示图形所占平面的大小", lv=2))
    out.append(g_corner_cut())
    out.append(g_scale_area())
    out.append(g_perim_area_order())
    out.append(g_two_shapes_area())
    out.append(g_reverse_area())
    return out


def gen_a2_3():
    """用线测量周长"""
    out = []
    p = rng.randint(14, 40)
    out.append(mk("input",
                  f"用一根细线沿着一个图形的边绕一圈，再把细线拉直，"
                  f"细线长 {p} 厘米，这个图形的周长是（ ）厘米", p,
                  "拉直后的细线长度就是图形一周的长度。",
                  "绕一圈用掉的长度正好是周长。",
                  f"细线绕图形一周后拉直长 {p} 厘米，"
                  f"所以周长是 {p} 厘米", lv=1))
    a = rng.randint(5, 12)
    b = rng.randint(3, 8)
    out.append(mk("input",
                  f"用细线绕一个长 {a} 厘米、宽 {b} 厘米的长方形一周，"
                  f"拉直后细线长 {2 * (a + b)} 厘米，"
                  f"这个长方形的宽是（ ）厘米", b,
                  "周长的一半是一条长加一条宽。",
                  "先用周长的一半减去长，就算出宽。",
                  f"长＋宽＝{2 * (a + b)}÷2＝{a + b}（厘米），"
                  f"宽＝{a + b}－{a}＝{b}（厘米）", lv=1))
    out.append(mk_choice("用线测量周长的正确方法是（ ）",
                         "用细线绕图形一圈，拉直后量出细线的长度",
                         ["用尺子量图形里面最长的一条线",
                          "用尺子量图形里面最短的一条线",
                          "把图形放在方格纸上数格子"],
                         "线要正好沿着图形的一圈走。",
                         "想一想线绕的是图形的哪一部分。",
                         "用细线沿图形边界绕一圈，拉直后量长度", lv=1))
    out.append(mk_choice("下面哪些图形可以用绕线的方法量周长（ ）",
                         "圆形和三角形都可以",
                         ["只有三角形可以", "只有圆形可以", "谁都不可以"],
                         "只要边界能沿着走一圈就可以。",
                         "想一想线能不能沿着这些图形的边走。",
                         "任何封闭图形都可以用绕线的方法量出周长", lv=1))
    a = rng.randint(6, 14)
    b = rng.randint(4, 10)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"用绳子绕它的边一圈需要（ ）厘米长的绳子", 2 * (a + b),
                  "绳子要够绕满一圈。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=2))
    out.append(mk("input",
                  f"绕一个图形一周用了 {p} 厘米长的绳子，"
                  f"这个图形的周长是（ ）厘米", p,
                  "用掉多少绳子就说明一周有多长。",
                  "绳子的长度和周长是一回事。",
                  f"绳子用完正好一圈，周长就是 {p} 厘米", lv=2))
    out.append(mk_choice("绕线量周长时，线一定要拉直，这样做是因为（ ）",
                         "拉直以后才能用尺子量出长度",
                         ["拉直以后图形更好看", "拉直以后线会变长",
                          "拉直以后线会变短"],
                         "尺子量的是两点之间的直线长度。",
                         "想一想弯曲的线能不能直接用尺子量。",
                         "拉直后线的长度就是周长，才能用尺子测量", lv=2))
    out.append(mk_choice("下面哪种做法不能量出图形的周长（ ）",
                         "只量图形里面最长的一条线",
                         ["用细线绕一圈再拉直量", "沿边界一段一段加起来量",
                          "把图形放在方格纸上数格子"],
                         "有些做法量到的不是一周的长度。",
                         "想一想量的是不是图形的一整圈。",
                         "只量里面最长的一条线量到的不是周长", lv=2))
    out.append(g_rope_perim())
    out.append(g_two_shapes_perim())
    out.append(g_corner_cut())
    out.append(g_notch_perim())
    out.append(g_perim_area_order())
    return out


def gen_a2_4():
    """圆规展开比较周长"""
    out = []
    a = rng.randint(5, 14)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"把一个长 {a} 厘米、宽 {b} 厘米的长方形的边依次展开在一条直线上，"
                  f"展开后这条线段长（ ）厘米", 2 * (a + b),
                  "展开以后所有边接成了一条线段。",
                  "四条边的长度加起来就是线段的长度。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
    a1, b1 = rng.randint(4, 12), rng.randint(3, 9)
    a2, b2 = rng.randint(4, 12), rng.randint(3, 9)
    p1, p2 = 2 * (a1 + b1), 2 * (a2 + b2)
    if p1 == p2:
        return gen_a2_4()
    out.append(mk("input",
                  f"两个长方形的边分别展开成两条线段，第一条长 {p1} 厘米，"
                  f"第二条长 {p2} 厘米，两条线段相差（ ）厘米", abs(p1 - p2),
                  "展开后的线段长度就是各自的周长。",
                  "用长的减去短的。",
                  f"{max(p1, p2)}－{min(p1, p2)}＝{abs(p1 - p2)}（厘米）", lv=1))
    out.append(mk_choice("把图形的边依次展开成一条线段，量得的长度是（ ）",
                         "这个图形的周长",
                         ["这个图形的面积", "这个图形的对角线",
                          "这个图形里最长的一条边"],
                         "展开的是图形的边。",
                         "想一想展开后这条线段是由哪几部分组成的。",
                         "展开后线段的长度正好是图形的周长", lv=1))
    out.append(mk_choice("两个图形展开后，第一条线段比第二条长，那么（ ）",
                         "第一个图形的周长比第二个长",
                         ["第一个图形的面积比第二个大",
                          "第二个图形的周长比第一个长",
                          "两个图形的面积一样大"],
                         "线段的长短就是周长的长短。",
                         "展开的线和周长是一一对应的。",
                         "线段长说明周长长，所以第一个图形的周长更长", lv=1))
    a, b = rng.randint(5, 13), rng.randint(4, 9)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的周长是（ ）厘米", 2 * (a + b),
                  "把四条边的长度加起来。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=2))
    out.append(mk("input",
                  f"一个图形有四条边，展开以后线段长 {p1} 厘米，"
                  f"其中一条边长 {a1} 厘米，和它相对的那条边长 {b1} 厘米，"
                  f"另外两条边长（ ）厘米", (p1 - a1 - b1) // 2,
                  "相对的两条边一样长。",
                  "先减去已知的两条边，再把剩下的平均分。",
                  f"剩下 {p1}－{a1}－{b1}＝{p1 - a1 - b1}（厘米），"
                  f"两条边一样长，每条 {p1 - a1 - b1}÷2＝{(p1 - a1 - b1) // 2}（厘米）", lv=2))
    out.append(mk_choice("比较两个图形的周长，可以把它们的边展开成线段（ ）",
                         "再比一比线段的长短",
                         ["再比一比图形的颜色", "再数一数图形的顶点",
                          "再比一比图形的位置"],
                         "展开是为了让周长变成看得见的长短。",
                         "想一想展开以后线段表示的是什么。",
                         "把边展开成线段后，线段的长短就是周长的长短", lv=2))
    out.append(mk_choice("一个长方形的边展开后线段长 {p1} 厘米，"
                         "这个长方形一定是（ ）".format(p1=p1),
                         "周长是 {p1} 厘米的长方形".format(p1=p1),
                         ["面积是 {p1} 平方厘米的长方形".format(p1=p1),
                          "对角线是 {p1} 厘米的长方形".format(p1=p1),
                          "面积和周长相等的正方形".format(p1=p1)],
                         "线段长是周长，和面积没有关系。",
                         "想一想展开的是哪一部分。",
                         "展开后的线段长就是周长，所以周长是 {p1} 厘米".format(p1=p1), lv=2))
    out.append(g_two_shapes_perim())
    out.append(g_notch_perim())
    out.append(g_corner_cut())
    out.append(g_puzzle_perim())
    out.append(g_perim_area_order())
    return out


def gen_a2_5():
    """组合图形的周长"""
    out = []
    for i in range(2):
        a = rng.randint(8, 16)
        b = rng.randint(5, 10)
        c = rng.randint(2, a - 3)
        d = rng.randint(2, b - 3)
        out.append(mk("input",
                      f"一个长 {a} 厘米、宽 {b} 厘米的长方形，"
                      f"从一个角上剪去一个长 {c} 厘米、宽 {d} 厘米的小长方形，"
                      f"剩下这个图形的周长是（ ）厘米", 2 * (a + b),
                      "从角上剪掉一块，两条边变短，新添的两条边正好补上。",
                      "先算原长方形的周长，再想想剪掉以后边长怎么变。",
                      f"原来周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米），"
                      f"剪后长＝{a}－{c}＋{d}＝{a - c + d}，宽＝{b}－{d}＋{c}＝{b - d + c}，"
                      f"周长＝（{a - c + d}＋{b - d + c}）×2＝{2 * (a + b)}（厘米）", lv=1))
    out.append(mk_choice("求组合图形的周长时，下面哪句话是对的（ ）",
                         "沿着图形的外轮廓走一圈，把这一圈的长度加起来",
                         ["把图形的所有边都加起来",
                          "把图形里面的边也算进去",
                          "只看图形最长的那条边"],
                         "内部的小边是在图形里面的。",
                         "想一想拿绳子沿图形外面绕一圈会经过哪些边。",
                         "求组合图形的周长要沿外轮廓走一圈", lv=1))
    out.append(mk_choice("一个长方形从中间剪开，分成两个小长方形，"
                         "两个小长方形的周长和与原来的周长比（ ）",
                         "周长和比原来的周长长",
                         ["周长和与原来的周长相等", "周长和比原来的周长短",
                          "周长和无法比较"],
                         "剪开以后多出了两条边。",
                         "想一想剪开的地方多出了什么。",
                         "剪开以后多出两条边，所以周长和变长了", lv=1))
    a = rng.randint(9, 17)
    b = rng.randint(5, 10)
    d = rng.randint(2, b - 2)
    out.append(mk("input",
                  f"一个长 {a} 厘米、宽 {b} 厘米的长方形，"
                  f"从一条长边的中间剪去一个深 {d} 厘米的缺口，"
                  f"剩下图形的周长是（ ）厘米", 2 * (a + b) + 2 * d,
                  "缺口让边界上多出两条竖边。",
                  "先算原来长方形的周长，再加上多出来的两条边。",
                  f"原来周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米），"
                  f"多出两条 {d} 厘米的边，{2 * (a + b)}＋{d}＋{d}＝{2 * (a + b) + 2 * d}（厘米）",
                  lv=2))
    a = rng.randint(5, 12)
    b = rng.randint(4, 9)
    c = rng.randint(5, 12)
    out.append(mk("input",
                  f"把一个长 {a} 厘米、宽 {b} 厘米的长方形和一个长 {c} 厘米、"
                  f"宽 {b} 厘米的长方形拼在一起，"
                  f"拼成的大长方形的周长是（ ）厘米", 2 * (a + c + b),
                  "拼在中间的那条边藏到里面去了。",
                  "先算拼成的长方形长和宽各是多少。",
                  f"拼成的长方形长 {a}＋{c}＝{a + c}（厘米），宽 {b} 厘米，"
                  f"周长＝（{a + c}＋{b}）×2＝{2 * (a + c + b)}（厘米）", lv=2))
    out.append(mk_choice("组合图形的面积，应该怎样求（ ）",
                         "也可以先算外轮廓的大图形，再减去里面的部分",
                         ["只要把每条边乘起来就行",
                          "把图形拆开以后只算一块的面积",
                          "数一数图形有几个顶点就行"],
                         "面积也有拆开和合起来两种做法。",
                         "想一想能不能把图形变成容易算的样子。",
                         "组合图形的面积可以用加减法求", lv=2))
    out.append(mk_choice("一个组合图形沿外轮廓走一圈，"
                         "遇到的边一共是（ ）",
                         "外轮廓上的全部边",
                         ["图形内画出的所有线段", "图形的所有边包括内部的",
                          "只算最长的三条边"],
                         "内部的线段不属于外轮廓。",
                         "拿绳子绕图形外面一圈，看会碰到哪些边。",
                         "只算外轮廓上的边，内部的边不算", lv=2))
    out.append(g_notch_perim())
    out.append(g_corner_cut())
    out.append(g_puzzle_perim())
    out.append(g_two_shapes_perim())
    out.append(g_reverse_perim())
    return out


def gen_a2_6():
    """长方形周长的计算"""
    out = []
    for i in range(2):
        a = rng.randint(6, 16)
        b = rng.randint(3, 11)
        out.append(mk("input",
                      f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                      f"它的周长是（ ）厘米", 2 * (a + b),
                      "长方形有两条长和两条宽。",
                      "先把长和宽加起来，再乘二。",
                      f"周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
    out.append(mk_choice("长方形周长的计算公式是（ ）",
                         "长方形周长＝（长＋宽）×2",
                         ["长方形周长＝长×宽", "长方形周长＝长＋宽",
                          "长方形周长＝长×2＋宽×2÷2"],
                         "想想四条边是怎么排的。",
                         "两条长加两条宽可以先合并。",
                         "长方形周长＝（长＋宽）×2", lv=1))
    out.append(mk_choice("一个长方形的长增加 1 厘米，宽不变，它的周长（ ）",
                         "增加 2 厘米",
                         ["增加 1 厘米", "增加 4 厘米", "不变"],
                         "长方形有两条长。",
                         "想一想长方形有几条长边。",
                         "长增加 1 厘米，两条长就一共增加 2 厘米", lv=1))
    a = rng.randint(5, 14)
    b = rng.randint(3, 9)
    p = 2 * (a + b)
    out.append(mk("input",
                  f"一个长方形的周长是 {p} 厘米，长是 {a} 厘米，"
                  f"宽是（ ）厘米", p // 2 - a,
                  "周长的一半是一条长加一条宽。",
                  "先算出长加宽是多少，再减去长。",
                  f"长＋宽＝{p}÷2＝{p // 2}（厘米），"
                  f"宽＝{p // 2}－{a}＝{p // 2 - a}（厘米）", lv=2))
    out.append(mk("input",
                  f"一个长方形花坛长 {a} 米、宽 {b} 米，"
                  f"在四周围一圈栅栏，需要栅栏（ ）米", 2 * (a + b),
                  "栅栏沿着四边走一圈。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（米）", lv=2))
    out.append(mk_choice("一个长方形的周长是 30 厘米，长是 9 厘米，"
                         "宽是（ ）",
                         "6 厘米",
                         ["12 厘米", "15 厘米", "21 厘米"],
                         "先求出一条长加一条宽。",
                         "周长的一半减去长就是宽。",
                         "长＋宽＝30÷2＝15（厘米），宽＝15－9＝6（厘米）", lv=2))
    out.append(mk_choice("周长相等的长方形，下面说法正确的是（ ）",
                         "它们的面积不一定相等",
                         ["它们的面积一定相等", "它们的面积一定不相等",
                          "面积和长宽没有关系"],
                         "长宽的搭配不同，周长可以一样。",
                         "想一个细长的长方形和一个扁一些的长方形。",
                         "周长相等的长方形面积可能不等", lv=2))
    out.append(g_reverse_perim())
    out.append(g_notch_perim())
    out.append(g_corner_cut())
    out.append(g_puzzle_perim())
    out.append(g_perim_area_order())
    return out


def gen_a2_7():
    """正方形周长的计算"""
    out = []
    for i in range(2):
        a = rng.randint(3, 20)
        out.append(mk("input",
                      f"一个正方形的边长是 {a} 厘米，"
                      f"它的周长是（ ）厘米", 4 * a,
                      "正方形有四条一样长的边。",
                      "边长乘以边数。",
                      f"周长＝{a}×4＝{4 * a}（厘米）", lv=1))
    out.append(mk_choice("正方形周长的计算公式是（ ）",
                         "正方形周长＝边长×4",
                         ["正方形周长＝边长×2", "正方形周长＝边长×边长",
                          "正方形周长＝边长＋边长"],
                         "正方形有四条相等的边。",
                         "把四条边的长度加起来。",
                         "正方形周长＝边长×4", lv=1))
    out.append(mk_choice("一个正方形的边长增加 1 厘米，它的周长（ ）",
                         "增加 4 厘米",
                         ["增加 1 厘米", "增加 2 厘米", "不变"],
                         "正方形有四条边。",
                         "想一想边长出现在周长的算式里几次。",
                         "边长增加 1 厘米，周长增加 4 厘米", lv=1))
    a = rng.randint(3, 20)
    out.append(mk("input",
                  f"一个正方形的周长是 {4 * a} 厘米，"
                  f"它的边长是（ ）厘米", a,
                  "周长是边长的四倍。",
                  "用周长除以正方形的边数。",
                  f"边长＝{4 * a}÷4＝{a}（厘米）", lv=2))
    a = rng.randint(3, 12)
    out.append(mk("input",
                  f"用一根 {4 * a} 厘米长的铁丝围成一个正方形，"
                  f"这个正方形的边长是（ ）厘米", a,
                  "铁丝的长度就是正方形的周长。",
                  "先用周长除以四，得到边长。",
                  f"边长＝{4 * a}÷4＝{a}（厘米）", lv=2))
    out.append(mk_choice("一个正方形的周长是 36 厘米，它的边长是（ ）",
                         "9 厘米",
                         ["6 厘米", "12 厘米", "18 厘米"],
                         "正方形的周长是边长的四倍。",
                         "用周长除以四。",
                         "边长＝36÷4＝9（厘米）", lv=2))
    out.append(mk_choice("正方形的周长和边长相比，下面说法正确的是（ ）",
                         "周长总是边长的四倍",
                         ["周长和边长一样大", "周长总是比边长小",
                          "边长总是周长的四倍"],
                         "正方形有四条一样的边。",
                         "把四条边都加起来看看。",
                         "正方形周长＝边长×4", lv=2))
    out.append(g_reverse_sq_perim())
    out.append(g_puzzle_perim())
    out.append(g_corner_cut())
    out.append(g_two_shapes_perim())
    out.append(g_scale_area())
    return out


def gen_a2_8():
    """剪拼后的周长面积"""
    out = []
    a = rng.randint(5, 14)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一个长 {a} 厘米、宽 {b} 厘米的长方形，"
                  f"剪一刀分成两个小长方形，这两个小长方形的面积和是（ ）平方厘米", a * b,
                  "剪开只是把图形分开。",
                  "先算原来长方形的面积。",
                  f"原来面积＝{a}×{b}＝{a * b}（平方厘米），剪开以后面积不变", lv=1))
    a = rng.randint(5, 14)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一个长 {a} 厘米、宽 {b} 厘米的长方形，"
                  f"它的周长是（ ）厘米", 2 * (a + b),
                  "把四条边的长度加起来。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
    out.append(mk_choice("把一个长方形剪成两个图形，下面说法正确的是（ ）",
                         "面积不变，周长可能会变",
                         ["面积和周长都不变", "面积和周长都会变",
                          "面积会变，周长不变"],
                         "剪拼改变的是边，不是占的地方。",
                         "想一想剪的时候有没有多出边来。",
                         "剪拼后面积不变，周长可能变长或变短", lv=1))
    out.append(mk_choice("两个完全一样的正方形拼成一个长方形，"
                         "和原来比周长（ ）",
                         "变长了",
                         ["变短了", "不变", "一样长"],
                         "拼在一起的时候有一条边藏到里面。",
                         "把两个正方形的周长加起来，再和拼成后的比一比。",
                         "两个正方形的周长和比拼成后的长方形周长长", lv=1))
    a = rng.randint(3, 8)
    b = rng.randint(3, 8)
    out.append(mk("input",
                  f"两个边长都是 {a} 厘米的正方形拼成一个长方形，"
                  f"拼成的长方形面积是（ ）平方厘米", 2 * a * a,
                  "拼起来的面积是两个正方形面积的和。",
                  "先算一个正方形的面积，再乘二。",
                  f"一个正方形面积＝{a}×{a}＝{a * a}（平方厘米），"
                  f"两个是 {a * a}×2＝{2 * a * a}（平方厘米）", lv=2))
    a = rng.randint(3, 8)
    out.append(mk("input",
                  f"两个边长都是 {a} 厘米的正方形拼成一个长方形，"
                  f"拼成的长方形周长是（ ）厘米", 2 * (2 * a + a),
                  "拼成的长方形长是两条边长，宽是一条边长。",
                  "先想拼成的长方形长和宽各是多少。",
                  f"长＝{a}×2＝{2 * a}（厘米），宽＝{a} 厘米，"
                  f"周长＝（{2 * a}＋{a}）×2＝{2 * (2 * a + a)}（厘米）", lv=2))
    out.append(mk_choice("剪拼以后周长变长，最常见的原因是（ ）",
                         "剪的时候多出了两条边",
                         ["剪的时候少了两条边", "剪的时候图形变小了",
                          "剪的时候面积变大了"],
                         "周长的变化来自边。",
                         "数一数剪完以后边上多出了什么。",
                         "剪拼后多出两条边，周长就变长", lv=2))
    out.append(mk_choice("一个长方形剪一刀，正好分成两个完全一样的正方形，"
                         "这两个正方形的周长和与原来的周长比（ ）",
                         "周长和比原来的周长长",
                         ["周长和与原来的周长相等", "周长和比原来的周长短",
                          "面积和周长都比原来小"],
                         "剪开的地方会多出两条边。",
                         "想一想剪开以后边上多出了什么。",
                         "剪开以后多出两条边，周长和比原来长", lv=2))
    out.append(g_corner_cut())
    out.append(g_notch_perim())
    out.append(g_puzzle_perim())
    out.append(g_scale_area())
    out.append(g_perim_area_order())
    return out


def gen_a2_9():
    """面积大小的比较"""
    out = []
    a1, b1 = rng.randint(4, 12), rng.randint(3, 9)
    a2, b2 = rng.randint(4, 12), rng.randint(3, 9)
    if a1 * b1 == a2 * b2:
        a2 = a2 + 1
    s1, s2 = a1 * b1, a2 * b2
    correct = "第一个长方形的面积大" if s1 > s2 else "第二个长方形的面积大"
    out.append(mk_choice(
        f"一个长方形长 {a1} 厘米、宽 {b1} 厘米，另一个长方形长 {a2} 厘米、"
        f"宽 {b2} 厘米，（ ）",
        correct,
        [x for x in ("第一个长方形的面积大", "第二个长方形的面积大", "两个长方形面积一样大")
         if x != correct],
        "先算出两个长方形的面积再比较。",
        "两个长方形都是长乘宽。",
        f"第一个面积＝{a1}×{b1}＝{s1}（平方厘米），"
        f"第二个面积＝{a2}×{b2}＝{s2}（平方厘米），所以{correct}", lv=1))
    a, b = rng.randint(4, 12), rng.randint(3, 9)
    out.append(mk("input",
                  f"用边长 1 厘米的小正方形铺满一个长 {a} 厘米、宽 {b} 厘米的长方形，"
                  f"一共需要（ ）个小正方形", a * b,
                  "一个小正方形代表一平方厘米。",
                  "沿着长能摆几个，沿着宽能摆几个。",
                  f"{a}×{b}＝{a * b}（个）", lv=1))
    out.append(mk_choice("比较两个图形的面积大小，下面做法正确的是（ ）",
                         "用同样大的方格纸铺满两个图形，看铺的格子数",
                         ["看两个图形谁看起来更大",
                          "谁画得高谁的面积就大",
                          "比较两个图形的边长总和"],
                         "要公平地比，就用一样的单位。",
                         "想一想怎样才能公平地比较两个图形。",
                         "用同样大的单位正方形铺满图形再比较", lv=1))
    out.append(mk_choice("一个长方形和一个正方形的面积相等，"
                         "那么它们的周长（ ）",
                         "不一定相等",
                         ["一定相等", "一定不相等", "无法判断图形形状"],
                         "面积相等不代表一圈的长度相等。",
                         "想一想周长和面积各由什么决定。",
                         "面积相等的长方形和正方形周长不一定相等", lv=1))
    a, b = rng.randint(5, 13), rng.randint(4, 9)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积是图形所占平面的大小。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=2))
    a1, b1 = rng.randint(4, 12), rng.randint(3, 9)
    a2, b2 = rng.randint(4, 12), rng.randint(3, 9)
    if a1 * b1 == a2 * b2:
        a2 += 1
    out.append(mk("input",
                  f"一个长方形长 {a1} 厘米、宽 {b1} 厘米，另一个长方形长 {a2} 厘米、"
                  f"宽 {b2} 厘米，它们的面积相差（ ）平方厘米",
                  abs(a1 * b1 - a2 * b2),
                  "先分别算出两个面积，再比较。",
                  "两个长方形都是长乘宽。",
                  f"第一个面积＝{a1}×{b1}＝{a1 * b1}（平方厘米），"
                  f"第二个面积＝{a2}×{b2}＝{a2 * b2}（平方厘米），"
                  f"相差 {abs(a1 * b1 - a2 * b2)}（平方厘米）", lv=2))
    out.append(mk_choice("一个长方形的周长是 20 厘米，"
                         "把它拉长以后周长不变，它的面积会（ ）",
                         "变大",
                         ["变小", "不变", "先变大再变小"],
                         "周长不变而长宽更接近，面积就更大。",
                         "想一个长得很扁的长方形和一个接近正方形的长方形。",
                         "周长不变时越接近正方形面积越大", lv=2))
    out.append(mk_choice("下面哪个方法能公平地比较两个图形的面积（ ）",
                         "把它们放在同样的方格纸上数格子",
                         ["用眼睛看谁大", "比一比谁的周长长",
                          "量一量谁的高度高"],
                         "比较要用一样的东西。",
                         "想一想怎样把面积变成可以数的东西。",
                         "用同样大小的方格铺满再数格子才公平", lv=2))
    out.append(g_two_shapes_area())
    out.append(g_unit_count())
    out.append(g_scale_area())
    out.append(g_frame_area())
    out.append(g_perim_area_order())
    return out


def gen_a2_10():
    """统一的面积单位"""
    out = []
    out.append(mk_choice("为什么要用统一的面积单位（ ）",
                         "只有单位一样，面积才能比较和计算",
                         ["单位越好看越容易算", "单位统一了图形更好看",
                          "因为不同的图形本来就该用不同的单位"],
                         "比一比的时候要用同一把尺子。",
                         "想一想用不同的单位能不能公平地比。",
                         "统一单位才能公平地比较、计算面积", lv=1))
    a = rng.randint(4, 12)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"用平方厘米作单位，它的面积是（ ）平方厘米", a * b,
                  "边长用厘米，面积就用平方厘米。",
                  "面积是长乘宽。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("下面哪个面积单位用起来最方便（ ）",
                         "量教室地面用平方米，量橡皮大小用平方厘米",
                         ["量教室地面用平方厘米，量橡皮大小用平方米",
                          "量教室地面用平方米，量橡皮大小也用平方米",
                          "量橡皮大小用厘米，量教室地面也用厘米"],
                         "单位要跟东西的大小相配。",
                         "想一想教室和橡皮哪个大得多。",
                         "大东西用大单位，小东西用小单位", lv=1))
    out.append(mk_choice("面积单位是（ ）",
                         "用来表示面的大小",
                         ["用来表示一周的长度", "用来表示东西有多重",
                          "用来表示东西有多高"],
                         "面积是平面上占的地方。",
                         "想想长和宽合起来是什么。",
                         "面积单位用来表示图形所占平面的大小", lv=1))
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积是图形所占平面的大小。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=2))
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a} 平方分米 = （ ）平方厘米", a * 100,
                  "相邻两个面积单位之间的进率是一百。",
                  "大单位换成小单位要乘进率。",
                  f"1 平方分米＝100 平方厘米，所以 {a} 平方分米＝{a}×100＝{a * 100} 平方厘米",
                  lv=2))
    out.append(mk_choice("下面说法正确的是（ ）",
                         "长度用厘米、面积用平方厘米，不能混用",
                         ["长度用平方厘米、面积用厘米",
                          "长度和面积可以用同一个单位",
                          "面积可以用厘米作单位"],
                         "两个量量的东西不一样。",
                         "想一想围一圈和铺一面有什么不同。",
                         "长度单位表示长度，面积单位表示面积，不能互换", lv=2))
    out.append(mk_choice("测量一张课桌面的面积，用（ ）作单位比较合适",
                         "平方分米",
                         ["平方毫米", "平方千米", "平方米"],
                         "要看东西有多大。",
                         "想一想课桌面大约有多大。",
                         "课桌面的大小用平方分米比较合适", lv=2))
    out.append(g_convert_chain())
    out.append(g_unit_count())
    out.append(g_frame_area())
    out.append(g_tile_area())
    out.append(g_estimate_area())
    return out


def gen_a2_11():
    """用平方厘米量面积"""
    out = []
    for i in range(2):
        a = rng.randint(3, 10)
        b = rng.randint(2, 8)
        out.append(mk("input",
                      f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                      f"用边长 1 厘米的小正方形铺满，"
                      f"一共需要（ ）个小正方形", a * b,
                      "一个小正方形就是一个平方厘米。",
                      "沿着长摆一摆，沿着宽摆一摆。",
                      f"{a}×{b}＝{a * b}（个）", lv=1))
    out.append(mk_choice("1 平方厘米表示的是（ ）",
                         "边长 1 厘米的正方形的面积",
                         ["边长 1 米的正方形的面积", "边长 1 厘米的长方形的面积",
                          "长 1 厘米、宽 1 厘米的图形的周长"],
                         "面积单位要用正方形来定义。",
                         "想一想正方形的边长是多少。",
                         "1 平方厘米就是边长 1 厘米的正方形所占的面积", lv=1))
    out.append(mk_choice("一个图形用同样大的方格铺满，铺了 18 个小方格，"
                         "它的面积是（ ）",
                         "18 平方厘米",
                         ["18 厘米", "6 平方厘米", "36 平方厘米"],
                         "每一个小方格代表一个平方厘米。",
                         "铺的格子数就是面积数。",
                         "18 个 1 平方厘米合起来是 18 平方厘米", lv=1))
    a = rng.randint(3, 10)
    b = rng.randint(2, 8)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积就是数一数里面有多少个平方厘米。",
                  "沿着长和宽各能摆几个小正方形。",
                  f"{a}×{b}＝{a * b}（平方厘米）", lv=2))
    a = rng.randint(4, 12)
    out.append(mk("input",
                  f"一个图形里有 {a} 个边长 1 厘米的小正方形，"
                  f"这个图形的面积是（ ）平方厘米", a,
                  "一个小正方形就是一个平方厘米。",
                  "把格子的个数直接写成面积。",
                  f"{a} 个 1 平方厘米合起来是 {a} 平方厘米", lv=2))
    out.append(mk_choice("用方格纸量面积时，下面哪种做法是对的（ ）",
                         "不满一格的部分也要估出来，合起来算",
                         ["不满一格的部分直接不算",
                          "只数完整的格子就当作全部面积",
                          "把图形外面的格子也算进去"],
                         "真实的面积不会正好都是整格。",
                         "想一想图形边上多半格的部分怎么办。",
                         "不满一格的部分要估出来一起算", lv=2))
    out.append(mk_choice("下面哪个图形的面积可以用一个平方厘米作单位来量（ ）",
                         "一张邮票",
                         ["一间教室", "一块操场", "一个足球场"],
                         "要看东西有多大。",
                         "想一想哪个东西比较小。",
                         "邮票的大小用平方厘米作单位比较合适", lv=2))
    out.append(g_unit_count())
    out.append(g_frame_area())
    out.append(g_two_shapes_area())
    out.append(g_scale_area())
    out.append(g_tile_area())
    return out


def gen_a2_12():
    """长方形的面积公式"""
    out = []
    for i in range(2):
        a = rng.randint(4, 14)
        b = rng.randint(3, 11)
        out.append(mk("input",
                      f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                      f"它的面积是（ ）平方厘米", a * b,
                      "面积是图形所占平面的大小。",
                      "长方形面积用长乘宽来计算。",
                      f"面积＝长×宽＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("长方形面积的计算公式是（ ）",
                         "长方形面积＝长×宽",
                         ["长方形面积＝长＋宽", "长方形面积＝（长＋宽）×2",
                          "长方形面积＝长×宽×2"],
                         "面积和周长的算法不一样。",
                         "用一行一列的小正方形去摆一摆。",
                         "长方形面积＝长×宽", lv=1))
    a = rng.randint(3, 12)
    b = rng.randint(3, 10)
    out.append(mk("input",
                  f"一个长方形的面积是 {a * b} 平方厘米，长是 {a} 厘米，"
                  f"宽是（ ）厘米", b,
                  "面积除以长就得到宽。",
                  "用面积去除以一条边。",
                  f"宽＝{a * b}÷{a}＝{b}（厘米）", lv=1))
    a = rng.randint(3, 12)
    b = rng.randint(3, 10)
    out.append(mk("input",
                  f"一个长方形的面积是 {a * b} 平方厘米，宽是 {b} 厘米，"
                  f"长是（ ）厘米", a,
                  "面积除以宽就得到长。",
                  "用面积去除以一条边。",
                  f"长＝{a * b}÷{b}＝{a}（厘米）", lv=2))
    a = rng.randint(3, 9)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一块长方形玻璃长 {a} 分米、宽 {b} 分米，"
                  f"它的面积是（ ）平方分米", a * b,
                  "边长用分米，面积就用平方分米。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方分米）", lv=2))
    out.append(mk_choice("长方形的面积与下面的哪个量无关（ ）",
                         "周长",
                         ["长", "宽", "长和宽的乘积"],
                         "面积由长和宽决定。",
                         "想想改变长和宽会怎么样影响面积。",
                         "长方形的面积只与长和宽有关，与周长无关", lv=2))
    out.append(mk_choice("一个长方形的长扩大到原来的 2 倍，宽不变，"
                         "它的面积（ ）",
                         "扩大到原来的 2 倍",
                         ["扩大到原来的 4 倍", "扩大到原来的 3 倍", "不变"],
                         "面积是长乘宽。",
                         "长变了以后面积乘了几。",
                         "宽不变、长乘二，面积也乘二", lv=2))
    out.append(g_reverse_area())
    out.append(g_tile_area())
    out.append(g_frame_area())
    out.append(g_scale_area())
    out.append(g_estimate_area())
    return out


def gen_a2_13():
    """正方形的面积公式"""
    out = []
    for i in range(2):
        a = rng.randint(3, 15)
        out.append(mk("input",
                      f"一个正方形的边长是 {a} 厘米，"
                      f"它的面积是（ ）平方厘米", a * a,
                      "面积是图形所占平面的大小。",
                      "正方形面积等于边长乘边长。",
                      f"面积＝边长×边长＝{a}×{a}＝{a * a}（平方厘米）", lv=1))
    out.append(mk_choice("正方形面积的计算公式是（ ）",
                         "正方形面积＝边长×边长",
                         ["正方形面积＝边长×4", "正方形面积＝边长×2",
                          "正方形面积＝边长＋边长"],
                         "面积是铺满图形需要多少个小方格。",
                         "想一想一行摆几个、一列摆几个。",
                         "正方形面积＝边长×边长", lv=1))
    out.append(mk_choice("正方形的面积与下面哪个量有关（ ）",
                         "边长",
                         ["周长", "边长和周长的差", "图形的颜色"],
                         "面积是由哪一段长度决定的。",
                         "想一想那一条变长以后铺的方格数怎么变。",
                         "正方形的面积只与边长有关", lv=1))
    a = rng.randint(3, 15)
    out.append(mk("input",
                  f"一个正方形的面积是 {a * a} 平方厘米，"
                  f"它的边长是（ ）厘米", a,
                  "面积是边长乘边长。",
                  "想一想哪两个相同的数相乘正好是这个面积。",
                  f"因为 {a}×{a}＝{a * a}，所以边长是 {a} 厘米", lv=2))
    a = rng.randint(3, 10)
    out.append(mk("input",
                  f"用边长 {a} 厘米的地砖铺一个正方形客厅，"
                  f"正好铺 {a} 行 {a} 列，这个客厅的面积是（ ）平方厘米", a * a,
                  "一共铺了多少块地砖就是多少平方厘米。",
                  "把行数和列数相乘。",
                  f"{a}×{a}＝{a * a}（平方厘米）", lv=2))
    a = rng.randint(3, 10)
    out.append(mk("input",
                  f"一个正方形的边长是 {a} 厘米，"
                  f"它的周长是（ ）厘米", 4 * a,
                  "正方形有四条一样长的边。",
                  "边长乘以边数。",
                  f"周长＝{a}×4＝{4 * a}（厘米）", lv=2))
    out.append(mk_choice("一个正方形的面积是 36 平方厘米，它的边长是（ ）",
                         "6 厘米",
                         ["18 厘米", "12 厘米", "9 厘米"],
                         "边长乘自己正好等于这个面积。",
                         "想一想两个相同的数相乘得三十六。",
                         "边长＝6（厘米），因为 6×6＝36", lv=2))
    out.append(g_reverse_sq_area())
    out.append(g_tile_area())
    out.append(g_puzzle_perim())
    out.append(g_scale_area())
    out.append(g_estimate_area())
    return out


def gen_a2_14():
    """周长与面积的综合"""
    out = []
    a = rng.randint(5, 14)
    b = rng.randint(3, 10)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的周长是（ ）厘米", 2 * (a + b),
                  "把四条边的长度加起来。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积是图形所占平面的大小。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("下面各式中，单位和图形配对正确的是（ ）",
                         "正方形的周长用厘米，正方形的面积用平方厘米",
                         ["正方形的周长用平方厘米，正方形的面积用厘米",
                          "正方形的周长和面积都用厘米",
                          "正方形的周长和面积都用平方厘米"],
                         "一圈长度和一面大小，量的东西不同。",
                         "想一想周长和面积各自表示什么。",
                         "周长是长度用厘米，面积是面的大小用平方厘米", lv=1))
    out.append(mk_choice("一个长方形和一个正方形的周长相等，"
                         "它们的面积（ ）",
                         "不一定相等",
                         ["一定相等", "一定不相等", "无法比较"],
                         "周长一样不代表形状一样。",
                         "想一想长宽的搭配不同会怎么样。",
                         "周长相等的两个图形面积可能不等", lv=1))
    a = rng.randint(6, 15)
    b = rng.randint(4, 10)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积是图形所占平面的大小。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=2))
    out.append(mk("input",
                  f"一个正方形的边长是 {a} 厘米，"
                  f"它的周长是（ ）厘米", 4 * a,
                  "正方形有四条一样长的边。",
                  "边长乘以边数。",
                  f"周长＝{a}×4＝{4 * a}（厘米）", lv=2))
    out.append(mk_choice("下面关于周长和面积的说法，正确的是（ ）",
                         "同一个图形的周长和面积是两个不同的量",
                         ["同一个图形的周长和面积总是一样的",
                          "同一个图形的周长一定比面积大",
                          "同一个图形的面积一定比周长大"],
                         "两个量量的东西不一样。",
                         "分别想一个长条形的例子。",
                         "周长和面积意义不同，不能互相代替", lv=2))
    out.append(mk_choice("要求一个长方形窗户的玻璃面积，"
                         "下面做法正确的是（ ）",
                         "量出长和宽，再相乘",
                         ["量出长和宽，再相加",
                          "量出长和宽，再都乘二",
                          "只要量出周长就够了"],
                         "面积和周长的算法不同。",
                         "想一想玻璃铺满多大地方。",
                         "面积＝长×宽，先量长和宽再相乘", lv=2))
    out.append(g_perim_area_order())
    out.append(g_two_shapes_perim())
    out.append(g_notch_perim())
    out.append(g_corner_cut())
    out.append(g_scale_area())
    return out


def gen_a2_15():
    """平方分米"""
    out = []
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a} 平方分米 = （ ）平方厘米", a * 100,
                  "相邻两个面积单位之间的进率是一百。",
                  "大单位换成小单位要乘进率。",
                  f"1 平方分米＝100 平方厘米，所以 {a} 平方分米＝{a}×100＝{a * 100} 平方厘米",
                  lv=1))
    out.append(mk_choice("1 平方分米表示的是（ ）",
                         "边长 1 分米的正方形的面积",
                         ["边长 1 厘米的正方形的面积", "边长 1 米的正方形的面积",
                          "长 1 分米、宽 1 米的图形的周长"],
                         "面积单位用正方形来定义。",
                         "想一想边长一分米有多大。",
                         "1 平方分米是边长 1 分米的正方形所占的面积", lv=1))
    a = rng.randint(3, 9)
    b = rng.randint(2, 8)
    out.append(mk("input",
                  f"一块长方形玻璃长 {a} 分米、宽 {b} 分米，"
                  f"它的面积是（ ）平方分米", a * b,
                  "边长用分米，面积就用平方分米。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方分米）", lv=1))
    out.append(mk_choice("下面哪个物体的面积用平方分米作单位比较合适（ ）",
                         "一张课桌面",
                         ["一间教室", "一块操场", "一个足球场"],
                         "要看东西有多大。",
                         "想一想课桌面和教室差多少。",
                         "课桌面的大小用平方分米比较合适", lv=1))
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a * 100} 平方厘米 = （ ）平方分米", a,
                  "小单位换成大单位要除以进率。",
                  "除以一百就是换成平方分米。",
                  f"1 平方分米＝100 平方厘米，{a * 100}÷100＝{a}（平方分米）", lv=2))
    a = rng.randint(3, 9)
    b = rng.randint(2, 8)
    out.append(mk("input",
                  f"一个长方形长 {a} 分米、宽 {b} 分米，"
                  f"它的面积是（ ）平方厘米", a * b * 100,
                  "先用分米算出平方分米，再换成平方厘米。",
                  "面积单位之间进率是一百。",
                  f"面积＝{a}×{b}＝{a * b}（平方分米）＝{a * b}×100＝{a * b * 100}（平方厘米）",
                  lv=2))
    out.append(mk_choice("一个正方形的边长是 1 分米，它的面积是（ ）",
                         "1 平方分米",
                         ["1 平方厘米", "1 分米", "4 平方分米"],
                         "边长一分米的正方形有多大。",
                         "面积单位是平方分米。",
                         "边长 1 分米的正方形面积是 1 平方分米", lv=2))
    out.append(mk_choice("下面关于平方分米的说法，正确的是（ ）",
                         "平方米比平方分米大，平方厘米比平方分米小",
                         ["平方厘米比平方分米大", "平方分米是最大的面积单位",
                          "平方米比平方厘米小"],
                         "面积单位也有大小。",
                         "想一想常见的长度单位谁大谁小。",
                         "平方米＞平方分米＞平方厘米", lv=2))
    out.append(g_convert_chain())
    out.append(g_unit_count())
    out.append(g_tile_area())
    out.append(g_frame_area())
    out.append(g_estimate_area())
    return out


def gen_a2_16():
    """平方米"""
    out = []
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a} 平方米 = （ ）平方分米", a * 100,
                  "相邻两个面积单位之间的进率是一百。",
                  "大单位换成小单位要乘进率。",
                  f"1 平方米＝100 平方分米，所以 {a} 平方米＝{a}×100＝{a * 100} 平方分米",
                  lv=1))
    out.append(mk_choice("1 平方米表示的是（ ）",
                         "边长 1 米的正方形的面积",
                         ["边长 1 分米的正方形的面积", "边长 1 厘米的正方形的面积",
                          "长 1 米、宽 1 米的图形的周长"],
                         "面积单位要用正方形来定义。",
                         "想一想边长一米有多大。",
                         "1 平方米是边长 1 米的正方形所占的面积", lv=1))
    a = rng.randint(5, 11)
    b = rng.randint(4, 8)
    out.append(mk("input",
                  f"一间教室长 {a} 米、宽 {b} 米，"
                  f"它的面积是（ ）平方米", a * b,
                  "边长用米，面积就用平方米。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方米）", lv=1))
    out.append(mk_choice("下面哪个面积用平方米作单位比较合适（ ）",
                         "一间教室的地面",
                         ["一张邮票", "一块橡皮", "课本的一个小方格"],
                         "要看东西有多大。",
                         "想一想哪个东西大得多。",
                         "教室地面的大小用平方米作单位比较合适", lv=1))
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a * 100} 平方分米 = （ ）平方米", a,
                  "小单位换成大单位要除以进率。",
                  "除以一百就是换成平方米。",
                  f"1 平方米＝100 平方分米，{a * 100}÷100＝{a}（平方米）", lv=2))
    a = rng.randint(4, 11)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一间教室长 {a} 米、宽 {b} 米，"
                  f"它的面积是（ ）平方分米", a * b * 100,
                  "先用米算出平方米，再换成平方分米。",
                  "面积单位之间进率是一百。",
                  f"面积＝{a}×{b}＝{a * b}（平方米）＝{a * b}×100＝{a * b * 100}（平方分米）",
                  lv=2))
    out.append(mk_choice("一个正方形的边长是 1 米，它的面积是（ ）",
                         "1 平方米",
                         ["1 平方分米", "1 米", "4 平方米"],
                         "边长一米的正方形有多大。",
                         "面积单位是平方米。",
                         "边长 1 米的正方形面积是 1 平方米", lv=2))
    out.append(mk_choice("一间教室的面积大约是 50（ ）",
                         "平方米",
                         ["平方米", "平方分米", "平方厘米"],
                         "教室地面有多大。",
                         "想一想教室有多大，单位要能表示这么大的面。",
                         "教室的面积用平方米作单位", lv=2))
    out.append(g_convert_chain())
    out.append(g_tile_area())
    out.append(g_spray_area())
    out.append(g_frame_area())
    out.append(g_estimate_area())
    return out


def gen_a2_17():
    """面积单位的进率"""
    out = []
    out.append(mk("input",
                  "1 平方米 = （ ）平方分米", 100,
                  "相邻两个面积单位之间的进率。",
                  "大单位换成小单位要乘进率。",
                  "1 平方米＝100 平方分米", lv=1))
    out.append(mk("input",
                  "1 平方分米 = （ ）平方厘米", 100,
                  "相邻两个面积单位之间的进率。",
                  "大单位换成小单位要乘进率。",
                  "1 平方分米＝100 平方厘米", lv=1))
    out.append(mk_choice("面积单位的进率和长度单位的进率（ ）",
                         "不一样，面积的进率是平方关系",
                         ["完全一样", "面积的进率是长度进率的十倍",
                          "面积没有进率"],
                         "面积单位是用正方形定义的。",
                         "想一想边长扩大以后面积会怎么变。",
                         "面积单位每相邻两级的进率是一百，和长度单位不同", lv=1))
    a = rng.randint(2, 8)
    out.append(mk("input",
                  f"{a} 平方米 = （ ）平方厘米", a * 10000,
                  "要连着换两次。",
                  "平方米先换平方分米，平方分米再换平方厘米。",
                  f"{a} 平方米＝{a}×100＝{a * 100} 平方分米＝{a * 100}×100＝{a * 10000} 平方厘米",
                  lv=2))
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a * 100} 平方厘米 = （ ）平方分米", a,
                  "小单位换成大单位要除以进率。",
                  "除以一百就是换成平方分米。",
                  f"{a * 100}÷100＝{a}（平方分米）", lv=2))
    out.append(mk_choice("下面换算正确的是（ ）",
                         "3 平方分米＝300 平方厘米",
                         ["3 平方分米＝30 平方厘米", "3 平方分米＝3 平方米",
                          "3 平方米＝3 平方分米"],
                         "大单位换小单位要乘进率。",
                         "想一想平方分米和平方厘米谁大。",
                         "1 平方分米＝100 平方厘米，所以 3 平方分米＝300 平方厘米", lv=2))
    out.append(mk_choice("把 5 平方米换算成平方厘米，正确的做法是（ ）",
                         "先换成平方分米，再换成平方厘米",
                         ["直接乘一百", "直接除以一百",
                          "先换成厘米再换成平方厘米"],
                         "换算要一级一级来。",
                         "面积单位之间要一级一级地换。",
                         "面积单位要逐级换算：平方米→平方分米→平方厘米", lv=2))
    out.append(g_convert_chain())
    out.append(g_estimate_area())
    out.append(g_frame_area())
    out.append(g_tile_area())
    out.append(g_spray_area())
    return out


def gen_a2_18():
    """估测面积"""
    out = []
    a = rng.choice([8, 10, 12, 15, 20])
    b = rng.choice([4, 5, 6, 8, 10])
    out.append(mk("input",
                  f"一块长方形菜地长大约 {a} 米、宽大约 {b} 米，"
                  f"它的面积大约是（ ）平方米", a * b,
                  "估测时把长和宽看成整十数再算。",
                  "先估长和宽大约是多少，再相乘。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=1))
    out.append(mk_choice("估测面积时，下面哪种做法比较可靠（ ）",
                         "先量一量其中一条边，再用身体的尺子估另一条边",
                         ["完全不看，凭想象随便写一个数",
                          "只看一眼就决定，不作任何比较",
                          "把长和宽都猜成一样的数"],
                         "估测也要有依据。",
                         "想一想我们可以用自己的步子、手掌去量。",
                         "用身体的尺子配合实际测量，估测才靠谱", lv=1))
    out.append(mk_choice("估测出来的结果和实际结果不完全一样，"
                         "这是因为（ ）",
                         "估测只是大概，不是精确计算",
                         ["估测的方法一定错了",
                          "所有的估测结果都不能相信",
                          "面积没有办法测量"],
                         "估测本来就不要求完全准确。",
                         "想一想估测和计算的区别。",
                         "估测允许有误差，用它可以快速判断大概的范围", lv=1))
    a = rng.choice([8, 9, 10, 11, 12])
    b = rng.choice([6, 7, 8, 9])
    out.append(mk("input",
                  f"一间教室长大约 {a} 米、宽大约 {b} 米，"
                  f"它的面积大约是（ ）平方米", a * b,
                  "先估长和宽，再相乘。",
                  "把长宽看成接近整米的数再相乘。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=2))
    out.append(mk_choice("小明估计一间教室的面积大约是 60 平方米，"
                         "这个结果（ ）",
                         "比较合理",
                         ["一定错了", "大得离谱", "小得离谱"],
                         "看看这个数和教室的大小搭不搭。",
                         "想一想一间教室大概有多大。",
                         "一间教室大约几十到一百平方米，六十平方米是合理的", lv=2))
    a = rng.choice([20, 30, 40, 50])
    b = rng.choice([10, 15, 20])
    out.append(mk("input",
                  f"一块长方形菜地长大约 {a} 米、宽大约 {b} 米，"
                  f"它的面积大约是（ ）平方米", a * b,
                  "先估长和宽，再相乘。",
                  "把长宽看成好算的整十数。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=2))
    out.append(mk_choice("要估计教室黑板面的面积，下面做法最合适的是（ ）",
                         "用一拃量出黑板的长和宽，再算面积",
                         ["用眼睛看黑板有多大",
                          "用尺子量出黑板有几条线",
                          "数一数黑板上有几个字"],
                         "要用能重复使用的尺子去量。",
                         "想一想我们身上有哪些能当尺子的东西。",
                         "用身体尺子量出长和宽再计算最合适", lv=2))
    out.append(g_estimate_area())
    out.append(g_frame_area())
    out.append(g_spray_area())
    out.append(g_tile_area())
    out.append(g_two_shapes_area())
    return out


def gen_a2_19():
    """校园里的估测"""
    out = []
    a = rng.choice([30, 40, 50, 60])
    b = rng.choice([15, 20, 25])
    out.append(mk("input",
                  f"学校操场是长方形，长大约 {a} 米、宽大约 {b} 米，"
                  f"操场的面积大约是（ ）平方米", a * b,
                  "先估长和宽，再相乘。",
                  "把长宽看成好算的整十数。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=1))
    out.append(mk_choice("在校园里估测面积，下面哪种工具最方便（ ）",
                         "用自己的步子量长度",
                         ["用一台很大的天平", "用一张报纸的重量",
                          "用一块玻璃的硬度"],
                         "要能反复使用的量长工具。",
                         "想一想我们每天走路的步子有多长。",
                         "用步子、手掌这些身体尺子来量最方便", lv=1))
    out.append(mk_choice("小丽估测教室的面积用了两种方法，"
                         "一种是直接看，另一种是先量一条边再估算，"
                         "第二种更可靠是因为（ ）",
                         "有测量和计算作依据",
                         ["第二种看起来更认真",
                          "第一种方法根本不能写",
                          "第二种方法算出来的数更大"],
                         "可靠的结果要有依据。",
                         "想一想这两种方法分别用了什么。",
                         "先量再估算有测量和计算作依据，所以更可靠", lv=1))
    a = rng.choice([8, 9, 10, 11, 12])
    b = rng.choice([6, 7, 8])
    out.append(mk("input",
                  f"一间教室长大约 {a} 米、宽大约 {b} 米，"
                  f"它的面积大约是（ ）平方米", a * b,
                  "先估长和宽，再相乘。",
                  "把长宽看成好算的整十数。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=2))
    out.append(mk_choice("一间教室大约 60 平方米，"
                         "学校有 12 间这样的教室，"
                         "这些教室的总面积大约是（ ）平方米",
                         "720",
                         ["60", "72", "7200"],
                         "总面积就是每间乘以间数。",
                         "先算出每间的面积，再乘间数。",
                         "60×12＝720（平方米）", lv=2))
    out.append(mk("input",
                  f"一块长方形花圃长大约 {a} 米、宽大约 {b} 米，"
                  f"它的面积大约是（ ）平方米", a * b,
                  "先估长和宽，再相乘。",
                  "把长宽看成好算的整十数。",
                  f"长约 {a} 米、宽约 {b} 米，面积约 {a}×{b}＝{a * b}（平方米）", lv=2))
    out.append(mk_choice("要估计一间教室的面积，选用的单位最好是（ ）",
                         "平方米",
                         ["平方毫米", "平方千米", "平方厘米"],
                         "单位要和东西的大小相配。",
                         "想一想教室有多大。",
                         "教室面积用平方米作单位最合适", lv=2))
    out.append(g_estimate_area())
    out.append(g_frame_area())
    out.append(g_spray_area())
    out.append(g_tile_area())
    out.append(g_convert_chain())
    return out


def gen_a2_20():
    """周长与面积单位辨析"""
    out = []
    a = rng.randint(4, 12)
    b = rng.randint(3, 9)
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的周长是（ ）厘米", 2 * (a + b),
                  "周长是绕一圈的长度。",
                  "两条长加两条宽。",
                  f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1))
    out.append(mk("input",
                  f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
                  f"它的面积是（ ）平方厘米", a * b,
                  "面积是图形所占平面的大小。",
                  "长方形面积用长乘宽来计算。",
                  f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=1))
    out.append(mk_choice("下面各式中单位用得正确的是（ ）",
                         "教室门的高度是 2 米",
                         ["教室地面的面积是 50 厘米", "铅笔的长度是 8 平方厘米",
                          "课桌面的面积是 1 平方米"],
                         "长度和面积要用不同的单位。",
                         "想一想量的是绕一圈还是铺一面。",
                         "门高量的是长度，要用米", lv=1))
    out.append(mk_choice("周长的单位是（ ）",
                         "厘米、米、分米",
                         ["平方厘米、平方米、平方分米",
                          "厘米、平方厘米、平方米", "克、千克、吨"],
                         "周长是长度。",
                         "长度单位我们已经很熟悉了。",
                         "周长是长度，要用长度单位", lv=1))
    a = rng.randint(2, 9)
    out.append(mk("input",
                  f"{a} 平方米 = （ ）平方分米", a * 100,
                  "相邻两个面积单位之间的进率是一百。",
                  "大单位换成小单位要乘进率。",
                  f"1 平方米＝100 平方分米，{a} 平方米＝{a}×100＝{a * 100} 平方分米",
                  lv=2))
    out.append(mk_choice("一个长方形的周长是 20 厘米，它的面积单位应该是（ ）",
                         "平方厘米",
                         ["厘米", "米", "分米"],
                         "面积要用面积单位。",
                         "面积单位都有平方两个字。",
                         "面积用平方厘米、平方分米、平方米", lv=2))
    out.append(mk_choice("下面关于周长和面积单位的说法，正确的是（ ）",
                         "周长用长度单位，面积用面积单位，两者不能换着写",
                         ["周长和面积可以互相换算",
                          "面积可以写成厘米",
                          "周长可以写成平方米"],
                         "两个量的意义不同。",
                         "想一想围一圈和铺一面的区别。",
                         "周长用长度单位、面积用面积单位，不能互换", lv=2))
    out.append(mk_choice("把 4 平方分米换算成平方厘米，正确的做法是（ ）",
                         "4×100＝400 平方厘米",
                         ["4÷100＝0.04 平方厘米", "4＋100＝104 平方厘米",
                          "4×10＝40 平方厘米"],
                         "大单位换小单位要乘进率。",
                         "想一想平方分米和平方厘米谁大。",
                         "1 平方分米＝100 平方厘米，4 平方分米＝400 平方厘米", lv=2))
    out.append(g_convert_chain())
    out.append(g_estimate_area())
    out.append(g_perim_area_order())
    out.append(g_two_shapes_perim())
    out.append(g_unit_count())
    return out


def gen_a2_21():
    """面积的实际问题"""
    out = []
    a = rng.randint(5, 12)
    b = rng.randint(4, 9)
    c = rng.choice([c for c in (1, 2, 4, 5) if (a * b) % c == 0])
    out.append(mk("input",
                  f"一间教室长 {a} 米、宽 {b} 米，要用每块 {c} 平方米的地砖铺满，"
                  f"至少需要（ ）块地砖", a * b // c,
                  "先算出要铺的地方有多大。",
                  "先用长乘宽求出面积，再除以每块地砖的面积。",
                  f"教室面积＝{a}×{b}＝{a * b}（平方米），"
                  f"{a * b}÷{c}＝{a * b // c}（块）", lv=1))
    a = rng.randint(5, 12)
    b = rng.randint(4, 9)
    w = rng.choice([2, 3])
    out.append(mk("input",
                  f"给一块长 {a} 米、宽 {b} 米的菜地浇水，"
                  f"每平方米浇 {w} 千克水，一共需要（ ）千克水", a * b * w,
                  "先算出菜地有多大，再算需要多少水。",
                  "先求面积，再乘每平方米需要的水量。",
                  f"面积＝{a}×{b}＝{a * b}（平方米），"
                  f"{a * b}×{w}＝{a * b * w}（千克）", lv=1))
    out.append(mk_choice("解决面积的实际问题，一般要先（ ）",
                         "求出面积",
                         ["求出周长", "求出边长", "求出重量"],
                         "实际问题多半是围绕面积来的。",
                         "想一想题目问的是铺多少、种多少还是浇多少。",
                         "面积的实际问题一般先求面积，再按每份量算份数", lv=1))
    out.append(mk_choice("给教室铺地砖，用到的面积单位是（ ）",
                         "平方米",
                         ["平方厘米", "平方毫米", "平方米和平方厘米都可以"],
                         "要看教室有多大。",
                         "想一想教室和邮票的大小差别。",
                         "教室地面用平方米作单位", lv=1))
    a = rng.randint(6, 13)
    b = rng.randint(4, 9)
    w = rng.choice([2, 3])
    out.append(mk("input",
                  f"一个长方形花坛长 {a} 米、宽 {b} 米，"
                  f"在花坛里铺草皮，每平方米需要草皮 {w} 千克，"
                  f"这个花坛一共需要草皮（ ）千克", a * b * w,
                  "先算出花坛的面积，再算需要多少草皮。",
                  "每平方米需要多少，乘以花坛的面积。",
                  f"花坛面积＝{a}×{b}＝{a * b}（平方米），"
                  f"{a * b}×{w}＝{a * b * w}（千克）", lv=2))
    a = rng.randint(5, 12)
    b = rng.randint(4, 9)
    k = rng.choice([2, 3, 4])
    out.append(mk("input",
                  f"一块长方形菜地长 {a} 米、宽 {b} 米，"
                  f"如果每平方米收白菜 {k} 千克，"
                  f"这块地一共可以收白菜（ ）千克", a * b * k,
                  "先求出菜地的面积。",
                  "总面积乘以每平方米的产量。",
                  f"面积＝{a}×{b}＝{a * b}（平方米），"
                  f"{a * b}×{k}＝{a * b * k}（千克）", lv=2))
    ta = rng.randint(2, 4)
    tb = rng.randint(1, 3)
    out.append(mk_choice(f"食堂有 6 张长方形餐桌，每张长 {ta} 米、宽 {tb} 米，"
                         "餐厅的用餐区域面积是（ ）平方米",
                         str(6 * ta * tb),
                         [str(2 * ta * tb), str(6 * ta + tb), str(ta * tb)],
                         "先算一张餐桌的面积，再乘张数。",
                         "总面积＝每张的面积×张数。",
                         f"一张餐桌 {ta}×{tb}＝{ta * tb}（平方米），"
                         f"{ta * tb}×6＝{6 * ta * tb}（平方米）", lv=2))
    out.append(mk_choice("下面哪个问题需要先求出面积（ ）",
                         "给教室铺地砖需要多少块",
                         ["教室有几扇窗", "教室的灯有多少瓦",
                          "教室的课桌椅有多少把"],
                         "哪些问题是在算铺满一块地方要多少。",
                         "想一想哪个问题和面积有关。",
                         "铺地砖要用总面积去分，所以要先求面积", lv=2))
    out.append(g_tile_area())
    out.append(g_spray_area())
    out.append(g_frame_area())
    out.append(g_estimate_area())
    out.append(g_scale_area())
    return out


def gen_a2_22():
    """拼摆中的周长变化"""
    out = []
    side = rng.choice([3, 4])
    n = side * side
    a = rng.choice([2, 3, 4])
    out.append(mk("input",
                  f"用 {n} 个边长 {a} 厘米的小正方形拼成一个大正方形，"
                  f"这个大正方形的周长是（ ）厘米", 4 * side * a,
                  "先想大正方形每边有几个小正方形。",
                  "每边的小正方形个数乘以小正方形的边长，就是大正方形的边长。",
                  f"每边有 {side} 个，边长＝{side}×{a}＝{side * a}（厘米），"
                  f"周长＝{side * a}×4＝{4 * side * a}（厘米）", lv=1))
    n2 = rng.choice([9, 12, 16])
    a2 = rng.choice([2, 3])
    out.append(mk("input",
                  f"用 {n2} 个边长 {a2} 厘米的小正方形拼成一条长条"
                  f"（每排只摆一个），这条长条的周长是（ ）厘米",
                  2 * (n2 * a2 + a2),
                  "长条的长是小正方形边长的多少倍。",
                  "先算长条的长和宽，再算周长。",
                  f"长＝{n2}×{a2}＝{n2 * a2}（厘米），宽＝{a2} 厘米，"
                  f"周长＝（{n2 * a2}＋{a2}）×2＝{2 * (n2 * a2 + a2)}（厘米）", lv=1))
    out.append(mk_choice("同样多的小正方形，拼法不同，（ ）",
                         "周长可能不同",
                         ["周长一定相同", "面积一定会变", "周长一定会变"],
                         "面积一样，但边界的长短不一定一样。",
                         "想一想拼得扁一点和拼得方一点的区别。",
                         "同样多的小正方形面积相同，周长可能不同", lv=1))
    out.append(mk_choice("把 {n} 个小正方形摆成两排，每排 {side} 个，"
                         "和摆成一个正方形比（ ）".format(n=n, side=side),
                         "摆成正方形的周长更短",
                         ["摆成长方形的周长更短", "两种拼法周长一样",
                          "两种拼法周长无法比较"],
                         "摆得越接近正方形，外圈越短。",
                         "想一想两种摆法外轮廓的长短。",
                         "拼得越接近正方形，周长越短", lv=1))
    n3 = rng.choice([9, 16, 25])
    a3 = rng.choice([2, 3])
    side3 = int(math.isqrt(n3))
    out.append(mk("input",
                  f"用 {n3} 个边长 {a3} 厘米的小正方形拼成一个大正方形，"
                  f"再把这 {n3} 个小正方形排成一条长条，"
                  f"两种拼法的周长相差（ ）厘米",
                  2 * (n3 * a3 + a3) - 4 * side3 * a3,
                  "分别算出两种拼法的周长再相减。",
                  "拼成正方形时每边的小正方形个数一样多。",
                  f"拼成正方形：每边 {side3} 个，周长 {4 * side3 * a3} 厘米；"
                  f"拼成长条：长 {n3 * a3} 厘米，宽 {a3} 厘米，"
                  f"周长 {2 * (n3 * a3 + a3)} 厘米；"
                  f"相差 {2 * (n3 * a3 + a3)}－{4 * side3 * a3}＝{2 * (n3 * a3 + a3) - 4 * side3 * a3}（厘米）",
                  lv=2))
    out.append(mk_choice("要使拼成的图形周长最短，应该（ ）",
                         "拼得尽量接近正方形",
                         ["拼得尽量长", "拼得尽量窄", "怎么拼都一样"],
                         "外轮廓越短，周长就越短。",
                         "想一想哪种形状的轮廓最短。",
                         "同样的面积，形状越接近正方形周长越短", lv=2))
    out.append(mk("input",
                  f"用 {n3} 个边长 {a3} 厘米的小正方形拼成一个大正方形，"
                  f"这个大正方形的面积是（ ）平方厘米", n3 * a3 * a3,
                  "面积就是这些小正方形加起来。",
                  "先算一个小正方形的面积，再乘个数。",
                  f"一个小正方形面积＝{a3}×{a3}＝{a3 * a3}（平方厘米），"
                  f"{a3 * a3}×{n3}＝{n3 * a3 * a3}（平方厘米）", lv=2))
    out.append(mk_choice("两个图形用的同样多的小正方形，"
                         "一个拼成接近正方形，一个拼成长条，（ ）",
                         "它们的面积相等，但周长不相等",
                         ["它们的面积和周长都相等", "它们的面积不等，周长相等",
                          "它们的面积和周长都不等"],
                         "小正方形一样多，面积当然一样。",
                         "想一想面积由什么决定，周长又由什么决定。",
                         "面积由小正方形个数决定，周长由外轮廓决定", lv=2))
    out.append(g_puzzle_compare())
    out.append(g_puzzle_perim())
    out.append(g_corner_cut())
    out.append(g_notch_perim())
    out.append(g_two_shapes_perim())
    return out


def gen_a2_23():
    """周长最短的拼法"""
    out = []
    side = rng.choice([3, 4])
    a = rng.choice([2, 3, 4])
    out.append(mk_choice(f"用 {side * side} 个边长 {a} 厘米的小正方形拼成图形，"
                         "下面哪种拼法的周长最短（ ）",
                         "拼成大正方形",
                         ["拼成一条长条", "拼成矮胖的长方形", "拼成又长又窄的条"],
                         "同样的面积，形状越方周长越短。",
                         "比较两种拼法的外轮廓长短。",
                         "拼成大正方形时外轮廓最短，周长最短", lv=1))
    out.append(mk("input",
                  f"用 {side * side} 个边长 {a} 厘米的小正方形拼成一个大正方形，"
                  f"这个大正方形的周长是（ ）厘米", 4 * side * a,
                  "先想大正方形每边有几个小正方形。",
                  "每边的小正方形个数乘以小正方形的边长，就是大正方形的边长。",
                  f"每边有 {side} 个，边长＝{side}×{a}＝{side * a}（厘米），"
                  f"周长＝{side * a}×4＝{4 * side * a}（厘米）", lv=1))
    out.append(mk_choice("同样的面积，图形周长最短的形状是（ ）",
                         "正方形",
                         ["长方形", "圆形", "细长的长方形"],
                         "形状越接近四条边相等，外轮廓越短。",
                         "想一想哪一种形状围一圈最短。",
                         "同样的面积，正方形的周长最短", lv=1))
    n = rng.choice([9, 16, 25])
    a = rng.choice([2, 3])
    side = int(math.isqrt(n))
    out.append(mk("input",
                  f"用 {n} 个边长 {a} 厘米的小正方形拼成周长最短的图形，"
                  f"这个图形的周长是（ ）厘米", 4 * side * a,
                  "周长最短的拼法就是拼成正方形。",
                  "先算大正方形的边长。",
                  f"每边有 {side} 个小正方形，边长＝{side}×{a}＝{side * a}（厘米），"
                  f"周长＝{side * a}×4＝{4 * side * a}（厘米）", lv=2))
    out.append(mk_choice("把一个长方形剪成一个周长更短的正方形，"
                         "面积会（ ）",
                         "不变",
                         ["变小", "变大", "无法确定"],
                         "剪掉的部分正好拼回去。",
                         "想一想剪掉的部分去哪了。",
                         "剪拼只改变形状，不改变面积", lv=2))
    out.append(mk("input",
                  f"用 {n} 个边长 {a} 厘米的小正方形拼成一个大正方形，"
                  f"这个大正方形的面积是（ ）平方厘米", n * a * a,
                  "面积就是所有小正方形的面积和。",
                  "先算一个小正方形的面积，再乘个数。",
                  f"一个小正方形面积＝{a}×{a}＝{a * a}（平方厘米），"
                  f"{a * a}×{n}＝{n * a * a}（平方厘米）", lv=2))
    out.append(mk_choice("要围一个周长一定的篱笆，围成下面哪种形状"
                         "围出的面积最大（ ）",
                         "正方形",
                         ["又长又窄的长方形", "细长的长条", "扁扁的长方形"],
                         "同样的周长，形状越方面积越大。",
                         "想一想长和宽越接近，面积会怎么样。",
                         "周长一定时，长宽越接近面积越大，正方形最大", lv=2))
    out.append(g_puzzle_compare())
    out.append(g_puzzle_perim())
    out.append(g_scale_area())
    out.append(g_perim_area_order())
    out.append(g_two_shapes_perim())
    return out


# ---------------------------------------------------------------- 补题与主流程
TARGET_LV = {1: 4, 2: 4, 3: 5}


def g_fill_rect():
    """补题（基础）：长方形周长"""
    a = rng.randint(6, 18)
    b = rng.randint(3, 12)
    return mk("input",
              f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
              f"它的周长是（ ）厘米", 2 * (a + b),
              "把四条边的长度加起来。",
              "两条长加两条宽。",
              f"（{a}＋{b}）×2＝{2 * (a + b)}（厘米）", lv=1)


def g_fill_area():
    """补题（基础）：长方形面积"""
    a = rng.randint(4, 16)
    b = rng.randint(3, 12)
    return mk("input",
              f"一个长方形长 {a} 厘米、宽 {b} 厘米，"
              f"它的面积是（ ）平方厘米", a * b,
              "面积是图形所占平面的大小。",
              "长方形面积用长乘宽来计算。",
              f"面积＝{a}×{b}＝{a * b}（平方厘米）", lv=1)


def g_fill_inv_perim():
    """补题（中等）：已知周长求长"""
    b = rng.randint(4, 14)
    a = b + rng.randint(1, 18)
    p = 2 * (a + b)
    return mk("input",
              f"一个长方形的周长是 {p} 厘米，宽是 {b} 厘米，"
              f"长是（ ）厘米", a,
              "周长的一半就是一条长加一条宽。",
              "先算长加宽是多少，再减去宽。",
              f"长＋宽＝{p}÷2＝{p // 2}（厘米），长＝{p // 2}－{b}＝{a}（厘米）", lv=2)


def g_fill_inv_area():
    """补题（中等）：已知面积求宽"""
    a = rng.randint(3, 14)
    b = rng.randint(3, 11)
    s = a * b
    return mk("input",
              f"一个长方形的面积是 {s} 平方厘米，长是 {a} 厘米，"
              f"宽是（ ）厘米", b,
              "面积除以长就得到宽。",
              "用面积去除以一条边。",
              f"宽＝{s}÷{a}＝{b}（厘米）", lv=2)


def g_fill_composite():
    """补题（拔高）：组合图形周长"""
    a = rng.randint(9, 18)
    b = rng.randint(5, 10)
    d = rng.randint(2, b - 2)
    ans = 2 * (a + b) + 2 * d
    return mk("input",
              f"一个长 {a} 厘米、宽 {b} 厘米的长方形，"
              f"从一条长边的中间剪去一个深 {d} 厘米的缺口，"
              f"剩下图形的周长是（ ）厘米", ans,
              "缺口让边界上多出两条竖边。",
              "先算原来长方形的周长，再加上多出来的两条边。",
              f"原来周长＝（{a}＋{b}）×2＝{2 * (a + b)}（厘米），"
              f"多出两条 {d} 厘米的边，{2 * (a + b)}＋{d}＋{d}＝{ans}（厘米）", lv=3)


def g_fill_convert():
    """补题（拔高）：面积单位换算"""
    a = rng.randint(2, 9)
    return mk("input",
              f"{a} 平方米 = （ ）平方厘米", a * 10000,
              "要连着换两次。",
              "平方米先换平方分米，平方分米再换平方厘米。",
              f"{a} 平方米＝{a}×100＝{a * 100} 平方分米＝{a * 100}×100＝{a * 10000} 平方厘米",
              lv=3)


FILLERS = {
    1: (g_fill_rect, g_fill_area),
    2: (g_fill_inv_perim, g_fill_inv_area),
    3: (g_fill_composite, g_fill_convert),
}


GENS = {
    "A2-1": gen_a2_1, "A2-2": gen_a2_2, "A2-3": gen_a2_3, "A2-4": gen_a2_4,
    "A2-5": gen_a2_5, "A2-6": gen_a2_6, "A2-7": gen_a2_7, "A2-8": gen_a2_8,
    "A2-9": gen_a2_9, "A2-10": gen_a2_10, "A2-11": gen_a2_11, "A2-12": gen_a2_12,
    "A2-13": gen_a2_13, "A2-14": gen_a2_14, "A2-15": gen_a2_15, "A2-16": gen_a2_16,
    "A2-17": gen_a2_17, "A2-18": gen_a2_18, "A2-19": gen_a2_19, "A2-20": gen_a2_20,
    "A2-21": gen_a2_21, "A2-22": gen_a2_22, "A2-23": gen_a2_23,
}


def item_key(it):
    return re.sub(r"\s+", "", it.get("q", "")) + "|" + "|".join(
        str(o) for o in (it.get("opts") or []))


def main():
    kps = parse_map()
    _ = [GENS[k]() for k in sorted(GENS)]
    if HINT_DIGITS:
        print("提示语含数字的位置：")
        for q, h1, h2 in HINT_DIGITS:
            print("  题干：", q)
            print("    hint :", h1)
            print("    hint2:", h2)
        raise SystemExit("请先把提示语里的数字改成中文写法")
    HINT_DIGITS.clear()
    units = []
    seen = set()
    for i in range(1, 24):
        kp = f"A2-{i}"
        info = kps[kp]
        items = []
        for it in GENS[kp]():
            if it is None:
                continue
            k = item_key(it)
            if k in seen:
                continue
            seen.add(k)
            items.append(it)
        # 难度配比：基础 4 / 中等 4 / 拔高 5；多退少补
        for lv in (1, 2, 3):
            have = [it for it in items if it.get("lv") == lv]
            if len(have) > TARGET_LV[lv]:
                drop = set(id(x) for x in have[TARGET_LV[lv]:])
                items = [it for it in items if id(it) not in drop]
                for it in have[TARGET_LV[lv]:]:
                    seen.discard(item_key(it))
        guard = 0
        while guard < 400:
            need = None
            for lv in (1, 2, 3):
                have = sum(1 for it in items if it.get("lv") == lv)
                if have < TARGET_LV[lv]:
                    need = lv
                    break
            if need is None:
                break
            guard += 1
            it = rng.choice(FILLERS[need])()
            if it is None:
                continue
            k = item_key(it)
            if k in seen:
                continue
            seen.add(k)
            items.append(it)
        # 保证顺序：基础 → 中等 → 拔高
        items.sort(key=lambda it: it.get("lv", 2))
        items = items[:PER_UNIT]
        assign_levels(items)
        for n, it in enumerate(items, 1):
            it["id"] = f"u2-{i}-{n:02d}"
            it["kp"] = kp
        units.append({
            "id": f"u2-{i}",
            "name": info["name"],
            "chapter": CHAPTER,
            "chapter_pages": CHAPTER_PAGES,
            "pages": f"P{info['page']}",
            "points": [kp],
            "kp_names": [info["name"]],
            "items": items,
        })

    total = sum(len(u["items"]) for u in units)
    payload = {
        "meta": {
            "title": "苏教版四年级数学 · 上册第 2 单元",
            "textbook": "苏教版 义务教育教科书 数学 四年级上册（2022 年版课程标准修订）",
            "version": "unit02-v1",
            "total_items": total,
        },
        "books": [{"id": "up", "name": "四年级上册", "units": units}],
        "kp_names": {kp: kps[kp]["name"] for kp in sorted(kps)},
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(f"已生成 {OUT_FILE}")
    print(f"关卡数 {len(units)}，总题数 {total}")
    for u in units:
        lv = {}
        for it in u["items"]:
            lv[it["lv"]] = lv.get(it["lv"], 0) + 1
        print(f"  {u['id']:<6} {u['name']:<18} {u['pages']:<5} "
              f"{len(u['items'])} 题  lv1={lv.get(1, 0)} lv2={lv.get(2, 0)} lv3={lv.get(3, 0)}")


if __name__ == "__main__":
    main()
