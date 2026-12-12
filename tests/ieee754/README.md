# ieee754 vectors (UCBTest)

`addd.tsv`, `subd.tsv`, `muld.tsv`, `divd.tsv` and `sqrtd.tsv` are the `eq` rows (the correctly rounded claims) of
the double-precision input files of UCBTest, `ucb/ucblib/{add,sub,mul,div,sqrt}d.input`, from
<https://www.netlib.org/fp/ucbtest.tgz> (`ucbtest.tgz`, 1,021,833 bytes, sha256
`d9ce3515417faefd4918a60ceb3976718b3eafb3e5f20e1bcf4fc785b1909c7a`), fetched 2026-12-12. a converted compact form,
not the upstream bytes: `convert.py` here makes them (`python -I convert.py <ucb/ucblib> <this dir>`).
`tests/test_ieee754_vectors.py` runs them (IV-67, D-133: IEEE 754 vectors are degenerate intervals).

## format

one row per line, tab separated: `rm flags operands... result`. `rm` is the rounding mode `n` nearest even, `z`
toward zero, `p` up, `m` down. `flags` is UCBTest's flag column (the exception flags the row expects, `-` for none; kept for reference, not used). operands and result are binary64 as 16 hex
digits (UCBTest's two 32-bit words, high then low, joined). line 1 is a `#` comment.

## what was kept and dropped

| file | rows in the upstream file | `eq` (kept) | sha256 of the upstream `.input` | sha256 of the `.tsv` |
|---|---|---|---|---|
| `addd` | 1395 | 1179 | `ff3fc40f7b2ccd9f82a76b232b8ad3de56fe1039b15cf241d93b1bd6ae3868dc` | `bc6913e9e6be7fe5a05e345ea5bbd4f2f95460e8b7dc15b7728c41f11ce0b9a2` |
| `subd` | 1277 | 1061 | `445da1d1611b2df0a8875e463247f1cf97fb0c00776e96a4e673ddf6b4da0365` | `d1f3c5598c8ad0b2a88d894b4e9f772af0516e8bbcfa177481062e60d36bd4d4` |
| `muld` | 1321 | 1088 | `7c079139c2a3a96c0241587fac2d5056d52dc0e45224e5be0d9e7fbd40db58e4` | `310e11f32fdaa6e917c4835fea639629ea88939087c650dd6d94a9157705cec9` |
| `divd` | 1522 | 1282 | `e2b76ec3c3c0b850fa25372f6ef3490f4f3c7754a8a47283d2967beb2cc793d9` | `967ed6a0a228656026d92f6f914300987f9efc916aa5710d855c05fd0ca6e193` |
| `sqrtd` | 357 | 230 | `3115c3cbe65036a13499ea5e6ee0ecf503fd48fd2935f92e241eef1646bded86` | `1e4c3fe305c101023ea43718c0d1e16fb5d412ee644da75d31e6a4d3ec8f5ad9` |

the dropped rows are the `uo` rows (unordered: the result is a NaN, 30 to 60 per mode and file, 216 in `addd`, 216 in
`subd`, 233 in `muld`, 240 in `divd`, 127 in `sqrtd`), the invalid operations. an interval class has no NaN result
to compare, so they are not vendored; no `eq` row has a NaN operand or result (the test asserts it). the kept rows
per mode (`n`/`z`/`p`/`m`): `addd` 298/294/294/293, `subd` 267/265/265/264, `muld` 281/265/271/271, `divd`
323/320/320/319, `sqrtd` 65/55/55/55. infinities and subnormals are in them (`addd` 132 infinite results, `muld` 192,
`divd` 301).

## licence

Sun Microsystems' notice, verbatim, is `NOTICE.txt` (the header of every upstream `.input` file; the five are
identical). it lets anyone download, copy, use and distribute the software on three conditions: no redistribution
for a fee beyond media costs, every copy keeps the notice, and distribution complies with US export control laws.
the notice stays with these files. test data only: the wheel ships `multiinterval/` alone.
