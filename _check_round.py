# -*- coding: utf-8 -*-
"""近似数/改写专项复核：万、亿级四舍五入与改写必须精确。

用法：python _check_round.py [questions/questions_unitXX.json ...]
"""
import io
import json
import math
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")


def half_up(n, base):
    return (n + base // 2) // base


def main():
    files = sys.argv[1:]
    if not files:
        base = os.path.dirname(os.path.abspath(__file__))
        files = [os.path.join(base, "questions", "questions_unit0%d.json" % i) for i in range(1, 7)]
    total = 0
    for f in files:
        if not os.path.isfile(f):
            continue
        db = json.load(io.open(f, encoding="utf-8"))
        n = 0
        for u in db["books"][0]["units"]:
            for it in u["items"]:
                q, a = it["q"], it.get("a")
                if it.get("type") == "choice":
                    continue
                m = re.search(r"(\d+)\s*省略\s*(万|亿)\s*后面的尾数", q)
                if m:
                    num, to = int(m.group(1)), m.group(2)
                    base = 10000 if to == "万" else 100000000
                    want = half_up(num, base)      # 近似数（以"万 / 亿"为单位）
                    # 这类题有三种问法，答案口径不一样，不能一律按"近似数本身"判：
                    #   ① "约是（ ）万"      -> 答案就是近似数（万 / 亿为单位）
                    #   ② "与原数相差（ ）"  -> 答案 = 近似数 － 原数（以"个"为单位）
                    #   ③ "比原数少（ ）"    -> 答案 = 原数 － 近似数（以"个"为单位）
                    if "与原数相差" in q or "比原数多" in q:
                        expect = abs(want * base - num)
                        unit = "个"
                    elif "比原数少" in q:
                        expect = abs(num - want * base)
                        unit = "个"
                    else:
                        expect = want
                        unit = to
                    if isinstance(a, (int, float)) and a != expect:
                        n += 1
                        print("  [" + it["id"] + "] 省略尾数：" + q + " 答案=" + str(a)
                              + " 应为 " + str(expect) + "（" + unit + "）")
                    continue
                m = re.search(r"(\d+)\s*(?:改写成用|＝)\s*[（(]\s*([万亿])\s*[）)]", q)
                if m:
                    num, to = int(m.group(1)), m.group(2)
                    base = 10000 if to == "万" else 100000000
                    want = num // base
                    if isinstance(a, (int, float)) and a != want:
                        n += 1
                        print("  [" + it["id"] + "] 改写：" + q + " 答案=" + str(a) + " 应为 " + str(want))
        print(os.path.basename(f) + ": " + str(n) + " 处问题")
        total += n
    print("合计 " + str(total) + " 处")
    return total


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
