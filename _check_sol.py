# -*- coding: utf-8 -*-
"""解析（sol）一致性复核 v2：算术等式、单位换算、提问单位与解析单位、答案数值。

用法：python _check_sol.py [questions/questions_unitXX.json ...]
"""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

PHYS = {
    "千克": ("质", 1.0), "公斤": ("质", 1.0), "吨": ("质", 1000.0),
    "克": ("质", 0.001), "毫克": ("质", 0.000001), "市斤": ("质", 0.5),
    "千米": ("长", 1000.0), "米": ("长", 1.0), "厘米": ("长", 0.01),
    "毫米": ("长", 0.001), "分米": ("长", 0.1), "市尺": ("长", 1.0 / 3.0),
    "丈": ("长", 10.0 / 3.0),
    "升": ("容", 1.0), "毫升": ("容", 0.001), "斗": ("容", 10.0), "石": ("容", 100.0),
    "万人": ("计数", 10000.0), "万": ("计数", 10000.0),
    "亿人": ("计数", 100000000.0), "亿": ("计数", 100000000.0),
}
UNITS = sorted(PHYS.keys(), key=len, reverse=True)
UNIT_RE = "|".join(re.escape(u) for u in UNITS)

SPAN = re.compile(r"[0-9\.\s()\uFF08\uFF09\uFF0B+\-\uFF0D\u2212\u00D7\u00F7*]+")
EXPR_OK = re.compile(r"^[0-9\.\(\)\+\-\u00D7\u00F7*]+$")
TOK = re.compile(r"(\d+(?:\.\d+)?)\s*(" + UNIT_RE + r")")
BLANK = re.compile(r"（\s*）\s*(" + UNIT_RE + r")")
LAST_UNIT = re.compile(r"（\s*(" + UNIT_RE + r")\s*）")
ANS_EQ = re.compile(r"＝\s*(\d+(?:\.\d+)?)\s*（\s*(" + UNIT_RE + r")\s*）")
ANS_TOK = re.compile(r"(\d+(?:\.\d+)?)\s*[（(]?\s*(" + UNIT_RE + r")\s*[）)]?")
READ_CH = re.compile(r"读作（\s*）")
# 「135 ÷ 40 = 3」「135 ÷ 40 = 3……15」+ 对吗 的判断题
JUDGE_DIV = re.compile(r"(\d+)\s*÷\s*(\d+)\s*=\s*(\d+)\s*(?:\u2026\u2026\s*(\d+))?[^\uff1f]*对吗")


def norm_expr(s):
    s = s.replace("\uFF08", "(").replace("\uFF09", ")").replace("\uFF0B", "+")
    s = s.replace("\uFF0D", "-").replace("\u2212", "-").replace("\u00D7", "*").replace("\u00F7", "/")
    return s.replace(" ", "")


def evaluate(expr):
    e = norm_expr(expr)
    if not e or not EXPR_OK.match(e):
        return None
    try:
        return eval(e, {"__builtins__": {}}, {})
    except Exception:
        return None


def split_top(s):
    """按 ＝ / = / ≈ 切分，括号内的不算。"""
    out, depth, cur, seps = [], 0, "", []
    for ch in s:
        if ch in "（(":
            depth += 1
        elif ch in "）)":
            depth -= 1
        if depth == 0 and ch in "＝=≈":
            out.append(cur)
            cur = ""
            seps.append(ch)
            continue
        cur += ch
    out.append(cur)
    return out, seps


