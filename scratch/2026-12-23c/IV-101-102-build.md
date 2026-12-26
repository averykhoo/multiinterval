# IV-101 / IV-102 build notes (base 32074b4, worktree wf_07180453-2f0-2)
design: applicator.warn(category, op, text, operands=()) -> instance with .op/.operands, operands in __notes__;
named(op) ContextVar, outermost wins; OpDescriptor.written; recorded() collects instances, issue() re-gives.

done: committed b3a4a0c307d12735030be28fe78b5b5ffb04feb4 in /home/user/multiinterval/.claude/worktrees/wf_07180453-2f0-2. lint green; old/new sweep 57197 calls, 0 differences in result,
category order, count or attributed file; sabotage 4/4 red; new tests 27/27 red on base.
