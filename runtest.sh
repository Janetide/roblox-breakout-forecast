#!/bin/bash
KIT=~/workspace/make-fun/roblox-forecast-kit
for id in ex1 p01 p02 p03 p04 p05 p06 p07 p08 p09 p10 p11 p12; do
  rm -rf /tmp/rb-in /tmp/rb-out && mkdir -p /tmp/rb-in /tmp/rb-out
  cp "$KIT/examples/input/$id.in" /tmp/rb-in/
  start=$(date +%s%N)
  MAKEFUN_INPUT_DIR=/tmp/rb-in MAKEFUN_OUTPUT_DIR=/tmp/rb-out python3 main.py
  end=$(date +%s%N)
  ms=$(( (end-start)/1000000 ))
  score=$(node "$KIT/examples/reference/checker/pack/main.ts" "$KIT/examples/input/$id.in" "$KIT/examples/reference/$id.out" "/tmp/rb-out/$id.out" 2>&1)
  rc=$?
  picks=$(cat /tmp/rb-out/$id.out)
  echo "$id ${ms}ms checker_rc=$rc score_out=$score picks=$picks"
done
