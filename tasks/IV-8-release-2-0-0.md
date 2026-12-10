---
type: Task
id: IV-8
title: Release 2.0.0
brief: 'Waits on x2-cosh-zero, from-cuts-reason, release-meta; owner 2026-09-26: release when everything is fully done'
pri: NOW
state: closed
deps: [IV-1, IV-2, IV-3, IV-28, IV-29, IV-30, IV-31, IV-32, IV-33, IV-34, IV-35, IV-36, IV-39, IV-45, IV-46, IV-51]
source: session 2026-11-02a
created: 2026-11-02
moved: 2026-12-10b
updated: 2026-12-10b
aliases: [H1]
status: deprecated
closed: 2026-12-10b
---

Imported 2026-11-02 (CE-11 adoption of intervals) from `HANDOFF.md` at fa4cf12, section "open items (ranked)", row 8 of 8 (id `H1`). The cells below are verbatim.

What: release 2.0.0 (`pyproject.toml` is `2.0.0.dev0`, no tag). before it: rows x2-cosh-zero, from-cuts-reason and release-meta (the licence, metadata, publish workflow and changelog with the release notes, D36), the CORE-MATH full check again if the scalar evaluator changes (clean at `7dd2c0d`), claiming `multiinterval` on PyPI (the first upload, by the publish workflow)

Status / blocker: waiting on those rows (owner, 2026-09-26: release "when everything is fully done")

Spec: `docs/decisions.md` D5, D17, D36, H1 in "owner answers to the open questions" (2026-09-26)

## Log

- 2026-12-03c (claude-code/claude-opus-5-5): Owner 2026-12-03 (D-92): a test release first, not 2.0.0 out of the gate; everything ready before any release. Version of the test release: the coordinator recommends 2.0.0rc1 (pip skips pre-releases by default; claims the name; leads to 2.0.0); awaiting the owner's pick.
- 2026-12-03c (claude-code/claude-opus-5-5): Owner 2026-12-03 picked 2.0.0rc1 for the test release (D-92 amendment): tag v2.0.0rc1 once IV-1..3 are done, verified and pushed; then 2.0.0.
- 2026-12-03c (claude-code/claude-opus-5-5): 2.0.0rc1 published 2026-12-03 11:08 from tag v2.0.0rc1 on bcd9ded (publish run 47025257228, 36 s); https://pypi.org/pypi/multiinterval/2.0.0rc1/json 200. CI on bcd9ded all green: ci 47019569565 (12m40s), fuzz 47019569585 (40m08s), tag ci 47025257077. Prepush on that src: fuzz-x10 itf 27798 + rest 7223 passed, gate:gmpy2 35021 passed.
  
  D-93 installed trial (sonnet reader; env multiinterval-pypi-trial, python 3.12, `multiinterval[test]==2.0.0rc1` from the index, removed after and confirmed absent): `tools/installed_trial.sh` gave `1 failed, 34912 passed in 773.79s`. The failure is tests/test_coremath.py::test_the_scalar_closure_is_read_from_the_source: it reads multiinterval/ source files via tools/coremath.py::closure(), which the installed run has none of by design (passes in the repo env). Harness, not package: before 2.0.0, add it to installed_trial.sh's skips beside test_gate_ledger.py and test_sabotage_tool.py. Wheel: 26 multiinterval/*.py + dist-info, nothing else. sdist from the index: 38 files (CHANGELOG.md, LICENSE, MANIFEST.in, PKG-INFO, README.md, pyproject.toml, setup.cfg, 26 modules, 5 egg-info); no tests/tasks/docs/tools/notes. PyPI metadata: requires_python >=3.12, MIT, project_urls all github.com/averykhoo/multiinterval, description is the README.
- 2026-12-03e (claude-code/claude-opus-5-5): 2026-12-03e: owner asked what to do before 2.0 and what to hide; fable review (read-only) at references/v2-surface-review-2026-12-03.md. Verdict: hide nothing; must-do = a stability paragraph naming the public set and marking the solver stack and allen_matrix/allen_relations provisional; Root/RootBox namedtuple -> frozen dataclass; Dual pickling/eq/hash; decide reductions' return type; EXACT_*_LIMIT documented as constants. Good-to-have: __version__, eval-able Cut/TruthSet reprs, degenerate_points frozenset. Not in 2.0: py.typed, module renames. Awaiting the owner's go.
- 2026-12-03f (claude-code/claude-opus-5-5): Owner, 2026-12-03, verbatim: "Yes file all of them but don't start just yet, tag them to the 2.0 release but if there are new things not needed for 2.0 then just file them for later". Filed IV-29..IV-36 as deps of IV-8; IV-37 (py.typed, 2.x) and IV-38 (property/method naming, 3.0) at LATER, no dep. IV-32 needs the owner's call on the reductions' return type. The version/CHANGELOG bump and the Beta->Stable classifier (owner's taste) stay in IV-8 itself.
- 2026-12-07c (claude-code/claude-opus-5-5): 2026-12-07c: full CORE-MATH check clean at 92ad545 (17959805 inputs, 0 mismatches, 3890 s on 6 jobs; a first run on 4 jobs was killed at the 2-hour background limit at 8600/8993 chunks, 0 mismatches). Left for 2.0.0: owner review of D-95..D-104 and RISK-2, the version/classifier/CHANGELOG bump, then docs/runbooks/release.md.
- 2026-12-09a (claude-code/claude-opus-5-5): 2026-12-09a: 2.0.0rc2 published (IV-49): IV-45 and IV-46 are on PyPI; installed trial 35799 passed, 1 deselected; CORE-MATH full check 0 mismatches. 2.0.0 itself waits on the owner.
- 2026-12-10a (claude-code/claude-opus-5-5): 2026-12-10a: owner, verbatim: "Get fable to check those decisions and lmk". Fable review (read-only) of D-114, D-115, D-117, D-118, D-119 at references/decision-review-2026-12-10.md: accept D-115 and D-119; accept D-114, D-117, D-118 with amendments to the record text; no correctness blocker. One missed stall site (log to a base near 1), filed as its own item; whether it blocks 2.0.0 is the owner's call. Decisions stay PROVISIONAL until the owner accepts.
- 2026-12-10b (claude-code/claude-opus-5-5): closed: IV-8: 2.0.0 released: tag v2.0.0 at 24117c2 (owner go D-121); ci 48467015707 and fuzz 48467015743 green; publish 48473965061 green; live on PyPI; installed trial from the index 35799 passed, 1 deselected, exit 0; wheel 31 entries, sdist 38 files, Production/Stable (D-122)
  residual risk: none
