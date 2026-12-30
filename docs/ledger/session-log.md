# Session ledger

Append-only, newest first, one entry per session (FRAMEWORK §7.1).

---

## 2026-12-30a · kind: close

- **follows:** 2026-12-29d
- **rows:** IV-92 (open: its reading is tracked now); IV-124 (open: two limits added); D-187
  (recorded)
- **receipts:**
  - guards: gate not run (records only, no code changed); context-engine lint: clean
  - read: the archive's README, ten of its reports, HANDOFF.md pushed state
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-29a
- **summary** (the owner digest):
  - archive/cloud-2026-12-26 is the tag archive-cloud-2026-12-26 (D-187); master is the only branch
  - What the archive held and no tracked file did is in
    docs/evidence/IV-124-cloud-archive-2026-12-30.md
- **Still owed:**
  - rerank: NEXT is empty
  - the owner's look at D-177
- **start head:** da984a9fb12d5db729f95ddb3c16a5c3aa2669b3

---

## 2026-12-29d · kind: close

- **rows:** IV-124 (filed, open)
- **receipts:**
  - guards: gate not run (records only, no code changed); context-engine lint: clean
  - read: orient, CLAUDE.md, HANDOFF.md pushed state, three sweep reports
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-29a
- **summary** (the owner digest):
  - The merged branch claude/intelligent-ritchie-rlqc0v is deleted on GitHub (owner's word)
  - The .scratch/ sweep: findings kept in docs/evidence (IV-124, IV-46 audit and plan, IV-69
    ruling); 1.5 GB moved to the Recycle Bin
- **Still owed:**
  - the owner's go to push these record commits to master
  - the owner's choice on archive/cloud-2026-12-26: turn it into a tag, or keep the branch
  - rerank: NEXT is empty
- **start head:** 9bb2a61a36dc8835c5df98312f1f9fee6de32cb6

---

## 2026-12-29c · kind: close

- **follows:** 2026-12-29b
- **rows:** IV-123 (filed)
- **receipts:**
  - guards: 70 passed (the two coremath test files); tools/lint.sh green; context-engine lint: clean
  - read: orient, IV-114
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-29a
- **summary** (the owner digest):
  - tools/coremath.py asks nothing of gitlab.inria.fr: pin and the upstream line are gone; one copy
    is kept (D-186, owner)
  - 2026-12-29b closed before the code and D-186 were committed (a citation order mistake); this
    session commits them
- **Still owed:**
  - ci and fuzz on the work branch, then the owner's go for master
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
- **start head:** 06c028dfa778a4a72bda947e9b34cb0fdec33669

---

## 2026-12-29b · kind: close

- **continues:** 2026-12-29a
- **rows:** IV-123 (filed)
- **receipts:**
  - guards: 70 passed (the two coremath test files); tools/lint.sh green; context-engine lint: clean
  - read: orient, IV-114
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-29a
- **summary** (the owner digest):
  - tools/coremath.py asks nothing of gitlab.inria.fr: pin and the upstream line are gone; one copy
    is kept (D-186, owner)
  - IV-123: look at CORE-MATH's newer worst cases, not before April 2027
- **Still owed:**
  - ci and fuzz on the work branch, then the owner's go for master
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
- **start head:** 71949e5802ed2df4ede1d8e1236c9ee3758e26e0

---

## 2026-12-29a · kind: close

- **continues:** 2026-12-27d
- **tasks:** IV-114
- **rows:** IV-114 (closed); IV-122 (promoted to NOW)
- **receipts:**
  - guards: 71 passed (the two coremath test files); tools/lint.sh green; context-engine lint: clean
  - read: orient, IV-114
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: 89a7ea2: 2026-12-27d's own close, records only; lint clean before it
- **summary** (the owner digest):
  - tools/coremath.py fetch takes the pinned files only from this repo's GitHub release (D-185,
    owner)
  - gitlab.inria.fr is asked only by status and pin; pin refuses its busy page and writes the next
    release's archive
- **Still owed:**
  - ci and fuzz on the work branch for this change, then master with the next change
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
- **start head:** 89a7ea293d4dce3dd53f118d574290fb25965e3c

---

## 2026-12-27d · kind: close

- **continues:** 2026-12-27c
- **tasks:** IV-116, IV-117, IV-119, IV-118, IV-121
- **rows:** IV-116 (closed); IV-117 (closed); IV-118 (closed); IV-119 (closed); IV-121 (closed);
  IV-120 (filed); IV-122 (filed); IV-114 (promoted to NOW)
- **receipts:**
  - guards: 38358 passed, 1 skipped on the installed 2.4.0; ci 52319700009 and fuzz 52319699983
    green at fa37b48; context-engine lint: clean
  - read: HANDOFF.md, orient, IV-116
  - granted: ASK-21
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - 2.4.0 is live on PyPI (tag v2.4.0 at fa37b48, D-183, D-184)
  - ASK-21 granted: "Okay"
  - the installed package passes the whole suite on 3.12.5; its files are the tag's source and
    nothing else
  - a fresh-user trial found nothing broken; three small gaps and a test deprecation are on IV-122
  - newton's results are tidied and better proved (D-181); time sets end at math.inf (D-182); a
    guide and an introduction in help()
- **Still owed:**
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
  - the records after fa37b48 are on the work branch, not on master
- **start head:** 20b9576f3c3c00f09d1d8d5da4f2d46fcb64d386

---

## 2026-12-27c · kind: close

- **continues:** 2026-12-27b
- **tasks:** IV-110
- **rows:** IV-110 (closed)
- **receipts:**
  - guards: gate on d5be004: 27878 passed, 10562 passed; docs phase green on 137d1af, docstrings
    only since; context-engine lint: clean
  - read: HANDOFF.md, IV-110, D-178
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: b5e63c9: handoff and close records only, markdown; its ci was green afterwards
- **summary** (the owner digest):
  - IV-110 built: README 592 to 97 lines, the detail in a doctested guide page on the docs site
    (D-178, owner)
  - help() texts for the bare public methods; the nine rounding reverse functions say when a float x
    gives {}
  - changelog upgrade notes in plain words; tests and layout notes moved to CONTRIBUTING.md
  - no behaviour change: the code without docstrings is identical; verified by a second agent, its 8
    findings fixed
- **Still owed:**
  - ci and fuzz on the work branch with IV-110, pushed at this close and watched
  - master's fuzz on 4a58ba2, still running
  - the owner's go for master with IV-110, then a release with IV-115, IV-112 and IV-110
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
- **start head:** b5e63c987d1112465f5e98c82910c71b1fb6247d

---

## 2026-12-27b · kind: close

