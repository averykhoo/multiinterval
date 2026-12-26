# IV-105 build notes
worktree: /home/user/multiinterval/.claude/worktrees/agent-ab993f1c5da266516 (detached from 0c8bcc9)
commits: b6ecb68 ac07daf 
missed: _quotient_rule squared a nearest v beside an outward u; _in_class_of left a nearest outer Dual as it was (inner / and **).
fix: v = _in_class_of(q, v) in _quotient_rule; _in_class_of converts a Dual's value.
sweep (scratch, not kept): 8026 + 4991 checks per seed, seeds 1-3, no misses after; old code misses in / and nested **.
differential old/new: 8000 one-kind cases (M, O, plain subclasses; decorated too), 0 differences incl. warnings; cpu 19.3 s vs 20.2 s.
tests: test_autodiff + test_warning_text + test_solver 470 passed; lint green; context-engine lint clean.
