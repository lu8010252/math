# -*- coding: utf-8 -*-
"""上册第 6 单元《大数的运算》拔高档（lv=3）重做。

用法：python _gen_up_hard06.py

做法：
1) rewrite_hard()：用下面 57 类拔高模板重写每关的 5 道拔高题
   （保留原 id 与 kp，lv=3，跑结构自检；基础 / 中等题一题不动）。
2) verify_hard()：只从题干文本重新解析、独立复算本单元全部拔高题。

纪律：
- 答案一律由 Python 计算后写入，不手写答案、不写表达式。
- hint / hint2 一律不含阿拉伯数字（防泄题）。
- 每道拔高题至少命中两条难度特征：两步以上推理 / 错因分析 / 方案比较择优 /
  逆向求条件 / 变式对照 / 说理判断 / 估算与精确值对照。
- 只用本单元已有题目体现过的知识点，不超纲。
"""
import json
import math
import os
import random
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _gen_up_hard_common import mk, mk_choice, rewrite_hard

ROOT = os.path.dirname(os.path.abspath(__file__))
QDIR = os.path.join(ROOT, "questions")
UNIT_FILE = "questions_unit06.json"

YI = 100000000            # 一亿

# 计算器长算式按键顺序的标准说法（出题与独立复算共用同一份表述）
KEYS_MIX_TEXT = "先按数字键和乘号键算出积，再按加号键和数字键，最后按等号键"
KEYS_TWO_MUL_TEXT = ("先按数字键和乘号键算出第一个积，再按加号键和数字键、"
                     "乘号键算出第二个积，最后按等号键")


# ---------------------------------------------------------------- 小工具
def _round10(x):
    """看成最接近的整十数（与本单元原有题目口径一致）"""
    return int(math.floor(x / 10.0 + 0.5)) * 10


def _round100(x):
    """看成最接近的整百数"""
    return int(math.floor(x / 100.0 + 0.5)) * 100


