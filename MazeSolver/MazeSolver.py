"""Makes a random maze, then finds the shortest way out (A* search).

Run it:          python MazeSolver/MazeSolver.py
Bigger maze:     python MazeSolver/MazeSolver.py --width 30 --height 12
Same maze again: python MazeSolver/MazeSolver.py --seed 5
"""
import argparse
import heapq
import random

WALL, OPEN = "#", " "
SIDES = ((0, 1), (1, 0), (0, -1), (-1, 0))


def make_maze(width, height, seed=None, loops=0.06):
    """Carve a maze by walking at random and stepping back when stuck.

    A few extra walls are removed at the end, so there is more than one way
    through and finding the shortest one means something.
    """
    if width < 2 or height < 2:
        raise ValueError("The maze needs to be at least 2 x 2.")
    rng = random.Random(seed)
    rows, columns = height * 2 + 1, width * 2 + 1
    maze = [[WALL] * columns for _ in range(rows)]
    trail = [(1, 1)]
    maze[1][1] = OPEN
    while trail:
        row, column = trail[-1]
        ways = [
            (r, c) for r, c in SIDES
            if 0 < row + r * 2 < rows and 0 < column + c * 2 < columns and maze[row + r * 2][column + c * 2] == WALL
        ]
        if not ways:
            trail.pop()
            continue
        r, c = rng.choice(ways)
        maze[row + r][column + c] = OPEN
        maze[row + r * 2][column + c * 2] = OPEN
        trail.append((row + r * 2, column + c * 2))

    for row in range(1, rows - 1):
        for column in range(1, columns - 1):
            between_rooms = (row % 2) != (column % 2)
            if maze[row][column] == WALL and between_rooms and rng.random() < loops:
                maze[row][column] = OPEN
    return maze


def solve(maze, start, end):
    """Return (path, spots checked). The path is None if there is no way through."""
    def guess(spot):  # steps left if there were no walls
        return abs(spot[0] - end[0]) + abs(spot[1] - end[1])

    waiting = [(guess(start), 0, start)]
    steps, came_from, checked = {start: 0}, {start: None}, set()
    while waiting:
        _, so_far, spot = heapq.heappop(waiting)
        if spot in checked:
            continue
        checked.add(spot)
        if spot == end:
            path = []
            while spot:
                path.append(spot)
                spot = came_from[spot]
            return path[::-1], len(checked)
        for r, c in SIDES:
            beside = (spot[0] + r, spot[1] + c)
            if not (0 <= beside[0] < len(maze) and 0 <= beside[1] < len(maze[0])) or maze[beside[0]][beside[1]] == WALL:
                continue
            if so_far + 1 < steps.get(beside, float("inf")):
                steps[beside] = so_far + 1
                came_from[beside] = spot
                heapq.heappush(waiting, (so_far + 1 + guess(beside), so_far + 1, beside))
    return None, len(checked)


def draw(maze, path=()):
    on_path = set(path)
    lines = []
    for r, row in enumerate(maze):
        line = ""
        for c, spot in enumerate(row):
            if path and (r, c) in (path[0], path[-1]):
                line += "S " if (r, c) == path[0] else "E "
            else:
                line += "##" if spot == WALL else ". " if (r, c) in on_path else "  "
        lines.append(line)
    return "\n".join(lines)


def main():
    options = argparse.ArgumentParser(description="Make a maze and solve it")
    options.add_argument("--width", type=int, default=18)
    options.add_argument("--height", type=int, default=9)
    options.add_argument("--seed", type=int)
    chosen = options.parse_args()
    try:
        maze = make_maze(chosen.width, chosen.height, chosen.seed)
    except ValueError as problem:
        options.error(str(problem))
    path, checked = solve(maze, (1, 1), (chosen.height * 2 - 1, chosen.width * 2 - 1))
    print(draw(maze, path))
    print(f"\nShortest way: {len(path) - 1} steps. I looked at {checked} spots to find it.")


if __name__ == "__main__":
    main()
