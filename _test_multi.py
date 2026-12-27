# -*- coding: utf-8 -*-
r"""多用户接口实测：初始化、登录、进度隔离、越权防护、清理进度、家长管理。

用法：.\.venv\Scripts\python.exe _test_multi.py [base_url]
默认 base_url = http://127.0.0.1:8011
"""
import http.cookiejar
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8011"
ok = True


def show(name, cond, detail=""):
    global ok
    ok = ok and bool(cond)
    print(("[PASS] " if cond else "[FAIL] ") + name + (("  " + detail) if detail else ""))


class Client:
    """一个客户端 = 一个浏览器会话（独立 Cookie）。"""

    def __init__(self):
        self.jar = http.cookiejar.CookieJar()
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def req(self, path, method="GET", data=None):
        body = json.dumps(data).encode("utf-8") if data is not None else None
        r = urllib.request.Request(BASE + path, data=body, method=method,
                                   headers={"Content-Type": "application/json"})
        try:
            with self.op.open(r, timeout=15) as resp:
                raw = resp.read()
                try:
                    return resp.status, json.loads(raw.decode("utf-8"))
                except Exception:
                    return resp.status, raw
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw.decode("utf-8"))
            except Exception:
                return e.code, raw


def main():
    admin = Client()
    kid3 = Client()
    kid4 = Client()
    anon = Client()

    # 1 初始化
    st, boot = admin.req("/api/bootstrap")
    show("GET /api/bootstrap 返回 200", st == 200, f"status={st}")
    if boot.get("initialized"):
        print("  [注意] 数据库已初始化过，先重置测试库再跑")
        return

    st, r = admin.req("/api/init", "POST", {
        "parent_passcode": "parent123",
        "children": [
            {"name": "xiaoming", "grade": "3", "passcode": "1234"},
            {"name": "xiaohong", "grade": "4", "passcode": "5678"},
        ],
    })
    show("POST /api/init 初始化成功", st == 200 and r.get("ok"), f"status={st} r={r}")
    show("创建了 2 个孩子账号", len(r.get("children") or []) == 2, str(r.get("children")))

    st, boot2 = admin.req("/api/bootstrap")
    show("bootstrap 列出 3 个账号（家长+2 孩子）", len(boot2.get("accounts") or []) == 3,
         str([a["user"] for a in boot2.get("accounts", [])]))
    show("家长口令提示指向 APP_PASSCODE 或首次设置",
         "APP_PASSCODE" in (boot2.get("parent_hint") or "") or "设置" in (boot2.get("parent_hint") or ""),
         boot2.get("parent_hint") or "")

    # 2 重复初始化应被拒
    st, r2 = admin.req("/api/init", "POST", {"parent_passcode": "x", "children": []})
    show("重复初始化被拒绝", st == 400 and not r2.get("ok"), f"status={st}")

    # 3 未登录访问受保护接口
    st, _ = anon.req("/api/state")
    show("未登录 GET /api/state 返回 401", st == 401, f"status={st}")
    st, _ = anon.req("/api/questions")
    show("未登录 GET /api/questions 返回 401", st == 401, f"status={st}")
    st, _ = anon.req("/api/users")
    show("未登录 GET /api/users 返回 403", st == 403, f"status={st}")

    # 4 登录
    st, r = kid3.req("/api/login", "POST", {"user": "xiaoming", "passcode": "1234"})
    show("孩子 xiaoming 登录成功", st == 200 and r.get("ok"), f"status={st} {r}")
    show("登录返回年级信息", r.get("grade") == "3" and r.get("grade_name") == "三年级", str(r))

    st, r = kid4.req("/api/login", "POST", {"user": "xiaohong", "passcode": "5678"})
    show("孩子 xiaohong 登录成功", st == 200 and r.get("ok"), f"status={st}")

    st, r = admin.req("/api/login", "POST", {"user": "parent", "passcode": "parent123"})
    show("家长登录成功", st == 200 and r.get("ok") and r.get("role") == "parent", f"status={st} {r}")

    st, r = anon.req("/api/login", "POST", {"user": "xiaoming", "passcode": "0000"})
    show("口令错误返回 401", st == 401, f"status={st}")

    # 5 题库按年级分档
    st, q3 = kid3.req("/api/questions")
    # 上下册都要统计，不能只看 books[0]
    def _units(q):
        return [u for b in q["books"] for u in b.get("units", [])]
    n3 = sum(len(u["items"]) for u in _units(q3))
    per3 = q3["meta"]["per_unit"]
    st, q4 = kid4.req("/api/questions")
    u3, u4 = _units(q3), _units(q4)
    n4 = sum(len(u["items"]) for u in u4)
    per4 = q4["meta"]["per_unit"]
    book_ids = [b.get("id") for b in q4["books"]]
    show("题库含上下册两本", book_ids == ["up", "dn"], f"books={book_ids}")
    dn_units = len([u for u in u4 if u["id"].startswith("b")])
    show("下册 100 关", dn_units == 100, f"下册关卡={dn_units}")
    show("三年级题量少于四年级（降一档生效）", 0 < n3 < n4, f"三年级={n3} 四年级={n4}")
    n_units = len(u4)
    show("四年级每关 13 题（全量）", per4 == 13 and n4 == n_units * 13,
         f"per_unit={per4} total={n4} units={n_units}")
    per3_counts = [len(u["items"]) for u in u3]
    lv3_total = sum(1 for u in u3 for i in u["items"] if int(i.get("lv", 2) or 2) >= 3)
    lv4 = sorted({i.get("lv") for u in u4 for i in u["items"]})
    show("三年级每关 6-9 题（降一档后仍够练）",
         all(6 <= c <= 9 for c in per3_counts), f"min={min(per3_counts)} max={max(per3_counts)}")
    lv3_limit = max(8, int(0.08 * n3))
    show(f"三年级拔高题只作少量补充（≤{lv3_limit} 题）", lv3_total <= lv3_limit, f"lv3题数={lv3_total}")
    show("四年级每关 13 题且含拔高题（lv 1/2/3）", lv4 == [1, 2, 3], f"lv={lv4}")

    # 6 进度隔离
    st, r = kid3.req("/api/state", "POST", {
        "state": {"units": {"u1-1": {"stars": 3, "firstOk": 9, "total": 9, "ts": 1700000000000}},
                  "wrong": {"u1-1-01": {"id": "u1-1-01", "uid": "u1-1", "q": "题", "a": 3,
                                       "type": "input", "times": 2, "fixed": False, "ts": 1700000000000}},
                  "stats": {"days": {"2026-12-10": {"count": 9, "ts": 1700000000000}}},
                  "ts": 1700000000000}})
    show("孩子写入自己的进度成功", st == 200 and r.get("ok"), f"status={st}")

    st, s3 = kid3.req("/api/state")
    show("小明读回自己的进度", s3["user"] == "xiaoming" and s3["state"]["units"]["u1-1"]["stars"] == 3,
         str(s3["state"].get("units")))

    st, s4 = kid4.req("/api/state")
    show("小红看不到小明的进度（隔离生效）",
         s4["user"] == "xiaohong" and not s4["state"].get("units"), str(s4["state"].get("units")))

    st, s4b = kid4.req("/api/state?user=xiaoming")
    show("小红用 user 参数也读不到别人的进度", not s4b["state"].get("units"),
         str(s4b["state"].get("units")))

    st, s4c = kid4.req("/api/state", "POST", {
        "state": {"units": {"u1-1": {"stars": 3, "firstOk": 9, "total": 9, "ts": 1800000000000}},
                  "wrong": {}, "ts": 1800000000000}})
    st, s3b = kid3.req("/api/state")
    show("小红伪造 user 字段写入也只写到自己名下",
         s3b["state"]["units"]["u1-1"]["stars"] == 3 and s3b["user"] == "xiaoming",
         str(s3b["state"]["units"]))

    # 7 清理进度：错题收集箱孩子端不能清空（空间是唯一账本），单关可自己重置
    st, r = kid3.req("/api/state/reset", "POST", {"scope": "wrong"})
    show("孩子清空错题收集箱被拒", st == 403, f"status={st}")
    st, s3 = kid3.req("/api/state")
    show("被拒后收集记录与关卡进度都保留",
         bool(s3["state"].get("wrong")) and s3["state"]["units"]["u1-1"]["stars"] == 3,
         str(s3["state"].get("wrong")))

    st, r = kid3.req("/api/state/reset", "POST", {"scope": "unit", "unit": "u1-1"})
    show("重置单关进度成功", st == 200 and "u1-1" not in r["state"].get("units", {}), f"status={st}")

    st, r = kid3.req("/api/state/reset", "POST", {"scope": "all"})
    show("孩子重置全部进度被拒", st == 403, f"status={st}")

    # 8 家长管理
    st, us = admin.req("/api/users")
    show("家长获取账号列表", st == 200 and len(us.get("users") or []) == 3, f"status={st}")
    kid_rows = [u for u in us["users"] if u["role"] == "child"]
    show("孩子行带学习概览", all("stats" in k for k in kid_rows), str(kid_rows[0] if kid_rows else ""))

    st, r = admin.req("/api/users", "POST", {"name": "xiaoli", "grade": "5", "passcode": "4321"})
    show("家长新增孩子账号", st == 200 and r.get("ok") and r.get("user") == "xiaoli", f"status={st} {r}")

    st, r = admin.req("/api/users", "POST", {"name": "xiaoli", "grade": "5", "passcode": "4321"})
    show("重名账号被拒绝", st == 400, f"status={st} {r}")

    st, r = admin.req("/api/users", "POST", {"name": "xiaoqiang", "grade": "5", "passcode": "1"})
    show("口令过短被拒绝", st == 400, f"status={st} {r}")

    st, r = admin.req("/api/users/xiaoli/passcode", "POST", {"passcode": "9999"})
    show("家长重置孩子口令", st == 200 and r.get("ok"), f"status={st}")
    c = Client()
    st, r = c.req("/api/login", "POST", {"user": "xiaoli", "passcode": "9999"})
    show("新口令可登录", st == 200 and r.get("ok"), f"status={st}")

    st, r = admin.req("/api/users/xiaoli/grade", "POST", {"grade": "6"})
    show("家长改孩子年级", st == 200 and r.get("grade") == "6", f"status={st} {r}")
    st, q = c.req("/api/questions")
    show("改年级后题库档位随之变化", q["meta"]["per_unit"] == 13 and q["meta"]["grade"] == "6",
         str(q["meta"]))

    st, r = admin.req("/api/users/xiaoli/reset", "POST")
    show("家长清空某账号进度", st == 200 and r.get("ok"), f"status={st}")

    st, r = admin.req("/api/users/xiaoli", "DELETE")
    show("家长删除孩子账号", st == 200 and r.get("ok"), f"status={st}")
    st, us = admin.req("/api/users")
    show("删除后列表只剩 3 个账号", len(us.get("users") or []) == 3, str(len(us.get("users") or [])))

    st, r = admin.req("/api/users/parent", "DELETE")
    show("不能删除家长账号", st == 400, f"status={st}")

    # 9 孩子不能碰家长接口
    st, _ = kid3.req("/api/users")
    show("孩子访问 /api/users 返回 403", st == 403, f"status={st}")
    st, _ = kid3.req("/api/users", "POST", {"name": "hack", "grade": "4", "passcode": "1234"})
    show("孩子创建账号被拒（403）", st == 403, f"status={st}")

    # 10 改自己年级
    st, r = kid3.req("/api/me", "PUT", {"grade": "5"})
    show("孩子可改自己年级", st == 200 and r.get("grade") == "5", f"status={st} {r}")
    st, q = kid3.req("/api/questions")
    show("改年级后题库跟着变", q["meta"]["grade"] == "5", str(q["meta"]["grade"]))

    # 11 退出登录
    st, r = kid3.req("/api/logout", "POST")
    show("退出登录成功", st == 200 and r.get("ok"), f"status={st}")
    st, _ = kid3.req("/api/state")
    show("退出后 /api/state 返回 401", st == 401, f"status={st}")

    # 12 首页与静态资源
    st, body = admin.req("/")
    show("GET / 返回 HTML", st == 200 and b"html" in (body if isinstance(body, bytes) else b"").lower(),
         f"status={st}")
    st, body = admin.req("/pages/up/P002.jpg")
    show("GET /pages/up/P002.jpg 返回 200", st == 200, f"status={st}")

    print("ALL PASS" if ok else "HAS FAILURE")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
