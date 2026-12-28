# IV-121: math.inf for the time sets' infinite ends, and an introduction in help(multiinterval)

FROZEN 2026-12-28 (session 2026-12-27d): IV-121 closed; below, the plan as it stood

ACTIVE-PLAN for IV-121 (session 2026-12-27d).

## why

The owner asked whether coding agents look for `llms.txt`. No vendor page found says that they do unprompted; in Ahrefs'
study (137000 domains, May 2026) 97% of such files got no request. Fable, asked for an opinion, worked as an agent with
only the installed package: `help(multiinterval)` began with a pointer to an archived plan. Its advice: an introduction
there, `llms.txt` as it is, and no AGENTS.md, docs in the wheel, skill or MCP server. On the way it met `POS_INF`,
which `MultiInterval` refused: D-182.

## the check at `54cb0b4`, by an agent that did not write it

About 118000 calls on the old and the new code (19 operators both ways round, every public method, 60 kinds of
operand, the infinite end as a read-out, as `math.inf` and as numpy's float64): no result of a time set changed.
Old pickles load. 26 of 28 planted bugs were caught, the other two change nothing (one redundant line removed). Mended:

* the introduction called ints safe: `MI(2).sqrt() + 1` misses the true value, and it now says so; two sentences on
  warnings and on `if a < b` were too broad;
* `x.sup is POS_INF` had become False: the two ends are one object each again;
* a `repr` with an infinite end needs `math` to be read back: said in the guide, the reference and the docstring.

Left: an infinite read-out is a float in arithmetic too, so `TimeDeltaInterval(h) / x.sup` is a duration of 0 where it
was a `TypeError`, as `/ math.inf` always was.

## green

`0dc03c7`: `ci` 52296185051 and `fuzz` x10 52296185017 green on the work branch (2026-12-28).
