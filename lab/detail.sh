#!/bin/bash
# detail.sh CHIP SAMPLES F T C M SHAPE ST -> full compiler log
ulimit -c 0
n="$VARIANT-$1-$2-${*:3}"; n=${n// /-}
chip=$1 s=$2; shift 2
a=(); for x in "$@"; do a+=("${x//[a-z]/}"); done
ASAHI_SHIM_CHIP=$chip MESA_SHADER_CACHE_DISABLE=true VK_DRIVER_FILES=$ICD VK_LOADER_LAYERS_DISABLE="~implicit~" LD_PRELOAD=$SHIM AGX_MESA_DEBUG=${DBG:-refuse,shaders,internal} timeout 120 $LAB/adv $s one "${a[@]}" >$LAB/out/detail/$n.txt 2>&1
echo "$n rc=$?" >> $LAB/out/detail/rc.txt
