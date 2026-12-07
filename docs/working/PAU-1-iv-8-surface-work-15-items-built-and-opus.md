---
type: Pause
id: PAU-1
title: 'IV-8 surface work: 15 items built and opus-verified, uncommitted, waiting for a free CPU to run the '
session: 2026-12-06d
state: done
created: 2026-12-07
branch: master
uncommitted: [CHANGELOG.md, README.md, multiinterval/__init__.py, multiinterval/autodiff.py, multiinterval/cuts.py, multiinterval/elementary.py, multiinterval/errors.py, multiinterval/ieee1788.py, multiinterval/kernel.py, multiinterval/multi_interval.py, multiinterval/reductions.py, multiinterval/relations.py, multiinterval/solver.py, tests/itf1788/.gitattributes, tests/itf1788/README.md, tests/itf1788/test_ieee1788.py, tests/itf1788/test_itf1788.py, tests/test_applicator.py, tests/test_autodiff.py, tests/test_cuts.py, tests/test_fmt.py, tests/test_ieee1788_layer.py, tests/test_multi_interval.py, tests/test_orders.py, tests/test_pown_huge.py, tests/test_reductions.py, tests/test_relations.py, tests/test_solve.py, tests/test_solver.py, tools/installed_trial.sh, docs/evidence/IV-8-surface-work-2026-12-07.md, tests/itf1788/LICENSE.cuinterval, tests/itf1788/custom.itl]
resume_step: Read docs/evidence/IV-8-surface-work-2026-12-07.md, re-check git status against it, apply its 'Owed before the commit' fixes, then run tools/gate.py run gate:itf and gate:rest when the adhoc repo is idle
evidence: docs/evidence/IV-8-surface-work-2026-12-07.md; D-94 (owner words and amendments), D-95, D-96
deferred: ['full gate (gate:itf, gate:rest) and context-engine lint', record the provisional calls listed in the evidence doc, "commit the work by path and close IV-28..IV-36, IV-39, IV-5, IV-4, IV-6 (won't do), IV-9, IV-22", prepush (fuzz x10 + gate:gmpy2) and push only on the owner's go; then a CI watcher, ask the owner whether to run the full CORE-MATH check (elementary.py changed)]
resumed: 2026-12-07a
---

**In flight:** IV-8 surface work: 15 items built and opus-verified, uncommitted, waiting for a free CPU to run the full gate

**Resume step:** Read docs/evidence/IV-8-surface-work-2026-12-07.md, re-check git status against it, apply its 'Owed before the commit' fixes, then run tools/gate.py run gate:itf and gate:rest when the adhoc repo is idle
