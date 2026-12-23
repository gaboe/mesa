#!/bin/bash
# run.sh VARIANT SHA
set -euo pipefail
export VARIANT=$1; SHA=$2
git config --global --add safe.directory '*'
export LAB=/tmp/lab; rm -rf $LAB; cp -r lab $LAB; mkdir -p $LAB/out/detail $LAB/out/rows $LAB/t
if [ "$SHA" != self ]; then git fetch -q --depth 1 origin "$SHA"; git checkout -q --detach FETCH_HEAD; fi
case "$VARIANT" in m*) python3 $LAB/mutants.py "$VARIANT"; git diff HEAD --stat; esac
[ "${NC:-0}" = 1 ] && python3 $LAB/noclass.py && git diff --stat
[ "${UNIT:-0}" = 1 ] && python3 $LAB/sweep.py
export CC="ccache clang" CXX="ccache clang++" CCACHE_BASEDIR=$PWD CCACHE_COMPILERCHECK=content CCACHE_NAMESPACE=mesa-asahi
meson setup build -Dgallium-drivers=aurora -Dvulkan-drivers=aurora -Dplatforms=wayland,x11 -Dbuild-tests=true -Dtools=drm-shim >$LAB/out/meson.txt
T=$(ninja -C build -t targets all | grep -oE '^[^ :]*(libvulkan_aurora\.so|asahi_noop_drm_shim\.so|aurora_devenv_icd[^ :]*json|/vulkan-sample-shading-targets)(:|$)' | tr -d : | sort -u)
[ "${UNIT:-0}${NC:-0}" != 00 ] && T="$T $(ninja -C build -t targets all | grep -oE '^[^ :]*/(agx_tests|hk_spilled_blend_order_test):' | tr -d :)"
echo "$T"
ninja -C build $T | tail -3
ccache -s | head -5
export SHIM=$(find $PWD/build -name 'libasahi_noop_drm_shim.so' | head -1) ICD=$(find $PWD/build -name 'aurora_devenv_icd*.json' | head -1)
clang -O1 -w -Iinclude -I$LAB $LAB/adv.c -o $LAB/adv -lvulkan
export WALK=$(find $PWD/build -name hk_spilled_blend_order_test -type f | head -1)
J=$(nproc); chmod +x $LAB/*.sh
echo "== detail"; date
[ "${DETAIL:-1}" = 1 ] && [ -s $LAB/detail.txt ] && xargs -P$J -L1 $LAB/detail.sh < $LAB/detail.txt || true
cat $LAB/out/detail/rc.txt || true
echo "== unit"; date
[ "${UNIT:-0}" = 1 ] && { $(find $PWD/build -name agx_tests -type f | head -1) --gtest_brief=1 2>&1 | tail -60 || true; time $(find $PWD/build -name hk_spilled_blend_order_test -type f | head -1) > $LAB/out/order-$VARIANT.txt 2>&1; echo "order rc=$?"; tail -5 $LAB/out/order-$VARIANT.txt; } || true
[ "${UNIT:-0}" = 1 ] && { for C in g17s g17p; do echo "sweep $C"; seq 1 80 | xargs -P$J -I{} sh -c "ulimit -c 0; $WALK sweep {} 250 $C 2>/dev/null" | grep -a ^SWEEP | sort -V > $LAB/out/sweep-$C-$VARIANT.txt; grep -aoE "\| (OK|REFUSED|CRASH)" $LAB/out/sweep-$C-$VARIANT.txt | sort | uniq -c; done; }
echo "== rows"; date
export TST=$(find $PWD/build -name vulkan-sample-shading-targets -type f | head -1)
[ "${ROWS:-0}" = 1 ] && { tr '\n' '\0' < $LAB/${ROWSFILE:-rows.txt} | xargs -0 -P$J -n1 $LAB/row.sh; sort $LAB/out/rows/rc.txt; }
echo "== grid"; date
if [ -n "${PART:-}" ]; then awk -v p=$PART 'NR%2==p' $LAB/grid.txt | xargs -P$J -L1 $LAB/grid.sh > $LAB/out/grid-$VARIANT-$PART.txt; fi
if [ "${PROBE:-0}" = 1 ]; then for m in 0x1 0x3 0xf 0x5 0x33 0xf0; do for c in "4 f2 t8 c4 m1 s0 st2" "8 f2 t4 c4 m1 s0 st2" "8 f2 t8 c4 m1 s0 st2" "8 f2 t8 c4 m1 s1 st2" "8 f0 t8 c4 m1 s1 st2" "8 f2 t8 c4 m2 s1 st2" "8 f2 t8 c4 m8 s0 st2"; do echo "$m g17s $c"; done; done | xargs -P$J -L1 bash -c 'ADV_SMASK=$0 $LAB/grid.sh "$@" | sed "s/^/$0 /"' > $LAB/out/probe-$VARIANT.txt; sort $LAB/out/probe-$VARIANT.txt; fi
cat $LAB/out/grid-$VARIANT*.txt 2>/dev/null | awk '{print $1,$2,$10}' | sort | uniq -c || true
if [ "${NC:-0}" = 1 ] && [ "${SKIP:-0}" != 1 ]; then grep "^g17s" $LAB/grid.txt | xargs -P$J -L1 $LAB/nc.sh > $LAB/out/nc-$VARIANT.txt; grep -c "DRAW classes=0" $LAB/out/nc-$VARIANT.txt || true; fi
if [ "${SKIP:-0}" = 1 ]; then echo "== skip"; date; grep "^g17s" $LAB/skip.txt | xargs -P$J -L1 $LAB/nc.sh > $LAB/out/skipnc-$VARIANT.txt; grep -v "^g17s" $LAB/skip.txt | xargs -P$J -L1 $LAB/grid.sh > $LAB/out/skip-$VARIANT.txt; for f in $LAB/out/skip*.txt; do echo $f; awk '{print $1,$2,$12}' $f | sort | uniq -c; done; fi
echo "== random"; date
for c in ${CONFIGS:-}; do IFS=: read chip s seeds <<<"$c"; for seed in ${seeds//,/ }; do for ((a=0;a<400;a+=10)); do echo "$chip $s $seed $a $((a+10))"; done; done; done | xargs -r -P$J -L1 python3 $LAB/shard.py
date
cat $LAB/out/$VARIANT-*.log 2>/dev/null | cut -f2 | cut -d' ' -f1 | sort | uniq -c || true
