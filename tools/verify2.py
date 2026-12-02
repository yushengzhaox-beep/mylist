# -*- coding: utf-8 -*-
"""第三层：ffprobe 真解码验证（全量 608 条）
验证 HTTP 200 的源里有多少能真出画面。
"""
import csv
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

ROWS = [r for r in csv.DictReader(open("probe3.csv", encoding="utf-8-sig"))
        if r["探测状态"] == "有效"]
TIMEOUT = 22
WORKERS = 20


def ffprobe(url):
    cmd = ["ffprobe", "-v", "error", "-rw_timeout", "8000000",
           "-analyzeduration", "12M", "-probesize", "8M",
           "-select_streams", "v:0",
           "-show_entries", "stream=codec_name,width,height,avg_frame_rate",
           "-of", "csv=p=0", url]
    t0 = time.perf_counter()
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=TIMEOUT,
                           text=True, encoding="utf-8", errors="replace")
        el = round((time.perf_counter() - t0) * 1000)
        out = (p.stdout or "").strip().splitlines()
        if p.returncode == 0 and out and out[0].count(",") >= 2:
            f = out[0].split(",")
            codec, w, h, fr = (f + ["", "", "", ""])[:4]
            fps = ""
            if "/" in fr:
                a, b = fr.split("/")[:2]
                try:
                    fps = f"{int(a)/int(b):.0f}"
                except Exception:
                    fps = fr
            return {"可播": 1, "耗时ms": el, "编码": codec,
                    "分辨率": f"{w}x{h}", "帧率": fps, "错误": ""}
        err = (p.stderr or "").strip().splitlines()
        return {"可播": 0, "耗时ms": el, "编码": "", "分辨率": "", "帧率": "",
                "错误": (err[-1][:70] if err else f"rc={p.returncode}")}
    except subprocess.TimeoutExpired:
        return {"可播": 0, "耗时ms": TIMEOUT * 1000, "编码": "", "分辨率": "",
                "帧率": "", "错误": "探测超时"}
    except Exception as e:
        return {"可播": 0, "耗时ms": 0, "编码": "", "分辨率": "", "帧率": "",
                "错误": type(e).__name__}


print(f"ffprobe 验证 {len(ROWS)} 条，并发 {WORKERS}", flush=True)
res, t0, done = [], time.time(), 0
with ThreadPoolExecutor(max_workers=WORKERS) as ex:
    futs = {ex.submit(ffprobe, r["url"]): r for r in ROWS}
    for f in as_completed(futs):
        r = futs[f]
        o = f.result()
        row = dict(r)
        row.update({"ff可播": o["可播"], "ff耗时ms": o["耗时ms"], "编码": o["编码"],
                    "分辨率": o["分辨率"], "帧率": o["帧率"], "ff错误": o["错误"]})
        res.append(row)
        done += 1
        if done % 100 == 0:
            print(f"  {done}/{len(ROWS)}  {time.time()-t0:.0f}s", flush=True)

res.sort(key=lambda x: int(x["行号"]))
with open("verify.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(res[0].keys()), extrasaction="ignore")
    w.writeheader()
    w.writerows(res)

n = len(res)
ok = sum(r["ff可播"] for r in res)
print(f"\n=== ffprobe 结果（{n} 条 HTTP 有效源）===")
print(f"真解码成功: {ok} 条 ({ok/n*100:.1f}%)")
print(f"HTTP有效但不可播: {n-ok} 条 ({(n-ok)/n*100:.1f}%)")
print("\n不可播原因:")
for k, v in Counter(r["ff错误"] for r in res if not r["ff可播"]).most_common(8):
    print(f"  {k[:62]:<64} {v}")
print("\n分辨率分布（可播）:")
for k, v in Counter(r["分辨率"] for r in res if r["ff可播"]).most_common(12):
    print(f"  {k or '(未知)':<14} {v}")
print("\n编码分布（可播）:")
for k, v in Counter(r["编码"] for r in res if r["ff可播"]).most_common():
    print(f"  {k:<10} {v}")
print(f"\n判定依据 × 可播性:")
for k in sorted(set(r["判定依据"] for r in res)):
    sub = [r for r in res if r["判定依据"] == k]
    o = sum(r["ff可播"] for r in sub)
    print(f"  {k:<16} {o}/{len(sub)} 可播 ({o/len(sub)*100:.0f}%)")
p = sorted(int(r["ff耗时ms"]) for r in res if r["ff可播"])
if p:
    print(f"\n真解码探测耗时: 中位 {p[len(p)//2]}ms  P90 {p[int(len(p)*0.9)]}ms  最快 {p[0]}ms")
