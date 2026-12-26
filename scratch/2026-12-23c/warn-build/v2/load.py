import sys
def use(which):
    sys.path.insert(0, "/home/user/multiinterval/.claude/worktrees/agent-a3c7f63943cb4f1d9")
    import multiinterval
    assert multiinterval.__file__.startswith("/home/user/multiinterval/.claude/worktrees/agent-a3c7f63943cb4f1d9"), multiinterval.__file__
