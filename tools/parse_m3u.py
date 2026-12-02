# -*- coding: utf-8 -*-
"""m3u 结构分析：频道清单 + 重复检测 + 格式异常检测
输出 CSV 便于在 Excel 里逐条审。
"""
import csv
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import urlparse

SRC = sys.argv[1] if len(sys.argv) > 1 else "source.m3u"
OUT = sys.argv[2] if len(sys.argv) > 2 else "report.csv"

ATTR_RE = re.compile(r'([a-zA-Z0-9_-]+)="([^"]*)"')
VALID_SCHEMES = {"http", "https", "rtmp", "rtsp", "udp", "rtp", "p2p", "p8p", "mitv", "rtp2http"}

def read_text(path):
    raw = open(path, "rb").read()
    # BOM 检测
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig"), "utf-8-bom"
    try:
        return raw.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return raw.decode("gb18030", errors="replace"), "gb18030(回退)"

text, encoding = read_text(SRC)
lines = text.splitlines()

rows = []
issues = []
cur = None  # 待配 URL 的 EXTINF 记录

for i, line in enumerate(lines, 1):
    s = line.strip()
    if not s:
        continue
    if s.upper().startswith("#EXTM3U"):
        continue
    if s.startswith("#EXTINF"):
        # 若上一条 EXTINF 还没配到 URL，说明它下面直接跟了另一条 EXTINF
        if cur is not None:
            issues.append({"行号": cur["line"], "频道名": cur["name"],
                           "类型": "缺播放地址", "详情": "#EXTINF 之后没有 URL 行"})
            cur = None
        body = s[len("#EXTINF"):]
        # 时长与属性
        if not body.startswith(":"):
            issues.append({"行号": i, "频道名": "", "类型": "指令格式错误",
                           "详情": "#EXTINF 后缺少冒号"})
        else:
            body = body[1:]
        # 去掉时长部分（第一个逗号之后是显示名）
        attrs = dict(ATTR_RE.findall(body))
        if "," in body:
            disp = body.rsplit(",", 1)[1].strip()
        else:
            disp = ""
            issues.append({"行号": i, "频道名": "", "类型": "缺频道名称",
                           "详情": "#EXTINF 行没有逗号分隔的显示名称"})
        name = disp or attrs.get("tvg-name", "").strip()
        if not name:
            issues.append({"行号": i, "频道名": "", "类型": "缺频道名称",
                           "详情": "显示名与 tvg-name 均为空"})
        group = attrs.get("group-title", "").strip()
        cur = {"line": i, "name": name, "group": group,
               "tvg_id": attrs.get("tvg-id", "").strip(),
               "tvg_logo": 1 if attrs.get("tvg-logo") else 0,
               "attrs": attrs}
        continue
    if s.startswith("#"):
        # 其它指令（#EXTVLCOPT 等）跳过，但记录在 EXTINF 与 URL 之间的情形
        continue
    # 这是 URL 行
    if cur is None:
        rows.append({"行号": i, "频道名": "", "分组": "", "tvg_id": "",
                     "url": s, "协议": "", "主机": "", "重复URL": 0,
                     "重复次数": 0, "同名重复": 0, "分组缺失": 0,
                     "tvg_id缺失": 0, "异常": "孤儿URL(前面没有#EXTINF)"})
        continue
    url = s
    try:
        p = urlparse(url)
        scheme, host = (p.scheme or "").lower(), p.netloc
    except Exception:
        scheme, host = "", ""
    bad = ""
    if not scheme:
        bad = "URL缺协议头"
    elif scheme not in VALID_SCHEMES:
        bad = f"协议异常({scheme})"
    elif not host:
        bad = "URL缺主机名"
    elif " " in url:
        bad = "URL含空格"
    rows.append({"行号": cur["line"], "频道名": cur["name"], "分组": cur["group"],
                 "tvg_id": cur["tvg_id"], "url": url, "协议": scheme, "主机": host,
                 "重复URL": 0, "重复次数": 0, "同名重复": 0,
                 "分组缺失": 0 if cur["group"] else 1,
                 "tvg_id缺失": 0 if cur["tvg_id"] else 1,
                 "异常": bad})
    cur = None

if cur is not None:
    issues.append({"行号": cur["line"], "频道名": cur["name"],
                   "类型": "缺播放地址", "详情": "文件末尾的 #EXTINF 没有 URL"})

# 重复统计
url_count = Counter(r["url"] for r in rows)
name_count = Counter(r["频道名"] for r in rows if r["频道名"])
for r in rows:
    r["重复次数"] = url_count[r["url"]]
    r["重复URL"] = 1 if url_count[r["url"]] > 1 else 0
    r["同名重复"] = name_count[r["频道名"]] if r["频道名"] else 0

with open(OUT, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["行号", "频道名", "分组", "tvg_id", "url",
                                      "协议", "主机", "重复URL", "重复次数",
                                      "同名重复", "分组缺失", "tvg_id缺失", "异常"])
    w.writeheader()
    w.writerows(rows)

with open("issues.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["行号", "频道名", "类型", "详情"])
    w.writeheader()
    w.writerows(issues)

# 控制台汇总
print(f"文件编码      : {encoding}")
print(f"总行数        : {len(lines)}")
print(f"有效条目      : {len(rows)}")
print(f"唯一 URL      : {len(url_count)}")
print(f"唯一频道名    : {len(name_count)}")
print(f"唯一分组      : {len(set(r['分组'] for r in rows if r['分组']))}")
print(f"URL 完全重复  : {sum(1 for r in rows if r['重复URL'])} 条（占 {sum(1 for r in rows if r['重复URL'])/max(len(rows),1)*100:.1f}%）")
print(f"格式异常条目  : {sum(1 for r in rows if r['异常'])} 条")
print(f"分组缺失      : {sum(r['分组缺失'] for r in rows)} 条")
print(f"tvg-id 缺失   : {sum(r['tvg_id缺失'] for r in rows)} 条")
print()
print("协议分布:", dict(Counter(r["协议"] for r in rows).most_common()))
print()
print("异常类型:", dict(Counter(r["异常"] for r in rows if r["异常"])))
print()
print("分组 TOP20:")
for g, c in Counter(r["分组"] for r in rows).most_common(20):
    print(f"  {g or '(空)':<16} {c}")
print()
print("频道名 TOP15（按源数量）:")
for n, c in name_count.most_common(15):
    print(f"  {n:<16} {c}")
print()
print("主机 TOP10（按源数量）:")
for h, c in Counter(r["主机"] for r in rows if r["主机"]).most_common(10):
    print(f"  {h:<36} {c}")
print()
print(f"已写出: {OUT}, issues.csv")
