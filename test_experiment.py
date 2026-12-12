"""Integration checks including corrupted CSV detection."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from analyze import load, paired, read_csv, summarize
from experiment import cases, run, write_csv


class TestExperiment(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        with contextlib.redirect_stdout(io.StringIO()):
            run(self.folder, quick=True)

    def test_design(self):
        self.assertEqual(len(cases()), 160)
        self.assertEqual(len(set(cases())), 160)
        self.assertEqual(cases(), cases())

    def test_round_trip(self):
        maps, by_map = load(self.folder, verify=True)
        self.assertEqual(len(maps), 3)
        self.assertEqual(sum(m["ref_distance"] >= 0 for m in maps), 2)
        table = summarize(maps, by_map)
        rows = [r for r in table if r['size'] == r['wall_pct'] == 'all'
                and r['method'] == 'BFS' and r['outcome'] == 'failure']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['maps'], 1)
        self.assertEqual(paired(maps, by_map)['equal_exp_bfs_dij'], 3)

    def test_bad_median(self):
        path = self.folder / 'raw.csv'
        rows = read_csv(path)
        rows[0]['median_ns'] += 1
        write_csv(path, rows)
        with self.assertRaisesRegex(ValueError, 'timings'):
            load(self.folder)

    def test_bad_map(self):
        path = self.folder / 'maps.csv'
        rows = read_csv(path)
        rows[0]['sha256'] = '0' * 64
        write_csv(path, rows)
        with self.assertRaisesRegex(ValueError, 'Audit failed'):
            load(self.folder, verify=True)


if __name__ == "__main__":
    unittest.main()
