#!/bin/bash
# $1 = label, $2 = PROTO_B mode or "none"; runs each test file with a 75 s cap, 2 at a time
cd /home/user/multiinterval
label=$1; mode=$2
out=.scratch/2026-12-25-rules/runs/$label; mkdir -p $out
run() {
  f=$1; b=$(basename $f .py); d=""; [ "$f" = README.md ] && d="--doctest-glob=README.md"; [ "$f" = multiinterval ] && d="--doctest-modules"
  if [ "$mode" = none ]; then
    timeout 75 /usr/local/bin/python -m pytest $f -q -p no:cacheprovider --maxfail=1000 -o addopts="" $d > $out/$b.txt 2>&1
  else
    PYTHONPATH=.scratch/2026-12-25-rules PROTO_B=$mode timeout 75 /usr/local/bin/python -m pytest $f -q -p protoF -p no:cacheprovider --maxfail=1000 -o addopts="" $d > $out/$b.txt 2>&1
  fi
  echo "$b rc=$? $(tail -1 $out/$b.txt)" >> $out/SUMMARY
}
export -f run; export mode out
(ls tests/test_*.py | grep -v "gate_ledger\|ci_watch\|prepush\|sabotage_tool\|check_test_count\|fuzz_profile\|coremath\|ieee754\|backend"; echo README.md; echo multiinterval) | xargs -P 2 -I{} bash -c 'run {}'
echo DONE >> $out/SUMMARY
