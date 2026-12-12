"""Export the exact input grids or check them against the generator and hashes."""
import argparse
from pathlib import Path

from analyze import check, key, load
from experiment import fingerprint, make_grid


def grid_lines(maps):
    for m in sorted(maps, key=key):
        n, p, seed = key(m)
        grid = make_grid(n, p, seed)
        check(m['sha256'] == fingerprint(grid), key(m))
        yield f"> {n} {p} {seed}\n"
        for row in grid:
            yield ''.join('#' if cell else '.' for cell in row) + '\n'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data', type=Path, default=Path('results'))
    parser.add_argument('--file', type=Path, default=Path('inputs/grids.txt'))
    parser.add_argument('--write', action='store_true', help="create the text file")
    args = parser.parse_args()
    maps, _ = load(args.data)
    if args.write:
        args.file.parent.mkdir(parents=True, exist_ok=True)
        with args.file.open('w', encoding='ascii', newline='\n') as f:
            f.writelines(grid_lines(maps))
    with args.file.open(encoding='ascii') as f:
        for i, line in enumerate(grid_lines(maps), 1):
            check(f.readline() == line, f"grid file, line {i}")
        check(f.read(1) == "", "unexpected data at end of grid file")
    print(f"PASS  {len(maps)} grids match the generator and SHA-256 manifest")


if __name__ == '__main__':
    main()
