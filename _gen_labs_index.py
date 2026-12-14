# -*- coding: utf-8 -*-
"""生成 labs/index.html —— 学习站里的见理实验目录页。

课程库（lu8010252/jianli）是原件，labs/ 是同步过来的镜像。
这个脚本从 labs/ 里每份课件的 seeli-meta 读出课程信息，
生成一张静态目录页：纯 HTML，不用 JavaScript，点开就是课件。

为什么单独生成、而不是把见理站那页搬过来：
见理站的条目链的是中文文件名（数学/xxx.html），学习站里课件按 meta.id 命名
（u1-2-12.html），两者对不上；从 meta 生成才能保证链接不悬空。

用法：
    python _gen_labs_index.py            # 生成 labs/index.html
    python _gen_labs_index.py --check    # 只查目录页是否与 labs/ 一致（不一致退出码 1）
"""
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
LABS_DIR = os.path.join(ROOT, "labs")
INDEX_NAME = "index.html"
INDEX = os.path.join(LABS_DIR, INDEX_NAME)
META_RE = re.compile(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', re.S)

CSS = """  :root{
    --paper:#F6F4EE; --desk:#FCFBF8; --ink:#1C2B33;
    --accent:#00668A; --amber:#B8651B; --coral:#B8352E;
    --line:rgba(28,43,51,.14);
  }
  *{box-sizing:border-box}
  html,body{margin:0;padding:0}
  body{
    background:var(--paper); color:var(--ink);
    font-family:'PingFang SC','Hiragino Sans GB',-apple-system,'Microsoft YaHei',sans-serif;
    font-size:15px; line-height:1.7;
  }
  .wrap{max-width:960px;margin:0 auto;padding:28px 18px 60px}
  header{display:flex;align-items:center;gap:12px;flex-wrap:wrap;padding-bottom:16px;border-bottom:1px solid var(--line)}
  .seal{
    width:46px;height:46px;border-radius:9px;background:var(--coral);color:#fff;
    display:flex;align-items:center;justify-content:center;font-size:15px;font-weight:700;letter-spacing:1px;
    box-shadow:inset 0 0 0 2px rgba(255,255,255,.35);flex:0 0 auto
  }
  h1{margin:0;font-size:21px;letter-spacing:.5px}
  .count{font-size:15px;color:var(--accent);border:1px solid var(--accent);border-radius:999px;padding:2px 12px;white-space:nowrap}
  .sub{font-size:15px;color:#6B7A82;flex:1 1 100%;margin:0}
  .back{
    display:inline-flex;align-items:center;min-height:44px;margin-top:16px;padding:0 16px;
    border:1px solid var(--line);border-radius:10px;background:#fff;color:var(--accent);
    text-decoration:none;font-size:15px;font-weight:600
  }
  .back:hover{border-color:var(--accent)}
  .list{display:flex;flex-direction:column;gap:14px;margin-top:20px}
  .card{
    display:flex;gap:14px;align-items:flex-start;text-decoration:none;color:inherit;
    background:var(--desk);border:1px solid var(--line);border-left:5px solid var(--accent);
    border-radius:12px;padding:16px 18px
  }
  .card:hover{box-shadow:0 6px 18px rgba(4,27,38,.08);border-color:rgba(0,102,138,.40)}
  .card .body{flex:1 1 auto;min-width:0}
  .card h3{margin:0 0 4px;font-size:18px;font-weight:700}
  .card .desc{margin:0 0 10px;font-size:15px;color:#4A5B64}
  .meta{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px}
  .meta span{font-size:15px;color:#5C6A72;background:#F1EFE8;border-radius:999px;padding:1px 10px}
  .qs{display:flex;flex-wrap:wrap;gap:6px;align-items:center}
  .qs b{font-size:15px;color:#7F8E96;font-weight:500}
  .qs span{font-size:15px;color:#3D4A52;background:#EDF3F5;border-radius:6px;padding:1px 8px}
  .go{flex:0 0 auto;align-self:center;font-size:15px;color:var(--accent);font-weight:600;white-space:nowrap}
  .empty{margin-top:26px;padding:22px;border:1px dashed var(--line);border-radius:12px;color:#6B7A82;font-size:15px;text-align:center}
  footer{margin-top:30px;font-size:15px;color:#7F8E96;border-top:1px solid var(--line);padding-top:14px}
"""


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def read_meta(path):
    with io.open(path, encoding="utf-8") as fh:
        m = META_RE.search(fh.read())
    if not m:
        return None
    try:
        return json.loads(m.group(1).strip())
    except ValueError:
        return None


def collect():
    """labs/ 里的课程（跳过目录页本身），按 meta.id 排序。"""
    items = []
    if not os.path.isdir(LABS_DIR):
        return items
    for name in sorted(os.listdir(LABS_DIR)):
        if not name.endswith(".html") or name == INDEX_NAME:
            continue
        path = os.path.join(LABS_DIR, name)
        meta = read_meta(path)
        if not meta or not meta.get("id"):
            continue
        items.append((str(meta["id"]), name, meta))
    items.sort(key=lambda x: x[0])
    return items


def build(items):
    cards = []
    for lab_id, name, meta in items:
        chips = ['<span>题库编号 %s</span>' % esc(lab_id)]
        for key in ("stage", "subject"):
            if meta.get(key):
                chips.append("<span>%s</span>" % esc(meta[key]))
        for t in (meta.get("tags") or []):
            chips.append("<span>%s</span>" % esc(t))
        qs = ""
        covers = [str(c) for c in (meta.get("covers") or []) if str(c).strip()]
        if covers:
            qs = ('<div class="qs"><b>配套题目</b>'
                  + "".join("<span>%s</span>" % esc(c) for c in covers)
                  + "</div>")
        cards.append(
            '    <a class="card" href="%s">\n'
            '      <div class="body">\n'
            '        <h3>%s</h3>\n'
            '        <p class="desc">%s</p>\n'
            '        <div class="meta">%s</div>\n'
            '        %s\n'
            '      </div>\n'
            '      <span class="go">动手拆一拆 →</span>\n'
            '    </a>'
            % (esc(name), esc(meta.get("title") or lab_id),
               esc(meta.get("desc") or ""), "".join(chips), qs)
        )
    body = "\n".join(cards) if cards else (
        '    <div class="empty">还没有实验课。往见理课程库里加一节，这里就会出现。</div>')
    return """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>见理 · 机制实验库</title>
<style>
%s</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="seal">见理</div>
    <h1>见理 · 机制实验库</h1>
    <span class="count">共 %d 节</span>
    <p class="sub">一节课只拆一个卡点｜做错题时，错题本里点「动手拆一拆」也能直接进来</p>
  </header>

  <a class="back" href="/">← 回到学习站</a>

  <div class="list">
%s
  </div>

  <footer>这些课都是单文件网页，离线也能用。哪道题做错了，错题本里会挂上「动手拆一拆」，点开就是对应的实验。</footer>
</div>
</body>
</html>
""" % (CSS, len(items), body)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    check = "--check" in argv
    items = collect()
    if not items:
        print("[FAIL] labs/ 里没有成品课")
        return 1
    content = build(items)
    if check:
        old = None
        if os.path.exists(INDEX):
            with io.open(INDEX, encoding="utf-8") as fh:
                old = fh.read().replace("\r\n", "\n")
        if old != content:
            print("[FAIL] labs/index.html 和 labs/ 里的课不一致 —— 跑一次 python _gen_labs_index.py")
            return 1
        print("[PASS] labs/index.html 与 %d 节课一致" % len(items))
        return 0
    if not os.path.isdir(LABS_DIR):
        print("[FAIL] 没有 labs/ 目录")
        return 1
    with io.open(INDEX, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)
    print("[OK] 已生成 labs/index.html（%d 节课）" % len(items))
    for lab_id, name, meta in items:
        print("   %-10s %s" % (lab_id, meta.get("title") or name))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
