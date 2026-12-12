"""convert UCBTest *d.input to tests/ieee754/<fn>.tsv: eq rows only. args: srcdir outdir"""
import sys, hashlib


def main(src, out):
    for fn in ['addd', 'subd', 'muld', 'divd', 'sqrtd']:
        raw = open(f'{src}/{fn}.input', 'rb').read()
        rows = []; total = 0
        for line in raw.decode('latin-1').splitlines():
            s = line.split('/*')[0].strip()
            if not s: continue
            t = s.split(); total += 1
            name, rm, rel, flags = t[:4]
            assert name == fn and rm in 'nzpm', s
            words = [int(w, 16) for w in t[4:]]
            nin = 1 if fn == 'sqrtd' else 2
            assert len(words) == 2 * (nin + 1) and all(0 <= w < 2**32 for w in words), s
            if rel != 'eq': continue
            vals = [f'{words[2*i]:08x}{words[2*i+1]:08x}' for i in range(nin + 1)]
            rows.append('\t'.join([rm, flags] + vals))
        with open(f'{out}/{fn}.tsv', 'w', encoding='utf-8', newline='\n') as f:
            f.write('# rm flags operands... result (binary64 hex); eq rows of ucb/ucblib/%s.input (%d rows total)\n' % (fn, total))
            f.write('\n'.join(rows) + '\n')
        print(fn, total, len(rows), hashlib.sha256(raw).hexdigest())


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
