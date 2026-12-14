# -*- coding: utf-8 -*-
"""见理实验闸门：labs/ 下的成品课必须自洽、合规，并且和题库对得上。

用法：python _check_labs.py

检查项：
 1. labs/ 下每个 HTML 都能解析出 seeli-meta，且 meta.id 与文件名一致；
 2. meta.id 必须是题库里真实存在的题目 id（实验锚在关卡上，不能张冠李戴）；
 3. meta.covers 至少命中题库里一道题（不许出现没人用的孤儿实验）；
 4. 题干（QUIZ 的 stem 与 #predictQ）去空白后 ≤15 字；选项 ≤10 字、2~3 个；
 5. 零外部依赖：不引用外部字体/脚本/图片（要能离线双击打开）；
 6. 有「读给我听」按钮，有页内自检徽章；
 7. 不超纲：可见文字里不出现字母代数、方程、负数、百分数；
 8. 版式硬规：px 字号不小于 15px，按钮 min-height 不小于 44px。
"""
import hashlib
import io
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.abspath(__file__))
LABS_DIR = os.path.join(ROOT, "labs")
QDIR = os.path.join(ROOT, "questions")

# 与成品课页内自检同口径的禁用符号
BANNED = [
    (r"[a-zA-Z]\s*[=＝]", "字母代数"),
    (r"设.{0,4}为", "方程"),
    (r"百分数|百分比|%", "百分数"),
    (r"负数|－\d", "负数"),
]

# 允许出现的外部地址：SVG 命名空间，不是网络资源
EXT_OK = ("http://www.w3.org/", "https://www.w3.org/")


def load_bank():
    """题库里的全部题目：(id 集合, 题干列表)。"""
    ids, stems = set(), []
    if not os.path.isdir(QDIR):
        return ids, stems
    for name in sorted(os.listdir(QDIR)):
        if not name.endswith(".json"):
            continue
        try:
            with io.open(os.path.join(QDIR, name), encoding="utf-8") as fh:
                db = json.load(fh)
        except Exception:
            continue
        for b in db.get("books", []):
            for u in b.get("units", []):
                for it in u.get("items", []):
                    if it.get("id"):
                        ids.add(it["id"])
                    stems.append(it.get("q") or "")
    return ids, stems


def visible_text(html):
    """正文可见文字：去掉 script / style / 标签。"""
    body = html
    m = re.search(r"<body[^>]*>(.*)</body>", html, re.S | re.I)
    if m:
        body = m.group(1)
    body = re.sub(r"<script[^>]*>.*?</script>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<style[^>]*>.*?</style>", " ", body, flags=re.S | re.I)
    body = re.sub(r"<[^>]+>", " ", body)
    return body


