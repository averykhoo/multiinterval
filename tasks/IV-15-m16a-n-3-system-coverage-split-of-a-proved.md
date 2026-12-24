---
type: Task
id: IV-15
title: 'M16a: n = 3 system coverage, split of a proved-unique box, continuum output'
brief: n = 3 with two zeros costs over 120 s; a continuum costs up to 2n + 1 output boxes per box; output form never asked
pri: LATER
state: closed
deps: []
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-23c
updated: 2026-12-23c
status: deprecated
closed: 2026-12-23c
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "still owed", bullet 7 of 14. Source tag: M16a. The bullet below is verbatim.

* M16a: a constructed n = 3 system with two zeros costs more than 120 s, so n = 3 is covered by one
  constructed zero and the sphere only, with no random n = 3 test; whether a faster jacobian
  (Q12(a)) or a tighter form of `F` would change that is not measured. the natural path to a split
  of a box already proved unique was not found (pinned by a monkeypatched `_krawczyk` only). a
  continuum costs up to 2n + 1 output boxes per box of width `tol` (review F3); whether to output it
  differently (one box per connected unproved region) was never asked. `newton`'s own `width <=
  piece.wid() / 2` is left as M15 wrote it (archive plan §2 M16a)

## Log

- 2026-12-10b (claude-code/claude-sonnet-5-5): 2026-12-10 measured (1 core, 150 s cap, scripts in .scratch/backlog-2026-12-10/iv15/): n=3 one zero on [-6,6]^3 0.2 s; two zeros (sq 1/49 factor) on [-6,6]^3 still >150 s; same on [-1,1]^3 (no zero inside) 50 s, 2128 calls. Tighter F and faster jacobian not tried (library change). Split of a proved box found naturally (random search, 1 in 172 two-variable quadratics): F=(x^2-1/4-3y, y^2+1/3-3x) on [-1,1]^2, 0.14 s; gauss-seidel splits the krawczyk-proved box, one unique root results; pinned by tests/test_solve.py::test_a_proved_box_that_gauss_seidel_splits_is_a_natural_case (the proof-less piece is pruned here, so the unproved-piece claim stays pinned by the monkeypatched tests). Left for owner: continuum output form, faster jacobian (D-20a).
- 2026-12-10b (claude-code/claude-sonnet-5-5): Correction to the earlier Log line: F=(x^2-1/4-3y, y^2+1/3-3x) on [-1,1]^2 is NOT a gauss-seidel split. krawczyk proves the box, gauss-seidel returns one piece, and the magnitude split (solver.py bisection, y wide) bisects the proved box; the halves are re-solved and the zero re-proved. The test is renamed test_a_proved_box_that_is_bisected_is_a_natural_case and pins only that. A natural len(narrowed)>1 split of a proved box is still not found; the monkeypatched tests pin the unproved-piece claim.
- 2026-12-10b (claude-code/claude-sonnet-5-5): Wave 8: committed 1a71dc9 (gate itf+rest green on c:27abcd402381). Left open for the owner: the continuum output form (a public RootBox change) and a faster jacobian or tighter F (D-20(a) reopen); two-zero n=3 on [-6,6]^3 still over 150 s; no natural len(narrowed)>1 split of a proved box found.
- 2026-12-22a (claude-code/claude-opus-5-6): 2026-12-22: n = 3 built and verified (D-149, docs/evidence/IV-15-n3-2026-12-22.md): the two-zero system that took over 120 s takes 12 s. Left: how a continuum of zeros is output (owner), and splitting a box already proved unique.
- 2026-12-23c (claude-code/claude-opus-5-6): the output form is settled (D-158): solve keeps its many small unproved boxes for a curve of zeros. Left: the n = 3 system coverage and the split of a proved-unique box, for which no natural case is known
- 2026-12-23c (claude-code/claude-opus-5-6): closed: n = 3 is built (D-149), the output form is settled (D-158); no natural case for the split of a proved-unique box is known, so nothing is left to build (owner's go, on Fable's advice)
  residual risk: none
