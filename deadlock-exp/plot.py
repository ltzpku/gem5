#!/usr/bin/env python3
# 读取 ~/runs/sweep_<配置名>/result.csv，画延迟-注入率和吞吐量-注入率两张图
import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

RUNS = os.path.expanduser("~/runs")
OUT = "/mnt/d/ms_2/deadlock/gem5/results"
CONFIGS = [("xy", "XY (algo 1)"),
           ("mixed", "XY/YX mixed (algo 2)"),
           ("split", "Mixed + VC split (algo 3)")]
LAT_CAP = 60   # 延迟图的纵轴上限（周期）

def load(name):
    path = os.path.join(RUNS, f"sweep_{name}", "result.csv")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return list(csv.DictReader(f))

os.makedirs(OUT, exist_ok=True)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))
max_rate = 0

for name, label in CONFIGS:
    rows = load(name)
    if rows is None:
        continue
    ok = [r for r in rows if r["status"] == "ok" and r["latency_cycles"] != "nan"]
    bad = [r for r in rows if r not in ok]
    max_rate = max(max_rate, max(float(r["rate"]) for r in rows))

    line, = ax1.plot([float(r["rate"]) for r in ok],
                     [min(float(r["latency_cycles"]), LAT_CAP) for r in ok],
                     marker="o", label=label)
    color = line.get_color()
    # 失败（死锁）的点画在延迟图顶端，用 x 标出
    if bad:
        ax1.scatter([float(r["rate"]) for r in bad], [LAT_CAP] * len(bad),
                    marker="x", s=80, color=color)

    ax2.plot([float(r["rate"]) for r in rows],
             [float(r["throughput"]) for r in rows],
             marker="o", color=color, label=label)

ax1.set_xlabel("Injection rate (packets/node/cycle)")
ax1.set_ylabel("Avg packet latency (cycles)")
ax1.set_ylim(0, LAT_CAP * 1.05)
ax1.set_title(f"Latency  (x = deadlock / failed run, capped at {LAT_CAP})")
ax1.grid(alpha=0.3)
ax1.legend()

ax2.plot([0, max_rate], [0, max_rate], "--", color="gray", label="ideal (= injection)")
ax2.set_xlabel("Injection rate (packets/node/cycle)")
ax2.set_ylabel("Throughput (packets/node/cycle)")
ax2.set_title("Throughput")
ax2.grid(alpha=0.3)
ax2.legend()

fig.suptitle("4x4 mesh, uniform random, 2 VCs per vnet")
fig.tight_layout()
path = os.path.join(OUT, "curves.png")
fig.savefig(path, dpi=150)
print("saved:", path)