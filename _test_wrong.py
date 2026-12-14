# -*- coding: utf-8 -*-
"""错题本归一化实测：题库一更新，错题记录必须以现行题库为准。

背景：
- 错题本里存的是"当时那道题"的完整副本（题干 / 答案键 / 解析）。
- 题库更新后，这份副本可能变成孤儿记录，答案键甚至可能是错的
  （历史上 135 ÷ 40 = 3 那道判断题，副本里存的答案键是"正确"）。
- 服务端现在按现行题库归一化：能找回的题用现行版本覆盖，找不到的标记为已移除。

用法：
    python _test_wrong.py [BASE] [家长口令]
BASE 默认 http://127.0.0.1:8000；口令默认取环境变量 APP_PASSCODE，再回退到 parent123。
要在空数据目录上跑（脚本会首次初始化并建一个测试用孩子账号）。
"""
import http.cookiejar
import json
import os
import sys
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
PASS = sys.argv[2] if len(sys.argv) > 2 else (os.environ.get("APP_PASSCODE") or "parent123")
CHILD = "testkid"
CHILD_PW = "1234"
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
        return resp.status, json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------- 初始化
st, boot = jreq("/api/bootstrap")
if not boot.get("initialized"):
    st, r = jreq("/api/init", "POST", {"parent_passcode": PASS, "children": [
        {"name": CHILD, "grade": "4", "passcode": CHILD_PW}]})
    show("初始化并创建孩子账号", st == 200 and r.get("ok"), str(r.get("children")))

st, me = jreq("/api/login", "POST", {"user": "parent", "passcode": PASS})
show("家长登录", st == 200 and me.get("user") == "parent")

st, db = jreq("/api/questions")
cur = {}
for b in db.get("books") or []:
    for u in b.get("units") or []:
        for it in u.get("items") or []:
            cur[it["id"]] = it
show("题库可读", len(cur) > 0, "%d 题" % len(cur))

# 挑三道真题：一道填空、一道选择、一道判断
inp = next(i for i in cur.values() if i.get("type") == "input")
cho = next(i for i in cur.values() if i.get("type") == "choice")
oth = next(i for i in cur.values() if i.get("type") == "input" and i["id"] != inp["id"])

# 造四类"陈旧错题记录"：都长得像线上真实存下来的那份副本
bad_inp = dict(inp)
bad_inp["a"] = (inp["a"] if isinstance(inp["a"], (int, float)) else 0) + 1   # 答案键是错的
bad_inp["sol"] = "旧解析：当时就是这么写的"

bad_cho = dict(cho)
bad_cho["a"] = (cho["a"] + 1) % max(1, len(cho.get("opts") or [1]))          # 选项序号是错的
bad_cho["sol"] = "旧解析"

moved = dict(inp)            # id 被别的题占了：把题干换成另一道题
moved["q"] = oth["q"]
moved["a"] = 999
moved["id"] = oth["id"]      # 记录挂在"占用者"的 id 上
moved["uid"] = oth.get("_uid") or inp.get("_uid") or "u1-1"

ghost = {"id": "zz-9-99", "uid": "u1-1", "q": "这道题已经不在题库里了",
         "a": 1, "type": "input", "sol": "旧解析", "times": 2, "fixed": False, "ts": 1700000000000}

wrong = {
    inp["id"]: dict(bad_inp, id=inp["id"], times=1, fixed=False, ts=1700000000000),
    cho["id"]: dict(bad_cho, id=cho["id"], times=1, fixed=False, ts=1700000000000),
    moved["id"]: dict(moved, times=1, fixed=False, ts=1700000000000),
    ghost["id"]: ghost,
}
payload = {"state": {"units": {}, "wrong": wrong, "stats": {"days": {}}, "ts": 1700000000000}}

st, r = jreq("/api/state", "POST", payload)
show("POST /api/state 写入陈旧错题", st == 200, str(r.get("ok")))
st, r = jreq("/api/state", "GET")
w = (r.get("state") or {}).get("wrong") or {}

# 1 答案键错的记录必须被纠正
rec = w.get(inp["id"]) or {}
show("答案键错误的记录被纠正为现行答案",
     rec.get("a") == inp.get("a"), "记录=%s 现行=%s" % (rec.get("a"), inp.get("a")))
show("题干仍与现行题目一致", rec.get("q") == inp.get("q"))
show("标记为题目已更新", rec.get("updated") is True, str(rec.get("updated")))
show("记录指向现行位置", rec.get("live") == inp["id"], str(rec.get("live")))

# 2 选择题：选项序号与解析都要纠正
rec = w.get(cho["id"]) or {}
show("选择题答案键被纠正", rec.get("a") == cho.get("a"),
     "记录=%s 现行=%s" % (rec.get("a"), cho.get("a")))
show("选择题解析被纠正", rec.get("sol") == cho.get("sol"))

# 3 id 被别的题占了：按题干找回它现在在哪儿
rec = w.get(moved["id"]) or {}
show("id 被别的题占用时，按题干找回现行位置",
     rec.get("live") == oth["id"], "live=%s 期望=%s" % (rec.get("live"), oth["id"]))
show("找回后题干与现行题目一致", rec.get("q") == oth.get("q"))
show("找回后答案键正确", rec.get("a") == oth.get("a"),
     "记录=%s 现行=%s" % (rec.get("a"), oth.get("a")))
show("找回后标记为已更新", rec.get("updated") is True)

# 4 题库里彻底找不到的记录
rec = w.get(ghost["id"]) or {}
show("题库里没有的记录标记为已移除", rec.get("gone") is True, str(rec.get("gone")))

# 5 记录条数不变（不能因为归一化多出一条）
show("错题条数不变（没有多出重复记录）", len(w) == len(wrong), "%d / %d" % (len(w), len(wrong)))

# 6 客户端把陈旧副本再推回来，服务端要再次纠正
stale = dict(w)
stale[inp["id"]] = dict(stale[inp["id"]], a=999)
st, r = jreq("/api/state", "POST", {"state": {"units": {}, "wrong": stale,
                                              "stats": {"days": {}}, "ts": 1700000000001}})
rec = (r.get("state") or {}).get("wrong", {}).get(inp["id"]) or {}
show("客户端推回陈旧副本时被再次纠正", rec.get("a") == inp.get("a"),
     "记录=%s 现行=%s" % (rec.get("a"), inp.get("a")))

print("ALL PASS" if ok else "HAS FAILURE")
sys.exit(0 if ok else 1)
