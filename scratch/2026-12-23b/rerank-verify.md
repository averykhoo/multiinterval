# Rerank verification, step 2 (session 2026-12-23b, verifier; tree 834533c)

**PASS-WITH-NOTES.** Apply all three moves: IV-72 NOW -> NEXT, IV-88 LATER -> NOW, IV-81 LATER -> NEXT. Keep 75, 15, 21 LATER and 66 SOMEDAY.

## Conditions
- All 7 open items covered; deps [] on each; none on HOLD. After: NOW 1 (IV-88), NEXT 2 (IV-72, IV-81).
- `task promote` takes only id and tier: "first/second" within NEXT is not something the command sets. Demote IV-72 before promoting IV-88 (NOW holds one).
- The moves cite G-1, which says "exactly the set of values attained: an end is closed iff attained": supports all three.
- Charter: goals are G-n, no Next milestone, no `Last rerank:` line: confirmed. Step 5 has no line to fill in; it must be added.
- IV-72 and IV-81 wait for the owner, so once IV-88 closes nothing in NOW/NEXT is buildable until they answer.

## IV-88: confirmed
- Item's repro live: starts [-3e+16; without 27.6, (-90000000000000008/3.
- Single-piece loss real. x's closed end -178915353169762240 is an integer; its sin = -0.506313367209229256771397... by two methods
  (own Decimal/Machin pi/Taylor at 80 digits; flint arb 300 bits), strictly inside c = (-0.98174916..., 0.86774296...). Result is open there: a true solution, itself a double, is left out.
- Needs c's upper end OPEN and mixed types. c's upper end closed: kept. All-float, all-exact and outward: kept.
- Same results in v2.1.1 and ff5ca67: old and released, not a regression of IV-87.
- My rebuild of the prototype (union of first three branches) repairs both. All-float: 0 of 8838 changed (other seed). Single mixed open piece, closed float x:
  2126 of 9548 calls changed; 1033 closed x ends with a true solution (arb) were left out before.
- The item's title and brief ("closed exact end", "several pieces") are too narrow: amend when starting.

## IV-72: confirmed
- (-1e-20, 1.0) + {0.0, 1.0} = { (-1e-20, 1.0) , (1.0, 2.0) }; exact is one piece (-1e-20, 2); 1.0 = 0.0 + 1.0 is lost. All-float % repro live; the item's mixed + repro is fixed, (0.0, 2.0).
- D-134 is an AGENT's call (claude-opus-5-5), PROVISIONAL. The item reserves the choice for the owner (brief and body), as does D-150 item 3; these too are agents' words. So: ask, but do not call it the owner's rule.
- "largest hole left" is not measured.

## IV-81: confirmed, with a distinction
- Three repros live. Only the second loses a true value: cos(1 - 10**-30) is below the closed start 0.5403023058681398. In the first and third the true value is inside; what is missing is the double that cos of the float end gives. Third also in all-float form.
- D-116 is the owner's, ACCEPTED: "Closed and warn is fine but when would it be open?". It answers what to do when compare gives up. The fix does not contradict that; it makes the case not arise for sin and cos (sec, csc, cot keep it, D-155 item 3).
- Not rerun: the tried fix, its six failing tests, its counts.

## IV-75 item 1: confirmed
- x from 10**20+1 gives {1e20, next double}; the larger x from 10**20 gives only 1e20.
- D-26 is the owner's (option (a), BUILT). Its text does not name this case (a second solution where that part of x already has one); that limit is the implementation's (`_keep_squeezed`) and D-152 item 3's reading (agent, PROVISIONAL). Say "would extend D-26", not "the owner ruled against it". The five pins not rerun.

## IV-15, IV-21, IV-66
- IV-15: RootBox is public (box, unique). x^2+y^2=1 twice on [-2,2]^2: 52, 116, 200 boxes at tol 0.2, 0.1, 0.05. The item says the form was never asked. G-2 is a weak fit, no move rests on it.
- IV-21: owner, D-128: "21 is cpu bound, defer for now". Keep; no question needed.
- IV-66: speed only, serves no goal, already SOMEDAY.

## The four owner questions
rerank.md does not contain their text, so I could not check wording. Taken to be IV-72, IV-81, IV-75 item 1, IV-15; what each must say:
1. IV-72: may all-float + - * / % results change to close false gaps? The current rule is an agent's provisional one.
2. IV-81: may sin/cos take the outer of the two ends? The owner's "closed and warn" stays, but would no longer be reached for sin/cos. One double at most; one of three examples loses a true value.
3. IV-75 item 1: extend D-26 to keep every double a solution rounds to? Cost: five pins that want no `inf`.
4. IV-15: one box per connected unproved region instead of many? Changes public output; soundness is not at stake.
