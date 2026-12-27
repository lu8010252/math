# -*- coding: utf-8 -*-
"""
苏教版四年级数学学习 App · 后端（多用户版）
FastAPI + Python 内置 sqlite3，零前端构建工具。

账号体系
--------
· 家长账号 role=parent（user 固定为 "parent"），口令来自环境变量 APP_PASSCODE，
  或首次初始化时在网页上设置。
· 孩子账号 role=child，每个账号带年级（3/4/5/6），进度与错题本各自独立。
· 会话用服务端 sessions 表 + HttpOnly Cookie，不接受请求体里的 user 参数，
  杜绝越权读写他人进度。

接口
----
  GET  /                 -> web/index.html
  GET  /pages/*          -> 课本页图（静态）
  GET  /api/bootstrap    -> 是否已初始化、账号列表（登录页用）
  POST /api/init         -> 首次初始化：家长口令 + 孩子账号
  POST /api/login        -> 登录（家长 / 孩子）
  POST /api/logout       -> 退出登录
  GET  /api/me           -> 当前登录用户
  PUT  /api/me           -> 改自己的年级（会清空关卡进度）
  GET  /api/users        -> 家长：账号列表 + 各账号学习概览
  POST /api/users        -> 家长：新增孩子账号
  DELETE /api/users/{u}  -> 家长：删除孩子账号
  POST /api/users/{u}/passcode -> 家长：重置孩子口令
  POST /api/users/{u}/grade     -> 家长：改孩子年级
  POST /api/users/{u}/reset     -> 家长：清空某账号进度
  GET  /api/questions    -> 题库（按当前用户年级分档取题）
  GET  /api/state        -> 读取当前用户进度 / 星级 / 错题本
  POST /api/state        -> 合并写入（多设备实时同步）
  POST /api/state/reset  -> 清理进度（unit 本人可清；all / wrong 仅家长）
  POST /api/wrong-events -> 孩子端上报答错/复练事件（eventId 幂等去重）
  GET  /api/ext/wrong-events?since=<游标>
                         -> 家长导出错题事件 + 各孩子错题快照（家长 session
                            或 MATH_EXT_TOKEN 的 X-Ext-Token 头）
  GET  /api/health       -> 健康检查
"""
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta
from contextlib import contextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

BASE = Path(__file__).resolve().parent
WEB_DIR = BASE / "web"
PAGES_DIR = BASE / "pages"
LABS_DIR = BASE / "labs"          # 见理互动实验（单文件 HTML，挂在错题本里）
QUESTIONS_DIR = BASE / "questions"
DATA_DIR = Path(os.environ.get("APP_DATA_DIR", str(BASE / "data")))
DB_PATH = DATA_DIR / "math.db"

PARENT_USER = "parent"
SESSION_COOKIE = "sma_session"
SESSION_TTL = 60 * 60 * 24 * 30          # 30 天
PBKDF2_ROUNDS = 120000
GRADES = ("3", "4", "5", "6")
GRADE_NAMES = {"3": "三年级", "4": "四年级", "5": "五年级", "6": "六年级"}
# 预设头像：每个账号可自选，家长也能在家长中心替孩子改
CHILD_AVATARS = ("🐯", "🐰", "🐼", "🦊", "🐨", "🐹", "🐻", "🐮", "🐸", "🐧", "🐵", "🦉")

# 预设主题：薄荷绿 / 天空蓝 / 暖阳橙 / 葡萄紫 / 樱花粉
THEMES = {
    "mint": {
        "name": "薄荷绿", "brand": "#1fb29a", "dark": "#149a83", "light": "#e0f5f0",
        "grad": "linear-gradient(135deg,#20b79d,#42d3b6)",
    },
    "sky": {
        "name": "天空蓝", "brand": "#2f7fd4", "dark": "#1f66ae", "light": "#e3effb",
        "grad": "linear-gradient(135deg,#2f86d8,#63b4ef)",
    },
    "sunset": {
        "name": "暖阳橙", "brand": "#e8804a", "dark": "#c86634", "light": "#fdeee4",
        "grad": "linear-gradient(135deg,#e8804a,#f4ab6b)",
    },
    "grape": {
        "name": "葡萄紫", "brand": "#7b5cd6", "dark": "#6144b8", "light": "#eee9fb",
        "grad": "linear-gradient(135deg,#7b5cd6,#a98af0)",
    },
    "rose": {
        "name": "樱花粉", "brand": "#e0577f", "dark": "#bf4368", "light": "#fde8ef",
        "grad": "linear-gradient(135deg,#e0577f,#f08cad)",
    },
}
DEFAULT_THEME = "mint"

ENV_PASSCODE = os.environ.get("APP_PASSCODE", "").strip()

app = FastAPI(title="苏教版四年级数学学习 App", version="unit01-v3-multiuser")

# 登录失败限流（进程内即可，重启清零）
_fail_state = {}


# ------------------------------------------------------------------ 工具
def hash_pw(pw, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", pw.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ROUNDS
    ).hex()


def new_salt():
    return secrets.token_hex(16)


def norm_user(u):
    """账号名规范化：只保留字母数字下划线连字符与中文，限长 16。"""
    u = str(u or "").strip()
    u = "".join(ch for ch in u if ch.isalnum() or ch in "_-").lower()
    return u[:16]


def grade_of(g):
    g = str(g or "4").strip()
    return g if g in GRADES else "4"


def theme_of(t):
    t = str(t or "").strip()
    return t if t in THEMES else DEFAULT_THEME


def avatar_of(a):
    a = str(a or "").strip()
    return a if a in CHILD_AVATARS else CHILD_AVATARS[0]


def grade_plan(grade):
    """按年级给出（每关题量, 取题方式）。

    三年级用四上教材属于提前学，题干与步骤要降一档：只出基础与中等题，
    基础题不足 6 题的关卡才用最轻的拔高题补齐，避免一关只剩三四道；
    四年级全量 13 题，由易到难；五、六年级全量但先做拔高题。
    """
    grade = grade_of(grade)
    if grade == "3":
        return 9, "easy"
    if grade in ("5", "6"):
        return 13, "hard"
    return 13, "full"


def select_items(items, mode):
    """按难度档位挑选并排序本关题目（保持题库原始顺序做稳定分组）。"""
    lv1, lv2, lv3 = [], [], []
    for it in items:
        lv = int(it.get("lv", 2) or 2)
        if lv <= 1:
            lv1.append(it)
        elif lv == 2:
            lv2.append(it)
        else:
            lv3.append(it)
    if mode == "hard":
        return lv3 + lv2 + lv1
    if mode == "full":
        return lv1 + lv2 + lv3
    sel = lv1 + lv2
    if len(sel) < 6:
        # 基础题太少的关卡，用最轻的拔高题补到 6 题，保证一关不至于只有几道
        sel = sel + lv3[:6 - len(sel)]
    return sel


