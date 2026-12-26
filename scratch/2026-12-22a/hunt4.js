export const meta = {
  name: 'bug-hunt-4',
  description: 'Fourth bug hunt: the functions of the 1788 layer, time remainders, hashing, threads and settings, each finding checked by a skeptic',
  phases: [{ title: 'Hunt', detail: 'areas the earlier hunts named as not covered' }, { title: 'Confirm', detail: 'one skeptic over all findings' }],
}
const COMMON = `Repo: multiinterval, a python interval library. Python is /usr/local/bin/python. In your worktree first run: git checkout -q --detach ${args.base}. Run everything from the worktree root with PYTHONPATH=. and check multiinterval.__file__ is your worktree's copy. The 4-core machine is shared with other agents: at most ONE cpu-bound process at a time, each script about a minute, a timeout on anything that may hang, no astronomically large powers. The delegation rules in CLAUDE.md do not apply to you: do the work yourself. Change and commit nothing, never push, never touch /home/user/multiinterval itself, never write board or decision records. Scratch files go in your worktree's .scratch/ .
Already known, do not report: tasks IV-66, IV-72 to IV-78 and what their files and logs in tasks/ list as open or fixed, np.array of the time classes, false gaps of all-float results (D-134).`
const BUGS = { type: 'object', required: ['bugs', 'covered'], properties: { covered: { type: 'string', description: 'what was checked with counts, and what was not' },
  bugs: { type: 'array', items: { type: 'object', required: ['title', 'repro', 'got', 'expected', 'why', 'severity'], properties: {
    title: { type: 'string' }, repro: { type: 'string', description: 'minimal runnable python' }, got: { type: 'string' }, expected: { type: 'string' },
    why: { type: 'string', description: 'the documented promise it breaks, with file or decision id' }, severity: { type: 'string', enum: ['wrong-answer', 'error', 'slow', 'docs'] } } } } } }
const VERDICTS = { type: 'object', required: ['verdicts'], properties: { verdicts: { type: 'array', items: { type: 'object', required: ['title', 'real', 'why', 'cause', 'fix'], properties: {
  title: { type: 'string' }, real: { type: 'boolean' }, why: { type: 'string' }, cause: { type: 'string' }, fix: { type: 'string' } } } } } }
const AREAS = [
  ['layer-functions', 'what the ieee1788 layer and the decorated class do with the elementary functions, pow, atan2, hypot, min/max, overlap and the reverse ops (sin, cos, tan, cosh, pow, pown, the *_to_pair ones): soundness and tightness against MPFR through gmpy2 at enough bits, decorations and domains against the definitions of the standard, on empty, point, half-bounded, whole, subnormal and near-overflow input; and the same calls under MULTIINTERVAL_BACKEND=gmpy2 against the pure backend, for decorated, text and time classes too'],
  ['time-mod-config', '%, // and divmod of time sets against an exact integer-nanosecond model; the applicator / expand / map-like helpers and TruthSet logic of the core; step and slice functions, sizes and measures of mixed exact and float pieces; hashing against equality across every class and number type (int, bool, Fraction, Decimal if accepted, numpy scalars, floats with the same value); copy, pickle and subclassing of every public class; thread safety and re-entrancy of the caches, contexts and warning settings; behaviour under python -O, under warnings as errors (does an op leave state broken when its warning is raised?), and under sys.set_int_max_str_digits at its smallest value'],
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