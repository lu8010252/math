# -*- coding: utf-8 -*-
"""错题本实测：归一化 + 答错/复练事件上报/家长导出/排期补默认/重置墓碑。

背景：
- 错题本里存的是"当时那道题"的完整副本（题干 / 答案键 / 解析）。
- 题库更新后，这份副本可能变成孤儿记录，答案键甚至可能是错的
  （历史上 135 ÷ 40 = 3 那道判断题，副本里存的答案键是"正确"）。
- 服务端现在按现行题库归一化：能找回的题用现行版本覆盖，找不到的标记为已移除。

用法：
    python _test_wrong.py [BASE] [家长口令]
BASE 默认 http://127.0.0.1:8000；口令默认取环境变量 APP_PASSCODE，再回退到 parent123。
要在空数据目录上跑（脚本会首次初始化并建一个测试用孩子账号）。
测 X-Ext-Token 时，起服务和跑脚本都要带同一个 MATH_EXT_TOKEN 环境变量；
没带则跳过 token 用例（只验家长 session 与未授权拒绝）。
"""
import http.cookiejar
import json
import os
import sys
import urllib.error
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


def jreq(path, method="GET", data=None, op=None, headers=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    hdrs = {"Content-Type": "application/json"}
    hdrs.update(headers or {})
    r = urllib.request.Request(BASE + path, data=body, method=method, headers=hdrs)
    try:
        with (op or opener).open(r, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode("utf-8") or "{}")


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
    inp["id"]: dict(bad_inp, id=inp["id"], times=1, fixed=True, helped=True,
                    wrongAnswer="旧错答", ts=1700000000000),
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

# ---------------------------------------------------------------- 错题事件
# 孩子登录后上报事件：同一 eventId 重发不重复记
cj_child = http.cookiejar.CookieJar()
child_op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj_child))
st, me = jreq("/api/login", "POST", {"user": CHILD, "passcode": CHILD_PW}, op=child_op)
show("孩子登录", st == 200 and me.get("user") == CHILD)

ev = {"eventId": "test-ev-1", "type": "wrong", "qid": inp["id"], "uid": "u1-1",
      "kp": inp.get("kp") or "", "q": inp["q"], "wrongAnswer": "孩子填的错答",
      "hintUsed": True, "revealed": False, "ts": 1700000001000}
st, r = jreq("/api/wrong-events", "POST", {"events": [ev]}, op=child_op)
show("孩子上报错题事件", st == 200 and r.get("accepted") == 1, str(r))
st, r = jreq("/api/wrong-events", "POST", {"events": [ev]}, op=child_op)
show("同一 eventId 重发幂等去重",
     st == 200 and r.get("accepted") == 0 and r.get("duplicates") == 1, str(r))
anon_op = urllib.request.build_opener()
st, r = jreq("/api/wrong-events", "POST", {"events": [ev]}, op=anon_op)
show("未登录不能上报事件", st == 401, str(st))

# 孩子先把存量收集记录（含旧版 fixed）同步上来，快照要能带出去供首次导入
st, r = jreq("/api/state", "POST", {"state": {
    "units": {}, "stats": {"days": {}}, "ts": 1700000001500,
    "wrong": {inp["id"]: dict(inp, id=inp["id"], times=2, fixed=True,
                              wrongAnswer="存量错答", ts=1700000001500)},
    "wrongEvents": [], "wrongResetAt": 0}}, op=child_op)
show("孩子同步存量收集记录", st == 200)

# 家长导出：游标 + 快照（含旧 fixed 转 legacyFixed）
st, r = jreq("/api/ext/wrong-events?since=0")
evs = r.get("events") or []
show("家长 session 可导出事件", st == 200 and len(evs) == 1 and evs[0].get("qid") == inp["id"], str(st))
show("导出事件带孩子账号与错答",
     bool(evs) and evs[0].get("user") == CHILD and evs[0].get("wrongAnswer") == "孩子填的错答")
cursor = r.get("nextCursor") or 0
st, r2 = jreq("/api/ext/wrong-events?since=%d" % cursor)
show("游标之后无新事件", st == 200 and (r2.get("events") or []) == [] and r2.get("nextCursor") == cursor)
snap = (r.get("snapshot") or {}).get(CHILD) or {}
snap_rec = (snap.get("wrong") or {}).get(inp["id"]) or {}
show("快照含孩子收集记录", bool(snap_rec), str(list((snap.get("wrong") or {}).keys())))
show("快照里旧 fixed 已转 legacyFixed",
     snap_rec.get("legacyFixed") is True and "fixed" not in snap_rec)
show("快照存量记录补排期字段",
     snap_rec.get("mastered") is False and snap_rec.get("consecutivePasses") == 0
     and bool(snap_rec.get("nextReviewDate")) and snap_rec.get("reviews") == [],
     str(snap_rec.get("nextReviewDate")))
