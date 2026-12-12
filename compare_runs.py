"""Compare a rerun with the original data without requiring identical timings."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from analyze import check, load
from search import METHODS


def fastest(group):
    best = min(r['median_ns'] for r in group.values())
    return '/'.join(m for m in METHODS if group[m]['median_ns'] == best)


def main():
    parser = ArgumentParser()
    parser.add_argument('--other', type=Path, default=Path('replication'))
    args = parser.parse_args()
    before, first = load(Path('results'))
    after, second = load(args.other)
    check(before == after, 'input, reference or FIFO count changed')
    counts = Counter()
    changes = []
    for k in sorted(first):
        for name in METHODS:
            a, b = first[k][name], second[k][name]
            for field in ('reachable', 'distance', 'expanded'):
                check(a[field] == b[field], (k, name, field))
            counts['same_peak'] += int(a['peak_bytes'] == b['peak_bytes'])
        status = 'success' if first[k]['BFS']['reachable'] else 'failure'
        x, y = fastest(first[k]), fastest(second[k])
        counts['first', status, x] += 1
        counts['second', status, y] += 1
        if x != y:
            changes.append((k, x, y))
    print(f"PASS  {len(before)} inputs | {len(first)*len(METHODS)} search results")
    print('Identical peak bytes:', counts['same_peak'])
    for run in ('first', 'second'):
        for status in ('success', 'failure'):
            print(run, status, {k[2]: v for k, v in counts.items()
                                if isinstance(k, tuple) and k[:2] == (run, status)})
    print('Changed fastest method:', len(changes))
    for k, x, y in changes:
        print(k, x, '->', y)


if __name__ == '__main__':
    main()
