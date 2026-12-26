export const meta = {
  name: 'bug-hunt-5',
  description: 'Fifth bug hunt: solver and derivatives in several variables, float remainders, cancel, mixed operands, each finding checked by a skeptic',
  phases: [{ title: 'Hunt', detail: 'areas the earlier hunts named as not covered' }, { title: 'Confirm', detail: 'one skeptic over all findings' }],
}
const COMMON = `Repo: multiinterval, a python interval library. Python is /usr/local/bin/python. In your worktree first run: git checkout -q --detach ${args.base}. Run everything from the worktree root with PYTHONPATH=. and check multiinterval.__file__ is your worktree's copy. The 4-core machine is shared with other agents: at most ONE cpu-bound process at a time, each script about a minute, a timeout on anything that may hang, no astronomically large powers. The delegation rules in CLAUDE.md do not apply to you: do the work yourself. Change and commit nothing, never push, never touch /home/user/multiinterval itself, never write board or decision records. Scratch files go in your worktree's .scratch/ .
Already known, do not report: tasks IV-66, IV-72 to IV-80, and ties between exact and float ends in minimum, maximum and cos (IV-79, being fixed) and what their files and logs in tasks/ list as open or fixed, np.array of the time classes, false gaps of all-float results (D-134).`
const BUGS = { type: 'object', required: ['bugs', 'covered'], properties: { covered: { type: 'string', description: 'what was checked with counts, and what was not' },
  bugs: { type: 'array', items: { type: 'object', required: ['title', 'repro', 'got', 'expected', 'why', 'severity'], properties: {
    title: { type: 'string' }, repro: { type: 'string', description: 'minimal runnable python' }, got: { type: 'string' }, expected: { type: 'string' },
    why: { type: 'string', description: 'the documented promise it breaks, with file or decision id' }, severity: { type: 'string', enum: ['wrong-answer', 'error', 'slow', 'docs'] } } } } } }
const VERDICTS = { type: 'object', required: ['verdicts'], properties: { verdicts: { type: 'array', items: { type: 'object', required: ['title', 'real', 'why', 'cause', 'fix'], properties: {
  title: { type: 'string' }, real: { type: 'boolean' }, why: { type: 'string' }, cause: { type: 'string' }, fix: { type: 'string' } } } } } }
const AREAS = [
  ['solver-autodiff', 'newton and solve with 3 or more variables, at extreme scales, with the elementary functions, powers, quotients and Dual or set exponents inside f, unbounded and multi-piece and half-open boxes, max_steps small, tol of odd types; derivative, gradient and jacobian of every function a Dual supports against MPFR or exact oracles (enclosure in the outward class, right values to nearest), decorations as the proof they claim, nested derivatives, errors for wrong input'],
  ['core-float-mod', '%, // and divmod of float, exact and mixed MultiInterval and OutwardMultiInterval sets against an exact Fraction oracle (value, open or closed, tightness, enclosure); cancel_minus and cancel_plus, the layer add, sub, mul, div, fma; the numeric functions of the layer; exp and log families and inverse trig on exact non-dyadic and very long exact arguments; to-nearest results of mixed operands for every binary op against the exact image rounded once; numpy ufunc methods (reduce, accumulate, outer, at, out=) on object arrays of sets; DateTimeInterval arithmetic with TimeDeltaInterval across time-zone changes'],
]
phase('Hunt')
const found = (await parallel(AREAS.map(([k, d]) => () => agent(`${COMMON}
Hunt for real bugs in one area: ${d}.
Read README.md, docs/charter.md, docs/criteria.md and docs/invariants.md first, so that you report only behaviour that breaks a documented promise, and grep docs/decisions/ and tasks/ for each candidate before reporting. Write your own independent oracles and generators; aim where the existing tests do not look. Report at most 8 bugs, each reduced to a minimal runnable repro you ran, most serious first, near-duplicates merged. An empty list is a fine answer.`, { label: `hunt:${k}`, phase: 'Hunt', isolation: 'worktree', schema: BUGS })))).filter(Boolean)
const all = found.flatMap(r => r.bugs)
log(`${all.length} candidate bug(s) from ${found.length} of 2 hunters`)
if (!all.length) return { covered: found.map(r => r.covered), bugs: [] }
const v = await agent(`${COMMON}
Try to refute each reported bug below. Run each repro, check the expected value by an independent computation, and search README.md, docs/decisions/, docs/criteria.md, CHANGELOG.md and tasks/ for a decision that makes the behaviour intended. For each: real or not, why, duplicate or not, how serious for a user, root cause with file:line, and the smallest fix (tried on a scratch copy where it is small).
${JSON.stringify(all)}`, { label: 'confirm:all', phase: 'Confirm', isolation: 'worktree', schema: VERDICTS })
return { covered: found.map(r => r.covered), bugs: all, verdicts: v ? v.verdicts : null }