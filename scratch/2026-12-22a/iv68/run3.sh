S=.scratch/2026-12-22a/iv68
for j in "float 9000" "mixed 6000"; do set -- $j
PYTHONPATH=$S/old python -B $S/diff_gen.py $1 $2 $S/$1.old 7 & PYTHONPATH=. python -B $S/diff_gen.py $1 $2 $S/$1.new 7 & wait; done
cmp $S/float.old $S/float.new && echo FLOAT IDENTICAL $(wc -l < $S/float.new)
PYTHONPATH=. python $S/cmp2.py