# ------------------------------------------------------------------ 数据库
@contextmanager
def db():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS state ("
            " user TEXT PRIMARY KEY, payload TEXT NOT NULL, updated_at REAL NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS users ("
            " user TEXT PRIMARY KEY, name TEXT NOT NULL, grade TEXT NOT NULL,"
            " role TEXT NOT NULL, pw_hash TEXT NOT NULL, salt TEXT NOT NULL,"
            " avatar TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL,"
            " last_login REAL NOT NULL DEFAULT 0)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS sessions ("
            " token TEXT PRIMARY KEY, user TEXT NOT NULL, created_at REAL NOT NULL,"
            " expires_at REAL NOT NULL)"
        )
        conn.execute(
            "CREATE TABLE IF NOT EXISTS kv ("
            " k TEXT PRIMARY KEY, v TEXT NOT NULL, updated_at REAL NOT NULL)"
        )
        # 错题事件队列落表：站内间隔复练，答错/复练事件由家长 Muse
        # 按游标拉去心语错题本空间同步。event_id 唯一，重复上报不重复记。
        conn.execute(
            "CREATE TABLE IF NOT EXISTS wrong_events ("
            " id INTEGER PRIMARY KEY AUTOINCREMENT, event_id TEXT NOT NULL UNIQUE,"
            " user TEXT NOT NULL, payload TEXT NOT NULL, created_at REAL NOT NULL)"
        )
        # 旧库升级：补上主题列
        cols = {r[1] for r in conn.execute("PRAGMA table_info(users)").fetchall()}
        if "theme" not in cols:
            conn.execute(
                "ALTER TABLE users ADD COLUMN theme TEXT NOT NULL DEFAULT 'mint'"
            )
        conn.commit()
        yield conn
    finally:
        conn.close()


# ------------------------------------------------------------------ 键值表
def kv_get(key, default=None):
    """读 kv 表里的一个 JSON 值。"""
    with db() as conn:
        row = conn.execute("SELECT v FROM kv WHERE k = ?", (key,)).fetchone()
    if not row:
        return default
    try:
        return json.loads(row[0])
    except Exception:
        return default


def kv_set(key, value):
    """写 kv 表里的一个 JSON 值。"""
    with db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO kv (k, v, updated_at) VALUES (?, ?, ?)",
            (key, json.dumps(value, ensure_ascii=False), time.time()),
        )
        conn.commit()


def empty_state():
    return {"units": {}, "wrong": {}, "wrongEvents": [], "wrongResetAt": 0,
            "stats": {"days": {}}, "ts": 0}


def clean_wrong_record(rec):
    """旧版 fixed/helped 是当场订正标记，不认清账含义：转 legacy* 保留。
    无排期字段的存量记录补默认排期（未攻克、按最近答错次日到期），
    与前端 cleanWrongRec 同口径；_show 不再同步。"""
    if not isinstance(rec, dict):
        return rec
    if rec.pop("fixed", None):
        rec["legacyFixed"] = True
    if rec.pop("helped", None):
        rec["legacyHelped"] = True
    rec.pop("_show", None)
    if not isinstance(rec.get("reviews"), list):
        rec["reviews"] = []
    rec["reviews"] = rec["reviews"][-20:]
    if not isinstance(rec.get("consecutivePasses"), int):
        rec["consecutivePasses"] = 0
    if not isinstance(rec.get("mastered"), bool):
        rec["mastered"] = False
    if not rec.get("lastReviewAt"):
        rec["lastReviewAt"] = 0
    if rec["mastered"]:
        rec["nextReviewDate"] = None
    elif not rec.get("nextReviewDate"):
        base_ms = float(rec.get("lastWrongAt") or rec.get("ts") or 0)
        base = (datetime.fromtimestamp(base_ms / 1000).astimezone()
                if base_ms else datetime.now().astimezone())
        rec["nextReviewDate"] = (base + timedelta(days=1)).strftime("%Y-%m-%d")
    return rec


def read_state(user):
    with db() as conn:
        row = conn.execute(
            "SELECT payload, updated_at FROM state WHERE user = ?", (user,)
        ).fetchone()
    if not row:
        return empty_state(), 0.0
    try:
        data = json.loads(row[0])
    except Exception:
        data = empty_state()
    if not isinstance(data, dict):
        data = empty_state()
    data.setdefault("units", {})
    data.setdefault("wrong", {})
    data.setdefault("wrongEvents", [])
    data.setdefault("wrongResetAt", 0)
    data.setdefault("stats", {"days": {}})
    data.setdefault("ts", 0)
    if isinstance(data.get("wrong"), dict):
        for rec in data["wrong"].values():
            clean_wrong_record(rec)
    return data, row[1]


def merge_state(old, new):
    """多设备合并：按条目的 ts 后写覆盖，星级与错误次数取较大值。"""
    out = empty_state()
    for key in set(old.get("units", {})) | set(new.get("units", {})):
        o = old.get("units", {}).get(key, {}) or {}
        n = new.get("units", {}).get(key, {}) or {}
        pick = n if float(n.get("ts", 0)) >= float(o.get("ts", 0)) else o
        merged = dict(pick)
        merged["stars"] = max(int(o.get("stars", 0) or 0), int(n.get("stars", 0) or 0))
        merged["firstOk"] = max(int(o.get("firstOk", 0) or 0), int(n.get("firstOk", 0) or 0))
        merged["total"] = max(int(o.get("total", 0) or 0), int(n.get("total", 0) or 0))
        out["units"][key] = merged

    # 家长重置错题的墓碑：重置时刻之前的旧记录/旧事件不许再合并回来，
    # 否则另一台设备推一次旧状态，清空就白清了。
    reset_at = max(float(old.get("wrongResetAt", 0) or 0),
                   float(new.get("wrongResetAt", 0) or 0))
    out["wrongResetAt"] = reset_at
    for key in set(old.get("wrong", {})) | set(new.get("wrong", {})):
        o = clean_wrong_record(dict(old.get("wrong", {}).get(key, {}) or {}))
        n = clean_wrong_record(dict(new.get("wrong", {}).get(key, {}) or {}))
        pick = n if float(n.get("ts", 0) or 0) >= float(o.get("ts", 0) or 0) else o
        if float(pick.get("ts", 0) or 0) <= reset_at and reset_at:
            continue
        merged = dict(pick)
        merged["times"] = max(int(o.get("times", 0) or 0), int(n.get("times", 0) or 0))
        firsts = [float(x.get("firstWrongAt", 0) or 0) for x in (o, n)]
        firsts = [x for x in firsts if x]
        if firsts:
            merged["firstWrongAt"] = min(firsts)
        lasts = [float(x.get("lastWrongAt", 0) or 0) for x in (o, n)]
        if any(lasts):
            merged["lastWrongAt"] = max(lasts)
        # 排期字段以 ts 较新记录为准（pick 已带）；reviews 简史合并去重
        seen_rev, reviews = set(), []
        for r in list(o.get("reviews") or []) + list(n.get("reviews") or []):
            if not isinstance(r, dict):
                continue
            rk = "|".join(str(r.get(k) or "") for k in
                          ("ts", "date", "result", "hintLevel", "variantQid"))
            if rk in seen_rev:
                continue
            seen_rev.add(rk)
            reviews.append(r)
        reviews.sort(key=lambda r: (float(r.get("ts") or 0), str(r.get("date") or "")))
        merged["reviews"] = reviews[-20:]
        merged["lastReviewAt"] = max(float(o.get("lastReviewAt") or 0),
                                      float(n.get("lastReviewAt") or 0))
        merged["hintUsed"] = bool(o.get("hintUsed") or n.get("hintUsed"))
        merged["revealed"] = bool(o.get("revealed") or n.get("revealed"))
        if o.get("legacyFixed") or n.get("legacyFixed"):
            merged["legacyFixed"] = True
        if o.get("legacyHelped") or n.get("legacyHelped"):
            merged["legacyHelped"] = True
        out["wrong"][key] = merged

    # 待上报错题事件队列：按 eventId 去重合并，离线设备回来不丢也不重复。
    seen_events = set()
    for ev in list(old.get("wrongEvents") or []) + list(new.get("wrongEvents") or []):
        if not isinstance(ev, dict):
            continue
        eid = str(ev.get("eventId") or "")
        if not eid or eid in seen_events:
            continue
        if reset_at and float(ev.get("ts", 0) or 0) <= reset_at:
            continue
        seen_events.add(eid)
        out["wrongEvents"].append(ev)

    # 每日做题量：按日期取较大值，多设备合并不会互相覆盖
    od = (old.get("stats") or {}).get("days") or {}
    nd = (new.get("stats") or {}).get("days") or {}
    days = {}
    for day in set(od) | set(nd):
        o = od.get(day) or {}
        n = nd.get(day) or {}
        pick = n if float(n.get("ts", 0) or 0) >= float(o.get("ts", 0) or 0) else o
        days[day] = {
            "count": max(int(o.get("count", 0) or 0), int(n.get("count", 0) or 0)),
            "ts": max(float(o.get("ts", 0) or 0), float(n.get("ts", 0) or 0)),
        }
    out["stats"] = {"days": days}

    out["ts"] = max(float(old.get("ts", 0) or 0), float(new.get("ts", 0) or 0))
    return out