# 家长自己 state 里的存量记录在家长快照外；legacy 转换在家长 state 读出时验
st, r3 = jreq("/api/state", "GET")
rec = ((r3.get("state") or {}).get("wrong") or {}).get(inp["id"]) or {}
show("旧 fixed 转 legacyFixed 不再清账",
     rec.get("legacyFixed") is True and "fixed" not in rec, str(rec.get("legacyFixed")))
show("旧 helped 转 legacyHelped", rec.get("legacyHelped") is True and "helped" not in rec)


# 复练事件：站内复练结果上报与导出（同步回空间记 recordReview）
rev = {"eventId": "test-ev-review-1", "type": "review", "qid": inp["id"],
       "variantQid": cho["id"], "isVariant": True, "result": "pass",
       "hintLevel": 0, "ts": 1700000001600}
st, r = jreq("/api/wrong-events", "POST", {"events": [rev]}, op=child_op)
show("孩子上报复练事件", st == 200 and r.get("accepted") == 1, str(r))
st, r = jreq("/api/wrong-events", "POST", {"events": [rev]}, op=child_op)
show("复练事件重发幂等去重", st == 200 and r.get("duplicates") == 1, str(r))
bad_rev = dict(rev, eventId="test-ev-review-bad", hintLevel=9)
st, r = jreq("/api/wrong-events", "POST", {"events": [bad_rev]}, op=child_op)
show("提示等级越界的复练事件被拒", st == 200 and r.get("accepted") == 0, str(r))
bad_rev2 = dict(rev, eventId="test-ev-review-bad2", result="maybe")
st, r = jreq("/api/wrong-events", "POST", {"events": [bad_rev2]}, op=child_op)
show("结果非法的复练事件被拒", st == 200 and r.get("accepted") == 0, str(r))
st, r = jreq("/api/ext/wrong-events?since=%d" % cursor)
revs = [e for e in (r.get("events") or []) if e.get("type") == "review"]
show("导出含复练事件字段完整",
     len(revs) == 1 and revs[0].get("qid") == inp["id"]
     and revs[0].get("variantQid") == cho["id"] and revs[0].get("isVariant") is True
     and revs[0].get("result") == "pass" and revs[0].get("hintLevel") == 0
     and revs[0].get("user") == CHILD, str(revs))

# 免费探测：未登录可查有无新事件，但只回布尔不带内容
st, r = jreq("/api/ext/wrong-events/meta?since=0", op=anon_op)
show("探测接口报有新事件且不带内容",
     st == 200 and r.get("hasNew") is True and "events" not in r and "snapshot" not in r, str(r))
st, r = jreq("/api/ext/wrong-events/meta?since=999999", op=anon_op)
show("探测接口游标之后无新事件", st == 200 and r.get("hasNew") is False, str(r))

# 导出鉴权：孩子 session / 未登录都拒绝；token 视环境变量
st, r = jreq("/api/ext/wrong-events?since=0", op=child_op)
show("孩子 session 不能导出", st == 403, str(st))
st, r = jreq("/api/ext/wrong-events?since=0", op=anon_op)
show("未登录不能导出", st == 403, str(st))
ext_token = os.environ.get("MATH_EXT_TOKEN") or ""
if ext_token:
    st, r = jreq("/api/ext/wrong-events?since=0", op=anon_op,
                 headers={"X-Ext-Token": ext_token})
    show("X-Ext-Token 可导出（Muse 中转）", st == 200 and len(r.get("events") or []) == 2, str(st))
    st, r = jreq("/api/ext/wrong-events?since=0", op=anon_op,
                 headers={"X-Ext-Token": ext_token + "-wrong"})
    show("错误 token 不能导出", st == 403, str(st))
else:
    print("[SKIP] 未设 MATH_EXT_TOKEN，跳过 token 用例")

# 孩子不能清空收集箱；家长重置后旧状态合并不回来（墓碑）
st, r = jreq("/api/state/reset", "POST", {"scope": "wrong"}, op=child_op)
show("孩子不能清空错题收集箱", st == 403, str(st))
old_child_state = {"units": {}, "stats": {"days": {}}, "ts": 1700000002000,
                   "wrong": {inp["id"]: dict(inp, id=inp["id"], times=3, ts=1700000002000)},
                   "wrongEvents": [dict(ev, eventId="test-ev-old")], "wrongResetAt": 0}
st, r = jreq("/api/state", "POST", {"state": old_child_state}, op=child_op)
show("孩子写入收集记录", st == 200 and inp["id"] in ((r.get("state") or {}).get("wrong") or {}))
st, r = jreq("/api/users/%s/reset" % CHILD, "POST", {})
show("家长重置孩子进度", st == 200 and r.get("ok"))
st, r = jreq("/api/state", "POST", {"state": old_child_state}, op=child_op)
merged_wrong = (r.get("state") or {}).get("wrong") or {}
show("重置后旧收集记录合并不回来", inp["id"] not in merged_wrong, str(list(merged_wrong)))
show("重置后旧事件合并不回来",
     all(e.get("eventId") != "test-ev-old" for e in (r.get("state") or {}).get("wrongEvents") or []))

print("ALL PASS" if ok else "HAS FAILURE")
sys.exit(0 if ok else 1)
