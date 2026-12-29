"""Tic-tac-toe against a computer that never loses (minimax).

Run it:  python TicTacToe/TicTacToe.py
"""
from functools import lru_cache

LINES = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]
EMPTY = " " * 9  # the board is 9 letters: 'X', 'O' or a space


def winner(board):
    for a, b, c in LINES:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a]
    return None


def free_spots(board):
    return [i for i, mark in enumerate(board) if mark == " "]


def place(board, spot, mark):
    if board[spot] != " ":
        raise ValueError("That spot is taken.")
    return board[:spot] + mark + board[spot + 1:]


def other(mark):
    return "O" if mark == "X" else "X"


@lru_cache(maxsize=None)
def value(board, mark):
    """How good is this board for the player who moves next?

    More than 0 means they can win, 0 is a draw, less than 0 means they lose.
    Free spots are part of the score, so it likes to win fast and lose slowly.
    """
    if winner(board):
        return -(len(free_spots(board)) + 1)  # the other player just won
    if not free_spots(board):
        return 0
    return max(-value(place(board, spot, mark), other(mark)) for spot in free_spots(board))


def best_move(board, mark):
    spots = sorted(free_spots(board), key=lambda spot: (spot != 4, spot % 2))  # centre, corners, sides
    return max(spots, key=lambda spot: -value(place(board, spot, mark), other(mark)))


def show(board):
    cells = [mark if mark != " " else str(i + 1) for i, mark in enumerate(board)]
    rows = [" {} | {} | {} ".format(*cells[i:i + 3]) for i in (0, 3, 6)]
    print("\n" + "\n---+---+---\n".join(rows) + "\n")


def ask(board):
    while True:
        answer = input("Your move (1-9): ").strip()
        if answer in list("123456789") and int(answer) - 1 in free_spots(board):
            return int(answer) - 1
        print("Pick a number you can still see on the board.")


def main():
    print("You are X. The numbers are the free spots.")
    you_start = input("Do you want to go first? (yes/no): ").strip().lower().startswith("y")
    board, turn = EMPTY, "X" if you_start else "O"
    while not winner(board) and free_spots(board):
        if turn == "X":
            show(board)
            spot = ask(board)
        else:
            spot = best_move(board, "O")
            print(f"I pick {spot + 1}.")
        board = place(board, spot, turn)
        turn = other(turn)
    show(board)
    print({"X": "You won. That should not be possible!", "O": "I win. Try again?"}.get(winner(board), "Draw. Good game!"))


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")