def check_item(it):
    bad = []
    q = str(it.get("q", ""))
    sol = str(it.get("sol", ""))
    a = it.get("a")
    judge = ("对吗" in q) or ("判断" in q)
    # 1) 算术等式
    for span in SPAN.finditer(sol):
        s = span.group(0)
        if "＝" not in s and "=" not in s and "≈" not in s:
            continue
        parts, seps = split_top(s)
        if len(parts) < 2:
            continue
        if judge:
            continue
        for i in range(len(parts) - 1):
            lv = evaluate(parts[i])
            rv = evaluate(parts[i + 1])
            if lv is None or rv is None:
                continue
            sep = seps[i]
            if sep == "≈":
                if rv == 0 or abs(lv - rv) / abs(rv) > 0.05:
                    bad.append("约等式偏差过大：" + parts[i].strip() + " ≈ " + parts[i + 1].strip())
            else:
                if abs(lv - rv) <= 1e-9 * max(1.0, abs(rv)):
                    continue
                # 整数商（除法取整）与四舍五入估计也算成立
                if abs(lv - int(lv // 1)) < 1e-9 and abs(int(lv // 1) - rv) < 1e-9:
                    continue
                if abs(round(lv) - rv) < 1e-9:
                    continue
                bad.append("等式不成立：" + parts[i].strip() + " ＝ " + parts[i + 1].strip())
    # 2) 单位换算（相邻两个带单位的数，中间无数字才可能是换算式）
    toks = list(TOK.finditer(sol))
    for i in range(len(toks) - 1):
        t1, t2 = toks[i], toks[i + 1]
        gap = sol[t1.end():t2.start()]
        if any(ch.isdigit() for ch in gap):
            continue
        # 只有明确的换算写法才算：「X 米 ＝ Y 厘米」「X 米是 Y 厘米」「20000 米合 20 千米」
        # 「所以可以是 7 厘米」「正确选项是…" 这类句子里的数字不是换算式，跳过
        bare = gap.strip().strip("，,、（）() ")
        if "＝" in gap or "=" in gap:
            pass
        elif bare in ("是", "合", "为", "等于", "即"):
            pass
        else:
            continue
        # 「较大的是 X 万」这类比较句不是换算式，跳过
        if any(w in gap for w in ("较大", "较小", "最大", "最小", "多", "少")):
            continue
        u1, u2 = t1.group(2), t2.group(2)
        f1, k1 = PHYS[u1]
        f2, k2 = PHYS[u2]
        if f1 != f2:
            bad.append("跨量纲换算：" + t1.group(0) + " … " + t2.group(0))
            continue
        v1, v2 = float(t1.group(1)), float(t2.group(1))
        if f1 == "计数":
            if abs(v1 * k1 - v2 * k2) > k2 * 0.5 + 1e-9:
                bad.append("万/亿换算不成立：" + t1.group(0) + " … " + t2.group(0))
        else:
            if abs(v1 * k1 - v2 * k2) > 1e-9 * max(1.0, abs(v1 * k1)):
                bad.append("单位换算不成立：" + t1.group(0) + " … " + t2.group(0))
    # 3) 提问单位 vs 解析里的答案单位；4) 答案数值 vs 解析数值
    bm = BLANK.search(q)
    if bm:
        q_unit = bm.group(1)
        last = None
        for m in ANS_TOK.finditer(sol):
            last = m
        if last:
            sol_num, sol_unit = float(last.group(1)), last.group(2)
            if sol_unit != q_unit and PHYS[sol_unit][0] == PHYS[q_unit][0]:
                bad.append("提问单位(" + q_unit + ")与解析单位(" + sol_unit + ")不一致")
            if it.get("type") == "input" and isinstance(a, (int, float)):
                if abs(sol_num - float(a)) > 1e-9:
                    bad.append("答案(" + str(a) + ")与解析数值(" + str(sol_num) + ")不一致")
    # 5) 读数题的选项不得混用阿拉伯数字
    if READ_CH.search(q) and it.get("type") == "choice":
        opts = it.get("opts") or []
        if isinstance(a, int) and 0 <= a < len(opts):
            right = str(opts[a])
            if re.search(r"\d", right):
                bad.append("读法选项混用阿拉伯数字：" + right)
    # 6) 判断「商算得对不对」的选择题：选项必须与实际商/余数一致
    #    除不尽时算式里必须把余数写出来，只写商（哪怕商对）也要判错
    if it.get("type") == "choice" and "对吗" in q:
        jm = JUDGE_DIV.search(q)
        if jm:
            dv_a, dv_b, dv_c = int(jm.group(1)), int(jm.group(2)), int(jm.group(3))
            rem_written = jm.group(4)
            real, rem = divmod(dv_a, dv_b)
            if rem == 0:
                truth = "正确" if dv_c == real else "错误"
            else:
                truth = "正确" if (rem_written is not None and int(rem_written) == rem
                                   and dv_c == real) else "错误"
            opts = it.get("opts") or []
            if isinstance(a, int) and 0 <= a < len(opts):
                chosen = str(opts[a])
                if chosen in ("正确", "错误") and chosen != truth:
                    bad.append("判断题答案与实际不符（应为“%s”）：%d÷%d=%d……%d" %
                               (truth, dv_a, dv_b, real, rem))
    return bad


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
        shown = 0
        for u in db["books"][0]["units"]:
            for it in u["items"]:
                for msg in check_item(it):
                    n += 1
                    if shown < 30:
                        shown += 1
                        print("  [" + it["id"] + "] " + msg + " | " + it["q"][:56])
        print(os.path.basename(f) + ": " + str(n) + " 处问题")
        total += n
    print("合计 " + str(total) + " 处")
    return total


if __name__ == "__main__":
    sys.exit(0 if main() == 0 else 1)
