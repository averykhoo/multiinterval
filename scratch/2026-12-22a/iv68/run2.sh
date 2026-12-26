S=.scratch/2026-12-22a/iv68
PYTHONPATH=. python -B $S/diff_gen.py mixed 40000 $S/mixed.new & PYTHONPATH=. python -B $S/diff_gen.py float 60000 $S/float.new & wait
cmp $S/float.old $S/float.new && echo FLOAT IDENTICAL
PYTHONPATH=. python $S/cmp2.py; echo done
