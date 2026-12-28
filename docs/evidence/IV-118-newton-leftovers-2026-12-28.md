# IV-118: what newton leaves over: research, build and checks

FROZEN 2026-12-28 (session 2026-12-27d): IV-118 closed; below, the plan as it stood

ACTIVE-PLAN for IV-118 (session 2026-12-27d).

Owner's order: D-180, D-181. Every zero of f in X stays in a root; a root is `unique` only by a proof.

## how others return results

Read in the source or the manual of each. IntervalRootFinding.jl, Arb and INTLAB give two classes, proved and
possible, and the search is complete only over both; Ibex adds a list of boxes left when it stops; kv gives the proved
ones and drops the rest unless asked for them; pyinterval and Octave unite what touches and prove nothing. Few
verified ones unite leftovers (kv does; for IntervalRootFinding.jl it is an open request, issue 185). So: one tuple with `.proved`,
`.unproved`, `.enclosure` and `.stopped_early`, touching leftovers united, no option to drop the unproved: an empty
`.unproved` is what says the proved ones are all.

## why newton

It is the one method that proves both that there is no zero and that there is exactly one. Bisection by range only rules
out; Krawczyk (in `solve`) proves less per step in one variable; secant, Brent and the like prove nothing about the
rest of X. The proofs below are additions, not a replacement.

## the proofs built, and where they come from

| proof | source |
|---|---|
| f^(k) not 0: k zeros at most; f, .., f^(k-1) exactly 0 at a rational point: that is the only one | Rolle |
| sign changes of f, .., f^(k) at both ends: none or one zero | Budan-Fourier; Coste and others 2005 |
| f'' of one sign, with a point of the other sign (two zeros) or a tangent on the right side (none) | Collins-Loos 1976 |
| f exactly 0 at a kink, strictly monotone on each side | worked out here |
| F' exactly {0}: constant, so not split | worked out here |

A first form of the third, "f'' has one sign and the critical value the other, so two zeros", is wrong: `x**2 - 4` on
`[-2, 1]` has one, `x**2 - 1` on `[-1/2, 1/2]` none. It needs f'''s own strict sign at both ends.

Not possible for a black-box f: a zero of even order at an irrational point (Rump: verification solves well-posed
problems only; a small change of f moves the zero away). It stays unproved, as in every library read.

Looked at and left out: derivatives past the third (nested derivatives cost exponentially; a Taylor mode would not),
tracing a polynomial f and counting with Sturm (exact, and would settle the irrational double zeros of polynomials),
counting zeros in complex discs (Rump-Oishi; needs complex evaluation), cone trims (no measured case gained).

## measured: 2.3.0's results, the first round (`094641f`), the second (`0bee733`)

Roots, of them proved.

| f, X | 2.3.0 | first | second |
|---|---|---|---|
| `x**2 - 2*x + 1` on `[-10, 10]` | 9, 1 | 1, 1 | 1, 1 |
| `(3*x - 1)**3` | 1, 0 | 1, 0 | 1, 1 |
| `x - x.sin()` | 3, 1 | 3, 1 | 1, 1 |
| `(x - 1) * (x - 1 - 1e-15)` | 2, 1 | 2, 1 | 2, 2 |
| `1 - x.cos() - 1e-25` | 44, 0 | 42, 0 | 2, 2 |
| `(x**2 - 2)**2` | 2, 0 | 2, 0 | 2, 0 |
| `t.exp() - 3*t`, all reals | 4997, 2 | 3, 2 | 3, 2 |
| `abs(x) - x` on `[-1, 1]` | 6631, 0, 6 s | 1, 0, 6 s | 1, 0, 0.03 s |

`x*exp(x) + 1/e` keeps its 30 unproved roots (a double zero at -1 only up to the rounding of 1/e). Ordinary functions
(`x**2 - 2`, `sin`, a cubic) keep their roots, calls and times.

## checks of the first round, by an agent that did not build it

5019 random cases with known zeros and an oracle of its own: no zero lost, no wrong proof; 4220 of them also on 2.3.0:
never more roots than there. The oracle caught each of three planted bugs. Found, and mended in the second round: the
rule for an f that overflows gave up at once (`exp((t-100)**2) - exp((t-100)**2/2 + 1)` on `[0, 1000]`, `tol=1`: 2.3.0
proved both zeros), and three wordings.

`ci` 52197853528 at `094641f` failed only `test_package_exports_unchanged`: the pinned list of public names lacked
`Roots` and `RootBoxes`; added in `bcdf35d`.

## checks of the second round

By the same agent, at `0bee733`: 4008 random cases built to hit the new proofs (zeros of multiplicity 1 to 4, close
pairs, kinks, zeros on ends), 2500 parabolas and 5771 pieces given straight to them, 33 functions with a point where they
are undefined or not smooth, and 10035 values of f', f'' and f''' against python-flint: no zero lost, no wrong proof,
no overlap. On 752 shared cases 2.3.0 gave 11360 roots, the first round 1403, the second 1211 (474 proved, 407 before).

* Its planted bugs were caught, but for two in `_cut_back`, which random cases hardly reach. The repo's own tests
  missed two of three there as well, one of which can lose a zero. Added
  `test_a_proof_on_a_whole_piece_is_cut_back_without_losing_its_zero`: it fails on all three.
* Left as it is: a zero in a narrow window of an f that overflows all round is still found only down to six splits:
  `exp((t-3000)**2) - exp((t-3000)**2/2 + 1)` on `[0, 8000]` gives the whole of it as one unproved root (2.3.0 proved
  both zeros, in 26 s). The reference says so. More splits cost much: 31 s at eight for a case that takes 14 at six.
* `exp(t) - 3*t` over all the reals takes 0.16 s, not the first round's 0.04 (2.3.0: 9 s); `(t*t - 2)**2` 15% more time
  than 2.3.0, `1 - cos(t)` 17%.
* Two stale docstrings corrected.

`bbfe4f3` holds all of it: `ci` 52209715340 and `fuzz` x10 52209715366 green on the branch; `macos` 52209715353: 3.14
green, 3.12 got no runner. `master` moved to it on 2026-12-28.
