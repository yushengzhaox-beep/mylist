# -*- coding: utf-8 -*-
"""可用性探测 v3
修正：取消"主机不可达"预判，全量逐条探测。
只要有 HTTP 响应（哪怕 400/403）即视为主机存活，只有网络层异常才算不可达。
"""
import csv
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlparse

import requests

ROWS = list(csv.DictReader(open("report.csv", encoding="utf-8-sig")))
UA = "VLC/3.0.20 LibVLC/3.0.20"
TIMEOUT = (5, 8)
CHUNK = 1024
WORKERS = 16

ERR_WORDS = ("404", "not found", "error", "无权限", "已过期", "expired",
             "forbidden", "失效", "不存在", "denied", "unauthorized")


def probe(url, retry=1):
    last = ""
    for attempt in range(retry + 1):
        t0 = time.perf_counter()
        try:
            r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT,
                             stream=True, allow_redirects=True)
            ttfb = round((time.perf_counter() - t0) * 1000)
            body = b""
            try:
                for chunk in r.iter_content(CHUNK):
                    body += chunk
                    if len(body) >= CHUNK:
                        break
            except Exception:
                pass
            ctype = (r.headers.get("Content-Type") or "").lower()
            st = r.status_code
            r.close()
            return {"status": st, "ttfb": ttfb, "ctype": ctype, "body": body, "err": ""}
        except Exception as e:
            last = type(e).__name__
            if attempt < retry:
                time.sleep(0.25)
    return {"status": 0, "ttfb": 0, "ctype": "", "body": b"", "err": last}


def judge(p):
    if p["err"]:
        return "失效", f"网络不通({p['err']})"
    st, ct, body = p["status"], p["ctype"], p["body"]
    if st == 400:
        return "失效", "HTTP 400 服务器拒绝"
    if st in (401, 403):
        return "失效", f"HTTP {st} 鉴权/防盗链"
    if st == 404:
        return "失效", "HTTP 404 不存在"
    if st >= 500:
        return "失效", f"HTTP {st} 服务端错误"
    if st >= 300:
        return "存疑", f"HTTP {st} 重定向"
    head = body[:400].decode("utf-8", "ignore").strip()
    low = head.lower()
    if head.startswith("#EXTM3U") or head.startswith("#EXTINF") or "mpegurl" in ct:
        return "有效", "M3U8播放列表"
    if "text/html" in ct or low.startswith("<!doctype") or low.startswith("<html"):
        if any(w in low for w in ERR_WORDS):
            return "失效", "错误网页(假直播)"
        if "m3u8" in low or ".ts" in low:
            return "有效", "网页内跳转"
        return "存疑", "返回网页(非流)"
    if b"#EXTM3U" in body[:300]:
        return "有效", "M3U8播放列表"
    if any(k in ct for k in ("video/", "audio/", "octet-stream", "mp2t", "x-flv")):
        return "有效", "裸流(TS/FLV)"
    if body and len(body) >= CHUNK:
        return "有效", "二进制流"
    return "存疑", f"未识别({ct or '无Content-Type'})"


print(f"全量探测 {len(ROWS)} 条，并发 {WORKERS}", flush=True)
results, done, t0 = [], 0, time.time()
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    futs = {ex.submit(probe, r["url"], 1): r for r in ROWS}
    for f in as_completed(futs):
        r = futs[f]
        p = f.result()
        st, why = judge(p)
        r2 = dict(r)
        r2.update({"探测状态": st, "判定依据": why, "HTTP": p["status"],
                   "耗时ms": p["ttfb"], "类型": p["ctype"][:40], "网络异常": p["err"]})
        results.append(r2)
        done += 1
        if done % 500 == 0:
            print(f"  {done}/{len(ROWS)}  {time.time()-t0:.0f}s", flush=True)

results.sort(key=lambda x: int(x["行号"]))
FN = ["行号", "频道名", "分组", "tvg_id", "url", "协议", "主机", "重复URL", "重复次数",
      "同名重复", "分组缺失", "tvg_id缺失", "异常", "探测状态", "判定依据",
      "HTTP", "耗时ms", "类型", "网络异常"]
with open("probe3.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=FN, extrasaction="ignore")
    w.writeheader()
    w.writerows(results)

n = len(results)
print(f"\n=== 结果 {n} 条，用时 {time.time()-t0:.0f}s ===", flush=True)
for k, v in Counter(r["探测状态"] for r in results).most_common():
    print(f"  {k:<4} {v:>5} 条  {v/n*100:5.1f}%")
print("\n判定依据:")
for k, v in Counter(r["判定依据"] for r in results).most_common():
    print(f"  {k:<24} {v:>5}  {v/n*100:5.1f}%")
ok = [r for r in results if r["探测状态"] == "有效"]
if ok:
    lat = sorted(int(r["耗时ms"]) for r in ok)
    print(f"\n有效源耗时: 中位 {lat[len(lat)//2]}ms  P90 {lat[int(len(lat)*0.9)]}ms  最快 {lat[0]}ms")

print("\n各主机有效/失效（TOP20 按条目数）:")
hr = Counter(r["主机"] for r in results)
hok = Counter(r["主机"] for r in results if r["探测状态"] == "有效")
for h, c in hr.most_common(20):
    print(f"  {h:<34} {c:>5} 条  有效 {hok[h]:>4}  ({hok[h]/c*100:4.1f}%)")
