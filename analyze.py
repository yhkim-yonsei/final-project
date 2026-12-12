"""Audit raw data, reproduce the report's grouped medians and paired counts."""
import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import median

from experiment import METHODS, REPEATS, QUICK_CASES, cases, fingerprint, make_grid, write_csv
from search import astar_fifo
from validation import reference_distance, validate


def read_csv(path):
    with path.open(encoding="utf-8", newline="") as handle:
        return [{k: v if k in {"method", "sha256"} else int(v) for k, v in row.items()}
                for row in csv.DictReader(handle)]


def key(row):
    return row["size"], row["wall_pct"], row["seed"]


def check(condition, detail):
    if not condition:
        raise ValueError(f"Audit failed: {detail}")


def load(folder, verify=False):
    maps = read_csv(folder / "maps.csv")
    raw = read_csv(folder / "raw.csv")
    check(len({key(m) for m in maps}) == len(maps) > 0, "map ids")
    check(len(raw) == len(maps) * len(METHODS), "raw rows")
    meta = json.loads((folder / "environment.json").read_text(encoding="utf-8"))
    expected = QUICK_CASES if meta["quick"] else cases()
    check(meta["repeats"] == REPEATS and [key(m) for m in maps] == expected,
          "experiment coverage and order")
    by_map = defaultdict(dict)
    for row in raw:
        times = [row[f'run{i}_ns'] for i in range(1, REPEATS+1)]
        check(min(times) > 0 and median(times) == row['median_ns'], "timings")
        check(row['peak_bytes'] > 0 and row['expanded'] >= 0, "metrics")
        by_map[key(row)][row['method']] = row
    for i, m in enumerate(maps):
        k = key(m)
        group = by_map[k]
        check(m['order'] == i and group.keys() == METHODS.keys(), k)
        d = m['ref_distance']
        for r in group.values():
            check(r['distance'] == d and r['reachable'] == int(d >= 0), k)
        if verify:
            grid = make_grid(*k)
            check(fingerprint(grid) == m['sha256'] and sum(map(sum, grid)) == m['blocked'], k)
            check(reference_distance(grid) == d, k)
            for name, fn in [*METHODS.items(), ('FIFO', astar_fifo)]:
                result = fn(grid)
                validate(grid, result, d)
                count = m['astar_fifo_expanded'] if name == 'FIFO' else group[name]['expanded']
                check(result.expanded == count, (k, name))
    return maps, by_map


def summarize(maps, by_map):
    groups = defaultdict(list)
    for m in maps:
        n, p, seed = key(m)
        outcome = "success" if m['ref_distance'] >= 0 else "failure"
        for nn in (n, 'all'):
            for pp in (p, 'all'):
                for out in (outcome, 'all'):
                    groups[nn, pp, out].append(m)
    table = []
    for (n, p, out), items in groups.items():
        for name in METHODS:
            rows = [by_map[key(m)][name] for m in items]
            table.append(dict(size=n, wall_pct=p, outcome=out, method=name,
                              maps=len(rows), time_ms=median(r["median_ns"] for r in rows)/1e6,
                              expanded=median(r["expanded"] for r in rows),
                              peak_kib=median(r["peak_bytes"] for r in rows)/1024,
                              fifo_expanded=(median(m["astar_fifo_expanded"] for m in items)
                                             if name == 'A*' else '')))
    return table


def paired(items, by_map):
    groups = [by_map[key(m)] for m in items]
    def column(a, field):
        return [g[a][field] for g in groups]
    b, d, a = METHODS
    bt, dt, at = [column(k, 'median_ns') for k in METHODS]
    be, de, ae = [column(k, 'expanded') for k in METHODS]
    bm, am = [column(k, 'peak_bytes') for k in (b, a)]
    def less(xs, ys):
        return sum(x < y for x, y in zip(xs, ys))
    return dict(maps=len(items), bfs_faster_dij=less(bt, dt),
                equal_exp_bfs_dij=sum(x == y for x, y in zip(be, de)),
                astar_faster_bfs=less(at, bt), astar_less_exp=less(ae, be),
                astar_less_mem=less(am, bm),
                astar_fewer_but_slower=sum(x < y and t > s for x, y, t, s in zip(ae, be, at, bt)),
                median_bfs_div_astar_time=median(x/y for x, y in zip(bt, at)),
                median_dij_div_bfs_time=median(x/y for x, y in zip(dt, bt)),
                median_astar_exp_reduction=median(1-x/y for x, y in zip(ae, be)),
                median_astar_mem_reduction=median(1-x/y for x, y in zip(am, bm)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("results"))
    parser.add_argument("--verify", action="store_true", help="recreate maps and recheck paths")
    args = parser.parse_args()
    maps, by_map = load(args.data, args.verify)
    table = summarize(maps, by_map)
    write_csv(args.data / "summary.csv", table)
    comparisons = []
    for label, subset in [('all', maps), ('success', [m for m in maps if m['ref_distance'] >= 0]),
                          ('failure', [m for m in maps if m['ref_distance'] < 0])]:
        for density in ['all'] + sorted({m['wall_pct'] for m in subset}):
            items = [m for m in subset if density in ('all', m['wall_pct'])]
            if items:
                comparisons.append(dict(outcome=label, wall_pct=density, **paired(items, by_map)))
    write_csv(args.data / "paired.csv", comparisons)
    print(f"PASS  {len(maps)} maps | {len(maps)*3} results | {len(maps)*3*REPEATS} timings")
    print("wall   reachable   BFS ms   Dijkstra ms   A* ms   (reachable only)")
    for p in sorted({m['wall_pct'] for m in maps}):
        items = [m for m in maps if m['wall_pct']==p]
        rows = [r for r in table if r['size']=='all' and r['wall_pct']==p and r['outcome']=='success']
        if rows:
            b, d, a = (r['time_ms'] for r in rows)
            print(f"{p:3d}%    {rows[0]['maps']:2d}/{len(items):2d}   {b:9.3f}   {d:10.3f}   {a:7.3f}")
        else:
            print(f"{p:3d}%     0/{len(items):2d}")
    print("Wrote summary.csv, paired.csv")


if __name__ == "__main__":
    main()