def write_state(user, state):
    ts = time.time()
    with db() as conn:
        conn.execute(
            "INSERT INTO state (user, payload, updated_at) VALUES (?, ?, ?) "
            "ON CONFLICT(user) DO UPDATE SET payload=excluded.payload, "
            "updated_at=excluded.updated_at",
            (user, json.dumps(state, ensure_ascii=False), ts),
        )
        conn.commit()
    return ts


# ------------------------------------------------------------------ 全库题目索引
# 错题本里存的是"当时那道题"的完整副本（题干 / 答案键 / 解析）。
# 题库一更新，这份副本就变成孤儿记录，答案键甚至可能是错的
# （历史上 135 ÷ 40 = 3 那道判断题，副本里存的答案键是"正确"）。
# 所以错题记录的信任源只能是现行题库：服务端按 id 找回现行题目并覆盖副本。
#
# 还要多认一层：题库是固定种子生成的，生成器一改，整批题目的内容会在 id 之间搬家
# （id 没变、题面换了位）。所以除了按 id 找，还要按题干找：
# 同一道题挪了位置，就把错题记录指到它的新位置，孩子的错题记录才留得住。
_QINDEX_CACHE = {"stamp": None, "items": {}, "texts": {}}


def _qkey(q):
    """题干归一化：去掉空白后作为匹配键。"""
    return re.sub(r"\s+", "", str(q or ""))


def _questions_stamp():
    """题库文件指纹（文件名 + 修改时间 + 大小），用来判断索引缓存是否过期。"""
    parts = []
    if QUESTIONS_DIR.is_dir():
        for f in sorted(QUESTIONS_DIR.glob("*.json")):
            try:
                st = f.stat()
                parts.append((f.name, st.st_mtime_ns, st.st_size))
            except OSError:
                parts.append((f.name, 0, 0))
    return tuple(parts)