def _est_mul(a, b):
    """估算口径：三位数看成最接近的整百数，两位数看成最接近的整十数"""
    return ((a + 50) // 100) * 100 * ((b + 5) // 10) * 10


def _num(x):
    """整数就写成整数，避免解析里出现 75000000.0 这种尾巴"""
    if isinstance(x, float) and x == int(x):
        return str(int(x))
    return str(x)


def _isqrt(n):
    r = math.isqrt(n)
    return r if r * r == n else None


# ================================================================
# u6-1 三位数乘两位数的笔算
# ================================================================

def t_shift_err(rng, v):
    """错因分析：第二个部分积没有向左错位（错因分析 + 两步推理）"""
    while True:
        a = rng.randint(124, 968)
        b = rng.randint(23, 86)
        if b % 10 and b // 10:
            break
    p1, p2 = a * (b % 10), a * (b // 10)
    wrong = p1 + p2
    q = (f"小明用竖式计算 {a} × {b} 时，把十位上的部分积直接写在个位积的下面，"
         f"没有向左错开一位，写出的积是 {wrong}。小明错在哪里？正确的积是（ ）")
    sol = (f"错在第二个部分积没有向左错开一位。个位积是 {a} × {b % 10}＝{p1}，"
           f"十位积是 {a} × {b // 10}＝{p2}，末位向左错开一位应写成 {p2 * 10}，"
           f"{p1} ＋ {p2 * 10}＝{a * b}，所以正确的积是 {a * b}")
    return mk("input", q, a * b,
              "想一想十位上的数表示几个十，它乘出来的积该写在哪一行。",
              "第二个部分积的末位要向左挪一位再相加。", sol)


def t_carry_err(rng, v):
    """错因分析：个位部分积多算了几（错因分析 + 两步推理）"""
    a = rng.randint(213, 897)
    b = rng.randint(23, 79)
    d = rng.choice([1, 2, 3])
    wrong = a * b + 10 * d
    q = (f"小红用竖式计算 {a} × {b} 时，个位上的部分积比正确的多算了 {d}，"
         f"最后写出的积是 {wrong}。请指出她的错误，正确的积是（ ）")
    sol = (f"个位上的部分积多算了 {d}，整个积就多了 {10 * d}；"
           f"正确的积是 {wrong} － {10 * d}＝{a * b}。"
           f"也可以重新列竖式：个位积 {a} × {b % 10}＝{a * (b % 10)}，"
           f"十位积 {a} × {b // 10}＝{a * (b // 10)}，"
           f"{a * (b % 10)} ＋ {a * (b // 10) * 10}＝{a * b}")
    return mk("input", q, a * b,
              "想一想个位上的部分积错了，积会多多少。",
              "用正确的部分积重新错位相加一遍。", sol)


def t_rev_factor(rng, v):
    """逆向求条件：已知积与一个因数，倒推另一个因数（逆向 + 两步）"""
    b = rng.randint(12, 98)
    x = rng.randint(13, 89)
    p = b * x
    q = f"小明算一道乘法题，算出的积是 {p}，其中一个因数是 {b}。另一个因数是（ ）"
    sol = (f"用积除以一个因数求出另一个因数：{p} ÷ {b}＝{x}；"
           f"验算：{b} × {x}＝{p}，所以另一个因数是 {x}")
    return mk("input", q, x,
              "想一想用积除以已经知道的因数能得到什么。",
              "求出以后再用乘法验算一遍，看看积对不对。", sol)


def t_est_best(rng, v):
    """方案比较择优：两种估法比较谁更接近 + 精确积（择优 + 两步）"""
    while True:
        a = rng.randint(324, 876)
        b = rng.randint(23, 86)
        if a % 100 != 50:
            break
    a1 = _round100(a)
    a2 = a1 + 100 if a < a1 else a1 - 100
    if a2 <= 0:
        a2 = a1 + 100
    e1, e2 = a1 * b, a2 * b
    exact = a * b
    closer = "甲" if abs(e1 - exact) < abs(e2 - exact) else "乙"
    q = (f"估算 {a} × {b} 的积：甲把 {a} 看作 {a1}，估得积是 {e1}；"
         f"乙把 {a} 看作 {a2}，估得积是 {e2}。谁的估计更接近正确的积？正确的积是（ ）")
    sol = (f"甲的估计 {e1} 与精确积相差 {abs(e1 - exact)}，"
           f"乙的估计 {e2} 与精确积相差 {abs(e2 - exact)}，"
           f"所以{closer}的估计更接近。精确积是 {a} × {b}＝{exact}")
    return mk("input", q, exact,
              "先把两种估计值都写出来，再和真实的积比一比谁更接近。",
              "被乘数看作哪个整百数更接近原数，估出来的积就更接近。", sol)


def t_est_exact_diff(rng, v):
    """估算与精确值对照：估计值与精确积相差多少（对照 + 两步）"""
    a = rng.randint(324, 876)
    b = rng.randint(23, 86)
    est = _est_mul(a, b)
    exact = a * b
    diff = abs(exact - est)
    q = (f"估算 {a} × {b} 的积：把 {a} 看作最接近的整百数，把 {b} 看作最接近的整十数，"
         f"估得积大约是 {est}。用竖式算出精确的积以后，估计值与精确积相差（ ）")
    sol = (f"估得积大约是 {est}，精确的积是 {a} × {b}＝{exact}，"
           f"估计值与精确积相差 {diff}。估算只能看出积大约有多大，"
           f"要写得数还得用竖式算出精确积。")
    return mk("input", q, diff,
              "先把估计值和精确积都算出来，再看它们相差多少。",
              "估出来的只是大概数，精确值要靠竖式。", sol)


# ================================================================
# u6-2 乘数中间或末尾有 0
# ================================================================

def t_zero_err(rng, v):
    """错因分析：乘数末尾的 0 补漏了（错因 + 两步）"""
    a = rng.randint(112, 986)
    t = rng.randint(11, 89)
    b0 = t * 10
    wrong = a * t
    q = (f"小明用竖式计算 {a} × {b0} 时，把乘数末尾的 0 补漏了，算出的积是 {wrong}。"
         f"小明错在哪里？正确的积是（ ）")
    sol = (f"乘数末尾有一个 0，先算 {a} × {t}＝{a * t}，再在积的末尾补上一个 0，"
           f"{a * t} × 10＝{a * b0}，所以正确的积是 {a * b0}")
    return mk("input", q, a * b0,
              "想一想乘数末尾的零是什么时候补上去的、要补几个。",
              "末尾的零先不算，最后在积的末尾补上同样多的零。", sol)


def t_mid_zero(rng, v):
    """错因分析：被乘数中间的 0 被漏掉（错因 + 两步）"""
    a = rng.choice([103, 205, 302, 407, 506, 604, 701, 809, 906, 208, 309, 507])
    b = rng.randint(23, 86)
    a2 = int(str(a)[0] + str(a)[2])
    wrong = a2 * b
    q = (f"小明用竖式计算 {a} × {b} 时，把被乘数中间的 0 漏掉了，算出的积是 {wrong}。"
         f"小明错在哪里？正确的积是（ ）")
    sol = (f"被乘数中间的 0 要占着位置，不能漏掉。漏掉以后算的是 {a2} × {b}＝{wrong}，"
           f"正确的积是 {a} × {b}＝{a * b}")
    return mk("input", q, a * b,
              "想一想中间的零在竖式里占的是什么位置。",
              "零乘任何数都得零，但位置要给它留着。", sol)


def t_zero_append(rng, v):
    """变式对照：把乘数末尾的 0 去掉，积会怎么变（变式 + 两步）"""
    a = rng.randint(113, 987)
    t = rng.randint(12, 89)
    b0 = t * 10
    q = (f"计算 {a} × {b0}。如果把这个算式里乘数末尾的 0 去掉，乘数变成 {t}，"
         f"去掉以后算出的积是（ ）")
    sol = (f"乘数末尾有一个 0，去掉后乘数变成 {t}，新的积是 {a} × {t}＝{a * t}，"
           f"正好是原积 {a * b0} 的十分之一")
    return mk("input", q, a * t,
              "去掉末尾的零以后，乘数就变小了，要重新算一遍积。",
              "去掉一个零，积就缩小到原来的十分之一。", sol)


def t_zero_talk(rng, v):
    """说理判断：乘数末尾有两个 0，积末尾就正好有两个 0 吗（说理 + 变式）"""
    q = "小红说：'乘数末尾有两个 0，积的末尾就一定正好有两个 0。' 小红说得对吗？请举例说明理由。"
    correct = "说得不对，积末尾的 0 可能比两个多"
    distractors = ["说得对，积的末尾一定正好有两个 0",
                   "说得不对，乘数末尾的 0 不用补到积上",
                   "说得对，因为 0 乘任何数都得 0"]
    sol = ("说得不对。乘数末尾的两个 0 要在积的末尾补出来，可如果被乘数的末尾也有 0，"
           "积末尾的 0 就更多。例如 250 × 100＝25000，积的末尾有 3 个 0，比两个多。")
    return mk_choice(q, correct, distractors,
                     "想一想被乘数的末尾有没有零。",
                     "举一个被乘数末尾也有零的例子。", sol, rng)


def t_zero_count(rng, v):
    """变式对照：两个因数末尾的 0 与积末尾的 0（变式 + 说理）"""
    t1 = rng.choice([1, 2])
    if t1 == 1:
        d = rng.choice([11, 12, 13, 21, 23, 31, 37, 41, 43, 47, 51, 53])
        a = d * 10
    else:
        d = rng.choice([1, 2, 3, 4, 6, 7, 8, 9])
        a = d * 100
    e = rng.choice([3, 7, 9, 11, 13])
    b = e * 10
    ans = t1 + 1
    q = (f"计算 {a} × {b}，被乘数末尾有 {t1} 个 0，乘数末尾有 1 个 0，"
         f"它们的积末尾至少有多少个 0？")
    sol = (f"{a} 末尾有 {t1} 个 0，{b} 末尾有 1 个 0，两个末尾的 0 相乘会得到 {ans} 个 0，"
           f"所以积末尾至少有 {ans} 个 0。{a} × {b}＝{a * b}，正好有 {ans} 个 0。")
    return mk("input", q, ans,
              "想一想两个因数末尾的零乘在一起会得到几个零。",
              "末尾的零相乘，个数是两边加起来。", sol)


# ================================================================
# u6-3 三位数乘两位数的应用
# ================================================================

def t_app_two(rng, v):
    """两步应用：卖出若干箱后还剩多少瓶（两步推理）"""
    a = rng.randint(9, 24)
    b = rng.randint(12, 48)
    c = rng.randint(2, a - 3)
    ans = (a - c) * b
    q = f"商店运来 {a} 箱饮料，每箱 {b} 瓶，卖出 {c} 箱后还剩（ ）瓶"
    sol = (f"卖出的箱数是 {c} 箱，剩下的箱数是 {a} － {c}＝{a - c} 箱，"
           f"{a - c} 箱 × {b} 瓶＝{ans} 瓶，所以还剩 {ans} 瓶")
    return mk("input", q, ans,
              "先算剩下几箱，再算每箱有多少瓶。",
              "剩下的箱数乘上每箱的瓶数，才是剩下的瓶数。", sol)


def t_plan_buy(rng, v):
    """方案比较择优：整件买与散买哪个省（择优 + 两步）"""
    n = rng.choice([12, 16, 18, 20, 24])
    k = rng.choice([2, 3, 4, 6])
    while n % k:
        k = rng.choice([2, 3, 4, 6])
    p1 = rng.randint(4, 9)
    pk = rng.randint(max(k, p1 * k - 8), p1 * k - 1)
    ans = n * p1 - (n // k) * pk
    q = (f"买 {n} 支笔，甲店每支 {p1} 元，乙店每 {k} 支 {pk} 元。"
         f"在两家店买同样多的笔，乙店比甲店省（ ）元")
    sol = (f"甲店：{n} × {p1}＝{n * p1}（元）；乙店：{n} ÷ {k}＝{n // k} 盒，"
           f"{n // k} × {pk}＝{(n // k) * pk}（元）；"
           f"{n * p1} － {(n // k) * pk}＝{ans}（元），所以乙店省 {ans} 元")
    return mk("input", q, ans,
              "分别算出两家店一共要多少钱，再比一比。",
              "先想清楚在每家店买这些笔要几盒或者几支。", sol)


def t_speed_cmp(rng, v):
    """方案比较择优：两车同时出发谁先到、早到几小时（择优 + 两步）"""
    v1 = rng.randint(48, 96)
    v2 = rng.randint(24, 45)
    d = v1 * v2
    ans = v1 - v2
    q = (f"甲车每小时行 {v1} 千米，乙车每小时行 {v2} 千米，两车同时从 A 地开往 B 地，"
         f"A、B 两地相距 {d} 千米。甲车比乙车早到（ ）小时")
    sol = (f"甲车行完全程要 {d} ÷ {v1}＝{v2}（小时）；乙车行完全程要 {d} ÷ {v2}＝{v1}（小时）；"
           f"{v1} － {v2}＝{ans}（小时），所以甲车早到 {ans} 小时")
    return mk("input", q, ans,
              "先分别算出两车行完全程各要几小时。",
              "速度大的车行完全程用的时间少。", sol)


def t_rev_qty(rng, v):
    """逆向求条件：知道总钱数和单价，求最多能买多少套（逆向 + 两步）"""
    price = rng.randint(35, 95)
    n = rng.randint(8, 25)
    rest = rng.randint(1, price - 1)
    total = price * n + rest
    q = f"用计算器算一算：妈妈带了 {total} 元，每套桌椅 {price} 元，最多能买（ ）套"
    sol = (f"{total} ÷ {price}＝{n}……{rest}，商是 {n}，余下的 {rest} 元不够再买一套，"
           f"所以最多能买 {n} 套")
    return mk("input", q, n,
              "用带的钱数除以一套的价钱。",
              "余下的钱如果不够再买一套，就不能再多买。", sol)


def t_unit_price(rng, v):
    """方案比较择优：两种单价买同样多，多花多少（择优 + 两步）"""
    w = rng.choice([5, 10])
    p = rng.randint(26, 60)
    q_price = p + rng.randint(2, 9)
    m = rng.randint(3, 9)
    ans = (q_price - p) * m
    q = (f"甲超市大米每袋 {w} 千克 {p} 元，乙超市大米每袋 {w} 千克 {q_price} 元。"
         f"买 {m} 袋大米，在乙超市比在甲超市多花（ ）元")
    sol = (f"每袋乙超市比甲超市贵 {q_price} － {p}＝{q_price - p}（元），"
           f"买 {m} 袋就多花 {q_price - p} × {m}＝{ans}（元）")
    return mk("input", q, ans,
              "先比一比每袋贵多少，再乘上袋数。",
              "每袋贵的钱乘上袋数，就是多花的钱。", sol)


# ================================================================
# u6-4 计算器的按键与用法
# ================================================================

def t_keys_order(rng, v):
    """计算器按键顺序：混合运算该怎样按（两步 + 说理）"""
    a = rng.randint(23, 89)
    b = rng.randint(12, 48)
    c = rng.randint(120, 980)
    q = f"用计算器算 {a} × {b} ＋ {c}，按的键的顺序是（ ）"
    correct = KEYS_MIX_TEXT
    distractors = ["先按加号键和数字键，再按乘号键和数字键，最后按等号键",
                   "先按数字键和加号键算出和，再按乘号键和数字键，最后按等号键",
                   "先按数字键、乘号键和数字键，按加号键和数字键后不用按等号键"]
    sol = (f"混合运算先算乘法：先按数字键 {a}、乘号键、数字键 {b}，再按加号键、"
           f"数字键 {c}，最后按等号键。")
    return mk_choice(q, correct, distractors,
                     "想一想混合运算先算哪一步，再想按键的先后。",
                     "计算器上的运算要一个一个按，顺序不能颠倒。", sol, rng)


def t_key_digit_err(rng, v):
    """错因分析：计算器上把乘数按错了（错因 + 两步）"""
    a = rng.randint(124, 968)
    b = rng.randint(23, 86)
    b2 = b + rng.choice([-2, -1, 1, 2])
    if b2 < 11 or b2 % 10 == 0 or b2 == b:
        b2 = b + 1
    wrong = a * b2
    q = (f"小明用计算器算 {a} × {b} 时，把乘数 {b} 按成了 {b2}，屏幕上显示 {wrong}。"
         f"他错在哪里？正确的积是（ ）")
    sol = (f"乘数按错了，按成了 {b2}，所以得数是 {a} × {b2}＝{wrong}；"
           f"正确的积是 {a} × {b}＝{a * b}")
    return mk("input", q, a * b,
              "先看看是哪个数按错了。",
              "把按错的数字改回来，再算一次。", sol)


def t_keys_seq_err(rng, v):
    """错因分析：加号与乘号按反了（错因 + 两步）"""
    a = rng.randint(23, 89)
    b = rng.randint(12, 48)
    c = rng.randint(120, 980)
    wrong = a + b + c
    q = (f"小明用计算器算 {a} × {b} ＋ {c} 时，先按了数字键和加号键，再按乘号键，"
         f"算出的得数是 {wrong}。他错在哪里？正确的得数是（ ）")
    sol = (f"他把加号按在了乘号前面，计算器就把三个数加在一起了："
           f"{a} ＋ {b} ＋ {c}＝{wrong}。正确的做法是先算乘法："
           f"{a} × {b}＝{a * b}，{a * b} ＋ {c}＝{a * b + c}")
    return mk("input", q, a * b + c,
              "想一想混合运算应该先算哪一步。",
              "先算出乘积，再把加数加上去。", sol)


def t_forget_clear(rng, v):
    """错因分析：没按清除键，计算器连着算（错因 + 两步）"""
    a = rng.randint(12, 48)
    b = rng.randint(11, 39)
    c = rng.randint(2, 9)
    d = rng.randint(3, 9)
    ans = a * b * c * d
    q = (f"小明用计算器算完 {a} × {b} 后，没有按清除键，就接着输入数字 {c}，按乘号键，"
         f"再输入数字 {d}，最后按等号键。计算器上显示的得数是（ ）")
    sol = (f"计算器会按输入的顺序从左到右连着算：{a} × {b}＝{a * b}，"
           f"{a * b} × {c}＝{a * b * c}，{a * b * c} × {d}＝{ans}，"
           f"所以屏上显示 {ans}；小明少按了清除键。")
    return mk("input", q, ans,
              "想一想上一个算式没有清空时，再输入数字会怎样。",
              "计算器上的运算是按从左到右的顺序连续进行的。", sol)


def t_calc_check(rng, v):
    """估算与精确值对照：计算器的得数与估计值相差多少（对照 + 两步）"""
    a = rng.randint(324, 876)
    b = rng.randint(23, 86)
    est = _est_mul(a, b)
    exact = a * b
    q = (f"用计算器算 {a} × {b}，屏幕上显示 {exact}。小明估算时把 {a} 看作最接近的整百数，"
         f"把 {b} 看作最接近的整十数，估得积大约是 {est}。估计值与得数相差（ ）")
    sol = (f"估得积大约是 {est}，计算器算出的得数是 {exact}，"
           f"两者相差 {abs(exact - est)}；相差不大，说明计算器算出的结果比较合理。")
    return mk("input", q, abs(exact - est),
              "先估一遍，再和计算器上的得数比一比。",
              "估出来的只是大概，结果还是要用计算器算。", sol)


# ================================================================
# u6-5 用计算器解决实际问题
# ================================================================

def t_rev_multiple(rng, v):
    """逆向求条件：由积与倍数关系倒推较大的因数（逆向 + 两步）"""
    s = rng.randint(6, 29)
    k = rng.randint(3, 9)
    p = k * s * s
    q = f"两个数的积是 {p}，其中较大的数是较小的数的 {k} 倍。较大的数是（ ）"
    sol = (f"先去掉 {k} 倍的关系：{p} ÷ {k}＝{s * s}，而 {s * s} 是 {s} × {s}，"
           f"所以较小的数是 {s}，较大的数是 {k} × {s}＝{k * s}")
    return mk("input", q, k * s,
              "先用积除以倍数，再看看剩下的是哪个数的平方。",
              "两个数的积除以倍数后，剩下的应该是较小数的平方。", sol)


def t_calc_change(rng, v):
    """用计算器解决实际问题：算出该找回多少钱（两步）"""
    p = rng.randint(45, 160)
    n = rng.randint(8, 24)
    m = p * n + rng.randint(6, 220)
    q = f"用计算器算一算：每套桌椅 {p} 元，买了 {n} 套，付了 {m} 元，应找回（ ）元"
    sol = f"一共花了 {p} × {n}＝{p * n}（元），找回 {m} － {p * n}＝{m - p * n}（元）"
    return mk("input", q, m - p * n,
              "先算一共花了多少钱，再从付出的钱里减掉。",
              "找回的钱等于付出的钱减去花掉的钱。", sol)


def t_calc_app(rng, v):
    """两步实际问题：原来一共有多少零件（逆向 + 两步）"""
    k = rng.randint(18, 96)
    t = rng.randint(6, 24)
    r = rng.randint(10, 300)
    ans = k * t + r
    q = (f"用计算器算一算：一台机器每小时加工 {k} 个零件，加工了 {t} 小时后，"
         f"还有 {r} 个零件没有加工完。原来一共有（ ）个零件")
    sol = (f"已经加工了 {k} × {t}＝{k * t}（个），加上没有加工完的 {r} 个，"
           f"原来一共有 {k * t} ＋ {r}＝{ans}（个）")
    return mk("input", q, ans,
              "先算已经加工了多少个，再把没加工完的加上。",
              "总数等于已经加工的加上还没加工的。", sol)


def t_calc_plan(rng, v):
    """方案比较择优：整箱买与单买，用计算器算总价（择优 + 两步）"""
    k = rng.randint(6, 12)
    p = rng.randint(4, 9)
    pk = rng.randint(int(k * p * 0.75) + 1, k * p - 1)
    n = rng.randint(3, 9)
    ans = n * k * p - n * pk
    q = (f"超市牛奶整箱买，每箱 {k} 瓶 {pk} 元；单买每瓶 {p} 元。"
         f"买 {n} 箱整箱牛奶，按单买的价格要花的钱比整箱买多（ ）元")
    sol = (f"整箱买要 {n} × {pk}＝{n * pk}（元）；这些牛奶一共 {n} × {k}＝{n * k} 瓶，"
           f"按单买的价格要 {n * k} × {p}＝{n * k * p}（元）；"
           f"{n * k * p} － {n * pk}＝{ans}（元），所以按单买要多花 {ans} 元")
    return mk("input", q, ans,
              "先算整箱买一共多少钱，再算按单买要多少钱。",
              "两种买法都要先算出一共有多少瓶。", sol)


def t_calc_talk(rng, v):
    """说理判断：计算器算完要不要检验（说理 + 变式）"""
    q = ("小明用计算器算完一道乘法题后说：'计算器算得又快又准，结果直接抄下来就行，"
         "不用检查。' 小明说得对吗？")
    correct = "说得不对，计算器按错键也会算错，还要估算一下检验结果是否合理"
    distractors = ["说得对，计算器不会算错，不用检查",
                   "说得不对，但只要多按几次等号键就行",
                   "说得对，检查太浪费时间"]
    sol = ("说得不对。计算器再快，也要看有没有按错键；算完先估一估积大约有多大，"
           "再和算出来的得数比一比，才能发现得数是否合理。")
    return mk_choice(q, correct, distractors,
                     "想一想计算器会不会按错键。",
                     "算完以后还要用估计的办法检验一下结果。", sol, rng)


# ================================================================
# u6-6 探索乘法规律
# ================================================================

def t_law_one(rng, v):
    """规律：一个因数不变，积跟着变，再把积扩大（规律 + 两步）"""
    a = rng.randint(13, 79)
    b = rng.randint(12, 48)
    k = rng.randint(2, 6)
    m = rng.randint(2, 5)
    p = a * b
    q = (f"已知 {a} × {b} ＝ {p}。一个因数不变，另一个因数扩大到原来的 {k} 倍，"
         f"积就扩大到原来的 {k} 倍；再把这个新的积扩大到原来的 {m} 倍，最终的积是（ ）")
    sol = (f"一个因数不变，另一个因数扩大到原来的 {k} 倍，积就扩大到 {p} × {k}＝{p * k}；"
           f"再把积扩大到原来的 {m} 倍，{p * k} × {m}＝{p * k * m}")
    return mk("input", q, p * k * m,
              "一个因数不变时，积跟着另一个因数同样地变。",
              "每扩大一次，就用原来的积乘一次扩大的倍数。", sol)


def t_law_both(rng, v):
    """规律：两个因数分别扩大，积扩大的是两个倍数的乘（规律 + 两步）"""
    a = rng.randint(13, 79)
    b = rng.randint(12, 48)
    k1 = rng.randint(2, 6)
    k2 = rng.randint(2, 5)
    p = a * b
    q = f"已知 {a} × {b} ＝ {p}。把两个因数分别扩大到原来的 {k1} 倍和 {k2} 倍，新的积是（ ）"
    sol = (f"一个因数扩大到原来的 {k1} 倍，积扩大到 {k1} 倍；"
           f"再把另一个因数扩大到原来的 {k2} 倍，积还要再扩大到 {k2} 倍。"
           f"所以新积是 {p} × {k1} × {k2}＝{p * k1 * k2}")
    return mk("input", q, p * k1 * k2,
              "两个因数分别变化时，积扩大的是两个倍数的乘。",
              "先算两个倍数的乘，再去乘原来的积。", sol)


def t_law_dist_err(rng, v):
    """错因分析：分配律用错了一步（错因 + 两步）"""
    a = rng.randint(23, 89)
    b = rng.randint(12, 48)
    c = rng.randint(12, 48)
    wrong = a * b + c
    q = (f"小明算 {a} × {b} ＋ {a} × {c} 时，先算 {a} × {b} ＋ {c}，算出的得数是 {wrong}。"
         f"他错在哪里？用简便方法算，正确的结果是（ ）")
    sol = (f"两个乘法里有相同的因数 {a}，要先算出另一个因数的和："
           f"{b} ＋ {c}＝{b + c}，再用 {a} × {b + c}＝{a * (b + c)}。"
           f"小明算的 {a} × {b} ＋ {c}＝{wrong}，少乘了一次 {a}。")
    return mk("input", q, a * (b + c),
              "先找出两个乘法里相同的因数。",
              "相同的因数要保留，把不同的两个因数先加起来。", sol)


def t_law_talk(rng, v):
    """说理判断：两个因数都扩大，积该扩大几倍（说理 + 规律）"""
    a = rng.randint(13, 79)
    b = rng.randint(12, 48)
    k = rng.randint(2, 6)
    p = a * b
    q = (f"已知 {a} × {b} ＝ {p}。小红说：'两个因数都扩大到原来的 {k} 倍，"
         f"积也只扩大到原来的 {k} 倍。' 小红说得对吗？"
         f"两个因数都扩大到原来的 {k} 倍后，新的积是（ ）")
    sol = (f"小红说得不对。两个因数都扩大到原来的 {k} 倍，积要扩大到 {k} × {k}＝{k * k} 倍，"
           f"所以新积是 {p} × {k * k}＝{p * k * k}")
    return mk("input", q, p * k * k,
              "想一想两个因数都变化时，积应该跟着变化几倍。",
              "两个扩大的倍数的乘，才是积扩大的倍数。", sol)


def t_law_zero(rng, v):
    """变式对照：两个因数末尾都添 0（变式 + 两步）"""
    a = rng.randint(12, 89)
    b = rng.randint(12, 48)
    q = f"把 {a} × {b} 的两个因数末尾都添上一个 0，得到的算式的积是（ ）"
    sol = (f"两个因数末尾都添 0，每个因数都扩大到原来的 10 倍，"
           f"积就扩大到 10 × 10＝100 倍。"
           f"原来的积是 {a} × {b}＝{a * b}，新的积是 {a * b} × 100＝{a * b * 100}")
    return mk("input", q, a * b * 100,
              "想一想两个因数各添一个零，积会变成原来的几倍。",
              "一个因数添零积扩大十倍，两个因数都添零积扩大一百倍。", sol)


# ================================================================
# u6-7 用规律推算积
# ================================================================

def t_known_same(rng, v):
    """用规律推算：两个因数同时扩大相同的倍数（规律 + 两步）"""
    a = rng.randint(12, 48)
    b = rng.randint(11, 39)
    k = rng.randint(2, 5)
    p = a * b
    c, d = a * k, b * k
    q = f"已知 {a} × {b} ＝ {p}，那么 {c} × {d} ＝（ ）"
    sol = (f"{c} 是 {a} 的 {k} 倍，{d} 是 {b} 的 {k} 倍，"
           f"积就扩大到 {k} × {k}＝{k * k} 倍：{p} × {k * k}＝{p * k * k}")
    return mk("input", q, p * k * k,
              "先比较两个因数分别扩大了几倍。",
              "两个因数扩大的倍数要相乘。", sol)


def t_known_diff(rng, v):
    """用规律推算：两个因数扩大的倍数不同（规律 + 两步）"""
    a = rng.randint(12, 48)
    b = rng.randint(11, 39)
    k1 = rng.randint(2, 5)
    k2 = rng.randint(2, 5)
    while k2 == k1:
        k2 = rng.randint(2, 5)
    p = a * b
    c, d = a * k1, b * k2
    q = f"已知 {a} × {b} ＝ {p}，用规律推算 {c} × {d} ＝（ ）"
    sol = (f"{c} 是 {a} 的 {k1} 倍，{d} 是 {b} 的 {k2} 倍，"
           f"积就扩大到 {k1} × {k2}＝{k1 * k2} 倍：{p} × {k1 * k2}＝{p * k1 * k2}")
    return mk("input", q, p * k1 * k2,
              "先分别找出两个因数扩大了几倍。",
              "两个扩大的倍数要相乘，再乘原来的积。", sol)


def t_known_one(rng, v):
    """用规律推算：只换一个因数，另一个不变（规律 + 两步）"""
    a = rng.randint(12, 48)
    b = rng.randint(11, 39)
    k = rng.randint(2, 6)
    p = a * b
    c = a * k
    q = (f"已知 {a} × {b} ＝ {p}，如果把 {a} 换成 {c}（{c} 是 {a} 的 {k} 倍），"
         f"{b} 不变，新的积是（ ）")
    sol = (f"一个因数不变，另一个因数扩大到原来的 {k} 倍，积就扩大到 {k} 倍："
           f"{p} × {k}＝{p * k}")
    return mk("input", q, p * k,
              "先找出换过去的因数扩大了几倍。",
              "一个因数变了，积就跟着按同样的倍数变。", sol)


def t_seq_push(rng, v):
    """照规律推算：按等差推第 n 个算式的积（规律 + 两步）"""
    a = rng.randint(12, 48)
    b = rng.randint(11, 39)
    n = rng.randint(8, 20)
    r0, r1, r2 = a * b, a * (b + 1), a * (b + 2)
    ans = a * (b + n - 1)
    q = (f"照规律推算：{a} × {b} ＝ {r0}，{a} × {b + 1} ＝ {r1}，"
         f"{a} × {b + 2} ＝ {r2}……第 {n} 个算式的积是（ ）")
    sol = (f"每个算式的积都比前一个多 {a}（{r0} 与 {r1} 相差 {r1 - r0}，"
           f"{r1} 与 {r2} 相差 {r2 - r1}）；"
           f"第 {n} 个算式的积是 {r0} ＋ {a} × {n - 1}＝{ans}")
    return mk("input", q, ans,
              "先看相邻两个积相差多少，再顺着往下推。",
              "每次增加的数是相同的，找到这个规律就能一直推下去。", sol)


# ================================================================
# u6-8 计算器的综合运用
# ================================================================

def t_mixed_bracket(rng, v):
    """带括号的混合运算（两步 + 合理性检验）"""
    a = rng.randint(13, 79)
    b = rng.randint(12, 48)
    c = rng.randint(11, 39)
    d = rng.randint(120, 980)
    ans = (a + b) * c - d
    q = f"用计算器算（ {a} ＋ {b} ）× {c} － {d}，结果是（ ）"
    sol = (f"先算括号里的和：（ {a} ＋ {b} ）＝{a + b}；"
           f"再乘 {c}：{a + b} × {c}＝{(a + b) * c}；"
           f"最后减 {d}：{(a + b) * c} － {d}＝{ans}")
    return mk("input", q, ans,
              "先算括号里的，再算乘法，最后算减法。",
              "有括号的算式，要先把括号里的算出来。", sol)


def t_mixed_two(rng, v):
    """两个乘法相减的混合运算（两步 + 估算检验）"""
    a = rng.randint(23, 89)
    b = rng.randint(12, 48)
    c = rng.randint(23, 89)
    d = rng.randint(12, 48)
    ans = a * b - c * d
    q = f"用计算器算 {a} × {b} － {c} × {d}，结果是（ ）"
    sol = (f"先算两个积：{a} × {b}＝{a * b}，{c} × {d}＝{c * d}；"
           f"再用大积减小积：{a * b} － {c * d}＝{ans}。"
           f"算完估一估两个积的大小，结果应当是两个积相差的那个数。")
    return mk("input", q, ans,
              "先算两个乘法，再用大积减小积。",
              "混合运算先算乘除，再算加减。", sol)


def t_mixed_app(rng, v):
    """混合运算的实际问题（三步 + 估算检验）"""
    a = rng.randint(9, 24)
    b = rng.randint(12, 48)
    c = rng.randint(2, a - 3)
    e = rng.randint(15, 260)
    ans = (a - c) * b + e
    q = (f"用计算器算一算：商店运来 {a} 箱饮料，每箱 {b} 瓶，卖出 {c} 箱后又买来 {e} 瓶，"
         f"现在共有（ ）瓶")
    sol = (f"剩下的箱数是 {a} － {c}＝{a - c} 箱，还有 {a - c} × {b}＝{(a - c) * b} 瓶；"
           f"再加上后来买的 {e} 瓶：{(a - c) * b} ＋ {e}＝{ans} 瓶")
    return mk("input", q, ans,
              "先算卖出后剩下多少瓶，再加上后来买的。",
              "先算剩下的箱数和瓶数，最后把新买的加上。", sol)


def t_keys_long(rng, v):
    """长算式的按键顺序（两步 + 说理）"""
    a = rng.randint(23, 89)
    b = rng.randint(12, 48)
    c = rng.randint(23, 89)
    d = rng.randint(12, 48)
    q = f"用计算器算 {a} × {b} ＋ {c} × {d}，按的键的顺序是（ ）"
    correct = KEYS_TWO_MUL_TEXT
    distractors = ["先按数字键和乘号键算出积，再按加号键和数字键，最后按等号键",
                   "先按加号键，再按数字键和乘号键算出两个积，最后按等号键",
                   "只按数字键和乘号键，两个积算完再按加号键，不用按等号键"]
    sol = (f"先按数字键 {a}、乘号键、数字键 {b}，算出第一个积；"
           f"再按加号键、数字键 {c}、乘号键、数字键 {d}，算出第二个积；最后按等号键。")
    return mk_choice(q, correct, distractors,
                     "想一想这个算式里有几处乘法，要先算哪几处。",
                     "计算器上一个运算一个运算地按，顺序不能颠倒。", sol, rng)


def t_bracket_err(rng, v):
    """错因分析：括号里的加法被当成了乘法（错因 + 两步）"""
    a = rng.randint(13, 79)
    b = rng.randint(12, 48)
    c = rng.randint(11, 39)
    wrong = a * c + b
    q = (f"小明用计算器算（ {a} ＋ {b} ）× {c} 时，先按数字键 {a}，再按乘号键和数字键 {c}，"
         f"然后按加号键和数字键 {b}，最后按等号键，屏幕上显示 {wrong}。"
         f"他错在哪里？正确的得数是（ ）")
    sol = (f"他把乘号按在了加号前面，括号里的加法没有先算。"
           f"正确的做法是先把括号里的和算出来：{a} ＋ {b}＝{a + b}，"
           f"再乘 {c}：{a + b} × {c}＝{(a + b) * c}")
    return mk("input", q, (a + b) * c,
              "想一想括号里的加法应该什么时候算。",
              "有括号的算式，要先按出括号里的运算。", sol)


# ================================================================
# u6-9 大数运算的评价反思
# ================================================================

def t_review_est(rng, v):
    """说理判断：能不能把估算结果直接当答案（说理 + 变式）"""
    q = "小明说：'用计算器算题的时候，可以把估算的结果直接当作答案写上去。' 小明说得对吗？"
    correct = "说得不对，估算只是估计，答案要用计算器算出的准确积"
    distractors = ["说得对，估算的结果和准确积差不多",
                   "说得不对，但可以把估算的结果写在括号里当答案",
                   "说得对，计算器算出来的本来就是估计值"]
    sol = ("说得不对。估算只能看出积大约有多大，写出来的数与准确积可能差很多；"
           "答案要用计算器算出的准确积，再用估算检验它合不合理。")
    return mk_choice(q, correct, distractors,
                     "想一想估算和计算器算出的准确值是不是一回事。",
                     "估算的结果不能直接当作答案。", sol, rng)


def t_review_check(rng, v):
    """错因分析 + 估算检验：把数按错了（错因 + 对照）"""
    a = rng.randint(324, 876)
    b = rng.randint(23, 86)
    a2 = a - rng.randint(10, 90)
    wrong = a2 * b
    est = _est_mul(a, b)
    q = (f"小明用计算器算 {a} × {b} 时，把 {a} 按成了 {a2}，屏幕上显示 {wrong}。"
         f"他估算的积大约是 {est}。他的得数合理吗？正确的积是（ ）")
    sol = (f"估算的积大约是 {est}，而屏幕上显示 {wrong}，和估计值相差很远，说明按错了数。"
           f"正确的积是 {a} × {b}＝{a * b}")
    return mk("input", q, a * b,
              "先看结果和估计值差得多不多。",
              "结果不合常理时，要回头看看是不是数按错了。", sol)


def t_review_method(rng, v):
    """评价反思：竖式和计算器各有什么长处（说理 + 择优）"""
    a = rng.randint(213, 897)
    b = rng.randint(23, 86)
    q = f"同样是算 {a} × {b}，小明用竖式一笔一笔算，小红用计算器算。下面哪种说法最合适（ ）"
    correct = "用计算器算又快又准，但算完还要用估算检验结果是否合理"
    distractors = ["用计算器算又快又准，结果一定不会错，不用再检查",
                   "用竖式算虽然慢，但能看清每一步，所以竖式一定比计算器好",
                   "两种方法完全一样，用哪一种都无所谓"]
    sol = ("竖式能看清每一步是怎么算的，计算器又准又快。"
           "用计算器算完，还要估一估积大约有多大，看看得数是否合理。")
    return mk_choice(q, correct, distractors,
                     "想一想两种方法各有什么长处，又各要注意什么。",
                     "算得快不等于不用检查。", sol, rng)


# ================================================================
# u6-10 感受大数的实际大小
# ================================================================

def t_huge_measure(rng, v):
    """量一小份再推算整体 + 单位换算（两步 + 推算）"""
    m, s = rng.choice([(20, 15), (20, 5), (40, 30), (40, 10), (50, 25),
                       (16, 12), (24, 18)])
    ans = s * 1000 // m
    q = f"量得 {m} 根头发接起来长 {s} 厘米，一亿根头发接起来大约长（ ）千米"
    sol = (f"一根头发约长 {s} ÷ {m}＝{_num(s / m)} 厘米，"
           f"一亿根头发约长 {_num(s / m)} × {YI}＝{_num(s / m * YI)} 厘米，"
           f"再把厘米换成千米就是 {ans} 千米")
    return mk("input", q, ans,
              "先量一小份，再按倍数推算整体。",
              "推算出总长度后，还要把单位换算成千米。", sol)


def t_huge_pick(rng, v):
    """说理判断：怎样才真正感受到大数很大（说理 + 变式）"""
    q = ("小明说：'一亿就是把 1 和 8 个 0 写出来，没什么特别的。' 小明说得对吗？"
         "下面哪种做法才能真正让人感受到一亿很大（ ）")
    correct = "把一亿和身边具体的量联系起来，比如先量一小份再按倍数推算"
    distractors = ["把一亿这个数多写几遍，就知道它有多大了",
                   "把一亿读出来，读得越慢就越能感觉到它大",
                   "只要在纸上把 1 和 8 个 0 画得很大，就感受到了"]
    sol = ("小明说得不对。只看写法感受不到大小，要把大数和具体的量联系起来："
           "先量出一小份（如一小叠纸、一小撮大米）的多少，再按倍数推算整体，"
           "才能感受到它有多大。")
    return mk_choice(q, correct, distractors,
                     "想一想光看数字能不能感受到大小。",
                     "要和大数有关的具体量联系起来。", sol, rng)


def t_huge_scale(rng, v):
    """变式对照：亿分之一的量有多大（变式 + 两步）"""
    x = rng.choice([5, 6, 7, 8, 9])
    n = rng.choice([1000, 2000, 5000])
    ans = x * n // 10
    q = f"一亿张纸叠起来大约高 {x} 千米，{n} 万张纸叠起来大约高（ ）米"
    sol = (f"一亿张纸大约高 {x} 千米，也就是 {x * 1000} 米；"
           f"{n} 万张纸有 {n * 10000} 张，"
           f"高度是 {x * 1000} × {n * 10000} ÷ {YI}＝{ans} 米")
    return mk("input", q, ans,
              "先算出一亿张纸有多高，再按张数的比例去推。",
              "万张纸和一亿张纸要先换算成同样的张数再比。", sol)


def t_huge_papers(rng, v):
    """量一小份大米再推算一亿粒（两步 + 推算）"""
    m = rng.choice([100, 200, 400])
    s = rng.choice([25, 50, 75, 100])
    while s * 100000 % m:
        s += 25
    ans = s * 100000 // m
    mult = YI // m                      # 一亿粒是 m 粒的多少倍
    q = f"量得 {m} 粒大米重 {s} 克，一亿粒大米大约重（ ）千克"
    # 解析里只用整数推算：写 "75 ÷ 400＝0.1875 克" 会用到小数，
    # 小数是四年级下册才学的，四上超纲。改成按倍数推算，全程整数。
    sol = (f"一亿粒大米是 {m} 粒的 {mult} 倍，"
           f"{s} × {mult}＝{s * mult}（克），"
           f"再把克换成千克就是 {s * mult // 1000} 千克")
    return mk("input", q, ans,
              "先量一小份，再按倍数推算整体。",
              "推算出总重量后，还要把单位换算成千克。", sol)


def t_huge_talk(rng, v):
    """说理判断：感受大数大小的方法（说理 + 变式）"""
    q = "要感受一个大数有多大，下面哪种做法最合适（ ）"
    correct = "把大数和身边熟悉的量联系起来，先量一小份再按倍数推算"
    distractors = ["把这个数一遍一遍地写出来",
                   "把这个数读得又慢又响",
                   "只看这个数一共有几位"]
    sol = ("光看数字或者只写数字，都不能让人真正感受到大小。"
           "要找出和大数有关的具体事物，先量出一小份，再按倍数推算整体。")
    return mk_choice(q, correct, distractors,
                     "想一想光看数字能不能让人感觉到大小。",
                     "具体的量比抽象的数字更有说服力。", sol, rng)


# ================================================================
# u6-11 用推算估计大数
# ================================================================

def t_est_pack(rng, v):
    """推算估计：每小份的重量推算整体（两步 + 推算）"""
    k = rng.choice([10, 20, 25, 50])
    s = rng.randint(8, 40)
    m = rng.randint(4, 20)
    n = k * m
    ans = m * s
    q = f"每 {k} 张纸约重 {s} 克，{n} 张纸大约重（ ）克"
    sol = (f"{n} 张纸里有 {n // k} 个 {k} 张，{n // k} × {s}＝{ans} 克，"
           f"所以 {n} 张纸大约重 {ans} 克")
    return mk("input", q, ans,
              "先想清楚整份里面包含几个小份，再乘每小份的重量。",
              "推算要有真实的小份作依据。", sol)


def t_est_which(rng, v):
    """方案比较择优：两种估法哪种更可靠（择优 + 说理）"""
    n = rng.choice([2000, 5000, 10000])
    k = rng.choice([100, 500, 1000])
    w = rng.randint(3, 9)
    q = (f"要估计 {n} 张纸的重量，甲先量出 {k} 张纸的实际重量再按份数推算，"
         f"乙直接按每张纸约重 {w} 克来相乘。两种方法都能估出结果，但（ ）的方法更可靠")
    correct = "先量出一小份再按倍数推算"
    distractors = ["两种方法一样可靠",
                   "直接按每张纸约重的克数相乘",
                   "哪一种都行，只要把最后的结果取整"]
    sol = (f"甲的方法先量出 {k} 张纸的真实重量，再按份数推算，是从实际测得的小份出发；"
           f"乙用的每张 {w} 克只是估计值，误差会随着张数放大，所以甲的方法更可靠。")
    return mk_choice(q, correct, distractors,
                     "想一想哪一种估计是从真实测量出发的。",
                     "推算要有真实的小份作依据。", sol, rng)


def t_est_small(rng, v):
    """量一小份笔再推算整体（两步 + 推算）"""
    m = rng.choice([10, 20, 25, 50])
    s = rng.randint(5, 40)
    mult = rng.randint(3, 12)
    n = m * mult
    ans = s * mult
    q = f"量得 {m} 支笔约重 {s} 克，{n} 支笔大约重（ ）克"
    sol = (f"{n} 支笔里有 {mult} 个 {m} 支，{mult} × {s}＝{ans} 克，"
           f"所以 {n} 支笔大约重 {ans} 克")
    return mk("input", q, ans,
              "先算整份里包含几个小份，再乘每小份的重量。",
              "先量出一小份，再按倍数推算整体。", sol)


def t_est_diff(rng, v):
    """估算与精确值对照：实际比估计的多多少（对照 + 两步）"""
    w = rng.randint(4, 12)
    n = rng.choice([1000, 2000, 5000])
    d = rng.randint(1, 5)
    e = w * n
    ans = n * d
    q = (f"每张纸约重 {w} 克，{n} 张纸大约重 {e} 克。"
         f"如果实际每张纸比估计的重 {d} 克，那么 {n} 张纸实际比估计的多重（ ）克")
    sol = (f"估计 {n} 张纸重 {w} × {n}＝{e} 克；"
           f"实际每张多 {d} 克，{n} 张就多 {n} × {d}＝{ans} 克")
    return mk("input", q, ans,
              "每张多出来的重量乘上张数，就是多出来的总重量。",
              "多出来的部分是每张多出的重量乘张数。", sol)


def t_est_talk(rng, v):
    """说理判断：为什么推算前要先量一小份（说理 + 变式）"""
    q = ("小明做重量估计时想：'只要算得快就行，不必先量一小份。' "
         "小红说：'先量一小份，再按倍数推算，估出来更可靠。' 小红说得对吗？")
    correct = "说得对，先量一小份再按倍数推算更可靠"
    distractors = ["说得不对，估出来的数不用管准不准",
                   "两种说法都有道理，量不测量都无所谓",
                   "小红说得不对，先猜一个数更省事"]
    sol = ("小红说得对。推算要有真实测得的小份作依据，"
           "这样按倍数推算出来的结果才可靠；凭感觉猜或者只用估计的单份重量，"
           "误差会大得多。")
    return mk_choice(q, correct, distractors,
                     "想一想推算的依据应该来自哪里。",
                     "先测出真实的一小份，再按倍数推算。", sol, rng)


# ================================================================
# u6-12 1 亿有多大的实验
# ================================================================

def t_exp_paper(rng, v):
    """实验方案：量一小叠纸推算一亿张有多厚（两步 + 推算）"""
    m = rng.choice([500, 1000, 2000])
    h = rng.choice([30, 50, 60, 80])
    while h * (YI // m) % 1000000:
        h += 10
    ans = h * (YI // m) // 1000000
    q = (f"做实验说明一亿有多大：量得 {m} 张纸叠起来厚 {h} 毫米，照这样推算，"
         f"一亿张纸叠起来大约厚（ ）千米")
    sol = (f"一亿张纸是 {m} 张纸的 {YI // m} 倍，"
           f"所以一亿张纸大约厚 {h} × {YI // m}＝{h * (YI // m)} 毫米，"
           f"再把毫米换成千米就是 {ans} 千米")
    return mk("input", q, ans,
              "先算出一亿张纸是量得的这几份的多少倍，再推算厚度。",
              "把毫米换算成千米时别忘了单位之间的关系。", sol)


def t_exp_water(rng, v):
    """一亿人节约用水有多少（两步 + 单位换算）"""
    v = rng.choice([200, 300, 400, 500, 600])
    ans = v * 100
    q = f"一亿人每人每天节约 {v} 毫升水，一天共节约（ ）吨水"
    sol = (f"一亿人一天共节约 {v} × {YI}＝{v * YI}（毫升），"
           f"一吨是 1000000 毫升，所以 {v * YI} ÷ 1000000＝{ans} 吨")
    return mk("input", q, ans,
              "先算一亿人一共节约多少毫升，再把毫升换成吨。",
              "换算成吨时别忘了单位之间的关系。", sol)


def t_exp_evidence(rng, v):
    """说理判断：实验记录要怎样才有说服力（说理 + 评价）"""
    q = ("小明做实验说明一亿有多大，他只把最后算出的数字写在纸上，没有写是怎么测出来的。"
         "这样做（ ）")
    correct = "不好，别人没法照着他的方法重新算，不能说明他的结论是对的"
    distractors = ["很好，数字写得清楚就够了",
                   "很好，只要最后的结果够大就有说服力",
                   "不好，但他可以再把数字取整到最好看的样子"]
    sol = ("这样不好。做实验要让人能够验证：每一步的量是怎样测出来的、"
           "按什么倍数推算，都要写清楚，别人才能照着重新算一遍。")
    return mk_choice(q, correct, distractors,
                     "想一想别人能不能照着你的方法重新算一遍。",
                     "把每一步的量都写清楚才有说服力。", sol, rng)


def t_exp_process(rng, v):
    """说理判断：实验记录还该补充什么（说理 + 评价）"""
    q = ("小红做实验说明一亿张纸有多高，实验记录里写着：'量得一小叠纸的厚度，"
         "再按倍数推算。' 她还应该补充下面哪一项（ ）")
    correct = "写清量的是多少张纸、推算时用了多少倍"
    distractors = ["写清最后算出的数字",
                   "写清一亿这个数怎么读",
                   "写清纸是白色的"]
    sol = ("还应该写清量的是多少张纸、推算时用了多少倍，别人才能照着重复这个实验，"
           "结论才有说服力。")
    return mk_choice(q, correct, distractors,
                     "想一想别人要照着做，需要知道哪些条件。",
                     "关键的条件和推算的倍数都要写清楚。", sol, rng)


def t_exp_err(rng, v):
    """错因分析：推算时忘了乘份数、也忘了换算单位（错因 + 两步）"""
    m = rng.choice([500, 1000, 2000])
    h = rng.choice([30, 50, 60, 80])
    while h * (YI // m) % 1000000:
        h += 10
    ans = h * (YI // m) // 1000000
    q = (f"小红量得 {m} 张纸叠起来厚 {h} 毫米，就直接写下一亿张纸大约厚 {h} 千米。"
         f"她的推算错在哪里？正确的推算结果是（ ）千米")
    sol = (f"她量的是 {m} 张纸，推算一亿张纸还要乘上 {YI // m} 倍，"
           f"毫米也要换成千米，不能直接用 {h}。"
           f"一亿张纸大约厚 {h} × {YI // m}＝{h * (YI // m)} 毫米，"
           f"再把毫米换成千米就是 {ans} 千米")
    return mk("input", q, ans,
              "先想想量的是多少张纸，推算整体时要乘上多少倍。",
              "推算整体要把份数乘上去，还要把单位换算好。", sol)


# ================================================================
# 关卡编排
# ================================================================

# 每关 5 道拔高题、5 种不同的题型；全单元共 57 类模板轮换，相邻关不撞模板。
PLAN = {
    "u6-1": ["t_shift_err", "t_carry_err", "t_rev_factor", "t_est_best", "t_est_exact_diff"],
    "u6-2": ["t_zero_err", "t_mid_zero", "t_zero_append", "t_zero_talk", "t_zero_count"],
    "u6-3": ["t_app_two", "t_plan_buy", "t_speed_cmp", "t_rev_qty", "t_unit_price"],
    "u6-4": ["t_keys_order", "t_key_digit_err", "t_keys_seq_err", "t_forget_clear", "t_calc_check"],
    "u6-5": ["t_rev_multiple", "t_calc_change", "t_calc_app", "t_calc_plan", "t_calc_talk"],
    "u6-6": ["t_law_one", "t_law_both", "t_law_dist_err", "t_law_talk", "t_law_zero"],
    "u6-7": ["t_known_same", "t_known_diff", "t_known_one", "t_rev_multiple", "t_seq_push"],
    "u6-8": ["t_mixed_bracket", "t_mixed_two", "t_mixed_app", "t_keys_long", "t_bracket_err"],
    "u6-9": ["t_review_est", "t_review_check", "t_review_method", "t_shift_err", "t_zero_err"],
    "u6-10": ["t_huge_measure", "t_huge_pick", "t_huge_scale", "t_huge_papers", "t_huge_talk"],
    "u6-11": ["t_est_pack", "t_est_which", "t_est_small", "t_est_diff", "t_est_talk"],
    "u6-12": ["t_exp_paper", "t_exp_water", "t_exp_evidence", "t_exp_process", "t_exp_err"],
}

TEMPLATES = {name: obj for name, obj in list(globals().items())
              if name.startswith("t_") and callable(obj)}

_used = {}


def build(u, rng):
    """u 是关卡 dict，返回 5 道拔高题（用 mk / mk_choice）。"""
    uid = u["id"]
    plan = PLAN.get(uid)
    if not plan:
        raise SystemExit("没有为关卡 " + uid + " 安排拔高题")
    out = []
    for name in plan:
        fn = TEMPLATES[name]
        n = _used.get(name, 0)
        _used[name] = n + 1
        out.append(fn(rng, n))
    return out


# ================================================================
# 独立复算：只从题干文本重新解析，不复用出题时的变量
# ================================================================

def _first_pair(q):
    m = re.search(r"(\d+)×(\d+)", q)
    return (int(m.group(1)), int(m.group(2))) if m else None


def _pairs(q):
    return [(int(m.group(1)), int(m.group(2)))
            for m in re.finditer(r"(\d+)×(\d+)", q)]


def _num_after(q, text):
    """取 text 后面的第一个数字"""
    i = q.find(text)
    if i < 0:
        return None
    m = re.search(r"\d+", q[i + len(text):])
    return int(m.group(0)) if m else None


def _choice_kw(opts, idx, kws):
    """选中的选项要包含关键理由，而且别的选项不能同时满足（保证唯一）"""
    if not isinstance(idx, int) or not (0 <= idx < len(opts)):
        return False
    right = opts[idx]
    for kw in kws:
        if kw not in right:
            return False
    for i, o in enumerate(opts):
        if i != idx and all(kw in o for kw in kws):
            return False
    return True


def _choice_exact(opts, idx, text):
    """按键顺序这类题，按标准说法重建答案文字再比"""
    if not isinstance(idx, int) or not (0 <= idx < len(opts)):
        return False
    if opts[idx] != text or text not in opts:
        return False
    return sum(1 for o in opts if o == text) == 1


def verify_hard(it):
    """只从题干文本重新解析并独立复算答案；返回 True / False / None（未覆盖）。"""
    q = re.sub(r"\s+", "", it.get("q", ""))
    a = it.get("a")
    opts = it.get("opts") or []
    is_choice = it.get("type") == "choice"
    if is_choice:
        if not isinstance(a, int) or not (0 <= a < len(opts)):
            return False
    elif not isinstance(a, (int, float)):
        return False

    # ---------------- 选择题：说理判断 ----------------
    if is_choice:
        if "乘数末尾有两个0" in q:
            return _choice_kw(opts, a, ["说得不对", "多"])
        if "计算器算得又快又准" in q:
            return _choice_kw(opts, a, ["说得不对", "估算"])
        if "把估算的结果直接当作答案" in q:
            return _choice_kw(opts, a, ["说得不对", "准确"])
        if "小明用竖式一笔一笔算" in q:
            return _choice_kw(opts, a, ["计算器", "检验"])
        if "把1和8个0写出来" in q:
            return _choice_kw(opts, a, ["推算"])
        if "要感受一个大数有多大" in q:
            return _choice_kw(opts, a, ["推算", "联系"])
        if "两种方法都能估出结果" in q:
            return _choice_kw(opts, a, ["量出", "推算"])
        if "估出来更可靠" in q:
            return _choice_kw(opts, a, ["说得对"])
        if "他只把最后算出的数字写在纸上" in q:
            return _choice_kw(opts, a, ["不好", "重新算"])
        if "量得一小叠纸的厚度" in q:
            return _choice_kw(opts, a, ["写清", "倍"])
        if "按的键的顺序是（）" in q:
            ps = _pairs(q)
            if len(ps) == 2:
                return _choice_exact(opts, a, KEYS_TWO_MUL_TEXT)
            if len(ps) == 1:
                return _choice_exact(opts, a, KEYS_MIX_TEXT)
            return None

    # ---------------- 错因分析：实验推算错了 ----------------
    if "正确的推算结果是（）千米" in q:
        m = re.search(r"量得(\d+)张纸叠起来厚(\d+)毫米", q)
        if not m:
            return None
        cnt, mm = int(m.group(1)), int(m.group(2))
        if YI % cnt:
            return False
        return a == mm * (YI // cnt) // 1000000

    # ---------------- 错因分析：分配律用错 ----------------
    if "用简便方法算，正确的结果是（）" in q:
        m = re.search(r"(\d+)×(\d+)＋(\d+)×(\d+)时", q)
        if not m:
            return None
        x1, x2, x3, x4 = [int(g) for g in m.groups()]
        return a == x1 * (x2 + x4)

    # ---------------- 只换一个因数 ----------------
    if "不变，新的积是（）" in q:
        m = re.search(r"已知(\d+)×(\d+)＝(\d+)，如果把(\d+)换成(\d+)", q)
        if not m:
            return None
        a0, b0, p, a1, c = [int(g) for g in m.groups()]
        if a0 * b0 != p or c % a0 or a1 != a0:
            return False
        return a == p * (c // a0)

    # ---------------- 规律：两个因数分别扩大 ----------------
    if "两个因数分别扩大到原来的" in q:
        m = re.search(r"已知(\d+)×(\d+)＝(\d+)。把两个因数分别扩大到原来的(\d+)倍和(\d+)倍", q)
        if not m:
            return None
        a0, b0, p, k1, k2 = [int(g) for g in m.groups()]
        if a0 * b0 != p:
            return False
        return a == p * k1 * k2

    # ---------------- 说理：两个因数都扩大 ----------------
    if "两个因数都扩大到原来的" in q:
        m = re.search(r"已知(\d+)×(\d+)＝(\d+)。小红说.*两个因数都扩大到原来的(\d+)倍后", q)
        if not m:
            return None
        a0, b0, p, k = [int(g) for g in m.groups()]
        if a0 * b0 != p:
            return False
        return a == p * k * k

    # ---------------- 变式：两个因数末尾都添 0 ----------------
    if "两个因数末尾都添上一个0" in q:
        p = _first_pair(q)
        if not p:
            return None
        return a == p[0] * p[1] * 100

    # ---------------- 规律：一个因数不变，再扩大积 ----------------
    if "最终的积是（）" in q:
        m = re.search(r"已知(\d+)×(\d+)＝(\d+)。一个因数不变，"
                      r"另一个因数扩大到原来的(\d+)倍.*再把这个新的积扩大到原来的(\d+)倍", q)
        if not m:
            return None
        a0, b0, p, k, mul = [int(g) for g in m.groups()]
        if a0 * b0 != p:
            return False
        return a == p * k * mul

    # ---------------- 等差序列推算 ----------------
    if "个算式的积是（）" in q:
        m = re.search(r"照规律推算：(\d+)×(\d+)＝(\d+)", q)
        n = _num_after(q, "第")
        if not m or n is None:
            return None
        a0, b0 = int(m.group(1)), int(m.group(2))
        return a == a0 * (b0 + n - 1)

    # ---------------- 已知积推算积 ----------------
    if "＝（）" in q and ("那么" in q or "用规律推算" in q):
        m = re.search(r"已知(\d+)×(\d+)＝(\d+)，(?:那么|用规律推算)(\d+)×(\d+)＝（）", q)
        if not m:
            return None
        a0, b0, p, c, d = [int(g) for g in m.groups()]
        if a0 * b0 != p or c % a0 or d % b0:
            return False
        return a == p * (c // a0) * (d // b0)

    # ---------------- 错因：正确的得数 ----------------
    if "正确的得数是（）" in q:
        m = re.search(r"（(\d+)＋(\d+)）×(\d+)", q)
        if m:
            return a == (int(m.group(1)) + int(m.group(2))) * int(m.group(3))
        m = re.search(r"(\d+)×(\d+)＋(\d+)", q)
        if m:
            return a == int(m.group(1)) * int(m.group(2)) + int(m.group(3))
        return None

    # ---------------- 错因：没按清除键 ----------------
    if "计算器上显示的得数是（）" in q:
        m = re.search(r"算完(\d+)×(\d+)后，没有按清除键，就接着输入数字(\d+)，"
                      r"按乘号键，再输入数字(\d+)", q)
        if not m:
            return None
        x, y, z, w = [int(g) for g in m.groups()]
        return a == x * y * z * w

    # ---------------- 变式：去掉乘数末尾的 0 ----------------
    if "去掉以后算出的积是（）" in q:
        p = _first_pair(q)
        t = _num_after(q, "乘数变成")
        if not p or t is None:
            return None
        return a == p[0] * t

    # ---------------- 逆向：已知积求另一个因数 ----------------
    if "另一个因数是（）" in q:
        m = re.search(r"积是(\d+)，其中一个因数是(\d+)", q)
        if not m:
            return None
        p, b0 = int(m.group(1)), int(m.group(2))
        if p % b0:
            return False
        return a == p // b0

    # ---------------- 逆向：由倍数关系倒推较大的数 ----------------
    if "较大的数是（）" in q:
        m = re.search(r"两个数的积是(\d+)，其中较大的数是较小的数的(\d+)倍", q)
        if not m:
            return None
        p, k = int(m.group(1)), int(m.group(2))
        if p % k:
            return False
        s = _isqrt(p // k)
        if s is None:
            return False
        return a == k * s

    # ---------------- 估算与精确值对照 ----------------
    if "估计值与精确积相差（）" in q or "估计值与得数相差（）" in q:
        p = _first_pair(q)
        est = _num_after(q, "大约是")
        if not p or est is None:
            return None
        if est != _est_mul(p[0], p[1]):
            return False
        return a == abs(p[0] * p[1] - est)

    # ---------------- 带括号的混合运算 ----------------
    if "用计算器算（" in q:
        m = re.search(r"用计算器算（(\d+)＋(\d+)）×(\d+)－(\d+)，结果是（）", q)
        if m:
            x, y, z, w = [int(g) for g in m.groups()]
            return a == (x + y) * z - w
        return None

    # ---------------- 两个乘法的混合运算 ----------------
    if "用计算器算" in q and "－" in q and "结果是（）" in q:
        m = re.search(r"用计算器算(\d+)×(\d+)－(\d+)×(\d+)，结果是（）", q)
        if not m:
            return None
        x, y, z, w = [int(g) for g in m.groups()]
        return a == x * y - z * w

    # ---------------- 混合运算的实际问题 ----------------
    if "现在共有（）瓶" in q:
        m = re.search(r"运来(\d+)箱饮料，每箱(\d+)瓶，卖出(\d+)箱后又买来(\d+)瓶", q)
        if not m:
            return None
        x, y, z, w = [int(g) for g in m.groups()]
        return a == (x - z) * y + w

    # ---------------- 两步应用：卖出后还剩 ----------------
    if "还剩（）瓶" in q:
        m = re.search(r"运来(\d+)箱饮料，每箱(\d+)瓶，卖出(\d+)箱后还剩", q)
        if not m:
            return None
        x, y, z = [int(g) for g in m.groups()]
        return a == (x - z) * y

    # ---------------- 方案比较：整件买与散买 ----------------
    if "乙店比甲店省（）元" in q:
        m = re.search(r"买(\d+)支笔，甲店每支(\d+)元，乙店每(\d+)支(\d+)元", q)
        if not m:
            return None
        n, p1, k, pk = [int(g) for g in m.groups()]
        if n % k:
            return False
        return a == n * p1 - (n // k) * pk

    # ---------------- 方案比较：两车谁先到 ----------------
    if "甲车比乙车早到（）小时" in q:
        m = re.search(r"甲车每小时行(\d+)千米，乙车每小时行(\d+)千米.*相距(\d+)千米", q)
        if not m:
            return None
        v1, v2, d = [int(g) for g in m.groups()]
        if d % v1 or d % v2:
            return False
        return a == d // v2 - d // v1

    # ---------------- 逆向：最多能买多少套 ----------------
    if "最多能买（）套" in q:
        m = re.search(r"带了(\d+)元，每套桌椅(\d+)元，最多能买（）套", q)
        if not m:
            return None
        total, price = int(m.group(1)), int(m.group(2))
        return a == total // price

    # ---------------- 方案比较：两种单价 ----------------
    if "多花（）元" in q:
        m = re.search(r"每袋(\d+)千克(\d+)元，乙超市大米每袋(\d+)千克(\d+)元。买(\d+)袋", q)
        if not m:
            return None
        w, p, w2, p2, m2 = [int(g) for g in m.groups()]
        return a == (p2 - p) * m2

    # ---------------- 方案比较：整箱买与单买 ----------------
    if "比整箱买多（）元" in q:
        m = re.search(r"每箱(\d+)瓶(\d+)元；单买每瓶(\d+)元。买(\d+)箱整箱牛奶", q)
        if not m:
            return None
        k, pk, p, n = [int(g) for g in m.groups()]
        return a == n * k * p - n * pk

    # ---------------- 用计算器解决实际问题：找回钱 ----------------
    if "应找回（）元" in q:
        m = re.search(r"每套桌椅(\d+)元，买了(\d+)套，付了(\d+)元，应找回（）元", q)
        if not m:
            return None
        p, n, money = [int(g) for g in m.groups()]
        return a == money - p * n

    # ---------------- 用计算器解决实际问题：原有总数 ----------------
    if "原来一共有（）个零件" in q:
        m = re.search(r"每小时加工(\d+)个零件，加工了(\d+)小时后，还有(\d+)个零件", q)
        if not m:
            return None
        k, t, r = [int(g) for g in m.groups()]
        return a == k * t + r

    # ---------------- 推算估计：每小份推整体 ----------------
    if "张纸大约重（）克" in q:
        m = re.search(r"每(\d+)张纸约重(\d+)克，(\d+)张纸大约重（）克", q)
        if not m:
            return None
        k, s, n = [int(g) for g in m.groups()]
        if n % k:
            return False
        return a == (n // k) * s

    # ---------------- 推算估计：量一小份笔 ----------------
    if "支笔大约重（）克" in q:
        m = re.search(r"量得(\d+)支笔约重(\d+)克，(\d+)支笔大约重（）克", q)
        if not m:
            return None
        k, s, n = [int(g) for g in m.groups()]
        if n % k:
            return False
        return a == s * (n // k)

    # ---------------- 估算与实际对照：多出多少 ----------------
    if "多重（）克" in q:
        m = re.search(r"每张纸约重(\d+)克，(\d+)张纸大约重(\d+)克。"
                      r".*每张纸比估计的重(\d+)克", q)
        if not m:
            return None
        w, n, e, d = [int(g) for g in m.groups()]
        if e != w * n:
            return False
        return a == n * d

    # ---------------- 感受大数：一亿根头发 ----------------
    if "大约长（）千米" in q:
        m = re.search(r"量得(\d+)根头发接起来长(\d+)厘米，一亿根头发接起来大约长（）千米", q)
        if not m:
            return None
        cnt, s = int(m.group(1)), int(m.group(2))
        if s * 1000 % cnt:
            return False
        return a == s * 1000 // cnt

    # ---------------- 感受大数：亿分之一的高度 ----------------
    if "大约高（）米" in q:
        m = re.search(r"一亿张纸叠起来大约高(\d+)千米，(\d+)万张纸叠起来大约高（）米", q)
        if not m:
            return None
        x, n = int(m.group(1)), int(m.group(2))
        return a == x * n // 10

    # ---------------- 感受大数：一亿粒大米 ----------------
    if "大约重（）千克" in q:
        m = re.search(r"量得(\d+)粒大米重(\d+)克，一亿粒大米大约重（）千克", q)
        if not m:
            return None
        cnt, s = int(m.group(1)), int(m.group(2))
        if s * 100000 % cnt:
            return False
        return a == s * 100000 // cnt

    # ---------------- 实验：一亿张纸有多厚 ----------------
    if "大约厚（）千米" in q:
        m = re.search(r"量得(\d+)张纸叠起来厚(\d+)毫米，照这样推算，"
                      r"一亿张纸叠起来大约厚（）千米", q)
        if not m:
            return None
        cnt, mm = int(m.group(1)), int(m.group(2))
        if YI % cnt:
            return False
        return a == mm * (YI // cnt) // 1000000

    # ---------------- 实验：一亿人节约用水 ----------------
    if "共节约（）吨水" in q:
        m = re.search(r"一亿人每人每天节约(\d+)毫升水，一天共节约（）吨水", q)
        if not m:
            return None
        v = int(m.group(1))
        return a == v * 100

    # ---------------- 积末尾 0 的个数 ----------------
    if "积末尾至少有多少个0" in q:
        m = re.search(r"被乘数末尾有(\d+)个0，乘数末尾有(\d+)个0", q)
        if not m:
            return None
        t1, t2 = int(m.group(1)), int(m.group(2))
        return a == t1 + t2

    # ---------------- 错因分析类：问正确的积 ----------------
    if "正确的积是（）" in q:
        p = _first_pair(q)
        if not p:
            return None
        return a == p[0] * p[1]

    return None


# ================================================================
# 主流程
# ================================================================

def main():
    rewrite_hard(UNIT_FILE, build)
    print("已重写 questions/questions_unit06.json")

    path = os.path.join(QDIR, UNIT_FILE)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    items = [it for b in data.get("books", []) for u in b.get("units", []) for it in u.get("items", [])]

    hard = [it for it in items if it.get("lv") == 3]
    ok, bad = 0, []
    for it in hard:
        res = verify_hard(it)
        if res is True:
            ok += 1
        else:
            bad.append((it, res))
    print("拔高题独立复算：通过 %d / %d（未覆盖 %d）" %
          (ok, len(hard), sum(1 for it, r in bad if r is None)))
    for it, r in bad[:15]:
        print("  [FAIL] %s %s 答案=%s" % (it["id"], it["q"], it["a"]))
    if ok != len(hard):
        raise SystemExit("独立复算未全部通过")


if __name__ == "__main__":
    main()
