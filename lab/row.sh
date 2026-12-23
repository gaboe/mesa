#!/bin/bash
ulimit -c 0
IFS='|' read chip s name opt <<<"$1"
n="$LAB/out/rows/$VARIANT-$chip-$s-${name//[ ,]/_}.txt"
ASAHI_SHIM_CHIP=$chip MESA_SHADER_CACHE_DISABLE=true VK_DRIVER_FILES=$ICD VK_LOADER_LAYERS_DISABLE="~implicit~" LD_PRELOAD=$SHIM timeout 900 $TST $s "$name" $opt >$n 2>&1
echo "$1 rc=$? $(grep recorded $n) $(grep -c FAIL $n)" >> $LAB/out/rows/rc.txt
