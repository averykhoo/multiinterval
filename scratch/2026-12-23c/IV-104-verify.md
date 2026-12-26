# IV-104 independent verify (worktree agent-a53a40bdbb50790ba; 84f8d15 + a99ea07 cherry-picked, no conflicts)
OLD=/tmp/tmp.l8md1OAnFB RELEASE=/tmp/tmp.b2lm4jliBS scripts=/tmp/tmp.AjpfAEIq9A
BASE84=/tmp/tmp.kaI0tVX1R1 (84f8d15 without the fix; isolates the fix)
- touched + neighbouring files + doctests: 1437 passed, exit 0
- differential inputs: gen.py/mk.py, 12 sets (fwd/near/far x mixed/float/exact/outward), 51,700 calls; evaluation done for NEW, OLD
- forward oracle (600 bits), 11,757 monotone mixed calls: 2826 squeezed; r missing NEW 0, OLD 1159, REL 888; NEW\OLD = exactly r in all 1159; closed-end value missing NEW 0, OLD 0, REL 478
- NEW vs OLD: exact, outward identical (9400, 9400); near_float identical; 1 fwd 'float' differs: atan((-inf, -7e22)) (inf end counts as exact) ; far: 2 calls hold LESS (an x-excluded end 8477121801682260; a double no solution rounds to)
- lint green (rc 0)
- near reverse mixed 7500 calls, 21,980 (double, solution) pairs: lost NEW 1203, OLD 1599, REL 1598; NEW lost but OLD/REL held: 0; 1497 extra doubles vs OLD all have a solution rounding to them
- remaining NEW losses all at an open end (as all-float); squeezed branch missing its double: 0
- sabotage (separate copy): closing line dropped 93 failed; always close (no nearest check) 57 failed
- fuzz profile x5 on mixed-ends + far_hull files: 424 passed, exit 0
- far mixed 3500: lost doubles NEW 85, OLD 723, REL 358; NEW lost but held by OLD/REL 0; extra doubles all justified
- narrow far, second seed 2400 calls: lost NEW 95, OLD 770, REL 336; NEW lost but held by OLD/REL 0
- zero/inf/huge ends 45,804 forward calls: 459 differ from OLD, all ok; 8 are float+inf ends of atan/acot (scope of 'all-float unchanged')
- NEW vs 84f8d15: float 8000 reverse/fwd reverse sets identical but 1 atan(-inf,-7e22); exact, outward identical
- hull vs union of branches (functions called directly): 1 mismatch in ~1800, the same one without the fix
- VERDICT PASS; worktree reset to 84f8d15, clean
