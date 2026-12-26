# IV-101/102 verify, round 1 (b3a4a0c vs 32074b4): PASS
- own differential, same repr/category/count/file/line: always 44446 calls, error 44564, reduced _WORK_BUDGET (1, 2000) 44632 + 44510, reverse ops 2 x 5000: 0 diffs
- names sweep: only autodiff's _ZEROED/_BLOWN carry no op (as before); every other op named as called
- lint green; 842 + 304 + 1011 + 176 + 1569 + 2324 tests passed; the new test file run on 32074b4 is red
- perf when ignored: about +0.4 us per warning, rest is noise
- notes: guards no test fails without: named_by('%'), named_by('hypot') (effective only on a give-up), reverse naming, ieee1788 naming (lift, pown), literal operands, the silenced check in issue()
