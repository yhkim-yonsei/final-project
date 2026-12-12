"""Reproduce the detour analysis and print the three time reversals."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

from analyze import key, load, paired, write_csv


def main():
    parser = ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("results"))
    args = parser.parse_args()
    maps, groups = load(args.data)
    print(f"Distinct grids: {len({m['sha256'] for m in maps})}")
    categories = {"direct": [], "detour": [], "unreachable": []}
    reversals = []
    for m in sorted(maps, key=key):
        n, p, s = key(m)
        d = m['ref_distance']
        category = 'unreachable' if d == -1 else ('direct' if d == 2*(n-1) else 'detour')
        categories[category].append(m)
        b, a = groups[key(m)]['BFS'], groups[key(m)]['A*']
        if a["expanded"] < b["expanded"] and a["median_ns"] > b["median_ns"]:
            reversals.append((n,p,s,d,b['expanded'],a['expanded'],
                              b['median_ns']/1e6, a['median_ns']/1e6))
    report = []
    for label, ms in categories.items():
        if not ms:
            continue
        row = dict(category=label, **paired(ms, groups))
        report.append(row)
        print(label, len(ms), "A* faster:", row['astar_faster_bfs'],
              "median BFS / A*:", round(row['median_bfs_div_astar_time'], 3))
    write_csv(args.data / 'detour.csv', report)
    print("A* expands fewer cells but takes longer than BFS")
    print("size,wall_pct,seed,distance,BFS_exp,A*_exp,BFS_ms,A*_ms")
    for row in reversals:
        print(*row, sep=',')
    for group in ['success','failure']:
        keep = [m for m in maps if (m['ref_distance'] >= 0) == (group == 'success')]
        if not keep:
            continue
        b = [groups[key(m)]['BFS']['expanded'] for m in keep]
        a = [groups[key(m)]['A*']['expanded'] for m in keep]
        f = [m['astar_fifo_expanded'] for m in keep]
        print(group, 'BFS range', min(b), max(b), 'A* vs FIFO (less, equal, more)',
              sum(x<y for x,y in zip(a,f)),sum(x==y for x,y in zip(a,f)),
              sum(x>y for x,y in zip(a,f)), 'median FIFO / A*', round(median(x/y for x,y in zip(f,a)),3))


if __name__ == '__main__':
    main()
