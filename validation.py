"""Distance oracle with bit-parallel layers, independent of search.neighbours."""


def reference_distance(grid):
    """Row-major bit board, one blocked separator bit after each row."""
    rows, cols = len(grid), len(grid[0])
    stride = cols + 1
    # Represent all rows in one integer. Sentinel bits prevent row wrapping.
    bits = '0'.join(''.join('0' if x else '1' for x in row) for row in grid)
    allowed = int(bits[::-1], 2)
    goal = 1 << (stride * (rows - 1) + cols - 1)
    frontier = 1 & allowed
    seen = frontier
    d = 0
    while frontier:
        if frontier & goal:
            return d
        reached = ((frontier << 1) | (frontier >> 1) |
                   (frontier << stride) | (frontier >> stride))
        frontier = reached & allowed & ~seen
        seen |= frontier
        d += 1
    return -1


def validate(grid, result, expected):
    if result.distance != expected:
        raise ValueError(f"Wrong distance: {result.distance} vs {expected}")
    path = result.path
    if path is None:
        return
    if not path or path[0] != (0, 0) or path[-1] != (len(grid)-1, len(grid[0])-1):
        raise ValueError("Wrong endpoints")
    for r, c in path:
        if not (0 <= r < len(grid) and 0 <= c < len(grid[0])) or grid[r][c]:
            raise ValueError("Path crosses a boundary or wall")
    for (r, c), (y, x) in zip(path, path[1:]):
        if abs(r-y) + abs(c-x) != 1:
            raise ValueError("Invalid step")
