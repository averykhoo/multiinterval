# ieee754 vectors

two sources: UCBTest (below) and Berkeley TestFloat (second half).

## UCBTest

`addd.tsv`, `subd.tsv`, `muld.tsv`, `divd.tsv` and `sqrtd.tsv` are the `eq` rows (the correctly rounded claims) of
the double-precision input files of UCBTest, `ucb/ucblib/{add,sub,mul,div,sqrt}d.input`, from
<https://www.netlib.org/fp/ucbtest.tgz> (`ucbtest.tgz`, 1,021,833 bytes, sha256
`d9ce3515417faefd4918a60ceb3976718b3eafb3e5f20e1bcf4fc785b1909c7a`), fetched 2026-12-12. a converted compact form,
not the upstream bytes: `convert.py` here makes them (`python -I convert.py <ucb/ucblib> <this dir>`).
`tests/test_ieee754_vectors.py` runs them (IV-67, D-133: IEEE 754 vectors are degenerate intervals).

### format

one row per line, tab separated: `rm flags operands... result`. `rm` is the rounding mode `n` nearest even, `z`
toward zero, `p` up, `m` down. `flags` is UCBTest's flag column (the exception flags the row expects, `-` for none; kept for reference, not used). operands and result are binary64 as 16 hex
digits (UCBTest's two 32-bit words, high then low, joined). line 1 is a `#` comment.

### what was kept and dropped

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

### licence

Sun Microsystems' notice, verbatim, is `NOTICE.txt` (the header of every upstream `.input` file; the five are
identical). it lets anyone download, copy, use and distribute the software on three conditions: no redistribution
for a fee beyond media costs, every copy keeps the notice, and distribution complies with US export control laws.
the notice stays with these files. test data only: the wheel ships `multiinterval/` alone.

## Berkeley TestFloat 3e

`testfloat_{add,sub,mul,div,sqrt,mulAdd}.tsv` are a sample of the f64 cases of `testfloat_gen`, Berkeley
TestFloat Release 3e (John R. Hauser), built on Berkeley SoftFloat 3e, 8086-SSE specialization.
`tests/test_ieee754_testfloat.py` runs them (about 1 s).

| | commit (2026-12-22) |
|---|---|
| <https://github.com/ucb-bar/berkeley-softfloat-3> | `c7108fe3ed4138751b141840b1cc359af0f1d445` |
| <https://github.com/ucb-bar/berkeley-testfloat-3> | `5dc488743ce3a2a39eb405a061e6b3696a945ac8` |

### making them

clone the two side by side (gcc 13.3.0 here), then from the directory holding both, with `<repo>` this repo
and `<gen>` an empty directory:

```
make -C berkeley-softfloat-3/build/Linux-x86_64-GCC
make -C berkeley-testfloat-3/build/Linux-x86_64-GCC testfloat_gen
G=berkeley-testfloat-3/build/Linux-x86_64-GCC/testfloat_gen
for m in rmin rmax rnear_even; do
    for op in add sub mul div; do $G -seed 1 -level 1 -$m f64_$op > <gen>/$op.$m.txt; done
    $G -seed 1 -level 2 -$m f64_sqrt > <gen>/sqrt.$m.txt
    $G -seed 1 -level 1 -$m f64_mulAdd | awk 'NR % 31 == 1' > <gen>/mulAdd.$m.txt   # 197847 of 6133248
done
python -I <repo>/tests/ieee754/testfloat_convert.py <gen> <repo>/tests/ieee754
```

the generator emits the same operands in the same order under every rounding mode, which is how the three
results are paired (the script asserts it). the script's own random seed is 67.

### format

one case per line, tab separated: `category operands... rd ru rne`, binary64 as 16 hex digits: the results under
`-rmin`, `-rmax`, `-rnear_even`. `category` is the quota that chose the row (the script's docstring and the
test's `CATEGORIES`); a row may match others too. `double_rounding` (mulAdd only) marks rows where
`a * b + c` in float arithmetic differs from the fused result. exception flags are dropped. NaN operands and
NaN results (invalid operations) are not vendored.

| file | rows | distinct NaN-free cases sampled from |
|---|---|---|
| `add` | 300 | 43390 |
| `sub` | 300 | 43390 |
| `mul` | 300 | 43384 |
| `div` | 300 | 43384 |
| `sqrt` | 200 | 12605 |
| `mulAdd` | 500 (120 `double_rounding`) | 175610 |

### the full run (one time, 2026-12-22)

`python tests/test_ieee754_testfloat.py <gen>` (with the repo importable; 2 processes) puts every generated case
through the test's `check`. 409815 cases, each under the three rounding modes: **0 disagreements**, about 2 min
on a loaded 4-core container.

| op | cases | value compared | divide by zero | invalid (empty set) | NaN operand, not run |
|---|---|---|---|---|---|
| add | 46464 | 43418 | 0 | 2 | 3044 |
| sub | 46464 | 43418 | 0 | 2 | 3044 |
| mul | 46464 | 43412 | 0 | 8 | 3044 |
| div | 46464 | 43075 | 337 | 8 | 3044 |
| sqrt | 26112 | 12774 | 0 | 12725 | 613 |
| mulAdd | 197847 | 175612 (3282 differ from `a * b + c`) | 0 | 63 | 22172 |

sabotage: with `fma` replaced by `self * b + addend`, the mulAdd test goes red on 218 of 500 rows when patched
on `MultiInterval` and 179 of 500 on `OutwardMultiInterval`.

### licence

BSD 3-clause style, "License for Berkeley TestFloat Release 3e", verbatim in `NOTICE_testfloat.txt`. what is
vendored is the program's output, not its source; the notice is kept with it. test data only, not in the wheel
or sdist.
