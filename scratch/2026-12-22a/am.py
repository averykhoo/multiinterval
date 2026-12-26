import glob
p=glob.glob('docs/decisions/D-150*.md')[0]; s=open(p).read()
a="""- 2026-12-22 (claude-code/claude-opus-5-6): the same now holds for `**` with an even or a set exponent and for `expand`. A set exponent fills a gap only between rational powers. Where the two sides of a gap both round to inf or both to 0, the values between them are past the doubles' reach and the pieces are joined although the exact result has the gap; `*` does so as well. An end of `%` that is an exact number of the exact result is exact, one that only rounds to it is a float (item 4 of D-134 as `%` applied it is narrowed). Checked by a second agent: about 99,000 even powers, 178,000 set powers, 258,000 `expand` calls.
"""
s=s.rstrip('\n')+('\n\n## Amendments\n\n' if '## Amendments' not in s else '\n')+a
open(p,'w').write(s)
