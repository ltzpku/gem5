#!/bin/bash
# 扫描注入率，结果写到 ~/runs/sweep_<配置名>/result.csv
# 用法: ./sweep.sh <配置名> <routing-algorithm> [其他 gem5 参数]
# 例如: ./sweep.sh xy 1
set -u
NAME=$1; ALGO=$2; shift 2

GEM5=~/gem5
OUT=~/runs/sweep_$NAME
CYCLES=10000                  # 仿真周期数
TICKS=$((CYCLES * 1000))      # 1 周期 = 1000 tick
RATES="0.02 0.04 0.06 0.08 0.10 0.12 0.14 0.16 0.18 0.20 0.22 0.24 0.26 0.28 0.30 0.35 0.40 0.45 0.50 0.55 0.60 0.65 0.70"

mkdir -p "$OUT"
CSV=$OUT/result.csv
echo "rate,status,injected,received,throughput,latency_cycles" > "$CSV"

for r in $RATES; do
  D=$OUT/r$r
  "$GEM5"/build/Garnet_standalone/gem5.opt -d "$D" \
    "$GEM5"/configs/example/garnet_synth_traffic.py \
    --network=garnet --num-cpus=16 --num-dirs=16 \
    --topology=Mesh_XY --mesh-rows=4 --routing-algorithm=$ALGO \
    --vcs-per-vnet=2 --sim-cycles=$TICKS \
    --injectionrate=$r --synthetic=uniform_random "$@" \
    > "$D.log" 2>&1
  rc=$?

  # 正常结束才算 ok；死锁时 gem5 通常会报错退出，记为 fail
  if [ $rc -eq 0 ] && grep -q "completed simCycles" "$D.log"; then
    status=ok
  else
    status=fail
  fi

  S=$D/stats.txt
  inj=$(awk '/packets_injected::total/ {print $2}' "$S" 2>/dev/null)
  rec=$(awk '/packets_received::total/ {print $2}' "$S" 2>/dev/null)
  lat=$(awk '$1=="system.ruby.network.average_packet_latency" {print $2}' "$S" 2>/dev/null)
  inj=${inj:-0}; rec=${rec:-0}; lat=${lat:-nan}

  thr=$(awk -v n="$rec" -v c=$CYCLES 'BEGIN {printf "%.4f", n / (16 * c)}')
  latc=$(awk -v l="$lat" 'BEGIN {if (l == "nan") print "nan"; else printf "%.2f", l / 1000}')

  echo "$r,$status,$inj,$rec,$thr,$latc" >> "$CSV"
  echo "rate=$r  status=$status  received=$rec  latency=${latc} cycles"
done
echo "结果: $CSV"