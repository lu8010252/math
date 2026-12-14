# -*- coding: utf-8 -*-
"""把见理课程库的成品课同步到学习站的 labs/。

课程库 lu8010252/jianli 是唯一原件；学习站的 labs/ 只是镜像。
每份课件在 <script id="seeli-meta"> 里带 id（如 u1-2-12），
同步时按 id 命名成 labs/<id>.html —— 于是三处共用同一套编号：

    课件 meta.id  ==  题库关卡号（u1-2-12）  ==  labs/ 文件名

学习站据此按题干片段把错题和实验对上；题库换版、题目搬家也不受影响。

用法：
    python _sync_labs.py                                  # 从 GitHub 拉课程库 main 分支
    python _sync_labs.py --repo lu8010252/jianli --branch main
    python _sync_labs.py --src E:\见理 --out labs        # 从本地目录同步（离线/调试）
    python _sync_labs.py --check                          # 只查差异，不写文件（有差异退出码 1）

退出码：0 = 一致或已同步完成；1 = --check 发现漂移，或同步失败。
"""
import argparse
import io
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request

DEFAULT_REPO = "lu8010252/jianli"
INDEX_NAME = "index.html"   # labs/index.html 是生成的课程目录页
DEFAULT_BRANCH = "main"
COURSE_DIR = "数学"
META_RE = re.compile(r'<script[^>]*id="seeli-meta"[^>]*>(.*?)</script>', re.S)


def _read_meta(text):
    """取出 seeli-meta 里的 JSON；解析不了就返回 None。"""
    m = META_RE.search(text)
    if not m:
        return None
    try:
        return json.loads(m.group(1).strip())
    except ValueError:
        return None


def fetch_from_github(repo, branch):
    """下载课程库 tarball，返回 (仓库根目录, 临时目录)。"""
    url = "https://codeload.github.com/%s/tar.gz/refs/heads/%s" % (repo, branch)
    tmp = tempfile.mkdtemp(prefix="jianli_")
    tar_path = os.path.join(tmp, "repo.tar.gz")
    req = urllib.request.Request(url, headers={"User-Agent": "jianli-sync"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = resp.read()
    with open(tar_path, "wb") as fh:
        fh.write(data)
    with tarfile.open(tar_path, "r:gz") as tf:
        try:
            tf.extractall(tmp, filter="data")
        except TypeError:
            tf.extractall(tmp)
    os.remove(tar_path)
    # tarball 里第一层是 <repo>-<branch>/
    dirs = [e for e in sorted(os.listdir(tmp)) if os.path.isdir(os.path.join(tmp, e))]
    root = os.path.join(tmp, dirs[0]) if dirs else tmp
    return root, tmp


def collect(src_root):
    """扫描课程库的科目目录，返回 {meta.id: (源文件名, 文本)}。"""
    out = {}
    cdir = os.path.join(src_root, COURSE_DIR)
    if not os.path.isdir(cdir):
        return out
    for name in sorted(os.listdir(cdir)):
        if not name.lower().endswith(".html"):
            continue
        path = os.path.join(cdir, name)
        with io.open(path, encoding="utf-8", newline="") as fh:
            text = fh.read()
        meta = _read_meta(text)
        if not meta or not meta.get("id"):
            print("[跳过] %s 里没有可用的 seeli-meta.id" % name)
            continue
        # 行尾统一成 LF：Windows 上 checkout 出来可能是 CRLF，统一后两边才真的同形
        text = text.replace("\r\n", "\n")
        out[str(meta["id"])] = (name, text)
    return out


def apply(items, out_dir, write=True):
    """把课程写进 out_dir。返回 (新增, 改动, 需删除)。"""
    if not os.path.isdir(out_dir):
        if not write:
            return [], [], []
        os.makedirs(out_dir)
    added, changed, removed = [], [], []
    for lab_id in sorted(items):
        name, text = items[lab_id]
        target = os.path.join(out_dir, lab_id + ".html")
        old = None
        if os.path.exists(target):
            with io.open(target, encoding="utf-8", newline="") as fh:
                old = fh.read().replace("\r\n", "\n")
        if old == text:
            continue
        if write:
            with io.open(target, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(text)
        (added if old is None else changed).append((lab_id, name))
    # 课程库删掉的课，labs/ 里的副本也得删，否则会挂到不存在的题上
    for f in sorted(os.listdir(out_dir)):
        if not f.endswith(".html"):
            continue
        if f == INDEX_NAME:
            continue          # 目录页是生成的，不是课程库里的课，别删
        if f[:-5] in items:
            continue
        if write:
            os.remove(os.path.join(out_dir, f))
        removed.append(f)
    return added, changed, removed


def main(argv=None):
    ap = argparse.ArgumentParser(description="同步见理课程库成品课到学习站 labs/")
    ap.add_argument("--repo", default=DEFAULT_REPO)
    ap.add_argument("--branch", default=DEFAULT_BRANCH)
    ap.add_argument("--src", default=None, help="课程库本地目录；不给就从 GitHub 拉")
    ap.add_argument("--out", default="labs", help="成品课输出目录")
    ap.add_argument("--check", action="store_true", help="只查差异不写文件")
    args = ap.parse_args(argv)

    tmp = None
    try:
        if args.src:
            src_root = os.path.abspath(args.src)
            print("[来源] 本地目录 %s" % src_root)
        else:
            src_root, tmp = fetch_from_github(args.repo, args.branch)
            print("[来源] %s@%s（已下载）" % (args.repo, args.branch))
        items = collect(src_root)
        if not items:
            print("[错误] 课程库 %s 下没找到成品课" % COURSE_DIR)
            return 1
        added, changed, removed = apply(items, args.out, write=not args.check)
    except Exception as exc:
        print("[错误] 同步失败：%s" % exc)
        return 1
    finally:
        if tmp and os.path.isdir(tmp):
            shutil.rmtree(tmp, ignore_errors=True)

    print("[课程] 共 %d 节" % len(items))
    for lab_id in sorted(items):
        print("   %-10s %s" % (lab_id, items[lab_id][0]))
    if added:
        print("[新增] %d 节：%s" % (len(added), "、".join(a[0] for a in added)))
    if changed:
        print("[更新] %d 节：%s" % (len(changed), "、".join(c[0] for c in changed)))
    if removed:
        print("[待删] %d 节：%s" % (len(removed), "、".join(removed)))
    if args.check:
        if added or changed or removed:
            print("[漂移] labs/ 和课程库不一致 —— 跑一次 python _sync_labs.py 即可同步")
            return 1
        print("[一致] labs/ 与课程库完全一致")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
