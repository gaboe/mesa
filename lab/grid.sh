#!/bin/bash
ulimit -c 0
# grid.sh CHIP SAMPLES F T C M SHAPE ST -> one line
chip=$1 s=$2; shift 2
a=(); for x in "$@"; do a+=("${x//[a-z]/}"); done
e=$LAB/t/e.$$
o=$(ASAHI_SHIM_CHIP=$chip MESA_SHADER_CACHE_DISABLE=true VK_DRIVER_FILES=$ICD VK_LOADER_LAYERS_DISABLE="~implicit~" LD_PRELOAD=$SHIM AGX_MESA_DEBUG=refuse timeout 120 $LAB/adv $s one "${a[@]}" 2>$e); rc=$?
r=$(echo "$o" | grep -oE "^(OK|REFUSED)" | tail -1); [ $rc = 0 ] || r="CRASH$rc"
y=$(grep -oE "refused [a-z_0-9]+ at line [0-9]+|declined at line [0-9]+|legal placement|Assertion .*" $e | sort -u | tr "\n" ";"); rm -f $e
echo "$chip $s $* $VARIANT ${r:-NONE} $y"
