"""Build a stand-alone HTML viewer. No network, server or third-party packages."""
import argparse
import base64
import json
from pathlib import Path

from analyze import check, key, load
from search import METHODS, make_grid, astar_fifo
from validation import validate


def build(folder, output):
    maps, groups = load(folder)
    records = []
    for m in sorted(maps, key=key):
        n, p, seed = key(m)
        grid = make_grid(n, p, seed)
        cells = bytearray(b''.join(grid))    # bit 0 = wall
        metrics = []
        for i, (name, solve) in enumerate([*METHODS.items(), ('FIFO', astar_fifo)]):
            trace = []
            result = solve(grid, trace)
            validate(grid, result, m['ref_distance'])
            if name == 'FIFO':
                check(m['astar_fifo_expanded'] == result.expanded, key(m))
                metrics.append([result.expanded, None, None])
            else:
                row = groups[key(m)][name]
                check(row['expanded'] == result.expanded, key(m))
                metrics.append([result.expanded, row['median_ns']/1e6, row['peak_bytes']/1024])
            for y, x in trace:
                cells[y*n+x] |= 2 << i
            # BFS and Dijkstra visit in the same order in this unit-cost experiment.
            # Keep a separate path bit for each of the three main algorithms.
            if i < 3:
                for y, x in result.path or ():
                    cells[y*n+x] |= 32 << i
        records.append(dict(n=n, p=p, seed=seed, d=m['ref_distance'], blocked=m['blocked'],
                            metrics=metrics, cells=base64.b64encode(cells).decode('ascii')))
    template = Path(__file__).with_name('viewer_template.txt').read_text(encoding='utf-8')
    output.write_text(template.replace('/*DATA*/', json.dumps(records, separators=(',', ':'))),
                      encoding='utf-8')
    print(f"Wrote {output} ({len(records)} cases)")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=Path('results'))
    parser.add_argument('--out', type=Path, default=Path('viewer.html'))
    args = parser.parse_args()
    build(args.data, args.out)