- **continues:** 2026-12-27a
- **tasks:** IV-115, IV-112
- **rows:** IV-115 (closed); IV-112 (closed); IV-110 (NOW)
- **receipts:**
  - guards: fuzz x10 on 25dc7ac: 38435 passed, 0 failed, 0 errors, 0 skipped; floor 34415; ci green
    on 4a58ba2; CORE-MATH 0 mismatches; context-engine lint: clean
  - read: HANDOFF.md, IV-115, IV-112, D-175, D-176
  - asked: none (no ASK open)
  - granted: ASK-20
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - IV-115 fixed and IV-112 built, on the owner's "Okay to both"; both on master at 4a58ba2, in one
    push
  - D-177 (agent's call, PROVISIONAL): a 0 taken as a limit beside a float is a float, outward too;
    atan2 left as it is
  - open float ends: 30 to 60% less time than in 2.3.0, reverse ops a fifth to a third less;
    sqr_rev, sin_rev, expand unchanged
  - an old crash of mul_rev (unbounded set, bound outside the float range) is fixed too
  - IV-110 (first-user docs) moved to NOW by the agent, provisional: the owner may pick another
- **Still owed:**
  - master's ci, macos and fuzz on 4a58ba2, being watched
  - the owner's word on a release with IV-115 and IV-112
  - the owner's look at D-177
  - ASK-26 in context-engine: the owner's laptop copies
- **start head:** 2c6a66c3ca95a276a767a24ea3c7d1601312f989

---

## 2026-12-27a · kind: close

- **continues:** 2026-12-26e
- **rows:** IV-115 (filed, LATER)
- **receipts:**
  - guards: gate not run (records only, no code changed); context-engine lint: G-W5 only (NOW is
    empty)
  - read: the failed run 52040615306, ops.fma
  - asked: none (no ASK open)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-26e
- **summary** (the owner digest):
  - master's fuzz on 2.3.0 is red from an old mismatch in fma, in 2.2.0 too, both answers right:
    IV-115 filed
- **Still owed:**
  - the owner's pick for NOW
  - the records after the tag to master, on the owner's go
- **start head:** d2dfedd56b4b5603655348b1147c37b1dee3e41b

---

## 2026-12-26e · kind: close

- **continues:** 2026-12-26d
- **rows:** IV-106 (closed); IV-109 (closed); IV-113 (closed); IV-112 (filed, LATER); IV-114 (filed,
  LATER); IV-110 (comment)
- **receipts:**
  - guards: ci on f5f6181: 15 of 15 jobs green; fuzz x10 on a28fc25 (the same code): 38411 passed, 0
    failed; since then only markdown and records; context-engine lint: G-W5 only (NOW is empty)
  - read: orient, HANDOFF.md, BTN-1, IV-106, IV-109, D-175, D-176
  - asked: none (no ASK open; IV-109, the check and the release were asked and answered in chat)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - 2.3.0 is on PyPI (tag v2.3.0 at f5f6181): IV-106 closes open ends, IV-109 checks x first (D-175,
    D-176)
  - Checks: ci, macos, fuzz x10, CORE-MATH 0 mismatches; installed trial 38234 passed; fresh-user
    trial, nothing broken
  - Two older defects of the reverse ops are fixed in it: a lost solution, and a double that solves
    nothing
  - Speed was paid for it: IV-112 (LATER). CORE-MATH files kept in the release coremath-284b3b0:
    IV-114 (LATER)
  - master's fuzz at a0ff6c6 was red from a wrong test oracle, corrected in 2.3.0
  - NOW is empty and a rerank is due: the owner picks what is next
- **Still owed:**
  - the owner's pick for NOW
  - master's own fuzz run 52040615306 on f5f6181 was still running (the same code is green on the
    branch)
  - the records after the tag are on the work branch only: to master on the owner's go
- **start head:** 7bf8ed3b82ff84b0e34c96df2dffd6cdc3e19fc1

---

## 2026-12-26d · kind: close