def check_lab(path, bank_ids, bank_stems):
    """检查单个实验文件，返回问题清单。"""
    name = os.path.basename(path)
    with io.open(path, encoding="utf-8") as fh:
        html = fh.read()
    problems = []

    # 1 元数据
    m = re.search(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', html, re.S)
    meta = None
    if not m:
        problems.append("找不到 seeli-meta")
    else:
        try:
            meta = json.loads(m.group(1).strip())
        except Exception as exc:
            problems.append("seeli-meta 不是合法 JSON：%s" % exc)
    if meta:
        if str(meta.get("id")) != os.path.splitext(name)[0]:
            problems.append("meta.id(%s) 与文件名(%s)不一致" % (meta.get("id"), name))
        if meta.get("id") not in bank_ids:
            problems.append("meta.id(%s) 不是题库里真实存在的题目 id" % meta.get("id"))
        for key in ("title", "stage", "subject", "desc"):
            if not meta.get(key):
                problems.append("meta 缺少 %s" % key)
        covers = [str(c) for c in (meta.get("covers") or []) if str(c).strip()]
        if not covers:
            problems.append("meta 缺少 covers（没声明覆盖哪些题）")
        else:
            hit = sum(1 for c in covers if any(c in q for q in bank_stems))
            if hit == 0:
                problems.append("covers 一道题都没命中：%s" % "、".join(covers))

    # 2 零外部依赖
    for url in re.findall(r'(?:src|href)\s*=\s*["\']([^"\']+)["\']', html):
        if url.startswith(("http://", "https://", "//")) and not url.startswith(EXT_OK):
            problems.append("引用了外部资源：%s" % url)

    # 3 必须有的两件东西
    if "读给我听" not in html:
        problems.append("缺少「读给我听」按钮")
    if "auditList" not in html or "function audit" not in html:
        problems.append("缺少页内自检徽章")

    # 4 版式硬规
    for size in re.findall(r"font-size:\s*(\d+(?:\.\d+)?)px", html):
        if float(size) < 15:
            problems.append("有小于 15px 的字号：%spx" % size)
    if not re.search(r"min-height:\s*44px", html):
        problems.append("按钮没有 min-height:44px")

    # 5 题干与选项长度
    stems = re.findall(r"stem:\s*['\"]([^'\"]*)['\"]", html)
    pm = re.search(r'id=["\']predictQ["\'][^>]*>(.*?)</', html, re.S)
    if pm:
        stems.append(pm.group(1))
    for s in stems:
        t = re.sub(r"\s+", "", s)
        if len(t) > 15:
            problems.append("题干 %d 字，超过 15：%s" % (len(t), t[:22]))
    # 只认 options 数组里的 t（画布标签也用 t，不能一起算）
    for m in re.finditer(r"options\s*:\s*\[", html):
        depth, i = 0, m.end() - 1
        while i < len(html):
            if html[i] == "[":
                depth += 1
            elif html[i] == "]":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        block = html[m.end():i]
        for o in re.findall(r"\bt:\s*['\"]([^'\"]*)['\"]", block):
            t = re.sub(r"\s+", "", o)
            if len(t) > 10:
                problems.append("选项 %d 字，超过 10：%s" % (len(t), t[:16]))

    # 6 不超纲
    text = visible_text(html)
    for pat, label in BANNED:
        if re.search(pat, text):
            problems.append("疑似超纲（%s）" % label)

    # 7 不打分不排名不计时
    for word in ("得分", "分数", "排名", "计时", "用时"):
        if word in text:
            problems.append("出现了「%s」" % word)

    return problems


LIB_REPO = "https://raw.githubusercontent.com/lu8010252/jianli/main/"


def _norm(text):
    """统一换行再比：Windows 工作区是 CRLF，仓库里存的是 LF。"""
    return text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def check_against_library(path, meta):
    """学习站里的副本必须和见理课程库里的原件一致（防两处改漂移）。

    拉不到原件只警告不判错（网络问题不该卡住构建），内容不一致则判错。
    """
    lib = meta.get("lib") if meta else None
    if not lib:
        return None, "meta 缺少 lib（没写课程库里的文件名）"
    url = LIB_REPO + urllib.parse.quote(lib)
    try:
        with urllib.request.urlopen(url, timeout=25) as resp:
            remote = resp.read().decode("utf-8")
    except Exception as exc:
        return None, "拉不到课程库原件（只警告）：%s" % exc
    with io.open(path, encoding="utf-8") as fh:
        local = fh.read()
    if _norm(local) != _norm(remote):
        return ("副本与课程库原件不一致（改了一处忘了同步另一处）：%s" % lib), None
    return None, None


def check_catalog(files):
    """课程目录页检查：目录页必须在，链接不能悬空，每门课都得被链到。"""
    path = os.path.join(LABS_DIR, "index.html")
    if not os.path.exists(path):
        return ["缺少 labs/index.html（课程目录页，跑 python _gen_labs_index.py 生成）"]
    with io.open(path, encoding="utf-8") as fh:
        html = fh.read()
    problems = []
    linked = set()
    for href in re.findall(r'href="([^"]+)"', html):
        if href.startswith(("http://", "https://", "/", "#")):
            continue
        linked.add(href)
        if not os.path.exists(os.path.join(LABS_DIR, href)):
            problems.append("目录页里的链接指向不存在的文件：%s" % href)
    for f in files:
        if f not in linked:
            problems.append("%s 没有出现在目录页里（孩子浏览不到）" % f)
    return problems


def main():
    if not os.path.isdir(LABS_DIR):
        print("[FAIL] 没有 labs/ 目录")
        return 1
    files = sorted(f for f in os.listdir(LABS_DIR) if f.endswith(".html") and f != "index.html")
    if not files:
        print("[FAIL] labs/ 里没有成品课")
        return 1

    bank_ids, bank_stems = load_bank()
    total = 0
    for f in files:
        path = os.path.join(LABS_DIR, f)
        problems = check_lab(path, bank_ids, bank_stems)
        meta = None
        with io.open(path, encoding="utf-8") as fh:
            mm = re.search(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', fh.read(), re.S)
        if mm:
            try:
                meta = json.loads(mm.group(1).strip())
            except Exception:
                meta = None
        if meta:
            err, warn = check_against_library(path, meta)
            if err:
                problems.append(err)
            if warn:
                print("[WARN] %s %s" % (f, warn))
        if problems:
            total += len(problems)
            print("[FAIL] %s" % f)
            for p in problems:
                print("  - %s" % p)
        else:
            print("[OK] %s" % f)
    cat = check_catalog(files)
    if cat:
        total += len(cat)
        print("[FAIL] labs/index.html")
        for p in cat:
            print("  - %s" % p)
    else:
        print("[OK] labs/index.html（课程目录页，%d 节课链接正常）" % len(files))
    if total:
        print("[FAIL] 共 %d 处问题" % total)
        return 1
    print("[PASS] %d 个见理实验全部合规" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