def all_question_index():
    """全库题目索引。

    返回 (items, texts)：
      items: id -> 现行题目
      texts: 题干匹配键 -> 现行题目（同一道题换了位置时靠它找回）

    不按年级分档、不按难度筛选，覆盖 questions/ 下所有题目的当前版本。
    用于把错题本里的历史副本按现行题库归一化。
    """
    stamp = _questions_stamp()
    if _QINDEX_CACHE["stamp"] == stamp:
        return _QINDEX_CACHE["items"], _QINDEX_CACHE["texts"]
    idx = {}
    texts = {}
    labs = lab_index()
    if QUESTIONS_DIR.is_dir():
        for f in sorted(QUESTIONS_DIR.glob("*.json")):
            try:
                with open(f, encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:
                continue
            for b in data.get("books", []):
                for u in b.get("units", []):
                    for it in u.get("items", []):
                        iid = it.get("id")
                        if not iid or iid in idx:
                            continue
                        rec = {
                            "id": iid,
                            "q": it.get("q"),
                            "a": it.get("a"),
                            "type": it.get("type"),
                            "opts": it.get("opts"),
                            "sol": it.get("sol"),
                            "kp": it.get("kp"),
                            "lab": match_lab(labs, it.get("q")),
                            "lv": it.get("lv"),
                            "uid": u.get("id"),
                            "unitName": u.get("name"),
                        }
                        idx[iid] = rec
                        k = _qkey(rec["q"])
                        if k and k not in texts:
                            texts[k] = rec
    _QINDEX_CACHE["stamp"] = stamp
    _QINDEX_CACHE["items"] = idx
    _QINDEX_CACHE["texts"] = texts
    return idx, texts


def normalize_wrong(state):
    """按现行题库归一化错题记录。

    · 同一道题还在题库里（id 对得上，或按题干能找回）：
      用现行题目覆盖副本（题干 / 答案键 / 选项 / 解析 / 知识点），
      并在 rec["live"] 里记下它在题库中的当前位置；
      题干或答案与旧副本不一致时标记 updated=True，前端提示"题目已更新"。
    · 这道题已经不在题库里了：标记 gone=True，前端不再显示旧答案，
      也不允许重做 —— 旧副本的答案键不可信，留着只会把孩子再错一次。

    记录本身的键（id）不动，避免多端合并时多出一条记录；位置变化记在 live 里。

    返回 True 表示记录发生了变化（调用方据此决定要不要落库）。
    """
    wrong = (state or {}).get("wrong") or {}
    if not wrong:
        return False
    items, texts = all_question_index()
    labs = lab_index()
    changed = False
    for key, rec in wrong.items():
        if not isinstance(rec, dict):
            continue
        qkey = _qkey(rec.get("q"))
        cur = items.get(rec.get("id") or key)
        live = None
        moved = False
        if cur and _qkey(cur.get("q")) == qkey:
            live = cur                       # 同一道题还在原来的位置
        elif qkey and qkey in texts:
            live = texts[qkey]               # 同一道题挪了位置
            moved = True
        if live is None:
            # 这道题在题库里找不到了：只留题面备查，答案键不再采用。
            # 但仍按题干找实验：题没了，动手练这个机制的路子不能断。
            lab = match_lab(labs, rec.get("q"))
            if rec.get("lab") != lab:
                rec["lab"] = lab
                changed = True
            if not rec.get("gone"):
                rec["gone"] = True
                changed = True
            if rec.pop("live", None) is not None:
                changed = True
            continue
        diff = (
            str(rec.get("q") or "") != str(live.get("q") or "")
            or json.dumps(rec.get("a"), ensure_ascii=False) != json.dumps(live.get("a"), ensure_ascii=False)
            or str(rec.get("sol") or "") != str(live.get("sol") or "")
            or json.dumps(rec.get("opts"), ensure_ascii=False) != json.dumps(live.get("opts"), ensure_ascii=False)
            or str(rec.get("type") or "") != str(live.get("type") or "")
        )
        for field in ("q", "a", "type", "opts", "sol", "lab"):
            val = live.get(field)
            if rec.get(field) != val:
                rec[field] = val
                changed = True
        if live.get("kp") is not None and rec.get("kp") != live.get("kp"):
            rec["kp"] = live.get("kp")
            changed = True
        if rec.get("live") != live.get("id"):
            rec["live"] = live.get("id")
            changed = True
        if rec.get("gone"):
            rec["gone"] = False
            changed = True
        # updated 标记一旦置上就保留，避免"改好了但徽章立刻消失"
        if diff or moved:
            if not rec.get("updated"):
                changed = True
            rec["updated"] = True
        if rec.get("uid") != live.get("uid"):
            rec["uid"] = live.get("uid")
            changed = True
    return changed


# ------------------------------------------------------------------ 题库
def load_questions(grade="4"):
    books = []
    kp_names = {}
    total = 0
    limit, mode = grade_plan(grade)
    if QUESTIONS_DIR.is_dir():
        for f in sorted(QUESTIONS_DIR.glob("*.json")):
            try:
                with open(f, encoding="utf-8") as fh:
                    data = json.load(fh)
            except Exception:
                continue
            for b in data.get("books", []):
                target = next((x for x in books if x.get("id") == b.get("id")), None)
                if target is None:
                    target = {"id": b.get("id"), "name": b.get("name"), "units": []}
                    books.append(target)
                have = {u.get("id") for u in target["units"]}
                for u in b.get("units", []):
                    if u.get("id") in have:
                        continue
                    # 按年级分档出题：难度分层后取本档题目
                    items = select_items(list(u.get("items", [])), mode)[:limit]
                    target["units"].append({
                        "id": u.get("id"), "name": u.get("name"),
                        "chapter": u.get("chapter"), "chapter_pages": u.get("chapter_pages"),
                        "pages": u.get("pages"), "points": u.get("points"),
                        "kp_names": u.get("kp_names"), "items": items,
                    })
                    total += len(items)
            kp_names.update(data.get("kp_names", {}) or {})
    # 书的顺序固定：上册在前、下册在后（与 questions/ 文件名排序无关）
    BOOK_ORDER = {"up": 0, "dn": 1}
    books.sort(key=lambda b: (BOOK_ORDER.get(b.get("id"), 9), str(b.get("id"))))
    parts = []
    for b in books:
        chs = []
        for u in b.get("units", []):
            c = (u.get("chapter") or "").strip()
            if c and c not in chs:
                chs.append(c)
        if chs:
            parts.append(((b.get("name") or "").strip(), chs))
    title = "苏教版四年级数学"
    if parts:
        title += " · " + "；".join(lbl + "（" + "、".join(chs) + "）" for lbl, chs in parts)
    book_ids = [str(b.get("id") or "") for b in books]
    names = {"up": "四年级上册", "dn": "四年级下册"}
    book_label = "、".join(names.get(b, b) for b in book_ids) or "四年级上册"
    ver = "+".join(book_ids) if book_ids else "up"
    return {
        "meta": {
            "title": title,
            "textbook": "苏教版 义务教育教科书 数学 %s（2022 年版课程标准修订）" % book_label,
            "version": ver + "-v5-multiuser",
            "total_items": total,
            "grade": grade_of(grade),
            "grade_name": GRADE_NAMES[grade_of(grade)],
            "per_unit": limit,
            "labs": available_labs(),
        },
        "books": books,
        "kp_names": kp_names,
    }


_LAB_CACHE = {"stamp": None, "labs": {}}


def _labs_stamp():
    parts = []
    if LABS_DIR.is_dir():
        for f in sorted(LABS_DIR.glob("*.html")):
            try:
                st = f.stat()
                parts.append((f.name, st.st_mtime_ns, st.st_size))
            except OSError:
                parts.append((f.name, 0, 0))
    return tuple(parts)


def _read_seeli_meta(path):
    """从成品课 HTML 里取出 seeli-meta JSON。"""
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return None
    m = re.search(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1).strip())
    except Exception:
        return None


def lab_index():
    """已发布的见理实验：id -> {id, title, covers, file}。

    每门实验在 meta 里用 covers 声明它覆盖哪些题（按题干片段匹配），
    所以题库换版、题目搬家之后，靠题干照样能把题目和实验对上；
    连已经从题库移除的旧题（错题本里的老副本）也能找到对应实验。
    """
    stamp = _labs_stamp()
    if _LAB_CACHE["stamp"] == stamp:
        return _LAB_CACHE["labs"]
    labs = {}
    if LABS_DIR.is_dir():
        for f in sorted(LABS_DIR.glob("*.html")):
            meta = _read_seeli_meta(f)
            if not meta or not meta.get("id"):
                continue
            labs[str(meta["id"])] = {
                "id": str(meta["id"]),
                "title": str(meta.get("title") or meta["id"]),
                "covers": [str(c) for c in (meta.get("covers") or []) if str(c).strip()],
                "file": f.name,
            }
    _LAB_CACHE["stamp"] = stamp
    _LAB_CACHE["labs"] = labs
    return labs


def match_lab(labs, q):
    """按题干片段找出这道题对应的见理实验 id。"""
    text = str(q or "")
    if not text:
        return None
    for lab in labs.values():
        for c in lab["covers"]:
            if c in text:
                return lab["id"]
    return None


def available_labs():
    """给前端的可用实验清单（前端只在实验确实存在时才显示按钮）。"""
    labs = lab_index()
    return [{"id": l["id"], "title": l["title"]} for _k, l in sorted(labs.items())]