- **continues:** 2026-12-26c
- **rows:** IV-106 (NOW, not started; its study tracked); IV-109 (open: the owner's answer); IV-92
  (note)
- **receipts:**
  - guards: gate not run (records only, no code changed); context-engine lint clean
  - read: orient, IV-106, IV-109, IV-92
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-26c
- **summary** (the owner digest):
  - Before the owner restarts the cloud environment: everything is pushed
  - IV-106's study and prototype: docs/evidence/IV-106-open-end-rule-study-2026-12-25.md
  - Scratch notes and 48 local agent commits: branch archive/cloud-2026-12-26 (never to be merged)
- **Still owed:**
  - the owner's answer on IV-109
  - the work branch's records to master, with 2.3.0 or on the owner's go
- **start head:** 2f988c43dd9e359355533f93439e84f3ba0cd076

---

## 2026-12-26c · kind: close

- **continues:** 2026-12-26a
- **rows:** IV-108 (closed); IV-106 (NOW, not started); IV-109 (LATER, new: decide with IV-106);
  IV-110 (LATER, new); IV-111 (SOMEDAY, new)
- **receipts:**
  - guards: 38 passed (test_prepush, test_typed); tools/lint.sh green; context-engine lint clean;
    38061 passed on the installed package
  - read: HANDOFF.md, orient, docs/runbooks/release.md, IV-108
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: 9e1d1e1: records only (the close of 2026-12-26a), engine lint clean before it
- **summary** (the owner digest):
  - 2.2.0 is on PyPI; the tag v2.2.0 at 9f09e2a was pushed from the owner's desktop
  - Installed suite: 38061 passed; the 10 failures were tests of tools/prepush.sh, absent from the
    trial folder, now left out
  - The trial script picked the old 2.1.1 tests at first (stale egg-info); fixed
  - Fresh-user trial: nothing broken; IV-109, IV-110, IV-111 filed
- **Still owed:**
  - the owner's decision on IV-109, with IV-106
- **start head:** 9e1d1e1e4520d39806929242483d532009c1ae6a

---

## 2026-12-26b · kind: foreign

- **commits:** 13cdd48 dependabot[bot]: actions/checkout from 5.1.0 to 7.0.1 in the four workflows that use it (#1);
  9c4b001 dependabot[bot]: actions/setup-python from 6.3.0 to 7.1.0 in the same four (#4);
  ba12962, 7dbbcbc, 827d95a, e46e7fd, ab6c4ca Claude: session 2026-12-23c's own work (IV-72, IV-81, IV-88, IV-91),
  committed by its building agents without the `Session:` trailer; already in that session's close
- **reconciled by:** 2026-12-26a

---

## 2026-12-26a · kind: close

- **continues:** 2026-12-23c
- **rows:** IV-94 (closed); IV-103 (closed: won't do); IV-75 (closed); IV-107 (closed); IV-106
  (NEXT, for 2.3.0); IV-108 (open: the owner's tag, then the trial); D-174, D-175 (recorded); ASK-17
  to ASK-19 (answered)
- **receipts:**
  - guards: not run locally (D-146): ci run 51898297467 and fuzz 51898297498 on master 9f09e2a
    green; test_reverse.py 261 passed; tools/lint.sh green; context-engine lint clean
  - read: orient, HANDOFF banner, D-26, D-40, D-47, D-155, IV-75, IV-94, IV-103, IV-106, IV-107,
    docs/runbooks/release.md
  - asked: none open: ASK-17 to ASK-19 were answered in chat
  - granted: ASK-19
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: 11c90f2: records only (the close of 2026-12-23c), engine lint clean before it
- **summary** (the owner digest):
  - ASK-19 granted: "But yes let's file the objections into 103 and close it as won't do for those
    reasons Then go do the rest of the things and get 2.2.0 ready for publication"
  - 2.2.0 is prepared and on master at 9f09e2a (ASK-19, used up); ci, fuzz x10, docs and macos are
    green there
  - IV-94 is in it: the far hull of a periodic reverse op, about 1 s to 5 ms at 1e300, results
    identical in a second agent's checks
  - CORE-MATH on the release code: 17959805 inputs, 0 mismatches; the sdist and wheel hold the same
    files as 2.1.1; type completeness 98.8%
  - D-174: a set never equals a number (IV-103 won't be done, the README says so); IV-75 and IV-107
    closed unchanged
  - D-175: IV-106, an open end closes when its double is in the exact set, is 2.3.0's main change
- **Still owed:**
  - the owner pushes the tag v2.2.0 on 9f09e2a
  - after publishing: the installed trial (D-93), then close IV-108
- **start head:** 11c90f2023bab2e350171b14e3f59478b8630e87

---

## 2026-12-23c · kind: close

- **continues:** 2026-12-23b
- **tasks:** IV-88, IV-72, IV-81, IV-75, IV-15, IV-90, IV-91, IV-95, IV-96
- **rows:** IV-15 (closed); IV-72 (closed); IV-81 (closed); IV-88 (closed); IV-90 (closed); IV-91
  (closed); IV-93 (closed); IV-95 (closed); IV-96 (closed); IV-97 (closed); IV-98 (closed); IV-99
  (closed); IV-100 (closed); IV-101 (closed); IV-102 (closed); IV-104 (closed); IV-105 (closed);
  IV-75 (open: item 1 only, the owner's choice); IV-92, IV-94, IV-103, IV-106, IV-107 (new, open);
  D-158 to D-173 (recorded); ASK-4 to ASK-16 (answered)
- **receipts:**
  - guards: not run whole locally (D-146); CI on a6f0374 (same code as ebd8c89): ci, macos, fuzz x10
    green; on master at ebd8c89: ci and fuzz green, macos no runner; context-engine lint clean
  - read: HANDOFF, orient, procedures.md, the task and decision records
  - granted: ASK-12, ASK-16
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-22a
- **summary** (the owner digest):
  - ASK-12 granted ("Okay push"): IV-96 and IV-97 merged to master at the owner's go
  - ASK-16 granted ("Okay to merge"), used up: master is ebd8c89; its ci, fuzz x10 and docs are
    green, macos got no runner (0 steps)
  - The Fable behaviour review (D-173) is built and independently checked: IV-99 to IV-102, IV-104,
    IV-105 and the wide-x hull end of IV-75
  - The changelog's Unreleased part is rewritten and checked against 2.1.1; 2.2.0 is ready to
    prepare
  - Open, none urgent: IV-75 item 1 and IV-106 are the owner's choices; IV-94 after 2.2.0; IV-103
    for 3.0; NEXT is empty, so a rerank is due
- **Still owed:**
  - the owner's go to prepare 2.2.0 (the owner pushes the tag); tools/coremath.py check before the
    tag
  - rerank: NEXT is empty
  - reconcile the Dependabot commits 13cdd48 and 9c4b001
- **start head:** 9e4d0cc89602dca83f4397a74c46d7e5bb70d4c2

---

## 2026-12-23b · kind: close

- **continues:** 2026-12-23a
- **rows:** ASK-3 (granted), IV-72 (NOW to NEXT), IV-81 (LATER to NEXT), IV-88 (LATER to NOW)
- **receipts:**
  - guards: not run locally; on the branch CI ci, macos and fuzz x10 green at 5cad008, ci green at
    4473c90; context-engine lint clean
  - read: HANDOFF, procedures.md, the workflows
  - granted: ASK-3
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-22a
- **summary** (the owner digest):
  - IV-89 merged to master on the owner's one-off permission (ASK-3): "okay"
  - Board reranked by one agent and checked by another: IV-88 NOW, IV-72 and IV-81 NEXT; no drops.
    The charter has no Next milestone section, so no Last rerank line was written
  - Four choices put to the owner in chat: IV-72, IV-81, IV-75 item 1, IV-15
- **Still owed:**
  - see master's ci and fuzz finish after the merge
  - the owner's answers on IV-72, IV-81, IV-75 item 1, IV-15, and whether to build IV-88 now
  - the owner's go for the CORE-MATH check and a release
- **start head:** 5cad008c6829533e3fedd92a88640d1fbbd7a71c

---

## 2026-12-23a · kind: close

- **continues:** 2026-12-22a
- **rows:** IV-89 (closed)
- **receipts:**
  - guards: 502 passed (tests/test_functions.py), 33 passed (isotone, fuzz profile), lint: green;
    whole gate left to CI
  - read: HANDOFF, CLAUDE.md, the fuzz log
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-22a
- **summary** (the owner digest):
  - Branch merged to master (b8524f2) on the owner's go; ci and docs green, macOS got no runner,
    fuzz x10 red on test_isotone[exp10]
  - IV-89: the test's oracle was wrong, not the library; fixed on the branch
- **Still owed:**
  - see ci and fuzz x10 finish on the branch, then the owner's go to merge IV-89 to master
  - the owner's go for the CORE-MATH check and a release
- **start head:** b8524f24ddc4af2d0cdf9ba5744c4a8f2bfdf366

---

## 2026-12-22a · kind: close

- **rows:** IV-26, IV-55, IV-65, IV-67..71, IV-73, IV-74, IV-76..80, IV-82..87 (closed); IV-72 (NOW,
  waits for the owner); IV-81, IV-88 (filed, open)
- **receipts:**
  - guards: CI on 2f55e2a: 37512 passed, 2 skipped (ci 51230932990, every job green); fuzz x10
    51229948385 green on 616a6d6, the same code; macOS got no runner for it, green on 2258d93;
    context-engine lint clean
  - read: orient, HANDOFF.md, the board, the tasks' records and the decisions they cite
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - 21 tasks closed on claude/ecstatic-euler-uypenz: to nearest, operands mixing float and exact
    ends no longer lose the value at a closed end in + - expand fma hypot % // the functions and the
    reverse ops; derivative, pandas and size fixes; TestFloat checks; Python 3.12.5 minimum
  - D-148 to D-157 are PROVISIONAL and wait for the owner's review; so do D-134, D-138, D-139, D-144
  - open for the owner: all-float + - * / % ** results (IV-72), D-26 (IV-75 item 1), the cos fix
    against D-116 (IV-81), IV-15's output form
  - nothing went to master and nothing was released: both need the owner's go
- **Still owed:**
  - owner: go for merging the branch to master
  - owner: go for the next release
  - owner: whether to run the full CORE-MATH check (the scalar evaluator changed)
  - owner: AC-15's wording
  - owner: session 2026-12-14a is still open
- **start head:** de52378d2d15341153a74f5078fb8225dd3ecfb5

---

## 2026-12-14a · kind: abandoned

- **opened:** 2026-12-14T09:16:44+08:00 by claude-code/claude-opus-5-5
- **start head:** 404de29e089ea52f41f2b591810ee1a95fba42c8
- **tasks:** IV-69, IV-54
- **abandoned:** 2026-12-23c: never closed or paused; last active 2026-12-14T16:27:54+08:00, 3
  closes or pauses since
- **derived digest:** 4 commits with `Session: 2026-12-14a` (de52378, 1ae0775, 852ef77, 228c7fa);
  `Closes:` IV-54; 10 op log lines

---

## 2026-12-12b · kind: pause

- **follows:** 2026-12-12a
- **rows:** IV-69 (fix committed 8b35b01, not released); D-138 (option A, built); D-139 (new,
  PROVISIONAL); IV-54 (2.1.0 published, open until 2.1.1)
- **deferred:** 2.1.1 bump, prepush, push, tag, publish, installed trial; close IV-69/IV-54; banner;
  clean close (see PAU-2)
- **start head:** 6fbdbbfd4ea4dcfb67860bba8d30b5bfee0b0cb7

---

## 2026-12-12a · kind: close

- **tasks:** IV-60, IV-37
- **rows:** IV-60 (closed: lint toolchain in CI, RISK-17); IV-37 (closed: reverse overloads,
  verifytypes 98.8%, RISK-18); IV-61 (filed: load-sensitive 0.5 s bound); IV-59 (comment: Dependabot
  runs hang ci_watch.sh); S-1 (owner words); D-127 (accepted, covered by S-1, 2 parts flagged)
- **receipts:**
  - guards: commit: the gate is green on this code (itf by fuzz-x10:itf, gate:itf; rest by
    fuzz-x10:rest); gate:itf 27878 passed; context-engine lint: clean
  - read: orient, CLAUDE.md, the contract, procedures § Clean close, IV-37, IV-59, IV-60
  - asked: none raised
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-09a
- **summary** (the owner digest):
  - Lint adopted (D-127): ruff (bug-finding rules), pyrefly with a baseline beside mypy, zizmor;
    tools/lint.sh runs locally and as ci.yml's lint job; ty rejected (noisier); pyright
    --verifytypes is a manual release check.
  - Pushed 135de76..308b638 (lint) and 308b638..24998fc (IV-37) on your go; prepush green on each
    (the first try lost one 0.5 s timing bound under load, IV-61); CI ci + lint + fuzz green on
    both.
  - IV-37 tested the new checks for real: reverse functions overloaded (decorated in ->
    DecoratedInterval), verifytypes 81.6% -> 98.8%, pyrefly baseline 25 -> 9, an assert_type probe
    makes lint catch a wrong stub; no real bug found by any tool.
  - Flagged on D-127: lint is not in tools/gate.py's ledger (CI catches a skipped run); actions
    pinned by SHA with dependabot.yml for github-actions: it already opened PRs #1-#4 (major bumps),
    each merge yours.
  - ci_watch.sh never exits when Dependabot runs exist (logged on IV-59); watchers read verdicts
    from gh directly.
  - Unpushed: records and prose commits after 24998fc (D-127 amendment, closes, CLAUDE.md/testing
    skill figures); docs only, push when convenient.
  - NOW is empty (G-W5): pick one; IV-54 (2.1.0 release) is the natural one.
- **Still owed:**
  - owner: CORE-MATH full check after the IV-37 evaluator annotations (now, or with IV-54)
  - owner: Dependabot PRs #1-#4 (action major bumps): merge or close
  - owner: pick NOW (G-W5); review the IV-37 overloads (agent call) and RISK-17, RISK-18
  - owner: push the docs-only commits after 24998fc
- **start head:** b4e649596a78a0bd07bdeaf0a7990947ecc25c85

---

## 2026-12-11a · kind: close

- **follows:** 2026-12-10b
- **rows:** IV-53 (closed: pushed 135de76, CI green); IV-54 (filed, NEXT: 2.1.0 release, not
  published); IV-55 (filed: user docs, LATER); IV-56, IV-57, IV-58 (closed: oracle bugs, not
  library); IV-10, IV-52, IV-18, IV-19, IV-11 (closed); IV-37 (mypy 98->0, owner halves open);
  IV-47, IV-16 (decisions D-125, D-126); IV-23 (amendments); IV-59 (filed)
- **receipts:**
  - guards: fuzz-x10:itf 27878 passed, fuzz-x10:rest 8348 passed 1 skipped, gate:gmpy2 36226 passed
    1 skipped, docs green on 135de76; lint: G-W5 only (NOW empty, owner's pick)
  - read: orient at compaction; .scratch/owner-brief-2026-12-11/context.md and fable-recs.md; task
    show IV-10/37/52/56/57/58 via agents
  - asked: none raised as ASK records; in chat: version (answered: 2.1.0, D-124), push (answered:
    yes, D-124), Everything indexer / other sessions load (open)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-09a
- **summary** (the owner digest):
  - Pushed 24117c2..135de76 to master on your go (D-124); prepush green on that commit, CI ci + fuzz
    both green. Not published: 2.1.0 is IV-54 (NEXT).
  - Worktrees cleaned up (yours plus every agent worktree of today); master is the only branch.
  - Board: IV-37 mypy 98->0 (no runtime change, verified); IV-52 installed trial takes tests from
    the tag; IV-10 float tests now compare ends (6/6 sabotages red); IV-18/19/11 closed; D-125,
    D-126 written; IV-23 amendments; CHANGELOG/README lines.
  - Prepush found 3 red tests, all oracle bugs, library right each time: IV-56 pow (libm oracle),
    IV-57 hypot overflow decoration, IV-58 add with an all-exact pair; each fixed, pinned,
    sabotage-proven, independently verified.
  - Prepush is unreliable under load (0xC0000142 process-start failures, a 4 s timing bound; CPU at
    100%, Everything indexer ~61k CPU-s); pausing the indexer for prepush would help (RISK-16).
  - All agent calls are PROVISIONAL for your review: D-125, D-126, the IV-23 amendments, IV-56/57/58
    verdicts, IV-52/IV-10 designs, the IV-18/19/11 closes (fable-recs 2026-12-11).
  - NOW is empty (G-W5): pick one; the natural one is IV-54, the 2.1.0 release.
- **Still owed:**
  - owner: publish 2.1.0 when ready (IV-54: CORE-MATH full check first, then tag and installed
    trial)
  - owner: pick NOW (G-W5); review PROVISIONAL D-122, D-125, D-126 and today's agent calls
  - owner: IV-37 halves (mypy in CI? reverse() return types; CORE-MATH), IV-15 continuum form, IV-21
    conda env, IV-26 CI matrix push, IV-7, IV-38, IV-55 docs when wanted
  - owner, optional: CLAUDE.md § publish line on the installed trial's git-archive ref
- **start head:** 02250b23d72bb1d653522676858e3bfe4a9aed88

---

## 2026-12-10b · kind: close

- **continues:** 2026-12-10a
- **rows:** IV-8 (closed: 2.0.0 released); IV-50, IV-14, IV-42, IV-17, IV-48, IV-47 (closed); IV-27,
  IV-43, IV-10, IV-15, IV-37, IV-11, IV-23, IV-18 (partial, left open); IV-52 (filed)
- **receipts:**
  - guards: gate:itf 27878 passed, gate:rest 8344 passed 1 skipped (on HEAD's code); lint: G-W5 only
  - read: orient, HANDOFF.md, the IV task files
  - asked: none raised in chat
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-09a
- **summary** (the owner digest):
  - 2.0.0 released and installed-trial verified (D-121); fable's D-114..D-119 review accepted and
    docs updated before it.
  - Backlog after 2.0 built in 10 verified waves, all local commits: IV-50, IV-48, IV-47, IV-17,
    IV-42, IV-14 closed; others partial with owner halves noted in their tasks.
  - IV-47: sorted early exit for sin/cos/tan/cot and scalar %/divmod (47f27c8); sin 739->2 ms, x%10
    124->3 ms on a wide piece beside huge ends; covered PrecisionLimitWarnings dropped, even under
    an error filter (agent call, flagged).
  - Nothing pushed since 24117c2: 2.0.1 release and push are the owner's (gate:gmpy2 and fuzz x10
    needed first: elementary.py changed).
  - NOW is empty (G-W5): owner picks the next item.
- **Still owed:**
  - owner: CORE-MATH full check? (elementary touched by IV-50, IV-48, IV-19)
  - owner: 2.0.1 release and push of the local commits
  - owner: pick NOW (G-W5); review D-122 PROVISIONAL
  - owner: IV-7, IV-38, IV-21 (conda env), IV-26 (CI matrix push), owner halves of
    IV-11/15/18/19/23/37/10, IV-41 empty-list sign, IV-16 M(2)**2**60 derivative, IV-52
- **start head:** 2f8a5856d3ee403ab2b4e391426d863c3ba5fbd2

---

## 2026-12-10a · kind: close

- **rows:** IV-8 (commented: fable review of D-114..D-119); IV-50 (filed at NEXT)
- **receipts:**
  - guards: pytest not run: only prose changed, and tools/gate.py status --require commit exits 0
    (gate, fuzz x10 already green on this code); context-engine lint: clean
  - read: HANDOFF via orient; IV-8 and deps; references/decision-review-2026-12-10.md
  - asked: none (no open questions)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-09a
- **summary** (the owner digest):
  - Owner: "Get fable to check those decisions and lmk". Fable review (read-only) at
    references/decision-review-2026-12-10.md: D-115, D-119 accept; D-114, D-117, D-118 accept with
    amendments to record text; no correctness blocker for 2.0.0. Missed stall site (log to a base
    near 1, time only) filed as IV-50; before 2.0.0 (rc3) or 2.0.1 is the owner's call.
- **Still owed:**
  - owner: accept D-114..D-119 (with or without fable's amendments); owner: IV-50 before 2.0.0 or in
    2.0.1; owner: 2.0.0 (IV-8) go
- **start head:** 8fdcbf9d42883acc23e71bd3d3a45b814b8b6f1a

---

## 2026-12-09a · kind: close

- **continues:** 2026-12-08b
- **tasks:** IV-49
- **rows:** IV-49 (closed: 2.0.0rc2 on PyPI); IV-8 (commented); ASK-2 (granted)
- **receipts:**
  - guards: gate:itf PASSED (27878 passed, 64 s, rc=0); gate:rest PASSED (8030 passed, 784 s, rc=0);
    fuzz-x10:itf 27878 passed; fuzz-x10:rest 8030 passed; gate:gmpy2 35908 passed; lint: clean
  - read: orient (via the continued session 2026-12-08b); docs/runbooks/release.md;
    tools/installed_trial.sh; tools/coremath.py
  - asked: none raised; ASK-2 granted in chat
  - granted: ASK-2
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - Owner, ASK-2: "okay to core math but maybe just 1 or 2 jobs, i need cpu for other things for
    now. and okay to rc2".
  - CORE-MATH full check on IV-46's evaluator, 2 jobs: every pinned input (17959805 x3), 0
    mismatches; the first run hit the 2-hour tool limit at 83%, the rest ran as a second part
    (references/coremath-runs.tsv).
  - 2.0.0rc2 released: gate, prepush on 2 workers (x10 fuzz, gmpy2), master pushed to 8aa5707, ci
    and fuzz green, tag v2.0.0rc2, publish green, live on PyPI.
  - Installed trial from PyPI (python 3.12): 35799 passed, 1 deselected, exit 0; artifacts hold only
    the 26 modules and metadata; env removed.
  - Still for owner review: D-114, D-115, D-117, D-118, D-119 (PROVISIONAL). Next: 2.0.0 itself
    (IV-8) on your word.
- **Still owed:**
  - owner: review D-114, D-115, D-117, D-118, D-119 (PROVISIONAL)
  - owner: 2.0.0 (IV-8) when you are ready
- **start head:** ac0ddefbc02a9cda9b67490c32b575503dfdf625

---

## 2026-12-08b · kind: close

- **continues:** 2026-12-08a
- **tasks:** IV-46
- **rows:** IV-46 (closed: waves 1-4 in 43b4957, a24eb57, 4844089, abec0b3, 67965d8; RISK-3 filed);
  IV-47 (filed, LATER); IV-48 (filed, LATER); D-113..D-119 (recorded)
- **receipts:**
  - guards: gate:itf PASSED (27878 passed, 60 s, rc=0); gate:rest PASSED (8030 passed, 831 s, rc=0);
    gate:gmpy2 PASSED (35908 passed, 234 s, rc=0); lint: clean
  - read: orient; CLAUDE.md; docs/framework/contract.md; IV-46; D-105..D-119; the IV-45 and IV-46
    evidence files
  - asked: none raised this session as ASK records; OQ-1..OQ-5 asked in chat and recorded in
    D-116/D-117
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - IV-46 is built and closed: every stall-prone computation (pow, named functions, atan2, the
    reverse trig ops, the end-compare corner) shares one private metered budget (2**36) and gives up
    with a loud PrecisionLimitWarning one ulp out.
  - Before the give-up: wave-1 speedups (Chudnovsky pi, integer floors/roots, log bracket; 8.1 s to
    0.37 s, 59.5 s to 1 ms), detect-first rows, and a periodic residual x - k pi/2 (D-119) that
    answers long exact trig arguments tightly; huge literals become float enclosures with
    PowerLimitWarning (D-117/D-118).
  - Wave 4 documented it (errors.py, backend.py, README, CHANGELOG since 2.0.0rc1); two verifier
    rounds caught wrong figures, all fixed. The IV-45 evidence row 'pow UP settles tight in 0.47 s'
    was a warm-cache mismeasure: UP has always given up (a test has pinned that since ffe488d);
    corrected in the wave-4 evidence, idea filed as IV-48.
  - For owner review (PROVISIONAL, flagged, not sent to an arbiter): D-114, D-115, D-117 (OQ-1
    coerce literals; OQ-4 IV-46 blocks 2.0.0 via an rc2), D-118, D-119.
  - Not pushed: HEAD is about 30 commits past origin/master; a push needs tools/prepush.sh (x10 fuzz
    plus gate:gmpy2) and the owner's go. Then 2.0.0rc2 before 2.0.0 (IV-8, D-117).
  - The scalar evaluator changed since the last full CORE-MATH check (2026-12-07 at 92ad545): ask
    the owner whether to run tools/coremath.py check (about 65 min at 4 jobs).
- **Still owed:**
  - owner: review D-114, D-115, D-117, D-118, D-119 (PROVISIONAL)
  - owner: push on your go (tools/prepush.sh first: x10 fuzz, gate:gmpy2)
  - owner: run the full CORE-MATH check (tools/coremath.py check --jobs 4)? the scalar evaluator
    changed
  - then 2.0.0rc2 (D-117), then IV-8 Release 2.0.0
- **start head:** a2a31a29d9f204f0caef9ae385db573595899e86

---

## 2026-12-08a · kind: close

- **tasks:** IV-45
- **rows:** IV-45: built, verified x3, committed ffe488d, closed; RISK-2: retired; IV-46: filed
  (LATER); D-95..D-104: accepted (covered by D-105)
- **receipts:**
  - guards: gate:itf PASSED 27878, gate:rest PASSED 7305, gate:gmpy2 PASSED 35183 on c:ffe488d's
    code; tools/gate.py status --require commit rc=0; lint clean
  - read: HANDOFF via orient; D-95..D-104; RISK-2
  - asked: none (no open questions; owner choices asked in chat and recorded as D-107, D-109, D-111)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Owner accepted D-95..D-104 (D-105). Built IV-45 (RISK-2): pow no longer stalls near a rounding
    boundary; a deterministic metered work budget (1<<36, private, D-108/D-112, fable) stops it,
    DOWN/UP give the outward neighbour, NEAREST the even one, with a new loud PrecisionLimitWarning
    (D-110). Committed ffe488d after three verified rounds; RISK-2 retired. Filed IV-46: named
    functions stall the same way on tiny exact arguments. For owner review: D-106, D-108, D-110,
    D-112 (PROVISIONAL; D-110 adds the public name PrecisionLimitWarning). Not pushed: a push needs
    the x10 fuzz (prepush) and the owner's go.
- **Still owed:**
  - owner: review D-106, D-108, D-110, D-112; decide whether IV-46 blocks 2.0.0; push (prepush x10
    fuzz first) on the owner's go; then the 2.0.0 bump (IV-8)
- **start head:** b6066d898e3a96d6d93ac4429fbc0349802bcb83

---

## 2026-12-07c · kind: close

- **rows:** push 4186590 (ci 47795457605 green, fuzz skipped by paths-ignore); IV-44 (filed, LATER,
  owner words); IV-8 (commented: CORE-MATH clean, what is left); IV-27 (commented: recurred on
  4186590)
- **receipts:**
  - guards: tools/gate.py status --require commit: rc=0, the gate is green on this code (gate:itf
    27878 passed, gate:rest 7289 passed, 2026-12-07 13:04/13:06); context-engine lint: clean
  - read: orient; IV-8; D-95..D-104 headers; RISK-2; docs/runbooks/procedures.md § Clean close;
    context-engine DEC-161, ASK-26
  - asked: none (orient listed none)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
  - pushed: 4186590: pushed before session start 2026-12-07c, on the owner's go; ci 47795457605
    success, fuzz skipped
- **summary** (the owner digest):
  - Pushed master 2839798..4186590 on the owner's go (records only); CI green, fuzz skipped (IV-27).
    Full CORE-MATH check clean at 92ad545: 17959805 inputs, 0 mismatches, 3890 s on 6 jobs; a first
    run was killed at the harness's 2-hour background limit at 8600/8993 chunks. Owner: split the
    check into resumable parts, jobs sized by CPU load: filed IV-44 (LATER). The 2-hour limit went
    into docs/context-engine-feedback.md. ASK-26 (context-engine): owner re-confirmed delete; only
    C:/Users/user/intervals-backup-2026-11-02 was left, sent to the Recycle Bin. Left for 2.0.0
    (IV-8): owner review of D-95..D-104 and RISK-2, then the version/classifier/CHANGELOG bump and
    release.md.
- **Still owed:**
  - owner: push 92ad545 and this close (records only) owner: review D-95..D-104 and RISK-2; 2.0.0
    bump, classifier and tag wait for the owner
- **start head:** 41865903ba9859e46ebe7833ebc0d0d67cc01319

---

## 2026-12-07b · kind: close

- **continues:** 2026-12-07a
- **rows:** push 2839798 (ci green, fuzz green); IV-40, IV-41, IV-42, IV-43 (filed, LATER)
- **receipts:**
  - guards: gate not run this session: push gate was prepush on 99392ce (fuzz-x10 27878+7289 passed,
    gate:gmpy2 35167 passed); lint clean
  - read: session 2026-12-07a close, tools/gate.py status --require push
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Pushed master bcd9ded..2839798 on the owner's go after prepush exited 0; CI ci run 47769340780
    and fuzz run 47769340802 both green.
  - Filed IV-40..IV-42 (signed-zero gaps in the ieee1788 layer and README) and IV-43 (ci_watch.sh
    missed finished runs).
- **Still owed:**
  - local commit 513ca79 and this close are unpushed (records only)
  - whether to run the full CORE-MATH check (elementary.py changed since 2026-10-08)
  - review D-95..D-104 and RISK-2; 2.0.0 bump, classifier and tag wait for the owner
- **start head:** 1a267472b0e16ee781d28d0b649a5bef9f0bb6fa

---

## 2026-12-07a · kind: close

- **tasks:** IV-28, IV-29, IV-30, IV-31, IV-32, IV-33, IV-34, IV-35, IV-36, IV-39, IV-5, IV-4, IV-6,
  IV-9, IV-22
- **rows:** IV-28 (closed); IV-29 (closed); IV-30 (closed); IV-31 (closed); IV-32 (closed); IV-33
  (closed); IV-34 (closed); IV-35 (closed); IV-36 (closed); IV-39 (closed); IV-5 (closed); IV-4
  (closed); IV-6 (closed, won't do); IV-9 (closed, close only); IV-22 (closed, close only); PAU-1
  (resumed)
- **receipts:**
  - guards: gate:itf 27878 passed, gate:rest 7289 passed, fuzz-x10 27878+7289 passed, gate:gmpy2
    35167 passed on 99392ce; lint clean
  - read: PAU-1, docs/evidence/IV-8-surface-work-2026-12-07.md, agent reports in .scratch
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Resumed PAU-1: the 15 IV-8 surface items are committed (b5ef996) and closed; gate fix to a
    coremath test wrapper rode along.
  - Prepush first failed gate:gmpy2 (IV-5 fallback tests spied past backend.fast); fixed in 99392ce,
    verified with sabotage; prepush now exits 0.
  - D-97..D-104 recorded PROVISIONAL (agent calls), plus D-95/D-96 (fable rulings): awaiting owner
    review; RISK-2 fields for IV-5 were filled by an agent.
  - Answered: signed zero is dropped in the core (D-41); ieee1788 keeps it only in inf/sup and
    exact-zero-down reductions; nearest-rounded gaps remain.
- **Still owed:**
  - push master (prepush green on 99392ce): needs the owner's go, then a CI watcher
  - whether to run the full CORE-MATH check (elementary.py changed since 2026-10-08)
  - review D-95..D-104 and RISK-2; planner call 8 (ieee1788.dot underflow -0.0) not filed; 2.0.0
    bump and classifier wait for the owner
- **start head:** ac79a1a951406bd100a8c07a8b54f6a2f35b7ea8

---

## 2026-12-06d · kind: pause

- **continues:** 2026-12-06c
- **tasks:** IV-28, IV-29, IV-30, IV-31, IV-32, IV-33, IV-34, IV-35, IV-36, IV-39
- **rows:** IV-28..IV-36, IV-39, IV-5, IV-4: built and opus-verified, uncommitted; IV-6, IV-9,
  IV-22: close only; IV-8: D-95, D-96 ruled (fable, PROVISIONAL); PAU-1
- **deferred:** full gate, provisional decisions, commit and task closes, prepush and push (owner's
  go), CORE-MATH ask; see PAU-1 and docs/evidence/IV-8-surface-work-2026-12-07.md
- **start head:** d75982a978ea71313a4ec6dfc6bb76513db72b4b

---

## 2026-12-06c · kind: close

- **continues:** 2026-12-06b
- **rows:** none
- **receipts:**
  - guards: gate not run: no code changed this session; tools/gate.py status --require commit exit 0
    at 2026-12-06a (gate:itf passed=27798, fuzz-x10:rest passed=7223 on this code)
  - read: task show IV-8, IV-28..IV-36
  - asked: none (no open questions)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Owner asked whether 2.0 or its deps need them. Read IV-8 and IV-28..IV-36: owner calls owed are
    the go to start IV-29..IV-36 (owner 2026-12-03: 'don't start just yet'), IV-32's reductions
    return type, IV-8's Beta->Stable classifier, and push/tag permission; the rest is agent work.
    Answered in chat; no records changed.
- **Still owed:**
  - nothing
- **start head:** f365fc9ce92a94138b179b51ae2f6d3ca60345fd

---

## 2026-12-06b · kind: close

- **continues:** 2026-12-06a
- **rows:** none
- **receipts:**
  - guards: gate not run: no code changed this session; tools/gate.py status --require commit exit 0
    at 2026-12-06a (gate:itf passed=27798, fuzz-x10:rest passed=7223 on this code)
  - read: task list
  - asked: none (no open questions)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Owner asked: clean up the paper, list the board. .scratch/papers/ (paper.pdf, assessment.md of
    arXiv 2609.37693; verdict already in 2026-12-06a's entry) sent to the Recycle Bin. Board listed
    in chat: NOW IV-8; NEXT IV-5, IV-28; 30 LATER. No code changed.
- **Still owed:**
  - nothing
- **start head:** 43dc30c8810de1a06b8f470ff783026a706a0414

---

## 2026-12-06a · kind: close

- **rows:** none
- **receipts:**
  - guards: gate not run: no code changed this session; tools/gate.py status --require commit exit 0
    (gate:itf passed=27798, fuzz-x10:rest passed=7223 on this code); lint: clean
  - read: CLAUDE.md, orient, docs/runbooks/procedures.md § Clean close,
    .scratch/papers/2609.37693/assessment.md
  - asked: none (no open questions)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Owner question: is arXiv 2609.37693 (Mazumder, Calotoiu, Hoefler, 'FP64 Is All You Want, INT8 Is
    All You Need, FP4/6/8 Is All You Have': Ozaki-II FP64 GEMM emulation on INT8/FP8/FP4 tensor
    cores via residues + CRT) useful here? Verdict (reader agent): no. RNS/CRT and limb splitting
    would be slower than CPython ints/GMP for elementary.py::_ziv's fixed-point work, and IV-5 is a
    precision-schedule problem, not slow multiplication. Paper and assessment in
    .scratch/papers/2609.37693/ (untracked). No code changed.
- **Still owed:**
  - nothing
- **start head:** ba437335f32ee0982252eb3fafed8af6c4083ff0

---

## 2026-12-03h · kind: close

- **rows:** none
- **receipts:**
  - guards: not run: docs-only; lint clean
  - read: CLAUDE.md
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03g
- **summary** (the owner digest):
  - Set up docs/context-engine-feedback.md and its CLAUDE.md paragraph (context-engine US-28)
- **Still owed:**
  - nothing
- **start head:** 134455d41b343a5a06938c2f0ee1af030ca6e962

---

## 2026-12-03g · kind: close

- **rows:** CE-272 migration: no board rows
- **receipts:**
  - guards: not run: records and prose only, tools/gate.py status --require commit exit 0; lint
    clean
  - read: CLAUDE.md, HANDOFF.md, orient, kit README step 4.1
  - asked: none raised in chat
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - Re-pinned the engine from 39edf65 to 8e253bb (OKF v0.3): superseded_by is a path, manual-mode.md
    copied, index.md in the three bundles; migrate found nothing.
- **Still owed:**
  - push of the local record commits
  - ASK-26 in context-engine
- **start head:** 6851106dd811239c1c5f231791c712b3cf14729f

---

## 2026-12-03f · kind: close

- **follows:** 2026-12-03e
- **rows:** IV-29..IV-36 (new, deps of IV-8); IV-37, IV-38 (new, LATER); IV-8, IV-22 (comments)
- **receipts:**
  - guards: not run
  - read: orient; references/v2-surface-review-2026-12-03.md
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03c
- **summary** (the owner digest):
  - Filed the review's 2.0 items as IV-29..IV-36 under IV-8 and the post-2.0 ones as IV-37
    (py.typed) and IV-38 (naming, 3.0); none started.
- **Still owed:**
  - IV-32: owner's call on the reductions' return type
  - push of the local record commits
  - ASK-26 in context-engine
- **start head:** c2fe64b6e229783507a9ab5af66e85066e63106f

---

## 2026-12-03e · kind: close

- **follows:** 2026-12-03d
- **rows:** IV-8 (comment: fable 2.0 surface review)
- **receipts:**
  - guards: not run
  - read: orient; fable report
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03c
- **summary** (the owner digest):
  - Fable reviewed the 2.0 public surface (references/v2-surface-review-2026-12-03.md): hide
    nothing, declare the public set, mark the solver stack provisional, a few small code fixes;
    awaiting the owner's go.
- **Still owed:**
  - owner's go on the 2.0 must-do list (IV-8 log)
  - IV-28 before 2.0.0
  - push of the local record commits
  - ASK-26 in context-engine
- **start head:** 2185a95a541bdf786f0ab4a6eb3fada674a61c55

---

## 2026-12-03d · kind: close

- **follows:** 2026-12-03c
- **rows:** IV-28 (new, NEXT: installed-trial skip); IV-8 (deps: + IV-28)
- **receipts:**
  - guards: not run
  - read: orient; task list
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-03c
- **summary** (the owner digest):
  - Filed IV-28 at NEXT: deselect the source-tree coremath test in tools/installed_trial.sh; IV-8
    (2.0.0) now waits on it.
- **Still owed:**
  - IV-28 before 2.0.0
  - push of 1a7145b and this close (records only)
  - ASK-26 in context-engine
- **start head:** 1a7145b996ac419762fe835891d87957557d8643

---

## 2026-12-03c · kind: close

- **follows:** 2026-12-03b
- **rows:** IV-8 (NOW; 2.0.0rc1 published, comment: CI, trial evidence); D-92 (amended: rc go); D-93
  (new: installed trial)
- **receipts:**
  - guards: fuzz-x10 27798 passed + 7223 passed, gate:gmpy2 35021 passed on s:1af36f10f380; lint:
    clean
  - read: orient, IV-8, D-92, publish.yml, tools/gate.py classify
  - asked: none raised
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: db9be43: earlier docs and records push (charter, ASK-1 answer) on the owner's go;
    docs-only, prepush skipped the fuzz as CLAUDE.md allows
- **summary** (the owner digest):
  - 2.0.0rc1 is on PyPI (tag v2.0.0rc1 at bcd9ded); CI ci, fuzz, publish and the tag's ci all green.
  - D-93 installed trial: install from the index, wheel, sdist and metadata clean; suite 34912
    passed, 1 failed (a source-tree test the trial must skip).
  - MANIFEST.in now prunes the partial tests/ from the sdist; tools/installed_trial.sh and CLAUDE.md
    § publish carry D-93.
- **Still owed:**
  - before 2.0.0: skip tests/test_coremath.py::test_the_scalar_closure_is_read_from_the_source in
    tools/installed_trial.sh
  - ASK-26 in context-engine
- **start head:** 08ed32df6c6fc67e4a762bb0ba9d66da494bee09

---

## 2026-12-03b · kind: close

- **follows:** 2026-12-03a
- **rows:** IV-3 (comment: publisher values)
- **receipts:**
  - guards: not run (records only); lint: clean
  - read: IV-3; D-36; docs/runbooks/release.md
  - asked: none raised this session
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-01a
- **summary** (the owner digest):
  - Fixed the publish workflow's names for the PyPI pending publisher (publish.yml, environment
    pypi) on IV-3; the name stays multiinterval (D-85).
- **Still owed:**
  - the owner registers the PyPI pending publisher
  - push: local records, needs the owner's go
- **start head:** 862b40d1f1d8e45907e6bca4ef15c542e8994d91

---

## 2026-12-03a · kind: close

- **follows:** 2026-12-02b
- **rows:** IV-3 (comment: repo renamed)
- **receipts:**
  - guards: not run (records only); lint: clean
  - read: orient; IV-3; IV-8
  - asked: none raised this session
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-01a
- **summary** (the owner digest):
  - GitHub repo renamed averykhoo/intervals to averykhoo/multiinterval on the owner's word (D-91);
    origin updated; the old URL redirects.
- **Still owed:**
  - push: the session's records, needs the owner's go
- **start head:** db9be43f07d1eae532c16185d375105c4808fa65

---

## 2026-12-02b · kind: close

- **follows:** 2026-12-02a
- **rows:** ASK-1 (answered, D-90); IV-27 (filed, LATER)
- **receipts:**
  - guards: not run (markdown and records only; prepush: nothing to run); lint: clean
  - read: orient; D-28; docs/criteria.md; Fable's opinion
  - asked: none raised this session
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-01a
  - pushed: 1978854: records and prose since c078698; prepush exit 0, verifier PASS, CI ci success
- **summary** (the owner digest):
  - ASK-1 answered: option (a), both classes give the open enclosure past the power limit (D-90);
    D-28 amended; AC-9 widened.
  - Pushed c078698..1978854 (records and prose only), verified first; prepush: nothing to run.
  - CI on 1978854: ci success (run 46899298706); fuzz skipped by paths-ignore, as designed.
  - ci_watch.sh hung waiting for the skipped fuzz run; filed as a LATER task.
- **Still owed:**
  - nothing
- **start head:** 738872017c78b4c8b01c939e760e505ac1d8c40b

---

## 2026-12-02a · kind: close

- **follows:** 2026-12-01a
- **rows:** ASK-1 (Fable opinion logged; still open)
- **receipts:**
  - guards: not run (markdown and records only); lint: clean
  - read: orient; docs/charter.md; D-28; README power section
  - asked: ASK-1 raised in chat
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-12-01a
- **summary** (the owner digest):
  - Charter confirmed by the owner (D-89, b37f1ca); charter_status: confirmed.
  - Fable on ASK-1: (a), keep the code and amend D-28, ~90%; logged on ASK-1.
- **Still owed:**
  - ASK-1: owner's answer, (a) or (b)
  - push: master is ahead of origin, records and prose only, needs the owner's go
- **start head:** 28b2a95cf822df49e11980c5e8fb4d77200cf474

---

## 2026-12-01a · kind: close

- **rows:** none (engine upgrade only)
- **receipts:**
  - guards: 27798 passed (gate:itf), 7188 passed (gate:rest) on the unchanged code, 2026-11-30; lint
    clean
  - read: CLAUDE.md, kit README section 4
  - asked: ASK-1 open, not raised in chat (upgrade-only session)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - Upgraded the engine pin f0469ad to 39edf65 (ac447e2): 3 runbooks, fan-out route caps, CLAUDE.md
    pin.
- **Still owed:**
  - ASK-1 still open
- **start head:** 94f9008e4b629a238b96b974db08b1c94471c6d3

---

## 2026-11-30d · kind: close

- **follows:** 2026-11-30c
- **tasks:** IV-25
- **rows:** IV-25 (closed); IV-26 (new, LATER); ASK-1 (new, raised); D-88 (new)
- **receipts:**
  - guards: lint: clean; code gate not run (prose and records only; tools/gate.py status --require
    commit exit 0)
  - read: orient, D-88, .scratch/charter-criteria/fable-review.md, .scratch/iv25/verify.md
  - asked: ASK-1
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-11-27a
- **summary** (the owner digest):
  - Owner: "Okay to all fables recommendations" (no-runtime-deps as a practice, not an anti-goal;
    wider CI if free): recorded as D-88; IV-26 filed at LATER.
  - IV-25: docs/charter.md (6 goals, anti-goals, mandates; charter_status unconfirmed) and
    docs/criteria.md (AC-1..15, all planned) filled, 8bb1c88 + 717acba.
  - Independent verifier PASS-WITH-FIXES; AC-14 re-sourced to D-1; 20+ behaviour claims spot-run
    true.
  - ASK-1 raised: past the 2**22-bit power limit, MI gives an open enclosure but D-28 says rounded
    to nearest; recommend amending D-28.
- **Still owed:**
  - Answer ASK-1 (power-limit result of MultiInterval)
  - Read docs/charter.md and confirm its wording (charter_status: unconfirmed)
  - Push the local prose-only commits since c078698: owner's go
- **start head:** bfb8828d407aa416a606d8e9f71037601e979118

---

## 2026-11-30c · kind: close

- **follows:** 2026-11-30b
- **rows:** none (D-64 amended with owner words)
- **receipts:**
  - guards: lint: clean; code gate not run (records only)
  - read: orient, D-64, .scratch/charter-criteria/suggestions.md
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-11-27a
- **summary** (the owner digest):
  - Owner on charter anti-goals: inward rounding and NaI are 'not now', not 'never'; recorded
    verbatim as a D-64 amendment (dbb51fc).
  - Fable review of the charter/criteria draft (owner asked):
    .scratch/charter-criteria/fable-review.md; main points: a real purpose sentence, soundness above
    precision, a correct-rounding goal, two-part soundness criterion.
- **Still owed:**
  - Fill docs/charter.md and docs/criteria.md: owner to pick from suggestions.md and fable-review.md
  - Push the local prose-only commits (4ba258f..this close): owner's go
- **start head:** 7f04b47becb7a59a9841381c383a3edfcad57422

---

## 2026-11-30b · kind: close

- **follows:** 2026-11-30a
- **rows:** none (housekeeping: deprecated config, old engine env)
- **receipts:**
  - guards: lint: clean; code gate not run (prose-only change; tools/gate.py status: commit green on
    this code)
  - read: orient, gate status, context.toml, docs/charter.md and docs/criteria.md via a reader agent
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-11-27a
- **summary** (the owner digest):
  - Owner: "yes to all the cleanup, do that now": context.toml [working] decision_index dropped,
    docs/decisions/index.md removed (c084562).
  - .context-engine/env-989982a deleted; its python.exe 'in use' lock was conda hardlinks shared
    with the live envs (fsutil hardlink list), nothing killed.
  - Charter/criteria candidates drafted by a reader agent, grounded in D-n records:
    .scratch/charter-criteria/suggestions.md; owner to pick.
- **Still owed:**
  - Push 4ba258f, c084562 and this close (prose only, push needs nothing run): owner's go
  - Fill docs/charter.md and docs/criteria.md with the owner, from
    .scratch/charter-criteria/suggestions.md
- **start head:** 4ba258fd79e44329d7bb0cc6d001440ce72d9109

---

## 2026-11-30a · kind: close

- **tasks:** IV-24
- **rows:** IV-24 (closed, cf7389d + c078698)
- **receipts:**
  - guards: gate:itf 27798 passed, gate:rest 7188 passed, fuzz-x10 27798 + 7188 passed on
    c:af5137819a71; lint: clean
  - read: orient; IV-24 (task show)
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: kept 2026-11-27a
  - pushed: ed10d54: README/engine close commits pushed 2026-11-17 outside a session; gate not
    recorded for that push
- **summary** (the owner digest):
  - Owner: "push", then "wait no gate and fix first, then push": IV-24 fixed, gated, pushed.
  - IV-24: tests/test_functions.py::_true_angle prec 60 -> 60 + e (e ~ log2(1/|z|)); failing example
    pinned with @example; library untouched.
  - Sabotage: at prec 60 the pinned example fails; independent verifier PASS (gmpy2 20000-bit
    cross-check, one-ulp wrong bounds still caught).
  - Prepush green (fuzz-x10 27798 + 7188); pushed ed10d54..c078698 to origin/master; CI ci
    46353983859 and fuzz 46353983689 both success.
- **Still owed:**
  - Delete .context-engine/env-989982a once nothing names it (owner's call)
  - Drop [working] decision_index from context.toml and git rm docs/decisions/index.md (owner's
    call)
  - Fill docs/charter.md and docs/criteria.md with the owner
- **start head:** 5ec521ac5039f533cb33a10c96c942eb5f6b805d

---

## 2026-11-27a · kind: close

- **rows:** IV-24 (filed at NEXT: atan2 soundness test oracle); no other board item (the work is
  context-engine CE-263)
- **receipts:**
  - guards: lint: clean; gate:itf 27798 passed; gate:rest 1 failed, 7187 passed
    (tests/test_functions.py::test_atan2_outward_sound_on_floats, test-oracle precision bug IV-24,
    on unchanged code c:3ffd72bd649a)
  - read: CLAUDE.md, HANDOFF.md, orient, procedures § Clean close, the CE-263 worker and verifier
    reports
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
- **summary** (the owner digest):
  - Engine re-pinned 989982a -> f0469ad, the ref a clone rebuilds .context-engine/env/ at (CLAUDE.md
    install line, fb132fc).
  - Runbooks manual-mode, procedures and sabotage replaced by the kit's; contract, kit block and the
    other runbooks unchanged.
  - Own orient hook removed from .claude/settings.local.json; plugin context-engine@context-engine
    installed at local scope (probe ba56e40e: default subagent started as context-engine:worker,
    orient once, from the plugin).
  - Old engine env kept at .context-engine/env-989982a (gitignored); deleting it is the owner's
    call.
  - gate:rest red on a pre-existing test-oracle bug, filed as IV-24 at NEXT (agent's cheap-to-undo
    call): _true_angle's prec 60 cannot resolve atan(2y) - 2y = 9.9e-161; the library is sound.
  - Left for the owner: orient's [working] decision_index deprecation (step 7a19c83, missed by an
    earlier upgrade).
  - Not recorded here: orient's flag that ed10d54 reached origin/master 2026-11-17 while no session
    was open (no --pushed; the flag stays).
- **Still owed:**
  - Fix IV-24 (test oracle) so gate:rest is green again
  - Push master (fb132fc and this close) on the owner's go, with a CI watcher
  - Record ed10d54's 2026-11-17 push with session close --pushed in a later close
  - Delete .context-engine/env-989982a once nothing names it (owner's call)
  - Drop [working] decision_index from context.toml and git rm docs/decisions/index.md (owner's
    call)
- **start head:** ed10d54ccde009ecba08d56594cfa15e6196c124

---

## 2026-11-16a · kind: close

- **rows:** D-46 (retitled "implementability review, second pass", G-I4); no board item (the work is
  context-engine CE-235)
- **receipts:**
  - guards: gate:itf 27798 passed, gate:rest 7188 passed (tools/gate.py, on c:3ffd72bd649a); lint
    clean
  - read: orient; CLAUDE.md; HANDOFF.md banner and next-session; kit README § Upgrade
  - housekeeping: hk run close: 0 writes, 0 op log lines
  - banner: set
  - pushed: 8f1cbab: pushed 2026-11-03 by context-engine session 2026-11-03a (its CE-11 finish)
    after the gate ran (27798 + 7188 passed, prepush fuzz x10); recorded in HANDOFF
- **summary** (the owner digest):
  - Engine upgraded 309641b -> 989982a (framework 0.5 -> 0.6) per kit README § Upgrade: contract,
    kit block, runbooks, ACCEPTED enum, Unverified hazards route (5b5c011).
  - README cites no record id and is listed under [guards] reader_docs, so G-D13 guards it
    (baf3269), for context-engine CE-235.
  - Agent call, PROVISIONAL in spirit: D-46 retitled "implementability review, second pass" so G-I4
    passes; both D-44 and D-46 stand.
  - Sabotage: D-26 put back in README.md prose -> G-D13 red, restored -> clean.
  - Old engine env kept at .context-engine/env-309641b (gitignored) for the owner to delete.
- **Still owed:**
  - Push master (5b5c011, baf3269 and records), on the owner's go, with a CI watcher
  - Delete .context-engine/env-309641b (the 0.5 engine env) once nothing names it
- **start head:** 594ef0f42b7d6f5c4034cc3cf5ae5e21a20f3165

---

## 2026-11-03a · kind: close

- **rows:** none (no board item touched; HANDOFF Pushed state and Verified figures updated)
- **receipts:**
  - guards: tools/gate.py status --require commit: green on this code (gate:itf 27798 passed,
    gate:rest 7188 passed, fuzz-x10 27798 + 7188, all on 8f1cbab's code); context-engine lint clean
  - read: orient; intervals CLAUDE.md, docs/framework/contract.md, docs/runbooks/procedures.md,
    HANDOFF.md
- **summary** (the owner digest):
  - push recorded: origin/master 478654a..8f1cbab at 2026-11-03T16:10:49+08:00, made by
    context-engine session 2026-11-03a (CE-11 finish) while no session was open here; the gate ran
    first
  - master fast-forwarded fa4cf12 -> 8f1cbab (= ce-cutover) on the owner's go (context-engine
    DEC-147): the engine is adopted and merged
  - gate on 8f1cbab before the push: gate:itf 27798 + gate:rest 7188 passed, lint clean;
    tools/prepush.sh fuzz x10 passed (27798 + 7188)
  - CI on 8f1cbab green: ci run 41601384313 and fuzz run 41601384275, both success
  - context-engine PROVISIONAL rulings: DEC-148 keeps commit A (engine records are prose to gate.py
    and fuzz CI); DEC-149 keeps D-37..D-87 as minted (IV-23 still reviews their statuses)
  - HANDOFF Pushed state and Verified figures brought up to 8f1cbab; no foreign commits since
    2026-11-02a's start head
- **Still owed:**
  - owner: ASK-26 in context-engine, deleting or keeping worktree intervals-ce-cutover (branch
    ce-cutover), C:/Users/user/ce11-rehearsal and C:/Users/user/intervals-backup-2026-11-02
  - owner: the go to push this close's records commits (docs-only)
  - owner: docs/charter.md and docs/criteria.md are still the kit's templates (orient asks to fill
    them with the owner)
- **start head:** 8f1cbabe3d1d8816fc328a6b12e6025b6ea925a2

---

## 2026-11-02a · kind: close

- **rows:** IV-1..IV-23 (created); D-1..D-87 (imported)
- **receipts:**
  - guards: gate:itf 27798 passed, 48 s; gate:rest 7188 passed, 615 s; context-engine lint clean
  - read: context-engine CE-11 plan and surveys; intervals CLAUDE.md, HANDOFF.md, docs/decisions.md
- **summary** (the owner digest):
  - context-engine adopted on branch ce-cutover (engine 309641b): kit, CLAUDE.md, routes; nothing
    pushed or merged
  - docs/decisions.md imported as D-1..D-87 (conservation check PASS); the log is FROZEN in place
  - HANDOFF archived to docs/archive/HANDOFF.md; its rows and still-owed bullets are IV-1..IV-22;
    IV-23 reviews the import
  - tools/gate.py and fuzz.yml treat context.toml, docs/ledger/ and docs/archive/ as prose
- **Still owed:**
  - the owner's call on merging ce-cutover into master
  - the owner's go to push (tools/prepush.sh first, then a CI watcher)
- **start head:** a27d50c2fd7d5318c6f7287c7686ef778f83fd7c
