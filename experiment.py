"""Run the fixed experiment. All output paths are relative to the current folder."""
import argparse
import csv
import gc
import hashlib
import itertools
import json
import platform
import statistics
import time
import tracemalloc
from pathlib import Path
from random import Random

from search import METHODS, astar_fifo, make_grid
from validation import reference_distance, validate

SIZES = (30, 60, 120, 240)
DENSITIES = (0, 10, 20, 30)
SEEDS = tuple(range(10))
REPEATS = 5
ORDER_SEED = 2026
QUICK_CASES = [(30, 0, 0), (30, 20, 0), (30, 30, 1)]


def cases():
    items = list(itertools.product(SIZES, DENSITIES, SEEDS))
    Random(ORDER_SEED).shuffle(items)
    return items


def fingerprint(grid):
    return hashlib.sha256(b"".join(grid)).hexdigest()


def run_case(n, walls, seed, index):
    grid = make_grid(n, walls, seed)
    expected = reference_distance(grid)
    names = list(METHODS)
    base = {}
    times = {key: [] for key in names}
    for name, solve in METHODS.items():       # one untimed warm-up
        base[name] = solve(grid)
        validate(grid, base[name], expected)
    # Rotate order across maps and repetitions. Keep all checks outside the timer.
    for rep in range(REPEATS):
        offset = (index + rep) % len(names)
        for name in names[offset:] + names[:offset]:
            solve = METHODS[name]
            start = time.perf_counter_ns()
            result = solve(grid)
            elapsed = time.perf_counter_ns() - start
            times[name].append(elapsed)
            if result != base[name]:
                raise ValueError(f"Non-deterministic result: {name}")
            del result
    records = []
    for name, solve in METHODS.items():
        gc.collect()
        tracemalloc.start(1)
        try:
            result = solve(grid)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        if result != base[name]:
            raise ValueError("Memory run mismatch")
        records.append(dict(
            size=n, wall_pct=walls, seed=seed, method=name,
            reachable=int(expected >= 0), distance=expected, expanded=result.expanded,
            **{f"run{i}_ns": t for i, t in enumerate(times[name], 1)},
            median_ns=statistics.median(times[name]), peak_bytes=peak))
    sensitivity = astar_fifo(grid)
    validate(grid, sensitivity, expected)
    manifest = dict(size=n, wall_pct=walls, seed=seed, order=index,
                    blocked=sum(map(sum, grid)), sha256=fingerprint(grid),
                    ref_distance=expected, astar_fifo_expanded=sensitivity.expanded)
    return records, manifest


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def run(folder, quick=False):
    if tracemalloc.is_tracing():
        raise RuntimeError("Start Python without the tracemalloc flag.")
    folder.mkdir(parents=True, exist_ok=True)
    inputs = QUICK_CASES if quick else cases()
    raw, manifest = [], []
    for i, (n, walls, seed) in enumerate(inputs):
        records, item = run_case(n, walls, seed, i)
        raw.extend(records)
        manifest.append(item)
        if (i+1) % 10 == 0 or i+1 == len(inputs):
            print(f"{i+1:3d}/{len(inputs)} maps checked", flush=True)
    write_csv(folder / "raw.csv", raw)
    write_csv(folder / "maps.csv", manifest)
    meta = dict(python=platform.python_version(), implementation=platform.python_implementation(),
                os=platform.platform(), architecture=platform.machine(),
                clock=time.get_clock_info('perf_counter').implementation,
                repeats=REPEATS, order_seed=ORDER_SEED, quick=quick)
    cpu = Path("/proc/cpuinfo")
    if cpu.exists():
        meta["cpu"] = next((s.split(":", 1)[1].strip() for s in cpu.read_text().splitlines()
                            if s.startswith("model name")), platform.processor())
    (folder / "environment.json").write_text(json.dumps(meta, indent=2)+"\n", encoding="utf-8")
    print(f"PASS  {len(raw)*REPEATS} timed runs, {len(raw)} memory runs")
    print(f"Reachable: {sum(i['ref_distance'] >= 0 for i in manifest)}/{len(inputs)}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=Path("rerun"))
    parser.add_argument("--quick", action="store_true", help="3-map smoke test")
    args = parser.parse_args()
    run(args.out, args.quick)
