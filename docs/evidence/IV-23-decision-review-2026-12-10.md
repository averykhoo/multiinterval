FROZEN 2026-12-12 (session 2026-12-12b): IV-23 closed; below, the plan as it stood

ACTIVE-PLAN: the owner's review list for IV-23; FROZEN once the owner has ruled.

# IV-23: review of the imported decisions D-1..D-87 (2026-12-10, session 2026-12-10b)

The autonomous part only. Every record is still PROVISIONAL or BUILT as imported: nothing was accepted, no actor was ruled
where the text is ambiguous. Each change below is an engine op that committed itself.

## Done

| record | op | what |
|---|---|---|
| D-37 | `decision supersede D-37 D-41` | D-37 (negative zero) is wholly replaced by D-41 (signed zero dropped); its own marker says "there is no signed zero in v2" |
| D-11 | `decision set title` | "power" -> "power: an integral exponent is pown, an interval or non-integral exponent is 1788 pow" |
| D-15 | `decision set title` | "licence" -> "licences: vendor all 19 ITF1788 files unmodified into tests/itf1788, none shipped in the wheel" |
| D-25 | `decision set title` | truncated sentence -> "python >= 3.12, because CPython 3.11 Fraction.__pow__ rounds a Fraction base to a float" |
| D-43, D-48, D-64, D-78, D-79, D-80, D-83, D-84 | `record amend` | actor read as owner, each amendment quoting the line that names the owner (the actor field itself is fixed at import) |
| D-31, D-40, D-42 | `record amend` | partial supersession or same-day amendment: stays BUILT, amendment names what replaced which part |
| D-33, D-34 | `record amend` | the text's "confirmed ... by the owner" points to D-35 (actor owner); actor left unrecorded |
| D-61, D-62 | `record amend` x2 | "PROPOSED ... awaiting the owner" noted, then corrected: D-18:13 and D-66 show the owner approved the category on 2026-09-27 |
| D-59, D-63 | `record amend` | same stale marker, noted |
| D-64, D-40 | `record amend` | a correction each: my first amendment named the wrong D-64 bullets (Q5, Q6 are the superseded ones) and an unverified clause on D-40 |

Titles checked and left: D-1..D-10, D-12..D-14, D-16..D-24, D-26..D-30, D-45, D-46 are specific enough to find the
decision by.

## One slip, fixed

`decision supersede` takes `old new`, not new-then-old. I first ran `decision supersede D-41 D-37`, which marked D-41
SUPERSEDED by D-37, the wrong way round (commit 44e1823). I restored the two files from 44e1823^ and ran `decision
supersede D-37 D-41` (commit b06eaaf). The wrong op line stays in `docs/ledger/ops.jsonl` (append-only). The task note
and the plan wrote the command in the wrong order; the order is D-37 then D-41.

## Left for the owner

1. `decision accept` for every record amended or retitled above, and for D-33/D-34 (confirmed by D-35).
2. Do D-67, D-69 and D-71 count as owner-actor? The owner asked for the work ("the owner asked for H3 first", "get the
   rest of h3 done"), but the build's choices are "each the session's default, open for the owner". Not ruled; amendments
   say so. D-78 confirms D19 whole (D-67), D21 except its (b) (D-69; its amendment first said D-78 confirmed D21, corrected), and D23 (a), (b), (d), (e) only (D-71): the owner has ruled on most of those choices, not all.
3. Whether the partly superseded D-31, D-40, D-64 should become SUPERSEDED (kept BUILT: the replaced part is small and
   the record still carries live rules).

## Fix round (2026-12-10)

Correction amendments: D-61 and D-62 (the "tighter than the vector" category is approved: D-18:13, D-66), D-78 (D-19..D-22 had no "awaiting" marker), D-69 (D-78 confirms D21 but (b)). Notes on D-59 and D-63. Owner item 3 removed. D-66 has an unrecorded actor and got no amendment (it is not on the triage list). Engine friction logged in `docs/context-engine-feedback.md`. The hand restore of D-37/D-41 is a hand edit of op-owned fields; the net state matches what the op gives.
