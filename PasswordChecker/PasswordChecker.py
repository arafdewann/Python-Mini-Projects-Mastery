"""Checks how strong a password is, and makes good ones.

Check one:          python PasswordChecker/PasswordChecker.py
Make a password:    python PasswordChecker/PasswordChecker.py --make 18
Make a passphrase:  python PasswordChecker/PasswordChecker.py --words 6
Nothing is saved or sent anywhere. The time to crack is a rough guess, not a promise.
"""
import argparse
import getpass
import math
import re
import secrets
import string

COMMON = set("password qwerty letmein welcome admin iloveyou dragon monkey football master login abc123 sunshine princess".split())
SWAPS = str.maketrans("@013457$!", "aoleastsi")  # p@ssw0rd is still password
ROWS = ("abcdefghijklmnopqrstuvwxyz", "0123456789", "qwertyuiop", "asdfghjkl", "zxcvbnm")
WORDS = (
    "apple arrow badge beach bread brick brush cabin candle canoe carpet castle cedar chalk cherry circle cloud "
    "clover coffee copper coral cotton crane cricket desert dinner dolphin drum eagle engine falcon feather fern "
    "field flame forest fossil garden ginger glacier guitar hammer harbor hazel helmet honey island jacket jungle "
    "kettle kitten ladder lantern lemon lizard magnet mango maple marble meadow mirror monsoon muffin needle noodle "
    "ocean olive onion orbit otter paddle panda paper pebble pencil pepper piano pillow planet pocket pumpkin quartz "
    "rabbit rainbow ribbon river rocket saddle salmon sandal scarf shadow silver spider spoon stone summer sunset "
    "tiger timber tomato tunnel turtle velvet violin walnut water whistle window winter yellow zebra"
).split()
GUESSES_PER_SECOND = 1e10  # a strong computer against a badly stored password


def patterns(password):
    """Find the easy parts that attackers try first."""
    lower, plain = password.lower(), password.lower().translate(SWAPS)
    found = []
    for word in sorted(COMMON, key=len, reverse=True):
        if word in lower or word in plain:
            found.append((f'It has "{word}" in it', len(word)))
            break
    for row in ROWS:
        for line in (row, row[::-1]):
            runs = [line[i:i + 4] for i in range(len(line) - 3) if line[i:i + 4] in lower]
            if runs:
                found.append((f'"{runs[0]}" is easy to guess', len(runs) + 3))
    repeat = re.search(r"(.)\1{2,}", password)
    if repeat:
        found.append((f'"{repeat.group()}" repeats', len(repeat.group()) - 1))
    year = re.search(r"(?:19|20)\d\d", password)
    if year:
        found.append((f"{year.group()} looks like a year", 3))
    return found


def strength(password):
    """Return (bits, problems). Each extra bit makes it twice as hard to guess."""
    if not password:
        return 0.0, ["It's empty"]
    size = 0
    size += 26 * any(c in string.ascii_lowercase for c in password)
    size += 26 * any(c in string.ascii_uppercase for c in password)
    size += 10 * any(c in string.digits for c in password)
    size += 33 * any(c not in string.ascii_letters + string.digits for c in password)
    found = patterns(password)
    # Letters inside an easy pattern count for almost nothing.
    counted = max(1, len(password) - sum(easy for _, easy in found))
    problems = [text for text, _ in found]
    if len(password) < 12:
        problems.append("It's short, use 12 or more characters")
    return counted * math.log2(size), problems


def verdict(bits):
    for limit, word in ((35, "Very weak"), (55, "Weak"), (75, "Good")):
        if bits < limit:
            return word
    return "Strong"


def crack_time(bits):
    """Average time to guess it, in words."""
    seconds = 2 ** (bits - 1) / GUESSES_PER_SECOND
    if seconds < 1:
        return "less than a second"
    for size, name in ((31_557_600, "years"), (86_400, "days"), (3600, "hours"), (60, "minutes"), (1, "seconds")):
        if seconds >= size:
            amount = seconds / size
            return "over a million years" if name == "years" and amount > 1e6 else f"about {amount:,.0f} {name}"


def make_password(length=18):
    if length < 8:
        raise ValueError("Use at least 8 characters.")
    groups = (string.ascii_lowercase, string.ascii_uppercase, string.digits, "!@#%&*-_=+?")
    while True:  # try again until every group is in it
        password = "".join(secrets.choice("".join(groups)) for _ in range(length))
        if all(any(c in group for c in password) for group in groups):
            return password


def make_phrase(words=6):
    if words < 4:
        raise ValueError("Use at least 4 words.")
    return "-".join(secrets.choice(WORDS) for _ in range(words))


def main():
    options = argparse.ArgumentParser(description="Check or make a password")
    options.add_argument("--make", type=int, metavar="LENGTH")
    options.add_argument("--words", type=int, metavar="COUNT")
    chosen = options.parse_args()
    try:
        if chosen.make is not None:
            print(make_password(chosen.make))
            return
        if chosen.words is not None:
            print(make_phrase(chosen.words))
            print(f"About {chosen.words * math.log2(len(WORDS)):.0f} bits, even if someone has this word list.")
            return
    except ValueError as problem:
        options.error(str(problem))
    bits, problems = strength(getpass.getpass("Password (it won't show): "))
    print(f"{verdict(bits)}. Time to guess it: {crack_time(bits)}")
    for problem in problems:
        print(f"  - {problem}")


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\nBye!")
