# -*- coding: utf-8 -*-
"""见理实验接入实测：错题记录要能按题干找到对应实验，实验文件要真的打得开。

用法：
    python _test_labs.py [BASE] [家长口令]
BASE 默认 http://127.0.0.1:8000；口令默认取环境变量 APP_PASSCODE，再回退到 parent123。
要在空数据目录上跑（脚本会首次初始化并建一个测试用孩子账号）。
"""
import http.cookiejar
import io
import json
import os
import re
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASS = sys.argv[2] if len(sys.argv) > 2 else (os.environ.get("APP_PASSCODE") or "parent123")
CHILD = "testkid"
CHILD_PW = "1234"
ROOT = os.path.dirname(os.path.abspath(__file__))
LABS_DIR = os.path.join(ROOT, "labs")
ok = True

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))


def show(name, cond, detail=""):
    global ok
    ok = ok and bool(cond)
    print(("[PASS] " if cond else "[FAIL] ") + name + ("  " + detail if detail else ""))


def jreq(path, method="GET", data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    r = urllib.request.Request(BASE + path, data=body, method=method,
                               headers={"Content-Type": "application/json"})
    with opener.open(r, timeout=20) as resp:
        return resp.status, resp.read()


def jjson(path, method="GET", data=None):
    st, raw = jreq(path, method, data)
    return st, json.loads(raw.decode("utf-8"))


def lab_files():
    """labs/ 下每个实验的 (id, covers)。"""
    out = []
    if not os.path.isdir(LABS_DIR):
        return out
    for name in sorted(os.listdir(LABS_DIR)):
        if not name.endswith(".html"):
            continue
        with io.open(os.path.join(LABS_DIR, name), encoding="utf-8") as fh:
            text = fh.read()
        m = re.search(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', text, re.S)
        if not m:
            continue
        meta = json.loads(m.group(1).strip())
        out.append((str(meta.get("id")), [str(c) for c in (meta.get("covers") or [])], name))
    return out


# 0 初始化 + 登录
st, boot = jjson("/api/bootstrap")
if not boot.get("initialized"):
    st, r = jjson("/api/init", "POST", {"parent_passcode": PASS, "children": [
        {"name": CHILD, "grade": "4", "passcode": CHILD_PW}]})
    show("初始化并创建孩子账号", st == 200 and r.get("ok"), str(r.get("children")))
st, me = jjson("/api/login", "POST", {"user": "parent", "passcode": PASS})
show("家长登录", st == 200 and me.get("user") == "parent")

st, db = jjson("/api/questions")
items = {}
for b in db.get("books") or []:
    for u in b.get("units") or []:
        for it in u.get("items") or []:
            items[it["id"]] = it
show("题库可读", len(items) > 0, "%d 题" % len(items))

labs = lab_files()
show("labs/ 里有实验", len(labs) > 0, "%d 个" % len(labs))
if not labs:
    print("ALL PASS" if ok else "HAS FAILURE")
    sys.exit(0 if ok else 1)

# 1 前端拿到的可用实验清单
avail = {l.get("id") for l in (db.get("meta") or {}).get("labs") or []}
show("题库接口带出可用实验清单", set(l[0] for l in labs) == avail,
     "meta=%s" % sorted(avail))

# 2 给每门实验造一条"答案键是错的"的错题记录，看能不能被纠正并挂上实验
wrong = {}
for lab_id, covers, fname in labs:
    hit = None
    for iid, it in items.items():
        if any(c in (it.get("q") or "") for c in covers):
            hit = (iid, it)
            break
    if not hit:
        show("实验 %s 在题库里找得到对应的题" % lab_id, False)
        continue
    iid, it = hit
    bad = dict(it)
    bad["a"] = (it.get("a") if isinstance(it.get("a"), (int, float)) else 0) + 7
    if it.get("type") == "choice":
        bad["a"] = (int(it.get("a") or 0) + 1) % max(1, len(it.get("opts") or [1]))
    bad["id"] = iid
    bad["times"] = 1
    bad["fixed"] = False
    bad["ts"] = 1700000000000
    wrong[iid] = bad

st, r = jjson("/api/state", "POST", {"state": {
    "units": {}, "wrong": wrong, "stats": {"days": {}}, "ts": 1700000000000}})
show("POST /api/state 写入错题", st == 200, str(r.get("ok")))
st, r = jjson("/api/state", "GET")
recs = (r.get("state") or {}).get("wrong") or {}

for lab_id, covers, fname in labs:
    hit = None
    for iid, rec in recs.items():
        if any(c in (rec.get("q") or "") for c in covers):
            hit = (iid, rec)
            break
    if not hit:
        show("实验 %s 对应的错题记录存在" % lab_id, False)
        continue
    iid, rec = hit
    show("实验 %s 挂到了错题 %s 上" % (lab_id, iid), rec.get("lab") == lab_id,
         "rec.lab=%s" % rec.get("lab"))
    show("错题 %s 的答案键被纠正" % iid, rec.get("a") == items[iid].get("a"),
         "记录=%s 现行=%s" % (rec.get("a"), items[iid].get("a")))
    st, raw = jreq("/labs/" + fname)
    show("实验文件可访问：/labs/%s" % fname, st == 200 and b"seeli-meta" in raw,
         "status=%d" % st)

print("ALL PASS" if ok else "HAS FAILURE")
sys.exit(0 if ok else 1)
