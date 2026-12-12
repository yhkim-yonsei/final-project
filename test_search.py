"""Run with python -m unittest -v."""
import itertools
import unittest

from search import METHODS, Result, astar, astar_fifo, bfs, dijkstra, make_grid
from validation import reference_distance, validate


def parse(*rows):
    return tuple(bytes(ch == '#' for ch in row) for row in rows)


def enumerate_distance(grid):
    """Exhaust all simple paths on a tiny map. No queue or heuristic."""
    target = (len(grid)-1, len(grid[0])-1)
    best = len(grid)*len(grid[0])+1

    def visit(r, c, seen):
        nonlocal best
        if (r, c) == target:
            best = min(best, len(seen)-1)
            return
        for x, y in ((r+1, c), (r-1, c), (r, c+1), (r, c-1)):
            if 0 <= x < len(grid) and 0 <= y < len(grid[0]):
                if not grid[x][y] and (x, y) not in seen:
                    visit(x, y, seen | {(x, y)})
    visit(0, 0, {(0, 0)})
    return -1 if best > len(grid)*len(grid[0]) else best


class TestSearch(unittest.TestCase):
    def verify_all(self, grid, d):
        self.assertEqual(reference_distance(grid), d)
        for fn in (*METHODS.values(), astar_fifo):
            trace = []
            result = fn(grid, trace)
            validate(grid, result, d)
            self.assertEqual(result.expanded, len(trace))
            self.assertEqual(len(set(trace)), len(trace))
            self.assertNotIn((len(grid)-1, len(grid[0])-1), trace)

    def test_single_cell(self):
        self.verify_all(parse('.'), 0)

    def test_one_row(self):
        self.verify_all(parse('.....'), 4)
        self.verify_all(parse('..#..'), -1)

    def test_no_diagonal(self):
        self.verify_all(parse('.#', '#.'), -1)

    def test_detour(self):
        self.verify_all(parse('.#...', '.#.#.', '...#.'), 10)

    def test_no_row_wrap(self):
        self.verify_all(parse('..#.', '..#.', '..#.'), -1)

    def test_isolated_goal(self):
        grid = parse('....', '...#', '..#.')
        self.verify_all(grid, -1)
        self.assertEqual(astar(grid).expanded, 9)

    def test_open_tie_break(self):
        grid = make_grid(30, 0, 7)
        self.assertEqual(bfs(grid).expanded, 899)
        self.assertEqual(dijkstra(grid).expanded, 899)
        self.assertEqual(astar_fifo(grid).expanded, 899)
        self.assertEqual(astar(grid).expanded, 58)

    def test_generator(self):
        self.assertEqual(make_grid(30, 20, 0), make_grid(30, 20, 0))
        self.assertEqual(make_grid(2, 100, 0), parse('.#', '#.'))
        with self.assertRaises(ValueError):
            make_grid(0, 20, 0)

    def test_validator(self):
        with self.assertRaises(ValueError):
            validate(parse('.#', '..'), Result(((0, 0), (0, 1), (1, 1)), 2), 2)
        with self.assertRaises(ValueError):
            validate(parse('..', '..'), Result(((0, 0), (1, 1)), 1), 1)

    def test_all_3_by_3(self):
        for bits in itertools.product((0, 1), repeat=7):
            flat = bytes([0, *bits, 0])
            grid = (flat[:3], flat[3:6], flat[6:])
            with self.subTest(bits=bits):
                self.verify_all(grid, enumerate_distance(grid))


if __name__ == '__main__':
    unittest.main()
