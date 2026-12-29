"""A spam filter that learns from examples (Naive Bayes).

Run it:           python SpamFilter/SpamFilter.py
Check a message:  python SpamFilter/SpamFilter.py "You won a free phone, click now"
It only knows the short list below, so treat it as a demo. More examples make it smarter.
"""
import math
import re
import sys
from collections import Counter

EXAMPLES = [
    ("spam", "Congratulations! You won a free iPhone, claim your prize now"),
    ("spam", "URGENT your bank account is locked, click this link to verify"),
    ("spam", "Make $5000 a week from home, no experience needed"),
    ("spam", "Your parcel is waiting, pay a small fee to release it"),
    ("spam", "Limited offer: 90% off designer watches, buy now"),
    ("spam", "You have been selected for a cash reward, reply with your details"),
    ("spam", "Final notice: your payment failed, update your card today"),
    ("spam", "Get rich fast with crypto, guaranteed profit, join now"),
    ("spam", "Click here to claim your free gift card before midnight"),
    ("spam", "Your tax refund is ready, verify your account to get the cash"),
    ("ok", "Hey, are we still meeting at the library for the assignment?"),
    ("ok", "Can you send me the notes from today's class?"),
    ("ok", "Dinner is at seven, bring your brother if he is free"),
    ("ok", "I pushed the fix to GitHub, can you review it before Friday?"),
    ("ok", "Happy birthday! Hope you have a great day"),
    ("ok", "The website is down again, I'm checking the server logs"),
    ("ok", "Thanks for your help yesterday, the project works now"),
    ("ok", "Your appointment is on Tuesday at 3, reply yes to confirm"),
    ("ok", "Let's play some games tonight after you finish studying"),
    ("ok", "The professor moved the exam to next week"),
]


def words_in(message):
    """Split a message into simple tokens. Links and money get their own token."""
    text = message.lower()
    text = re.sub(r"(https?://|www\.)\S+", " _link_ ", text)
    text = re.sub(r"[$€£]\s?\d[\d,.]*|\d+%", " _money_ ", text)
    return re.findall(r"_\w+_|[a-z']+", text)


class SpamFilter:
    def __init__(self):
        self.words = {"spam": Counter(), "ok": Counter()}
        self.messages = Counter()

    def learn(self, label, message):
        if label not in self.words:
            raise ValueError(f"Label must be 'spam' or 'ok', not {label!r}")
        self.words[label].update(words_in(message))
        self.messages[label] += 1

    def _word_chance(self, word, label, known):
        # Adding 1 means a word we never saw doesn't turn the whole answer into zero.
        counts = self.words[label]
        return (counts[word] + 1) / (sum(counts.values()) + known)

    def spam_chance(self, message):
        """Return a number from 0 (fine) to 1 (spam)."""
        if not all(self.messages[label] for label in self.words):
            raise RuntimeError("Teach me at least one spam and one ok message first.")
        vocabulary = set(self.words["spam"]) | set(self.words["ok"])
        # Logs, because multiplying many tiny numbers would round down to zero.
        gap = math.log(self.messages["spam"] / self.messages["ok"])
        for word in words_in(message):
            if word in vocabulary:
                gap += math.log(self._word_chance(word, "spam", len(vocabulary)))
                gap -= math.log(self._word_chance(word, "ok", len(vocabulary)))
        return 1 / (1 + math.exp(-gap))

    def reasons(self, message, limit=3):
        """The words that pushed the answer toward spam the most."""
        known = len(set(self.words["spam"]) | set(self.words["ok"]))
        pushes = {
            word: self._word_chance(word, "spam", known) / self._word_chance(word, "ok", known)
            for word in set(words_in(message)) if len(word) > 2 and self.words["spam"][word]
        }
        strong = [word for word, push in pushes.items() if push > 1.5]
        return sorted(strong, key=lambda word: (-pushes[word], word))[:limit]


def trained():
    spam_filter = SpamFilter()
    for label, message in EXAMPLES:
        spam_filter.learn(label, message)
    return spam_filter


def test_on_itself():
    """Hide one example, learn from the rest, then guess the hidden one."""
    right = 0
    for hidden, (label, message) in enumerate(EXAMPLES):
        spam_filter = SpamFilter()
        for i, example in enumerate(EXAMPLES):
            if i != hidden:
                spam_filter.learn(*example)
        right += (spam_filter.spam_chance(message) > 0.5) == (label == "spam")
    return right, len(EXAMPLES)


def report(spam_filter, message):
    chance = spam_filter.spam_chance(message)
    print(f"{'SPAM' if chance > 0.5 else 'ok':4} {chance:4.0%}  {message}")
    reasons = spam_filter.reasons(message)
    if chance > 0.5 and reasons:
        print(f"            because of: {', '.join(reasons)}")


def main():
    spam_filter = trained()
    if len(sys.argv) > 1:
        report(spam_filter, " ".join(sys.argv[1:]))
        return
    print("Fair test: {} of {} hidden messages guessed right\n".format(*test_on_itself()))
    print("Type a message to check it. Press Enter on an empty line to stop.")
    while True:
        try:
            message = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message:
            break
        report(spam_filter, message)


if __name__ == "__main__":
    main()
