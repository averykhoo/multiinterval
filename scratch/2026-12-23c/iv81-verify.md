# IV-81 verifier notes (af6a8ed); my scripts: /tmp/claude-0/s/345733957110/scratchpad/v81check
- oracle.py (own arb oracle), seeds 1,2,3,5 (5 on gmpy2 backend): ~89k one-extremum mixed pieces exact match on ends, flags and type, 0 bad (first reported BADs were only my -0.0 vs 0.0); parent seed 1: 303 bad
- dump.py old/new 40000 x 2 classes: only mixed MultiInterval pieces with exactly one extremum changed (1228, all supersets, within an ulp); gmpy2 == pure
- vs v2.1.1: 3 other changes, 1 -> exact 1 open end, that is IV-79, not this commit
- un.py unions of 2-4 pieces: mixed pieces lose nothing (parent lost 156); 23 losses left all-float open/closed ties, same in parent (D-134 item 1)
- warn.py: sin/cos silent at K 2000..200000; cot, sec, csc warn
- touched tests 342 pass, fuzz 342 pass (545 s), 13 red on parent functions.py; lint green
- mutants: 4 of 5 caught; survivor: flag of lower_end's order==0 branch, which the docstring calls unreachable
