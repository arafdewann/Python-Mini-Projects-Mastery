"""Snake that plays by itself.

Watch it:        python SnakeAI/SnakeAI.py
Play yourself:   python SnakeAI/SnakeAI.py --me      (arrow keys, q to quit)
Test the AI:     python SnakeAI/SnakeAI.py --test 20 (no screen, only scores)
Watching and playing need a real terminal. On Windows: pip install windows-curses
"""
import argparse
import random
from collections import deque

UP, DOWN, LEFT, RIGHT = (0, -1), (0, 1), (-1, 0), (1, 0)
MOVES = (UP, RIGHT, DOWN, LEFT)


class Snake:
    """The rules of the game. It knows nothing about screens or AI."""

    def __init__(self, width=20, height=12, seed=None):
        self.width, self.height = width, height
        self.random = random.Random(seed)
        x, y = width // 2, height // 2
        self.body = deque([(x, y), (x - 1, y), (x - 2, y)])  # the head is first
        self.direction = RIGHT
        self.alive = True
        self.won = False
        self.food = self._new_food()

    @property
    def score(self):
        return len(self.body) - 3

    def _new_food(self):
        taken = set(self.body)
        free = [(x, y) for x in range(self.width) for y in range(self.height) if (x, y) not in taken]
        return self.random.choice(free) if free else None

    def inside(self, spot):
        return 0 <= spot[0] < self.width and 0 <= spot[1] < self.height

    def turn(self, direction):
        """Change direction. Turning straight back into your own neck is ignored."""
        if (direction[0] + self.direction[0], direction[1] + self.direction[1]) != (0, 0):
            self.direction = direction

    def step(self):
        if not self.alive or self.won:
            return
        head = (self.body[0][0] + self.direction[0], self.body[0][1] + self.direction[1])
        eating = head == self.food
        # The tail moves away this turn, so its spot is safe unless the snake grows.
        blocked = self.body if eating else list(self.body)[:-1]
        if not self.inside(head) or head in blocked:
            self.alive = False
            return
        self.body.appendleft(head)
        if eating:
            self.food = self._new_food()
            self.won = self.food is None
        else:
            self.body.pop()


def find_path(game, start, goal, walls):
    """Shortest list of moves from start to goal (breadth-first search), or None."""
    came_from = {start: None}
    queue = deque([start])
    while queue:
        spot = queue.popleft()
        if spot == goal:
            moves = []
            while came_from[spot]:
                spot, move = came_from[spot]
                moves.append(move)
            return moves[::-1]
        for move in MOVES:
            beside = (spot[0] + move[0], spot[1] + move[1])
            if game.inside(beside) and beside not in came_from and (beside == goal or beside not in walls):
                came_from[beside] = (spot, move)
                queue.append(beside)
    return None


def after(body, moves, grows):
    """Where the body will be after these moves."""
    future = deque(body)
    for i, move in enumerate(moves):
        future.appendleft((future[0][0] + move[0], future[0][1] + move[1]))
        if not (grows and i == len(moves) - 1):
            future.pop()
    return future


def can_reach_tail(game, body):
    """If the head can always get to the tail, the snake can't trap itself."""
    path = find_path(game, body[0], body[-1], set(body))
    return path is not None and len(path) > 1


def choose_move(game):
    """1. Go to the food if it's safe. 2. If not, follow the tail. 3. If stuck, any open spot."""
    path = find_path(game, game.body[0], game.food, set(game.body))
    if path:
        future = after(game.body, path, grows=True)
        if len(future) == game.width * game.height or can_reach_tail(game, future):
            return path[0]

    best, longest = None, -1
    for move in MOVES:
        spot = (game.body[0][0] + move[0], game.body[0][1] + move[1])
        if not game.inside(spot) or spot in list(game.body)[:-1] or spot == game.food:
            continue
        future = after(game.body, [move], grows=False)
        to_tail = find_path(game, future[0], future[-1], set(future))
        # A long way round to the tail leaves more room to open up.
        if to_tail and len(to_tail) > longest:
            best, longest = move, len(to_tail)
    if best:
        return best

    for move in MOVES:
        spot = (game.body[0][0] + move[0], game.body[0][1] + move[1])
        if game.inside(spot) and spot not in list(game.body)[:-1]:
            return move
    return game.direction


def autoplay(seed=None, width=10, height=8):
    """Play one whole game without drawing it."""
    game = Snake(width, height, seed)
    hungry = 0
    while game.alive and not game.won and hungry < width * height * 4:
        before = game.score
        game.turn(choose_move(game))
        game.step()
        hungry = 0 if game.score > before else hungry + 1
    return game


def play_on_screen(by_hand):
    import curses  # only needed here, so --test works on every computer

    keys = {curses.KEY_UP: UP, curses.KEY_DOWN: DOWN, curses.KEY_LEFT: LEFT, curses.KEY_RIGHT: RIGHT}

    def run(screen):
        curses.curs_set(0)
        game = Snake()
        if screen.getmaxyx()[0] < game.height + 3 or screen.getmaxyx()[1] < game.width * 2 + 3:
            return "Make the terminal window bigger and try again."
        screen.timeout(130 if by_hand else 50)
        while game.alive and not game.won:
            screen.erase()
            edge = "+" + "--" * game.width + "+"
            screen.addstr(0, 0, edge)
            screen.addstr(game.height + 1, 0, edge)
            for y in range(1, game.height + 1):
                screen.addstr(y, 0, "|")
                screen.addstr(y, game.width * 2 + 1, "|")
            screen.addstr(game.food[1] + 1, game.food[0] * 2 + 1, "()")
            for i, (x, y) in enumerate(game.body):
                screen.addstr(y + 1, x * 2 + 1, "[]" if i else "@@")
            screen.addstr(game.height + 2, 0, f"Score {game.score}   q to quit")
            key = screen.getch()
            if key == ord("q"):
                break
            if not by_hand:
                game.turn(choose_move(game))
            elif key in keys:
                game.turn(keys[key])
            game.step()
        return f"{'You filled the board! ' if game.won else ''}Final score: {game.score}"

    print(curses.wrapper(run))


def main():
    options = argparse.ArgumentParser(description="Snake that plays by itself")
    options.add_argument("--me", action="store_true", help="play with the arrow keys")
    options.add_argument("--test", type=int, metavar="GAMES", help="play this many games without a screen")
    chosen = options.parse_args()
    if chosen.test:
        scores = [autoplay(seed).score for seed in range(chosen.test)]
        print(f"{chosen.test} games on a 10 x 8 board, the best possible score is {10 * 8 - 3}")
        print(f"Average {sum(scores) / len(scores):.1f}, best {max(scores)}, worst {min(scores)}")
    else:
        play_on_screen(chosen.me)


if __name__ == "__main__":
    main()
