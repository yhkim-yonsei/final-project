"""Unit-cost 4-neighbour search. A trace is optional and never timed."""
from collections import deque
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from random import Random

Point = tuple[int, int]          # (row, column)
Grid = tuple[bytes, ...]         # 0 = open, 1 = blocked
START = (0, 0)
STEPS = ((-1, 0), (1, 0), (0, -1), (0, 1))


@dataclass(frozen=True)
class Result:
    path: tuple[Point, ...] | None
    expanded: int

    @property
    def distance(self):
        return -1 if self.path is None else len(self.path) - 1


def make_grid(n: int, walls: int, seed: int) -> Grid:
    """walls is the probability in percent, not a fixed number of cells."""
    if n < 1 or not 0 <= walls <= 100:
        raise ValueError("Invalid grid parameters")
    rng = Random(seed)
    p = walls / 100
    cells = bytearray(rng.random() < p for _ in range(n * n))
    cells[0] = cells[-1] = 0
    return tuple(bytes(cells[i:i+n]) for i in range(0, n*n, n))


def neighbours(grid, u):
    r, c = u
    for dr, dc in STEPS:
        y, x = r + dr, c + dc
        if 0 <= y < len(grid) and 0 <= x < len(grid[0]) and not grid[y][x]:
            yield y, x


def recover(parent, u):
    path = []
    while u is not None:
        path.append(u)
        u = parent[u]
    return tuple(reversed(path))


def bfs(grid: Grid, trace=None) -> Result:
    """The parent map also marks a cell as discovered when enqueued."""
    goal = len(grid) - 1, len(grid[0]) - 1
    queue = deque([START])
    parent = {START: None}
    expanded = 0
    while queue:
        u = queue.popleft()
        if u == goal:
            return Result(recover(parent, u), expanded)
        expanded += 1
        if trace is not None:
            trace.append(u)
        for v in neighbours(grid, u):
            if v not in parent:
                parent[v] = u
                queue.append(v)
    return Result(None, expanded)


def _heap_search(grid, heuristic, prefer_goal, trace):
    goal = len(grid) - 1, len(grid[0]) - 1
    serial = count()
    cost = {START: 0}
    parent = {START: None}
    h0 = sum(goal) if heuristic else 0
    # Entries are (f, tie key, insertion index, g, point).
    heap = [(h0, h0 if prefer_goal else 0, next(serial), 0, START)]
    expanded = 0
    while heap:
        _, _, _, g, u = heappop(heap)
        if g != cost[u]:            # stale candidate
            continue
        if u == goal:
            return Result(recover(parent, u), expanded)
        expanded += 1
        if trace is not None:
            trace.append(u)
        for v in neighbours(grid, u):
            alt = g + 1
            if v in cost and alt >= cost[v]:
                continue
            cost[v] = alt
            parent[v] = u
            h = abs(goal[0]-v[0]) + abs(goal[1]-v[1]) if heuristic else 0
            heappush(heap, (alt+h, h if prefer_goal else 0, next(serial), alt, v))
    return Result(None, expanded)


def dijkstra(grid: Grid, trace=None) -> Result:
    return _heap_search(grid, False, False, trace)


def astar(grid: Grid, trace=None) -> Result:
    return _heap_search(grid, True, True, trace)


def astar_fifo(grid: Grid, trace=None) -> Result:
    """A separate sensitivity check: break equal f by insertion order only."""
    return _heap_search(grid, True, False, trace)


METHODS = {"BFS": bfs, "Dijkstra": dijkstra, "A*": astar}
