# IV-90 verify: scripts in /tmp/claude-0/s/345733957110/scratchpad/iv90v (old/ new/ archives); suspicions: by-hand Dual of INNER var meets outer; copy.copy(x) untags; zero-at-a-point + non-Lipschitz (abs(y+x**3)**(4/3))
- tests: 1023 passed 5 files. FINDING: own-chain-rule Dual (Dual(y.value**2, y.derivative*2*y.value)) in INNER fn times outer x: silently [0] (true 12; old 21); newton loses zero (hand.py). undocumented. copy.copy(x) untags -> silent [2]. abs(y+x**3)**(4/3) at 0 -> [1] vs 7/3 silent
- fuzz.py: new: 3 seeds, 0 WRONG, 0 false errors; old 1388 WRONG at seed 21; free/plain 19368 cases repr-identical old=new
- FAIL finding, REGRESSION (reg.py): own-chain-rule inner Dual meets outer Dual of zero derivative: result tagged OUTER, _result gives [0]. 
  D(x: x*D(y: Dual(y.value**2, 2*y.value*y.derivative)+x*0, 3), 2): old [6] right, new [0]; newton loses its zero. cause: _pair ignores untagged-vs-tagged
- pow43 (abs(y+x**3)**(4/3) at y=0,x=0): zero-at-a-point drop unsound for non-smooth; old equally wrong
- newton/solve fuzz: new 344 ok 114 NDE 0 lost; old 98 lost of 378. lint green, doctests 7 passed. free old/new identical

# Round 2: 1ab6368 (archive in /tmp/claude-0/s/345733957110/scratchpad/iv90v/fix)
- fuzzh.py (hand-made/copy/let) 4 mix seeds 27,010 cases, 0 undocumented wrong; free/plain identical to old (13,259). 1365 tests, 7 doctests, lint green; 8 new tests fail on 4acb83e
- LOW regression: inner by-hand Dual with ZERO derivative is not marked: d/dy (cube(y)+x).cbrt() at 0,0 -> [0], true 1, old {} (hh.py 1). pickle roundtrip of x silent [2]. x*tiny*tiny ok; x*0 variants ok
