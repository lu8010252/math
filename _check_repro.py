# -*- coding: utf-8 -*-
"""题库可复现性检查：生成器按固定种子重跑一遍，结果必须和仓库里的题库一致。

用法：
    python _check_repro.py            # 有差异就以非零码退出（CI 闸门）
    python _check_repro.py --report   # 只打印差异明细，不影响退出码

背景（这是踩过的坑）：
- 题库是生成器产物，questions/*.json 理应等于生成器按固定种子重跑的结果。
- 一旦有人直接手改题库、或者改了生成器却忘了重跑，仓库里的题库就和生成器脱了节；
  下一次再跑生成器，大批题目的内容会整体换掉（id 不变、题面变了），
  孩子已完成的进度、错题本、掌握度就全部对不上题。
- 所以要盯住"生成器 == 仓库题库"这条不变量，让它漂移时立刻有人知道。

流程：
1. 把生成器脚本和知识点地图复制到临时目录（不碰工作区，不留垃圾）。
2. 按固定顺序重跑：上册 6 个单元 → 上册拔高档 6 个 → 下册 8 个单元。
3. 把临时目录产出的 questions/*.json 与仓库里的逐题比对（比字段，不比排版）。
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.abspath(__file__))
SRC_Q = os.path.join(ROOT, "questions")

# 生成顺序：先出上册 6 个单元的题，再让拔高档重做各单元的 lv=3 题，最后出下册 8 个单元
ORDER = (
    ["_gen_up_unit%02d.py" % i for i in range(1, 7)]
    + ["_gen_up_hard%02d.py" % i for i in range(1, 7)]
    + ["_gen_dn_unit%02d.py" % i for i in range(1, 9)]
)

# 参与比对的字段：这些字段变了就说明题面/答案/解析变了
FIELDS = ("q", "a", "type", "opts", "sol", "hint", "hint2", "kp", "lv")


def copy_sources(dst):
    """把生成器需要的文件复制到临时目录。"""
    for name in os.listdir(ROOT):
        if name.startswith("_gen_") and name.endswith(".py"):
            shutil.copy2(os.path.join(ROOT, name), os.path.join(dst, name))
    shutil.copy2(os.path.join(ROOT, "_gen_common.py"), os.path.join(dst, "_gen_common.py"))
    mapfile = os.path.join(ROOT, "知识点地图.md")
    if os.path.isfile(mapfile):
        shutil.copy2(mapfile, os.path.join(dst, "知识点地图.md"))
    os.makedirs(os.path.join(dst, "questions"), exist_ok=True)


def run_pipeline(dst):
    """在临时目录里重跑整套生成器，返回失败脚本列表。"""
    failed = []
    for gen in ORDER:
        script = os.path.join(dst, gen)
        if not os.path.isfile(script):
            failed.append(gen + "（缺少脚本）")
            continue
        r = subprocess.run(
            [sys.executable, gen],
            cwd=dst,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if r.returncode != 0:
            tail = (r.stderr or r.stdout or "").strip().splitlines()
            failed.append(gen + "：" + (tail[-1][:160] if tail else "未知错误"))
    return failed


def index_items(path):
    """题库文件 -> {题 id: 该题的字段字典}"""
    with io.open(path, encoding="utf-8") as fh:
        db = json.load(fh)
    out = {}
    for b in db.get("books", []):
        for u in b.get("units", []):
            for it in u.get("items", []):
                iid = it.get("id")
                if iid:
                    out[iid] = {k: it.get(k) for k in FIELDS}
    return out


def compare_file(a_path, b_path):
    """比较两个题库文件，返回 (差异题数, 明细列表)。"""
    a = index_items(a_path)
    b = index_items(b_path)
    diffs = []
    for iid in sorted(set(a) | set(b)):
        if iid not in a:
            diffs.append((iid, "仓库里没有这一题"))
            continue
        if iid not in b:
            diffs.append((iid, "重跑结果里没有这一题"))
            continue
        changed = [k for k in FIELDS if a[iid].get(k) != b[iid].get(k)]
        if changed:
            diffs.append((iid, "字段变化：" + "、".join(changed)))
    return len(diffs), diffs


def main():
    report_only = "--report" in sys.argv
    tmp = tempfile.mkdtemp(prefix="math_repro_")
    try:
        copy_sources(tmp)
        failed = run_pipeline(tmp)
        if failed:
            print("[FAIL] 生成器重跑失败：")
            for f in failed:
                print("  - " + f)
            return 1

        gen_q = os.path.join(tmp, "questions")
        names = sorted(
            n for n in os.listdir(gen_q)
            if n.endswith(".json") and os.path.isfile(os.path.join(SRC_Q, n))
        )
        missing = sorted(
            n for n in os.listdir(SRC_Q)
            if n.endswith(".json") and not os.path.isfile(os.path.join(gen_q, n))
        )
        total = 0
        for n in names:
            cnt, diffs = compare_file(os.path.join(SRC_Q, n), os.path.join(gen_q, n))
            total += cnt
            if cnt:
                print("[DIFF] %s：%d 题与重跑结果不一致" % (n, cnt))
                for iid, why in diffs[:8]:
                    print("  - %s %s" % (iid, why))
                if cnt > 8:
                    print("  …… 另有 %d 题" % (cnt - 8))
        for n in missing:
            print("[MISS] 仓库里的 %s 没有被任何生成器产出" % n)
            total += 1

        if total == 0:
            print("[PASS] %d 个题库文件与生成器重跑结果完全一致" % len(names))
            return 0
        print("[FAIL] 共 %d 处与生成器不一致（仓库题库和生成器已经脱节）" % total)
        if report_only:
            return 0
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
