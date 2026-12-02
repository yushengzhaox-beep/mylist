# -*- coding: utf-8 -*-
"""汇总：按频道/分组交叉，并导出干净 m3u（每频道保留最快一条真可播源）"""
import csv
from collections import Counter, defaultdict

V = list(csv.DictReader(open("verify.csv", encoding="utf-8-sig")))
P = list(csv.DictReader(open("probe3.csv", encoding="utf-8-sig")))
rows_ok = [r for r in V if r["ff可播"] == "1"]

TOTAL_CH = len(set(r["频道名"] for r in P))
ok_ch = defaultdict(list)
for r in rows_ok:
    ok_ch[r["频道名"]].append(r)

print(f"总频道 {TOTAL_CH} 个；至少 1 条源真可播的频道 {len(ok_ch)} 个 "
      f"({len(ok_ch)/TOTAL_CH*100:.1f}%)")
print(f"完全无可用源的频道 {TOTAL_CH-len(ok_ch)} 个 ({(TOTAL_CH-len(ok_ch))/TOTAL_CH*100:.1f}%)")

# 分组维度
g_total = Counter(r["分组"] for r in P)
g_ok = Counter(r["分组"] for r in rows_ok)
print(f"\n{'分组':<16}{'总条目':>7}{'真可播':>7}{'可播频道':>9}{'总频道':>7}  状态")
gch = defaultdict(set); gch_ok = defaultdict(set)
for r in P: gch[r["分组"]].add(r["频道名"])
for r in rows_ok: gch_ok[r["分组"]].add(r["频道名"])
for g, c in g_total.most_common(25):
    print(f"{g or '(空)':<16}{c:>7}{g_ok[g]:>7}{len(gch_ok[g]):>9}{len(gch[g]):>7}"
          f"  {'✅' if g_ok[g] else '❌'}")

# 导出干净 m3u
best = {}
for name, rs in ok_ch.items():
    rs.sort(key=lambda x: int(x["ff耗时ms"]))
    best[name] = rs[0]
lines = ["#EXTM3U"]
for name, r in sorted(best.items(), key=lambda x: (x[1]["分组"], x[0])):
    lines.append(f'#EXTINF:-1 tvg-id="{r["tvg_id"]}" group-title="{r["分组"]}",{name}')
    lines.append(r["url"])
open("clean.m3u", "w", encoding="utf-8", newline="").write("\r\n".join(lines) + "\r\n")

# 干净版分组分布
print(f"\nclean.m3u 已生成：{len(best)} 个频道")
for g, c in Counter(r["分组"] for r in best.values()).most_common(15):
    print(f"  {g or '(空)':<14} {c}")

# 可用频道里画质分布
q = Counter()
for r in best.values():
    w = int(r["分辨率"].split("x")[0]) if "x" in r["分辨率"] else 0
    q["4K(2160p)" if w >= 3000 else "1080p" if w >= 1900 else
      "720p" if w >= 1200 else "576p及以下"] += 1
print("\n可用频道的最高画质分布:")
for k, v in q.most_common():
    print(f"  {k:<12} {v}")

# 403 归属分析
print("\n403 条目按 IP 首段归属（判断是否运营商内网源）:")
ip403 = [r for r in P if r["判定依据"].startswith("HTTP 403")]
pref = Counter(r["主机"].split(".")[0] for r in ip403 if r["主机"].count(".") >= 3)
for k, v in pref.most_common(8):
    print(f"  {k}.x.x.x   {v} 条")
