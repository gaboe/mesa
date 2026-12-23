#!/bin/bash
# nc.sh CHIP SAMPLES F T C M SHAPE ST -> outcome | draws | packed parts | refusals | walked programs
ulimit -c 0
chip=$1 s=$2; shift 2; a=(); for x in "$@"; do a+=("${x//[a-z]/}"); done
e=$LAB/t/n.$$
o=$(LAB_LINKED=1 ASAHI_SHIM_CHIP=$chip MESA_SHADER_CACHE_DISABLE=true VK_DRIVER_FILES=$ICD VK_LOADER_LAYERS_DISABLE="~implicit~" LD_PRELOAD=$SHIM timeout 120 $LAB/adv $s one "${a[@]}" 2>$e); rc=$?
r=$(echo "$o" | grep -oE "^(OK|REFUSED)" | tail -1)
w=$(grep -a '^LINKED 1 ' $e | sort -u | awk '{print "p" NR, $3, $4}' | $WALK - 2>&1 | grep -aE '^(FAIL )?(p[0-9]|walk)' | tr '\n' ';')
echo "$chip $s $* $VARIANT ${r:-CRASH$rc} | $(grep -aoE '^DRAW.*' $e | sort -u | tr '\n' ';') | $(grep -aoE 'PACK want.*' $e | sort -u | tr '\n' ';') | $(grep -ah 'inline sample shading: ' $e | sort -u | cut -c1-200 | tr '\n' ';') | $w"; rm -f $e