def all_items():
    """全库题目（错题重做时按 id 找题用，不受年级分档限制）。"""
    out = []
    if not QUESTIONS_DIR.is_dir():
        return out
    for f in sorted(QUESTIONS_DIR.glob("*.json")):
        try:
            with open(f, encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception:
            continue
        for b in data.get("books", []):
            for u in b.get("units", []):
                for it in u.get("items", []):
                    out.append(it)
    return out


# ------------------------------------------------------------------ 会话
def token_of(request):
    return request.cookies.get(SESSION_COOKIE, "") or ""


def current_user(request):
    """返回当前登录用户行；未登录或过期返回 None。"""
    tok = token_of(request)
    if not tok:
        return None
    now = time.time()
    with db() as conn:
        row = conn.execute(
            "SELECT s.user, s.expires_at, u.name, u.grade, u.role, u.avatar, u.theme"
            " FROM sessions s LEFT JOIN users u ON u.user = s.user"
            " WHERE s.token = ?", (tok,)
        ).fetchone()
        if not row:
            return None
        if float(row[1]) < now:
            conn.execute("DELETE FROM sessions WHERE token = ?", (tok,))
            conn.commit()
            return None
    if not row[0]:
        return None
    return {
        "user": row[0], "name": row[2] or row[0], "grade": grade_of(row[3]),
        "role": row[4] or "child", "avatar": row[5] or "",
        "theme": theme_of(row[6]),
    }


def is_parent(user):
    return bool(user) and user.get("role") == "parent"


def parent_passcode():
    """家长口令：优先环境变量，否则取数据库里的。"""
    if ENV_PASSCODE:
        return ENV_PASSCODE
    with db() as conn:
        row = conn.execute(
            "SELECT pw_hash, salt FROM users WHERE user = ?", (PARENT_USER,)
        ).fetchone()
    if not row:
        return ""
    return row[0] + ":" + row[1]


def check_parent_passcode(code):
    """校验家长口令，返回 True/False。"""
    if not code:
        return False
    if ENV_PASSCODE:
        return hmac.compare_digest(str(code), ENV_PASSCODE)
    with db() as conn:
        row = conn.execute(
            "SELECT pw_hash, salt FROM users WHERE user = ?", (PARENT_USER,)
        ).fetchone()
    if not row:
        return False
    return hmac.compare_digest(hash_pw(str(code), row[1]), row[0])


def parent_hint():
    return "家长口令由环境变量 APP_PASSCODE 指定" if ENV_PASSCODE else "家长口令在首次初始化时设置"


def rate_limit(user):
    """登录失败限流：同一账号连续失败 5 次锁 60 秒。"""
    now = time.time()
    fails, until = _fail_state.get(user, (0, 0.0))
    if until > now:
        return False
    if until and until <= now:
        _fail_state[user] = (0, 0.0)
    return True


def note_fail(user):
    now = time.time()
    fails, until = _fail_state.get(user, (0, 0.0))
    fails += 1
    if fails >= 5:
        _fail_state[user] = (fails, now + 60)
    else:
        _fail_state[user] = (fails, 0.0)


def clear_fail(user):
    _fail_state.pop(user, None)


def new_session(user):
    tok = secrets.token_urlsafe(32)
    now = time.time()
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE expires_at < ?", (now,))
        conn.execute(
            "INSERT INTO sessions (token, user, created_at, expires_at) VALUES (?, ?, ?, ?)",
            (tok, user, now, now + SESSION_TTL),
        )
        conn.execute("UPDATE users SET last_login = ? WHERE user = ?", (now, user))
        conn.commit()
    return tok


def drop_session(request):
    tok = token_of(request)
    if not tok:
        return
    with db() as conn:
        conn.execute("DELETE FROM sessions WHERE token = ?", (tok,))
        conn.commit()


# ------------------------------------------------------------------ 账号
def list_users():
    with db() as conn:
        rows = conn.execute(
            "SELECT user, name, grade, role, avatar, created_at, last_login, theme FROM users"
            " ORDER BY role DESC, created_at ASC"
        ).fetchall()
    return [
        {
            "user": r[0], "name": r[1], "grade": grade_of(r[2]),
            "grade_name": GRADE_NAMES[grade_of(r[2])], "role": r[3],
            "avatar": r[4], "created_at": r[5], "last_login": r[6],
            "theme": theme_of(r[7]),
        }
        for r in rows
    ]


def create_user(name, grade, passcode, role="child", avatar="", theme=""):
    user = norm_user(name)
    if not user:
        return None, "账号名只能用字母、数字、下划线或短横线"
    if len(str(passcode or "")) < 4:
        return None, "口令至少 4 位"
    salt = new_salt()
    if not avatar:
        if role == "child":
            with db() as conn:
                used = {r[0] for r in conn.execute("SELECT avatar FROM users").fetchall()}
            avatar = next((a for a in CHILD_AVATARS if a not in used), CHILD_AVATARS[0])
        else:
            avatar = ""
    theme = theme_of(theme)
    now = time.time()
    with db() as conn:
        if conn.execute("SELECT 1 FROM users WHERE user = ?", (user,)).fetchone():
            return None, "账号 " + user + " 已存在"
        conn.execute(
            "INSERT INTO users (user, name, grade, role, pw_hash, salt, avatar,"
            " theme, created_at, last_login) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0)",
            (user, str(name).strip()[:16], grade_of(grade), role,
             hash_pw(str(passcode), salt), salt, avatar, theme, now),
        )
        conn.commit()
    return user, None


def child_stats(user):
    state, updated = read_state(user)
    units = state.get("units", {})
    done = sum(1 for v in units.values() if int(v.get("firstOk", 0) or 0) > 0)
    stars = sum(int(v.get("stars", 0) or 0) for v in units.values())
    wrong = len(state.get("wrong", {}))
    return {
        "units_done": done, "units_total": len(units), "stars": stars,
        "wrong": wrong, "updated_at": updated,
    }


# ------------------------------------------------------------------ 初始化
@app.get("/api/bootstrap")
def api_bootstrap():
    users = list_users()
    return {
        "initialized": bool(users),
        "env_passcode": bool(ENV_PASSCODE),
        "parent_hint": parent_hint(),
        "themes": [{"id": k, "name": v["name"], "brand": v["brand"],
                    "dark": v["dark"], "light": v["light"], "grad": v["grad"]}
                   for k, v in THEMES.items()],
        "avatars": list(CHILD_AVATARS),
        "accounts": [
            {"user": u["user"], "name": u["name"], "grade": u["grade"],
             "grade_name": u["grade_name"], "role": u["role"], "avatar": u["avatar"],
             "theme": u["theme"]}
            for u in users
        ],
    }


@app.post("/api/init")
async def api_init(request: Request):
    if list_users():
        return JSONResponse({"ok": False, "error": "系统已初始化"}, status_code=400)
    try:
        body = await request.json()
    except Exception:
        body = {}
    parent_pw = str(body.get("parent_passcode") or "")
    if ENV_PASSCODE:
        if parent_pw and not hmac.compare_digest(parent_pw, ENV_PASSCODE):
            return JSONResponse({"ok": False, "error": "家长口令与 APP_PASSCODE 不一致"}, status_code=400)
        parent_pw = ENV_PASSCODE
    elif len(parent_pw) < 4:
        return JSONResponse({"ok": False, "error": "家长口令至少 4 位"}, status_code=400)

    salt = new_salt()
    now = time.time()
    with db() as conn:
        conn.execute(
            "INSERT INTO users (user, name, grade, role, pw_hash, salt, avatar,"
            " created_at, last_login) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)",
            (PARENT_USER, "家长", "4", "parent", hash_pw(parent_pw, salt), salt, "", now),
        )
        conn.commit()

    made = []
    for c in (body.get("children") or []):
        name = str(c.get("name") or "").strip()
        if not name:
            continue
        user, err = create_user(name, c.get("grade", "4"), c.get("passcode", "1234"))
        if user:
            made.append(user)
    return {"ok": True, "parent": PARENT_USER, "children": made}


# ------------------------------------------------------------------ 登录
@app.post("/api/login")
async def api_login(request: Request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    user = norm_user(body.get("user"))
    code = str(body.get("passcode") or "")
    if not user:
        return JSONResponse({"ok": False, "error": "请选择账号"}, status_code=400)
    if not rate_limit(user):
        return JSONResponse({"ok": False, "error": "失败次数过多，请 1 分钟后再试"}, status_code=429)

    with db() as conn:
        row = conn.execute(
            "SELECT name, grade, role, pw_hash, salt, avatar, theme FROM users WHERE user = ?",
            (user,)
        ).fetchone()
    if not row:
        note_fail(user)
        return JSONResponse({"ok": False, "error": "账号或口令不对"}, status_code=401)
    if not hmac.compare_digest(hash_pw(code, row[4]), row[3]):
        note_fail(user)
        return JSONResponse({"ok": False, "error": "账号或口令不对"}, status_code=401)

    clear_fail(user)
    tok = new_session(user)
    resp = JSONResponse({
        "ok": True,
        "user": user, "name": row[0], "grade": grade_of(row[1]),
        "grade_name": GRADE_NAMES[grade_of(row[1])], "role": row[2],
        "avatar": avatar_of(row[5]), "theme": theme_of(row[6]),
    })
    resp.set_cookie(
        SESSION_COOKIE, tok, httponly=True, samesite="lax",
        max_age=SESSION_TTL, path="/",
    )
    return resp


@app.post("/api/logout")
def api_logout(request: Request):
    drop_session(request)
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(SESSION_COOKIE, path="/")
    return resp


@app.get("/api/me")
def api_me(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    u["grade_name"] = GRADE_NAMES[u["grade"]]
    return u


@app.put("/api/me")
async def api_me_put(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    g = grade_of(body.get("grade"))
    if g == u["grade"]:
        return {"ok": True, "grade": g}
    with db() as conn:
        conn.execute("UPDATE users SET grade = ? WHERE user = ?", (g, u["user"]))
        conn.commit()
    # 年级变了，题目分档也变：关卡进度按新口径重算，清掉旧口径的星级
    state, _ = read_state(u["user"])
    state["units"] = {}
    state["ts"] = time.time()
    write_state(u["user"], state)
    return {"ok": True, "grade": g}


@app.put("/api/me/profile")
async def api_me_profile(request: Request):
    """改自己的头像与主题（不影响进度）。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    avatar = avatar_of(body.get("avatar")) if body.get("avatar") else u["avatar"]
    theme = theme_of(body.get("theme")) if body.get("theme") else u["theme"]
    with db() as conn:
        conn.execute(
            "UPDATE users SET avatar = ?, theme = ? WHERE user = ?",
            (avatar, theme, u["user"]),
        )
        conn.commit()
    return {"ok": True, "avatar": avatar, "theme": theme}


@app.put("/api/users/{user}/profile")
async def api_user_profile(user: str, request: Request):
    """家长替孩子改头像与主题。"""
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    try:
        body = await request.json()
    except Exception:
        body = {}
    with db() as conn:
        row = conn.execute(
            "SELECT avatar, theme FROM users WHERE user = ?", (user,)
        ).fetchone()
        if not row:
            return JSONResponse({"ok": False, "error": "账号不存在"}, status_code=404)
        avatar = avatar_of(body.get("avatar")) if body.get("avatar") else row[0]
        theme = theme_of(body.get("theme")) if body.get("theme") else row[1]
        conn.execute(
            "UPDATE users SET avatar = ?, theme = ? WHERE user = ?",
            (avatar, theme, user),
        )
        conn.commit()
    return {"ok": True, "avatar": avatar, "theme": theme}


# ------------------------------------------------------------------ 家长管理
def require_parent(request):
    u = current_user(request)
    if not is_parent(u):
        return None
    return u


@app.get("/api/users")
def api_users(request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    out = []
    for u in list_users():
        u["stats"] = child_stats(u["user"]) if u["role"] == "child" else {}
        out.append(u)
    return {"users": out}


@app.post("/api/users")
async def api_users_post(request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    try:
        body = await request.json()
    except Exception:
        body = {}
    user, err = create_user(
        body.get("name"), body.get("grade", "4"), body.get("passcode", "1234"), "child",
        body.get("avatar", ""), body.get("theme", "")
    )
    if not user:
        return JSONResponse({"ok": False, "error": err}, status_code=400)
    return {"ok": True, "user": user}


@app.delete("/api/users/{user}")
def api_users_del(user: str, request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    if user == PARENT_USER:
        return JSONResponse({"ok": False, "error": "不能删除家长账号"}, status_code=400)
    with db() as conn:
        conn.execute("DELETE FROM users WHERE user = ?", (user,))
        conn.execute("DELETE FROM state WHERE user = ?", (user,))
        conn.execute("DELETE FROM sessions WHERE user = ?", (user,))
        conn.execute("DELETE FROM wrong_events WHERE user = ?", (user,))
        conn.commit()
    return {"ok": True}


@app.post("/api/users/{user}/passcode")
async def api_user_passcode(user: str, request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    try:
        body = await request.json()
    except Exception:
        body = {}
    code = str(body.get("passcode") or "")
    if len(code) < 4:
        return JSONResponse({"ok": False, "error": "口令至少 4 位"}, status_code=400)
    salt = new_salt()
    with db() as conn:
        row = conn.execute("SELECT 1 FROM users WHERE user = ?", (user,)).fetchone()
        if not row:
            return JSONResponse({"ok": False, "error": "账号不存在"}, status_code=404)
        conn.execute(
            "UPDATE users SET pw_hash = ?, salt = ? WHERE user = ?",
            (hash_pw(code, salt), salt, user),
        )
        conn.execute("DELETE FROM sessions WHERE user = ?", (user,))
        conn.commit()
    return {"ok": True}


@app.post("/api/users/{user}/grade")
async def api_user_grade(user: str, request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    try:
        body = await request.json()
    except Exception:
        body = {}
    g = grade_of(body.get("grade"))
    with db() as conn:
        if not conn.execute("SELECT 1 FROM users WHERE user = ?", (user,)).fetchone():
            return JSONResponse({"ok": False, "error": "账号不存在"}, status_code=404)
        conn.execute("UPDATE users SET grade = ? WHERE user = ?", (g, user))
        conn.commit()
    state, _ = read_state(user)
    state["units"] = {}
    state["ts"] = time.time()
    write_state(user, state)
    return {"ok": True, "grade": g}


@app.post("/api/users/{user}/reset")
def api_user_reset(user: str, request: Request):
    if not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    if user == PARENT_USER:
        return JSONResponse({"ok": False, "error": "不能重置家长账号"}, status_code=400)
    state = empty_state()
    state["wrongResetAt"] = int(time.time() * 1000)
    state["ts"] = time.time()
    write_state(user, state)
    return {"ok": True}


# ------------------------------------------------------------------ 错题事件
def drop_known_events(user, state):
    """队列里已经落表的事件从状态里摘掉，免得合并时又被推回来反复上报。"""
    queue = state.get("wrongEvents") or []
    if not queue:
        return state
    with db() as conn:
        known = {r[0] for r in conn.execute(
            "SELECT event_id FROM wrong_events WHERE user = ?", (user,)).fetchall()}
    if known:
        state["wrongEvents"] = [e for e in queue
                                if str((e or {}).get("eventId") or "") not in known]
    return state


@app.post("/api/wrong-events")
async def api_wrong_events_post(request: Request):
    """孩子端上报答错/复练事件。站内按间隔排期复练，事件落表后由家长 Muse
    拉去心语错题本空间同步。eventId 幂等：离线重发、双设备同报都不重复。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    events = body.get("events") if isinstance(body, dict) else None
    if not isinstance(events, list):
        return JSONResponse({"ok": False, "error": "events 必须是数组"}, status_code=400)
    accepted = duplicates = 0
    with db() as conn:
        for ev in events[:200]:
            if not isinstance(ev, dict):
                continue
            eid = str(ev.get("eventId") or "")[:128]
            qid = str(ev.get("qid") or "")[:128]
            if not eid or not qid or ev.get("type") not in ("wrong", "review"):
                continue
            if ev.get("type") == "review":
                # 站内复练结果：同步回空间记 recordReview，字段严格校验
                if ev.get("result") not in ("pass", "fail"):
                    continue
                try:
                    hint_level = int(ev.get("hintLevel"))
                except (TypeError, ValueError):
                    continue
                if hint_level < 0 or hint_level > 3:
                    continue
                payload = {
                    "eventId": eid, "type": "review", "qid": qid,
                    "variantQid": str(ev.get("variantQid") or qid)[:128],
                    "isVariant": bool(ev.get("isVariant")),
                    "result": ev["result"], "hintLevel": hint_level,
                    "ts": float(ev.get("ts") or 0),
                }
            else:
                payload = {
                    "eventId": eid, "type": "wrong", "qid": qid,
                    "uid": str(ev.get("uid") or "")[:64],
                    "kp": str(ev.get("kp") or "")[:64],
                    "q": str(ev.get("q") or "")[:2000],
                    "wrongAnswer": str(ev.get("wrongAnswer") or "")[:500],
                    "hintUsed": bool(ev.get("hintUsed")),
                    "revealed": bool(ev.get("revealed")),
                    "ts": float(ev.get("ts") or 0),
                }
            cur = conn.execute(
                "INSERT OR IGNORE INTO wrong_events (event_id, user, payload, created_at)"
                " VALUES (?, ?, ?, ?)",
                (eid, u["user"], json.dumps(payload, ensure_ascii=False), time.time()),
            )
            if cur.rowcount:
                accepted += 1
            else:
                duplicates += 1
        conn.commit()
    return {"ok": True, "accepted": accepted, "duplicates": duplicates}


@app.get("/api/ext/wrong-events/meta")
def api_ext_wrong_events_meta(request: Request):
    """免费探测：只回答 since 游标之后有没有新错题事件，不带任何内容。

    供同步侧的本地脚本轮询，没新事件就不必唤醒同步任务。公开接口，
    因此只回一个布尔，不回数量、用户和时间。
    """
    try:
        since = int(request.query_params.get("since") or 0)
    except ValueError:
        since = 0
    with db() as conn:
        row = conn.execute(
            "SELECT 1 FROM wrong_events WHERE id > ? LIMIT 1", (since,)).fetchone()
    return {"ok": True, "hasNew": row is not None}


@app.get("/api/ext/wrong-events")
def api_ext_wrong_events(request: Request):
    """家长导出：since 游标之后的错题事件 + 各孩子当前收集快照。

    鉴权二选一：家长 session，或环境变量 MATH_EXT_TOKEN 对应的 X-Ext-Token 头
    （供 Muse 定时中转同步，免登录）。token 未设置时只认家长 session。
    快照供首次导入存量错题：含旧版 legacyFixed 标记，入不入账由家长 Muse 判断。
    """
    ext_token = os.environ.get("MATH_EXT_TOKEN", "").strip()
    header_token = request.headers.get("x-ext-token", "")
    token_ok = bool(ext_token) and hmac.compare_digest(header_token, ext_token)
    if not token_ok and not require_parent(request):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    try:
        since = int(request.query_params.get("since") or 0)
    except ValueError:
        since = 0
    try:
        limit = max(1, min(1000, int(request.query_params.get("limit") or 500)))
    except ValueError:
        limit = 500
    with db() as conn:
        rows = conn.execute(
            "SELECT id, user, payload FROM wrong_events WHERE id > ?"
            " ORDER BY id ASC LIMIT ?", (since, limit)).fetchall()
    events = []
    cursor = since
    for rid, user, payload in rows:
        try:
            ev = json.loads(payload)
        except Exception:
            ev = {}
        ev["cursor"] = rid
        ev["user"] = user
        events.append(ev)
        cursor = rid
    snapshot = {}
    for u in list_users():
        if u["role"] != "child":
            continue
        state, _ = read_state(u["user"])
        normalize_wrong(state)
        snapshot[u["user"]] = {
            "name": u["name"], "grade": u["grade"],
            "wrong": state.get("wrong") or {},
            "wrongResetAt": state.get("wrongResetAt") or 0,
        }
    return {"ok": True, "events": events, "nextCursor": cursor, "snapshot": snapshot}


# ------------------------------------------------------------------ 业务接口
@app.get("/api/questions")
def api_questions(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    return load_questions(u["grade"])


@app.get("/api/state")
def api_state(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    state, updated = read_state(u["user"])
    drop_known_events(u["user"], state)
    # 读出来就按现行题库校正错题副本（旧副本的答案键可能是错的），有变化就落库
    if normalize_wrong(state):
        updated = write_state(u["user"], state)
    return {"user": u["user"], "state": state, "updated_at": updated}


@app.post("/api/state")
async def api_state_post(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    incoming = body.get("state") or empty_state()
    old, _ = read_state(u["user"])
    merged = merge_state(old, incoming)
    drop_known_events(u["user"], merged)
    # 合并后再校正：客户端可能带着更旧的副本推回来，以现行题库为准
    normalize_wrong(merged)
    merged["ts"] = time.time()
    updated = write_state(u["user"], merged)
    return {"ok": True, "user": u["user"], "state": merged, "updated_at": updated}


@app.post("/api/state/reset")
async def api_state_reset(request: Request):
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    scope = str(body.get("scope") or "all")
    # 错题本孩子端不能清空，清理只能家长来（带墓碑）。
    if scope in ("wrong", "all") and not is_parent(u):
        return JSONResponse({"error": "unauthorized"}, status_code=403)
    state, _ = read_state(u["user"])
    if scope == "wrong":
        state["wrong"] = {}
        state["wrongEvents"] = []
        state["wrongResetAt"] = int(time.time() * 1000)
    elif scope == "unit":
        unit = str(body.get("unit") or "")
        state["units"].pop(unit, None)
    else:
        state["units"] = {}
        state["wrong"] = {}
        state["wrongEvents"] = []
        state["wrongResetAt"] = int(time.time() * 1000)
    state["ts"] = time.time()
    write_state(u["user"], state)
    return {"ok": True, "scope": scope, "state": state}


# ------------------------------------------------------------------ 星星屋同步
SH_CFG_KEY = "starhouse:cfg:"
SH_SYNC_KEY = "starhouse:synced:"


def sh_total_stars(state):
    """本地累计星星数（与前端口径一致：各关卡最高星级求和）。"""
    units = (state or {}).get("units") or {}
    total = 0
    for v in units.values():
        try:
            total += int((v or {}).get("stars") or 0)
        except Exception:
            pass
    return total


def sh_token(password):
    """星星屋外部接口令牌：sha256('xtd:' + 家长口令)。"""
    return hashlib.sha256(("xtd:" + str(password or "")).encode("utf-8")).hexdigest()


def sh_call(addr, path, method="GET", payload=None, password="", timeout=8):
    """调用星星屋接口，返回 (http 状态码, 解析后的 JSON)。"""
    base = str(addr or "").strip().rstrip("/")
    if not base:
        return 0, {"error": "还没填星星屋地址"}
    if not (base.startswith("http://") or base.startswith("https://")):
        base = "http://" + base
    data = None
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(base + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("X-Token", sh_token(password))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                return resp.status, json.loads(raw)
            except Exception:
                return resp.status, {"error": "星星屋返回的不是 JSON"}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"error": raw[:200]}
    except Exception as e:
        return 0, {"error": "连不上星星屋：" + str(e)}


def sh_cfg_of(user):
    cfg = kv_get(SH_CFG_KEY + user, {}) or {}
    return cfg if isinstance(cfg, dict) else {}


@app.get("/api/starhouse")
def api_starhouse_get(request: Request):
    """星星屋同步配置与进度（口令不回显）。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    cfg = sh_cfg_of(u["user"])
    syn = kv_get(SH_SYNC_KEY + u["user"], {}) or {}
    state, _ = read_state(u["user"])
    cid = cfg.get("childId")
    return {
        "configured": bool(cfg.get("addr")) and cid not in (None, ""),
        "addr": cfg.get("addr", ""),
        "hasPassword": bool(cfg.get("password")),
        "childId": cid,
        "childName": cfg.get("childName", ""),
        "totalStars": sh_total_stars(state),
        "syncedStars": int(syn.get("stars") or 0),
        "points": syn.get("points"),
        "lastSync": syn.get("last") or 0,
    }


@app.post("/api/starhouse")
async def api_starhouse_save(request: Request):
    """保存星星屋地址/口令/孩子。口令留空表示不修改。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    cfg = sh_cfg_of(u["user"])
    addr = str(body.get("addr") if body.get("addr") is not None else (cfg.get("addr") or "")).strip().rstrip("/")
    pw = body.get("password")
    pw = str(pw) if pw else str(cfg.get("password") or "")
    cid = body.get("childId", cfg.get("childId"))
    if cid in ("", None):
        cid = None
    else:
        try:
            cid = int(cid)
        except Exception:
            cid = None
    cname = body.get("childName")
    cname = str(cname) if cname is not None else str(cfg.get("childName") or "")
    if not addr:
        return JSONResponse({"error": "请先填星星屋地址"}, status_code=400)
    kv_set(SH_CFG_KEY + u["user"], {"addr": addr, "password": pw, "childId": cid, "childName": cname})
    return {"ok": True, "addr": addr, "hasPassword": bool(pw), "childId": cid, "childName": cname}


@app.post("/api/starhouse/test")
async def api_starhouse_test(request: Request):
    """测试连接：列出星星屋里的孩子。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        body = await request.json()
    except Exception:
        body = {}
    cfg = sh_cfg_of(u["user"])
    addr = str(body.get("addr") or cfg.get("addr") or "").strip().rstrip("/")
    pw = str(body.get("password") or cfg.get("password") or "")
    if not addr:
        return JSONResponse({"error": "请先填星星屋地址"}, status_code=400)
    status, j = sh_call(addr, "/api/ext/children", "GET", None, pw)
    if status != 200:
        msg = (j or {}).get("error") or ("HTTP " + str(status))
        if status == 401:
            msg = "口令不对，请填星星屋的家长口令"
        elif status == 0:
            msg = (j or {}).get("error") or "连不上星星屋"
        return {"ok": False, "error": msg}
    kids = j if isinstance(j, list) else []
    return {"ok": True, "children": kids, "count": len(kids)}


@app.post("/api/starhouse/sync")
async def api_starhouse_sync(request: Request):
    """把本地新增的星星同步到星星屋（增量 + 幂等）。"""
    u = current_user(request)
    if not u:
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    cfg = sh_cfg_of(u["user"])
    cid = cfg.get("childId")
    if not cfg.get("addr") or cid in (None, ""):
        return JSONResponse({"error": "还没设置星星屋地址和孩子"}, status_code=400)
    state, _ = read_state(u["user"])
    total = sh_total_stars(state)
    syn = kv_get(SH_SYNC_KEY + u["user"], {}) or {}
    synced = int(syn.get("stars") or 0)
    seq = int(syn.get("seq") or 0)
    delta = total - synced
    if delta == 0:
        return {"ok": True, "delta": 0, "total": total, "synced": synced,
                "points": syn.get("points"), "message": "星星已经同步过了"}
    if delta < 0:
        # 本地星星被重置过：星星屋不回退，只把基线拉回当前值
        kv_set(SH_SYNC_KEY + u["user"], {"stars": total, "seq": seq,
                                        "points": syn.get("points"), "last": time.time()})
        return {"ok": True, "delta": 0, "total": total, "synced": total,
                "points": syn.get("points"), "message": "本地星星有减少，星星屋保持不变"}
    ext_id = "mash:%s:%s:%s:%s" % (u["user"], cid, seq, total)
    payload = {"childId": cid, "delta": int(delta), "extId": ext_id,
               "reason": "数学练习", "source": "mash"}
    status, j = sh_call(cfg["addr"], "/api/ext/score", "POST", payload, cfg.get("password") or "")
    if status != 200:
        msg = (j or {}).get("error") or ("HTTP " + str(status))
        if status == 401:
            msg = "口令不对，请检查星星屋的家长口令"
        elif status == 0:
            msg = (j or {}).get("error") or "连不上星星屋"
        return {"ok": False, "error": msg}
    points = (j or {}).get("points")
    kv_set(SH_SYNC_KEY + u["user"], {"stars": total, "seq": seq + 1, "points": points,
                                     "last": time.time(), "extId": ext_id})
    return {"ok": True, "delta": int(delta), "total": total, "synced": total,
            "points": points, "dup": bool((j or {}).get("dup"))}


@app.get("/api/health")
def api_health():
    return {
        "ok": True, "questions_dir": str(QUESTIONS_DIR), "db": str(DB_PATH),
        "users": len(list_users()),
    }


# ------------------------------------------------------------------ 静态资源
if WEB_DIR.is_dir():
    app.mount("/web", StaticFiles(directory=str(WEB_DIR)), name="web")
if PAGES_DIR.is_dir():
    app.mount("/pages", StaticFiles(directory=str(PAGES_DIR)), name="pages")
if LABS_DIR.is_dir():
    # html=True：访问 /labs/ 时直接返回 labs/index.html（见理实验目录页）
    app.mount("/labs", StaticFiles(directory=str(LABS_DIR), html=True), name="labs")


@app.get("/")
def index():
    idx = WEB_DIR / "index.html"
    if idx.is_file():
        # 换镜像后平板必须马上拿到新前端：强制回源校验，别用旧缓存
        resp = FileResponse(str(idx))
        resp.headers["Cache-Control"] = "no-cache, must-revalidate"
        return resp
    return JSONResponse({"error": "web/index.html 未找到"}, status_code=404)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
