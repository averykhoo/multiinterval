S=.scratch/2026-12-22a/iv68
for pool in float mixed; do n=$([ $pool = float ] && echo 60000 || echo 40000)
PYTHONPATH=$S/old python -B $S/diff_gen.py $pool $n $S/$pool.old & PYTHONPATH=. python -B $S/diff_gen.py $pool $n $S/$pool.new & wait; done
