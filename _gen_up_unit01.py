# -*- coding: utf-8 -*-
"""
上册第 1 单元《一 两、三位数除以两位数》题库生成器 v2（拔高版）
输入：知识点地图.md（A1-1 … A1-15）
输出：questions/questions_unit01.json

难度设计：每关 13 题，结构为「课本基础 ~4 题 + 课内中等 ~4 题 + 拔高 ~5 题」。
拔高题型包括：
  · 拆分除数（把除数拆成两个易算的因数）
  · 进一法 / 去尾法（有余数的实际问题）
  · 两步、三步应用题与归一问题
  · 试商后调商的完整检验过程
  · 竖式中的规律（商不变、末尾添 0、余数变化）
  · 判断改错题（商对不对）
  · 估算结果与精确商的比较
  · 两种方案的优劣比较

纪律：
- 每题答案一律由 Python 计算后写入 JSON 数值，不手写答案、不写表达式。
- 每题必须带 hint / hint2 / sol；hint 与 hint2 不含任何数字、不含答案、不含中间结果。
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
OUT_FILE = os.path.join(OUT_DIR, "questions_unit01.json")

CHAPTER = "一 两、三位数除以两位数"
CHAPTER_PAGES = "P1–P16"
PER_UNIT = 13
SEED = 20261210

rng = random.Random(SEED)
CN = ["一", "二", "三", "四", "五", "六", "七", "八", "九", "十"]


# ---------------------------------------------------------------- 基础工具
def round10(x):
    """四舍五入成整十数"""
    return int(math.floor(x / 10.0 + 0.5)) * 10


def _mark(d):
    """记录出题来源（调用者函数名 + 调用行号），用于自动标注难度层级。"""
    f = sys._getframe(2)
    d["_src"] = (f.f_code.co_name, f.f_lineno)
    return d


def mk(t, q, a, hint, hint2, sol, opts=None):
    d = {"type": t, "q": q, "a": a, "hint": hint, "hint2": hint2, "sol": sol}
    if opts is not None:
        d["opts"] = opts
    return _mark(d)


def mk_choice(q, correct, distractors, hint, hint2, sol):
    opts = [d for d in distractors if d != correct]
    opts.append(correct)
    rng.shuffle(opts)
    idx = opts.index(correct)
    full = sol + "。正确选项是“" + correct + "”，选第" + CN[idx] + "项。"
    d = mk("choice", q, idx, hint, hint2, full, opts)
    f = sys._getframe(1)
    d["_src"] = (f.f_code.co_name, f.f_lineno)
    return d


def div_case(b_lo=11, b_hi=49, q_lo=2, q_hi=19, max_a=999, r_allow=True):
    while True:
        b = rng.randint(b_lo, b_hi)
        q = rng.randint(q_lo, q_hi)
        r = rng.randint(0, b - 1) if r_allow else 0
        a = b * q + r
        if a <= max_a and a >= 10:
            return a, b, q, r


def parse_map():
    with open(MAP_FILE, encoding="utf-8") as f:
        text = f.read()
    rows = {}
    pat = re.compile(
        r"^\|\s*(A1-\d+)\s*\|\s*([^|]+?)\s*\|\s*(P\d+)\s*\|\s*([^|]*?)\s*\|\s*$", re.M)
    for m in pat.finditer(text):
        rows[m.group(1)] = {"kp": m.group(1), "name": m.group(2),
                            "page": int(m.group(3)[1:]), "core": m.group(4)}
    missing = [f"A1-{i}" for i in range(1, 16) if f"A1-{i}" not in rows]
    if missing:
        raise SystemExit("知识点地图缺少：" + ",".join(missing))
    return rows


# ---------------------------------------------------------------- 拔高题型
def g_split_div():
    """拆分除数：把除数拆成两个好算的因数，先除后除"""
    for _ in range(80):
        x1 = rng.choice([2, 3, 4, 5, 6, 11, 12, 13, 14])
        x2 = rng.choice([2, 3, 4, 5, 6, 11, 12, 13, 14])
        if x1 == x2:
            continue
        b = x1 * x2
        if not (12 <= b <= 99):
            continue
        q = rng.randint(3, 40)
        a = b * q
        if a > 999:
            continue
        f, g = (x1, x2) if x1 < x2 else (x2, x1)
        return mk("input", f"{a} ÷ {b} = （ ）", q,
                  "把除数拆成两个好算的数。",
                  "先除以容易口算的那一个，再除另一个。",
                  f"{b}={f}×{g}，先算{a}÷{f}={a // f}，再算{a // f}÷{g}={q}")
    return None


def g_ceil_pack():
    """进一法：装东西至少要几个"""
    n = rng.randint(4, 15)
    k = rng.randint(3, 20)
    total = n * k + rng.randint(1, n - 1)
    need = (total + n - 1) // n
    return mk("input", f"{total} 个零件，每 {n} 个装一盒，至少要装（ ）盒", need,
              "剩下的也要再装一盒。",
              "先算能装满几盒，再看剩下的够不够一盒。",
              f"{total}÷{n}={total // n}……{total % n}，剩下 {total % n} 个还要一盒，至少要 {need} 盒")


def g_floor_share():
    """去尾法：最多能分给几个"""
    n = rng.randint(6, 20)
    k = rng.randint(3, 20)
    total = n * k + rng.randint(1, n - 1)
    cnt = total // n
    return mk("input", f"{total} 颗糖，平均分给小朋友，每人最多分 {n} 颗，能分给（ ）个小朋友", cnt,
              "分不完的可以先剩下。",
              "先算能分满几份，剩下的不够再分一份。",
              f"{total}÷{n}={cnt}……{total % n}，最多能分给 {cnt} 个小朋友")


def g_judge():
    """判断改错：商算得对不对

    关键：除不尽时，商后面必须写余数，只写商（哪怕商本身是对的）也算错。
    例：135÷40=3……15，写成 135÷40=3 是错的。
    """
    if rng.random() < 0.5:
        # 一半算对、一半算错，避免形成"猜错误"的套路；
        # 算对的必须是能整除的算式，商就是完整的得数
        a, b, q, r = div_case(b_lo=12, b_hi=49, q_lo=3, q_hi=30, max_a=999, r_allow=False)
        claim = q
        correct = "正确"
        sol = f"{a}÷{b}={q}，正好除尽，商是{q}，所以这个结果对"
        hint = "先算一算商是多少，再看有没有余数。"
        hint2 = "除得尽，商就是准确的。"
    else:
        a, b, q, r = div_case(b_lo=12, b_hi=49, q_lo=3, q_hi=30, max_a=999, r_allow=True)
        real = a // b
        if rng.random() < 0.5:
            # 商算对了，但有余数没有写出来
            claim = real
            correct = "错误"
            sol = f"{a}÷{b}={real}……{r}，余数{r}没有写出来，所以这个结果不对"
            hint = "有余数的除法，余数也要写出来。"
            hint2 = "把余数漏掉，算式就不完整了。"
        else:
            # 商本身算错了
            claim = max(0, real + rng.choice([-2, -1, 1, 2]))
            correct = "错误"
            exact = f"{a}÷{b}={real}" + (f"……{r}" if r else "")
            sol = f"{exact}，商是{real}而不是{claim}，所以这个结果不对"
            hint = "把商乘回除数，看看是不是正好等于被除数。"
            hint2 = "余数要比除数小，先检查商对不对。"
    return mk_choice(f"小丽算 {a} ÷ {b} = {claim}，她算得对吗？", correct,
                     [x for x in ("正确", "错误") if x != correct],
                     hint, hint2, sol)


def g_compare_est():
    """估算与精确值比较：商比某数大还是小"""
    a, b, q, r = div_case(b_lo=13, b_hi=45, q_lo=3, q_hi=25, max_a=999, r_allow=True)
    base = max(1, q + rng.choice([-1, 0, 1]))
    opts = [f"比{base}大", f"比{base}小", f"正好等于{base}"]
    if a > base * b:
        correct = opts[0]
    elif a == base * b:
        correct = opts[2]
    else:
        correct = opts[1]
    sol = (f"{base}×{b}={base * b}，{'大于' if a > base * b else ('等于' if a == base * b else '小于')}{a}，"
           f"所以{a}÷{b}的商{correct}")
    return mk_choice(f"{a} ÷ {b} 的商，{correct}？", correct,
                     [o for o in opts if o != correct],
                     "先想：除数乘几正好等于被除数。",
                     "把被除数和这个乘积比一比。",
                     sol)


def g_three_step():
    """三步应用题"""
    a = rng.randint(4, 9)
    b = rng.randint(3, 9)
    c = rng.randint(3, 9)
    total = a * b * c
    extra = rng.randint(1, 30)
    while (total + extra) % a != 0:
        extra += 1
    ans = (total + extra) // a
    return mk("input",
              f"学校买了 {total} 盒彩笔，每盒 {c} 支，后来又买来 {extra} 支，"
              f"把这些彩笔平均分给 {a} 个班，每个班分到（ ）支", ans,
              "先算一共有多少支，再平均分。",
              "把“每盒多少支”和“买了几盒”配成一组先算。",
              f"{total}×{c}={total * c}（支），一共{total * c + extra}（支），"
              f"{total * c + extra}÷{a}={ans}（支）")


def g_uniform():
    """归一问题：照这样计算"""
    per = rng.randint(3, 12)
    t1 = rng.randint(4, 15)
    k = rng.randint(2, 6)
    v1 = per * t1
    return mk("input",
              f"每人分 {per} 张卡片，{t1} 人一共分 {v1} 张，"
              f"照这样计算，{t1 * k} 人一共要分（ ）张", per * t1 * k,
              "先求一份是多少，再求几份是多少。",
              "同样多的东西，人越多要分得越多。",
              f"{v1}÷{t1}={per}（张），{per}×{t1 * k}={per * t1 * k}（张）")


def g_best_plan():
    """两种装箱方案哪种更省"""
    n = rng.randint(8, 20)
    total = n * rng.randint(3, 12)
    b = n + rng.randint(2, 8)
    need1 = (total + n - 1) // n
    need2 = (total + b - 1) // b
    if need1 < need2:
        correct = "方案一"
    elif need2 < need1:
        correct = "方案二"
    else:
        correct = "一样多"
    opts = ["方案一", "方案二", "一样多"]
    sol = (f"每 {n} 个一盒要 {need1} 盒，每 {b} 个一盒要 {need2} 盒，"
           f"所以{correct}更省（用的盒子少）")
    return mk_choice(f"有 {total} 个零件，方案一：每 {n} 个装一盒；方案二：每 {b} 个装一盒。"
                     f"哪种方案用的盒子更少？", correct, [o for o in opts if o != correct],
                     "两种方案都要先算需要几个盒子。",
                     "盒子装得越多，盒子数往往越少。",
                     sol)


def g_tail_zero():
    """竖式规律：被除数末尾添 0"""
    b = rng.randint(11, 45)
    q = rng.randint(3, 25)
    a = b * q
    if a > 999:
        return None
    return mk("input",
              f"在 {a} ÷ {b} = {q} 的算式中，只把被除数末尾添上一个 0，"
              f"新的算式的商是（ ）", (a * 10) // b,
              "除数不变，被除数变大了。",
              "被除数扩大了几倍，商也会跟着变。",
              f"{a * 10}÷{b}={a * 10 // b}")


def g_remainder_change():
    """规律：被除数与除数同时乘几，余数怎么变"""
    b = rng.randint(12, 40)
    q = rng.randint(3, 18)
    r = rng.randint(1, b - 1)
    k = rng.randint(2, 5)
    return mk("input",
              f"在 {b * q + r} ÷ {b} = {q} …… {r} 中，把被除数和除数同时乘 {k}，"
              f"新的算式的余数是（ ）", r * k,
              "同时乘相同的数，商不变，余数跟着乘。",
              "先想被除数和除数各变成了几倍。",
              f"{b * q + r}×{k}={k * b * q + r * k}，{k * b * q + r * k}÷{k * b}={q}……{r * k}")


def g_reverse_product():
    """逆向思维：已知商与除数反推被除数"""
    b = rng.randint(12, 45)
    q = rng.randint(3, 18)
    r = rng.randint(0, b - 1)
    return mk("input",
              f"一个数除以 {b}，商是 {q}，余数是 {r}，这个数是（ ）", b * q + r,
              "被除数＝商×除数＋余数。",
              "先把商和除数相乘，再加上余数。",
              f"{b}×{q}＋{r}={b * q + r}")


def g_mul_div_check():
    """乘除法互逆：乘法算式改写成除法"""
    a = rng.randint(12, 45)
    q = rng.randint(3, 18)
    p = a * q
    return mk_choice(f"算式 {a} × {q} = {p} 改写成除法算式，正确的是（ ）",
                     f"{p} ÷ {a} = {q}",
                     [f"{p} ÷ {q} = {a}", f"{a} ÷ {q} = {p}", f"{p} ÷ {a} = {q * 2}"],
                     "被除数和除数位置要换过来。",
                     "一个乘法算式可以写出两个除法算式。",
                     f"{a}×{q}={p}，所以{p}÷{a}={q}")


def g_division_pair():
    """一个乘法算式写出两个除法"""
    a = rng.randint(12, 40)
    q = rng.randint(3, 15)
    p = a * q
    return mk("input",
              f"已知 {a} × {q} = {p}，那么 {p} ÷ {a} = （ ）", q,
              "乘法和除法互为逆运算。",
              "用积除以其中一个因数。",
              f"{p}÷{a}={q}")


def g_multi_quotient():
    """积商关系：被除数是除数的几倍"""
    b = rng.randint(12, 40)
    k = rng.randint(3, 20)
    return mk("input",
              f"一个数是 {b} 的 {k} 倍，这个数除以 {b} 的商是（ ）", k,
              "被除数里有几个除数。",
              "倍数关系和除法是同一件事。",
              f"{b}×{k}={b * k}，{b * k}÷{b}={k}")


# ---------------------------------------------------------------- 各关题库
def gen_a1_1():
    out = []
    for _ in range(4):
        q = rng.randint(2, 9)
        b = rng.randint(2, 9) * 10
        a = b * q
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "把被除数和除数都看成几个十。",
                      "想：被除数里有几个除数那么大的十。",
                      f"{a}÷{b}={q}（{b}的{q}倍是{a}）"))
    for _ in range(3):
        b = rng.randint(2, 9) * 10
        q = rng.randint(2, 9)
        out.append(mk("input", f"（ ）÷ {b} = {q}", b * q,
                      "想被除数是除数的几倍。",
                      "被除数＝除数×商。",
                      f"被除数＝{b}×{q}＝{b * q}"))
    out.append(g_split_div())
    out.append(g_split_div())
    out.append(g_multi_quotient())
    out.append(g_division_pair())
    out.append(g_judge())
    out.append(mk_choice("下面哪道题的商是 3？", "60 ÷ 20",
                         ["80 ÷ 20", "90 ÷ 30", "120 ÷ 30"],
                         "把每个算式的两个数都看成几个十。",
                         "先估出每个算式的商，再和要求的商比一比。",
                         "60÷20=3"))
    return out


def gen_a1_2():
    out = []
    for _ in range(4):
        b = rng.randint(2, 9) * 10
        q = rng.randint(3, 19)
        while b * q > 999:
            q -= 1
        a = b * q
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "先看被除数的前两位够不够除。",
                      "不够除就把前三位合起来看。",
                      f"{a}÷{b}={q}（{b}的{q}倍是{a}）"))
    for _ in range(2):
        b = rng.randint(2, 9) * 10
        q = rng.randint(11, 30)
        while b * q > 999:
            q -= 1
        a = b * q
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "除数是整十数，可以先估一估商是几位数。",
                      "把被除数也看成几个十。",
                      f"{a}÷{b}={q}"))
    out.append(g_split_div())
    out.append(g_split_div())
    out.append(g_ceil_pack())
    out.append(g_floor_share())
    out.append(g_best_plan())
    out.append(g_judge())
    return out


def gen_a1_3():
    out = []
    for _ in range(4):
        b = rng.randint(21, 49)
        if b % 10 == 0:
            continue
        q = rng.randint(3, 18)
        r = rng.randint(0, b - 1)
        a = b * q + r
        est = a // round10(b)
        if est < 1:
            continue
        out.append(mk("input", f"估算 {a} ÷ {b} 的商大约是多少？", est,
                      "把除数看成最接近的整十数。",
                      "先看被除数里有几个这么大的十。",
                      f"把{b}看作{round10(b)}，{a}÷{round10(b)}≈{est}"))
    for _ in range(2):
        b = rng.randint(21, 49)
        if b % 10 == 0:
            continue
        b10 = round10(b)
        cands = [x for x in (b10 - 10, b10, b10 + 10) if x > 0 and x != b]
        out.append(mk_choice(f"估算 {rng.randint(120, 480)} ÷ {b} 时，可以把除数 {b} 看作（ ）",
                              str(b10), [str(c) for c in cands],
                              "用四舍法把除数看成整十数。",
                              "个位不满五就舍去，满五就进一。",
                              f"{b}最接近的整十数是{b10}"))
    out.append(g_compare_est())
    out.append(g_compare_est())
    out.append(g_judge())
    out.append(g_split_div())
    out.append(g_ceil_pack())
    out.append(mk_choice("用四舍法把除数看成整十数试商时，如果除数个位不满五，应该（ ）",
                          "舍去个位，把除数看小一些",
                          ["进一，把除数看大一些", "只试商一次不用再调", "把商写在个位上"],
                          "四舍法就是把除数的个位处理掉。",
                          "个位不满五就舍去。",
                          "个位不满五就舍去，试商后还要检验"))
    return out


def gen_a1_4():
    out = []
    for _ in range(4):
        while True:
            b = rng.randint(21, 49)
            if b % 10 == 0:
                continue
            q = rng.randint(3, 18)
            r = rng.randint(1, b - 1)
            a = b * q + r
            trial = a // round10(b)
            if trial == q:
                continue
            break
        if trial < q:
            sol = (f"试商{trial}时，{b}×{trial}={b * trial}，{a}－{b * trial}={a - b * trial}，"
                   f"比除数{b}还大，说明商偏小，要调大到{q}。{a}÷{b}={q}……{r}")
        else:
            sol = (f"试商{trial}时，{b}×{trial}={b * trial}，比被除数{a}还大，"
                   f"说明商偏大，要调小到{q}。{a}÷{b}={q}……{r}")
        out.append(mk("input", f"{a} ÷ {b} 的商是（ ）", q,
                      "把除数看成最接近的整十数先试商。",
                      "试完要检验余数，余数比除数大说明商要调。",
                      sol))
    for _ in range(2):
        while True:
            b = rng.randint(21, 49)
            if b % 10 == 0:
                continue
            q = rng.randint(3, 18)
            r = rng.randint(1, b - 1)
            a = b * q + r
            trial = a // round10(b)
            if trial == q:
                continue
            break
        if trial < q:
            correct = f"调大一格，改试商{q}"
            stem = f"在 {a} ÷ {b} 的竖式中，试商 {trial} 后发现商偏小，应该（ ）"
        else:
            correct = f"调小一格，改试商{q}"
            stem = f"在 {a} ÷ {b} 的竖式中，试商 {trial} 后发现商偏大，应该（ ）"
        opts = [f"调大一格，改试商{q}", f"调小一格，改试商{q}",
                f"不用调，商就是{trial}", "从个位重新试商"]
        out.append(mk_choice(stem, correct, [o for o in opts if o != correct],
                             "试商之后要把商乘除数回乘检验。",
                             "回乘以后看剩下的数比除数大还是小。",
                             f"{a}÷{b}={q}……{r}，正确商是{q}"))
    out.append(g_ceil_pack())
    out.append(g_floor_share())
    out.append(g_split_div())
    out.append(g_judge())
    out.append(g_compare_est())
    return out


def gen_a1_5():
    out = []
    for _ in range(4):
        a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=39, max_a=999, r_allow=False)
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "先看被除数的前两位够不够除。",
                      "不够除就把前三位合起来看。",
                      f"{a}÷{b}={q}（{b}的{q}倍是{a}）"))
    for _ in range(2):
        while True:
            b = rng.randint(11, 49)
            a = rng.randint(100, 999)
            if a // 10 < b and a % b == 0:
                break
        q = a // b
        size = "一位数" if q < 10 else ("两位数" if q < 100 else "三位数")
        opts = ["一位数", "两位数", "三位数"]
        out.append(mk_choice(f"{a} ÷ {b} 的商是几位数？", size, [o for o in opts if o != size],
                             "把被除数和除数都看成几个十。",
                             "先看被除数里能去掉几个除数。",
                             f"{a}÷{b}={q}，商是{size}"))
    out.append(g_split_div())
    out.append(g_split_div())
    out.append(g_three_step())
    out.append(g_three_step())
    out.append(g_ceil_pack())
    out.append(g_best_plan())
    return out


def gen_a1_6():
    out = []
    for _ in range(3):
        b = rng.randint(11, 49)
        r = rng.randint(1, b - 1)
        q = rng.randint(4, 39)
        while b * q + r > 999:
            q -= 1
        a = b * q + r
        out.append(mk("input", f"{a} ÷ {b} 的商是（ ）", q,
                      "余数一定要比除数小。",
                      "商乘除数加上余数，看是不是被除数。",
                      f"{a}÷{b}={q}……{r}"))
    for _ in range(2):
        b = rng.randint(11, 49)
        r = rng.randint(1, b - 1)
        q = rng.randint(4, 39)
        while b * q + r > 999:
            q -= 1
        a = b * q + r
        out.append(mk("input", f"{a} ÷ {b} 的余数是（ ）", r,
                      "余数一定比除数小。",
                      "用被除数减去商乘除数。",
                      f"{a}÷{b}={q}……{r}，余数是{r}"))
    out.append(g_tail_zero())
    out.append(g_tail_zero())
    out.append(g_remainder_change())
    out.append(g_compare_est())
    out.append(g_ceil_pack())
    out.append(g_floor_share())
    made, guard = 0, 0
    while made < 1 and guard < 200:
        guard += 1
        cand = []
        tries = 0
        while len(cand) < 4 and tries < 120:
            tries += 1
            b = rng.randint(11, 49)
            r = rng.randint(1, b - 1)
            q = rng.randint(4, 39)
            while b * q + r > 999:
                q -= 1
            a = b * q + r
            if any(c[0] == a for c in cand):
                continue
            cand.append((a, b, q, r))
        rs = [c[3] for c in cand]
        if len(cand) < 4 or len(set(rs)) < 4:
            continue
        made += 1
        best = max(cand, key=lambda c: c[3])
        correct = f"{best[0]} ÷ {best[1]} …… {best[3]}"
        dis = [f"{c[0]} ÷ {c[1]} …… {c[3]}" for c in cand if c is not best]
        out.append(mk_choice("下面各题中，余数最大的是（ ）", correct, dis,
                             "每个算式的余数都比除数小。",
                             "先算出每个算式的商和余数，再比一比。",
                             f"{best[0]}÷{best[1]}={best[2]}……{best[3]}"))
    return out


def gen_a1_7():
    out = []
    for _ in range(3):
        a = rng.randint(3, 9)
        b = rng.randint(3, 9)
        c = rng.randint(3, 9)
        total = a * b * c
        out.append(mk("input",
                      f"学校把 {total} 本图书平均分给 {a} 个年级，每个年级再平均分给 {b} 个班，"
                      f"每个班分到（ ）本", c,
                      "先求一层分到多少，再求下一层。",
                      "上一层分到的份数里，再平均分成更小的份。",
                      f"{total}÷{a}={total // a}（本），{total // a}÷{b}={c}（本）"))
    for _ in range(3):
        # 变式：连除逆向，先求班级总数再求年级数
        a2 = rng.randint(2, 6)
        b2 = rng.randint(2, 6)
        c2 = rng.randint(2, 6)
        total2 = a2 * b2 * c2
        out.append(mk("input",
                      f"学校把 {total2} 本图书平均分给若干个年级，每个年级有 {b2} 个班，"
                      f"每个班分到 {c2} 本，一共有（ ）个年级",
                      a2,
                      "先想一共有多少个班，再想有多少个年级。",
                      "用书的总数除以每班的本数，再除以每个年级的班数。",
                      f"{total2}÷{c2}={total2 // c2}（个班），{total2 // c2}÷{b2}={a2}（个年级）"))
    for _ in range(3):
        out.append(g_three_step())
    out.append(g_uniform())
    out.append(g_uniform())
    out.append(g_floor_share())
    out.append(g_ceil_pack())
    out.append(g_best_plan())
    out.append(g_judge())
    return out


def gen_a1_8():
    out = []
    for _ in range(3):
        x = rng.randint(6, 25)
        k = rng.randint(2, 5)
        out.append(mk("input",
                      f"果园里有梨树 {x} 棵，桃树的棵数是梨树的 {k} 倍，两种树一共有（ ）棵",
                      x + x * k,
                      "先由梨树求桃树，再把两种树合起来。",
                      "有关联的两个条件要配成一组用。",
                      f"桃树：{x}×{k}={x * k}（棵），一共 {x}＋{x * k}={x + x * k}（棵）"))
    for _ in range(3):
        # 变式：已知两种树总数与倍数关系，反推其中一种
        k2 = rng.randint(2, 4)
        x2 = rng.randint(3, 18)
        z2 = x2 * (k2 + 1)
        out.append(mk("input",
                      f"果园里梨树和桃树一共有 {z2} 棵，桃树的棵数是梨树的 {k2} 倍，"
                      f"桃树有（ ）棵",
                      x2 * k2,
                      "先求出梨树有多少棵，再求桃树。",
                      "把两种树看成几份，梨树是其中的一份，桃树是其中几份。",
                      f"一共 {k2 + 1} 份，梨树：{z2}÷{k2 + 1}={x2}（棵），"
                      f"桃树：{x2}×{k2}={x2 * k2}（棵）"))
    for _ in range(3):
        out.append(g_three_step())
    out.append(g_reverse_product())
    out.append(g_reverse_product())
    out.append(g_uniform())
    out.append(g_multi_quotient())
    out.append(g_best_plan())
    out.append(g_judge())
    return out


def gen_a1_9():
    out = []
    for _ in range(3):
        b = rng.randint(12, 45)
        q = rng.randint(3, 18)
        r = rng.randint(0, b - 1)
        out.append(mk("input",
                      f"一个数除以 {b}，商是 {q}，余数是 {r}，这个数是（ ）", b * q + r,
                      "被除数＝商×除数＋余数。",
                      "先乘后加，一步步算。",
                      f"{b}×{q}＋{r}={b * q + r}"))
    for _ in range(2):
        a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=30, max_a=999, r_allow=True)
        out.append(mk("input",
                      f"被除数是 {a}，除数是 {b}，商是 {q}，余数是（ ）", r,
                      "余数一定比除数小。",
                      "用被除数减去商乘除数。",
                      f"{a}－{b}×{q}={r}"))
    out.append(g_judge())
    out.append(g_judge())
    out.append(g_reverse_product())
    out.append(g_mul_div_check())
    out.append(g_division_pair())
    out.append(g_remainder_change())
    out.append(g_compare_est())
    return out


def gen_a1_10():
    out = []
    for _ in range(3):
        q = rng.randint(2, 9)
        b = rng.randint(2, 9) * 10
        a = b * q
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "把两个数都看成几个十。",
                      "用乘法口诀想商。",
                      f"{a}÷{b}={q}"))
    for _ in range(3):
        a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=39, max_a=999, r_allow=False)
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "先看被除数的前两位够不够除。",
                      "不够除就看前三位。",
                      f"{a}÷{b}={q}"))
    for _ in range(2):
        m = rng.randint(2, 9)
        q = rng.randint(2, 9)
        n = m * q
        out.append(mk_choice(f"{n * 10} ÷ {m * 10} 和 {n} ÷ {m} 的结果相同吗？",
                              "相同", ["不同", "前者大", "后者大"],
                              "把两个算式都化成几个十来比。",
                              "同一道算式，把两个数同时缩小十倍。",
                              f"{n * 10}÷{m * 10}={n}÷{m}={q}，两者结果相同"))
    out.append(g_split_div())
    out.append(g_judge())
    out.append(g_compare_est())
    out.append(g_mul_div_check())
    return out


def gen_a1_11():
    out = []
    for _ in range(3):
        q = rng.randint(2, 9)
        b = rng.randint(2, 9) * 10
        a = b * q
        k = rng.randint(2, 6)
        out.append(mk("input", f"在 {a} ÷ {b} = {q} 中，把被除数和除数同时乘 {k}，商是（ ）",
                      (a * k) // (b * k),
                      "被除数和除数同时乘相同的数，商不变。",
                      "同时乘或同时除以同一个不为零的数。",
                      f"{a * k}÷{b * k}={(a * k) // (b * k)}，商不变"))
    for _ in range(3):
        q = rng.randint(2, 9)
        b = rng.randint(2, 9) * 10
        a = b * q
        k = rng.choice([d for d in (2, 3, 4, 5) if b % d == 0])
        out.append(mk("input", f"在 {a} ÷ {b} = {q} 中，把被除数和除数同时除以 {k}，商是（ ）",
                      (a // k) // (b // k),
                      "被除数和除数同时除以相同的数，商不变。",
                      "同时乘或同时除以同一个不为零的数。",
                      f"{a // k}÷{b // k}={(a // k) // (b // k)}，商不变"))
    for k in (2, 3, 5):
        out.append(mk_choice(f"在除法算式中，把被除数乘 {k}，除数不变，商会（ ）",
                              "乘以相同的数",
                              ["变成原来的商", "除以相同的数", "无法确定"],
                              "被除数变了，除数没变，商也会跟着变。",
                              "商是被除数里面有几个除数。",
                              f"被除数乘{k}，除数不变，商也乘{k}"))
    out.append(g_tail_zero())
    out.append(g_remainder_change())
    out.append(g_division_pair())
    out.append(g_judge())
    return out


def gen_a1_12():
    out = []
    for _ in range(4):
        b = rng.randint(21, 79)
        if b % 10 == 0:
            continue
        q = rng.randint(3, 18)
        r = rng.randint(0, b - 1)
        a = b * q + r
        est = a // round10(b)
        if est < 2:
            continue
        out.append(mk("input", f"估算 {a} ÷ {b} 的商大约是多少？", est,
                      "把除数看成最接近的整十数。",
                      "把被除数也看成整十数再口算。",
                      f"把{b}看作{round10(b)}，{a}÷{round10(b)}≈{est}"))
    for _ in range(2):
        b = rng.randint(21, 79)
        if b % 10 == 0:
            continue
        b10 = round10(b)
        cands = [x for x in (b10 - 10, b10, b10 + 10) if x > 0 and x != b]
        out.append(mk_choice(f"估算 {rng.randint(150, 560)} ÷ {b}，应把 {b} 看作（ ）",
                              str(b10), [str(c) for c in cands],
                              "四舍法：把除数看成最接近的整十数。",
                              "个位不满五舍去，满五进一。",
                              f"{b}的最接近整十数是{b10}"))
    out.append(g_compare_est())
    out.append(g_compare_est())
    out.append(g_compare_est())
    out.append(g_judge())
    out.append(g_split_div())
    out.append(g_ceil_pack())
    return out


def gen_a1_13():
    out = []
    for _ in range(3):
        w = rng.randint(5, 20)
        n = rng.randint(3, 12)
        out.append(mk("input", f"商店运来 {w * n} 千克大米，每袋装 {w} 千克，能装（ ）袋", n,
                      "想：每袋装同样多，一共能装几袋。",
                      "用除法算一算。",
                      f"{w * n}÷{w}={n}（袋）"))
    for _ in range(3):
        # 变式：先乘后除，先算总量再平均分
        a3 = rng.randint(2, 6)
        b3 = rng.randint(2, 9)
        ab3 = a3 * b3
        cands = [d for d in range(2, 7) if ab3 % d == 0]
        c3 = rng.choice(cands)
        out.append(mk("input",
                      f"学校买来 {a3} 箱彩笔，每箱 {b3} 支，一共 {ab3} 支，"
                      f"平均分给 {c3} 个班，每个班分到（ ）支",
                      ab3 // c3,
                      "先算出一共有多少支，再想每个班分几支。",
                      "先乘后除，用总数除以班数。",
                      f"{a3}×{b3}={ab3}（支），{ab3}÷{c3}={ab3 // c3}（支）"))
    out.append(g_ceil_pack())
    out.append(g_ceil_pack())
    out.append(g_floor_share())
    out.append(g_floor_share())
    out.append(g_three_step())
    out.append(g_three_step())
    out.append(g_uniform())
    out.append(g_best_plan())
    out.append(g_compare_est())
    return out


def gen_a1_14():
    out = []
    for _ in range(3):
        q = rng.randint(2, 9)
        b = rng.randint(2, 9) * 10
        a = b * q
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "把两个数都看成几个十。",
                      "用乘法口诀想商。",
                      f"{a}÷{b}={q}"))
    for _ in range(3):
        a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=39, max_a=999, r_allow=False)
        out.append(mk("input", f"{a} ÷ {b} = （ ）", q,
                      "先看被除数的前两位够不够除。",
                      "不够除就看前三位。",
                      f"{a}÷{b}={q}"))
    for _ in range(2):
        b = rng.randint(21, 79)
        if b % 10 == 0:
            continue
        q = rng.randint(3, 18)
        r = rng.randint(0, b - 1)
        a = b * q + r
        est = a // round10(b)
        if est < 2:
            continue
        out.append(mk("input", f"估算 {a} ÷ {b} 的商大约是多少？", est,
                      "把除数看成最接近的整十数。",
                      "把被除数也看成整十数再口算。",
                      f"把{b}看作{round10(b)}，{a}÷{round10(b)}≈{est}"))
    out.append(g_split_div())
    out.append(g_judge())
    out.append(g_ceil_pack())
    out.append(g_best_plan())
    return out


def gen_a1_15():
    out = []
    for _ in range(3):
        a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=30, max_a=999, r_allow=True)
        out.append(mk("input",
                      f"在除法竖式中，被除数＝商×除数＋余数。已知被除数是 {a}，除数是 {b}，"
                      f"商是 {q}，余数是（ ）", r,
                      "余数一定比除数小。",
                      "用被除数减去商乘除数。",
                      f"{a}－{b}×{q}={r}"))
    out.append(g_tail_zero())
    out.append(g_tail_zero())
    out.append(g_remainder_change())
    out.append(g_remainder_change())
    out.append(g_reverse_product())
    out.append(g_reverse_product())
    out.append(g_mul_div_check())
    out.append(g_division_pair())
    for aa, bb, qq in ((60, 20, 3), (48, 24, 2)):
        out.append(mk_choice(f"观察 {aa}÷{bb}＝{qq}、{aa * 10}÷{bb * 10}＝{qq}、"
                              f"{aa * 100}÷{bb * 100}＝{qq}，这说明（ ）",
                              "被除数和除数同时乘相同的数，商不变",
                              ["被除数和除数同时乘相同的数，商也乘相同的数",
                               "除数越大商越小，两者没有关系",
                               "只有整十数才能这样算"],
                              "这几个算式之间有共同点。",
                              "看看被除数、除数各变成了几倍。",
                              "被除数和除数同时扩大相同倍数，商不变"))
    out.append(mk_choice("在除法竖式中，如果余数比除数大，说明商（ ）",
                          "试小了，要调大",
                          ["试大了，要调小", "正好，不用调整", "和除数没有关系"],
                          "试商之后要把商乘除数回乘检验。",
                          "回乘以后看看剩下的数比除数大还是小。",
                          "余数比除数大，说明商试小了，要调大"))
    return out


GENS = {
    "A1-1": gen_a1_1, "A1-2": gen_a1_2, "A1-3": gen_a1_3, "A1-4": gen_a1_4,
    "A1-5": gen_a1_5, "A1-6": gen_a1_6, "A1-7": gen_a1_7, "A1-8": gen_a1_8,
    "A1-9": gen_a1_9, "A1-10": gen_a1_10, "A1-11": gen_a1_11, "A1-12": gen_a1_12,
    "A1-13": gen_a1_13, "A1-14": gen_a1_14, "A1-15": gen_a1_15,
}


def item_key(it):
    return re.sub(r"\s+", "", it.get("q", "")) + "|" + "|".join(
        str(o) for o in (it.get("opts") or []))


def make_filler():
    """去重之后用来补题的备用题型（同样由 Python 计算答案）"""
    a, b, q, r = div_case(b_lo=11, b_hi=49, q_lo=4, q_hi=39, max_a=999, r_allow=False)
    style = rng.randint(0, 3)
    if style == 0:
        return mk("input", f"{a} ÷ {b} = （ ）", q,
                  "先看被除数的前两位够不够除。",
                  "不够除就把前三位合起来看。",
                  f"{a}÷{b}={q}（{b}的{q}倍是{a}）")
    if style == 1:
        return mk("input", f"{a} 个钉子，每 {b} 个装一盒，可以装（ ）盒", q,
                  "想：每盒装同样多，一共能装几盒。",
                  "用除法算一算能不能装满。",
                  f"{a}÷{b}={q}（盒）")
    if style == 2:
        b2 = rng.randint(21, 79)
        if b2 % 10 == 0:
            b2 += 1
        est = max(1, a // round10(b2))
        return mk("input", f"估算 {a} ÷ {b2} 的商大约是多少？", est,
                  "把除数看成最接近的整十数。",
                  "把被除数也看成整十数再口算。",
                  f"把{b2}看作{round10(b2)}，{a}÷{round10(b2)}≈{est}")
    return g_judge()


def assign_levels(items):
    """按出题来源自动标注难度层级 lv：

    · 拔高题（g_* 生成器产出）→ lv=3
    · 知识点生成器直出的题，按调用行号分组：第一组是课本基础题（lv=1），
      其余是课内变式/中等题（lv=2）
    标注结果写进题库 JSON 的 "lv" 字段，供按年级分档取题使用。
    """
    groups = {}
    for it in items:
        name, line = it.pop("_src")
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


def main():
    kps = parse_map()
    units = []
    seen = set()          # 全局去重：同一道题不在两个关卡里重复出现
    for i in range(1, 16):
        kp = f"A1-{i}"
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
        guard = 0
        while len(items) < PER_UNIT and guard < 400:
            guard += 1
            it = make_filler()
            if it is None:
                continue
            k = item_key(it)
            if k in seen:
                continue
            seen.add(k)
            items.append(it)
        items = items[:PER_UNIT]
        assign_levels(items)
        for n, it in enumerate(items, 1):
            it["id"] = f"u1-{i}-{n:02d}"
            it["kp"] = kp
        units.append({
            "id": f"u1-{i}",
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
            "title": "苏教版四年级数学 · 上册第 1 单元",
            "textbook": "苏教版 义务教育教科书 数学 四年级上册（2022 年版课程标准修订）",
            "version": "unit01-v2-adv",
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
        print(f"  {u['id']}  {u['name']:<18} {u['pages']:<5} {len(u['items'])} 题")


if __name__ == "__main__":
    main()
