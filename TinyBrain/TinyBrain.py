"""A small neural network made from scratch. It learns to read the digits 0 to 9.

Run it:  python TinyBrain/TinyBrain.py
No NumPy and no AI library, so you can see every step of how it learns.
"""
import math
import random

# Each digit is a 5 x 7 picture. '#' is ink and '.' is empty.
DIGITS = {
    0: ".###. #...# #..## #.#.# ##..# #...# .###.",
    1: "..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.",
    2: ".###. #...# ....# ...#. ..#.. .#... #####",
    3: "##### ...#. ..#.. ...#. ....# #...# .###.",
    4: "...#. ..##. .#.#. #..#. ##### ...#. ...#.",
    5: "##### #.... ####. ....# ....# #...# .###.",
    6: "..##. .#... #.... ####. #...# #...# .###.",
    7: "##### ....# ...#. ..#.. .#... .#... .#...",
    8: ".###. #...# #...# .###. #...# #...# .###.",
    9: ".###. #...# #...# .#### ....# ...#. .##..",
}


def to_pixels(picture):
    """Turn a picture into a list of 1s and 0s."""
    return [1.0 if dot == "#" else 0.0 for dot in picture.replace(" ", "")]


def add_noise(pixels, flips, rng):
    """Flip a few random pixels, like a messy scan."""
    messy = pixels[:]
    for i in rng.sample(range(len(messy)), flips):
        messy[i] = 1.0 - messy[i]
    return messy


def softmax(scores):
    """Turn raw scores into chances that add up to 1."""
    top = max(scores)  # taking the biggest away keeps exp() from getting huge
    powers = [math.exp(score - top) for score in scores]
    total = sum(powers)
    return [power / total for power in powers]


class TinyBrain:
    """35 pixels go in, one hidden layer thinks, 10 chances come out."""

    def __init__(self, inputs=35, hidden=20, outputs=10, seed=7):
        rng = random.Random(seed)
        size = 1 / math.sqrt(inputs)
        # One row of weights per neuron. The last number in each row is the bias.
        self.hidden = [[rng.gauss(0, size) for _ in range(inputs)] + [0.0] for _ in range(hidden)]
        self.output = [[rng.gauss(0, size) for _ in range(hidden)] + [0.0] for _ in range(outputs)]

    @staticmethod
    def _layer(rows, values):
        return [sum(w * v for w, v in zip(row, values)) + row[-1] for row in rows]

    def think(self, pixels):
        """Return what the hidden layer said and the chance of each digit."""
        middle = [math.tanh(x) for x in self._layer(self.hidden, pixels)]
        return middle, softmax(self._layer(self.output, middle))

    def learn(self, pixels, answer, rate=0.1):
        """Look at one example, see how wrong we were, and nudge every weight."""
        middle, chances = self.think(pixels)
        # How far each output was from the right answer.
        errors = [chance - (digit == answer) for digit, chance in enumerate(chances)]
        # Send that error back to the hidden layer (this is "backpropagation").
        blame = [
            (1 - m * m) * sum(error * row[i] for error, row in zip(errors, self.output))
            for i, m in enumerate(middle)
        ]
        self._nudge(self.output, middle, errors, rate)
        self._nudge(self.hidden, pixels, blame, rate)
        return -math.log(max(chances[answer], 1e-12))

    @staticmethod
    def _nudge(rows, values, errors, rate):
        for row, error in zip(rows, errors):
            for i, value in enumerate(values):
                row[i] -= rate * error * value
            row[-1] -= rate * error

    def guess(self, pixels):
        """Return the most likely digit and how sure we are."""
        chances = self.think(pixels)[1]
        best = max(range(len(chances)), key=chances.__getitem__)
        return best, chances[best]


def train(brain, rounds=150, seed=1, show=False):
    """Show every digit many times, clean and messy."""
    rng = random.Random(seed)
    lessons = [(digit, to_pixels(picture)) for digit, picture in DIGITS.items()]
    for number in range(1, rounds + 1):
        rng.shuffle(lessons)
        loss = 0
        for digit, pixels in lessons:
            loss += brain.learn(pixels, digit)
            brain.learn(add_noise(pixels, 2, rng), digit)
        if show and number % 30 == 0:
            print(f"Round {number:3}: average mistake {loss / len(lessons):.4f}")


def score(brain, flips, tries=500, seed=99):
    """How often is it right on messy digits it has never seen?"""
    rng = random.Random(seed)
    right = 0
    for _ in range(tries):
        digit = rng.randrange(10)
        right += brain.guess(add_noise(to_pixels(DIGITS[digit]), flips, rng))[0] == digit
    return right / tries


def main():
    brain = TinyBrain()
    print(f"Before training: {score(brain, 2):.0%} right (guessing gives about 10%)\n")
    train(brain, show=True)
    print()
    for flips in (0, 2, 4, 6):
        print(f"With {flips} wrong pixels: {score(brain, flips):.0%} right")

    messy = add_noise(to_pixels(DIGITS[random.randrange(10)]), 3, random)
    print("\nCan you read this one?\n")
    for row in range(7):
        print("   " + "".join("##" if dot else "  " for dot in messy[row * 5:row * 5 + 5]))
    digit, sure = brain.guess(messy)
    print(f"\nI think it's a {digit}. I'm {sure:.0%} sure.")


if __name__ == "__main__":
    main()
