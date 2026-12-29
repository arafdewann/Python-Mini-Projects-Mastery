"""Keeps track of what you spend, in a small database on your computer.

Add:      python ExpenseTracker/ExpenseTracker.py add 12.50 food "Lunch at school"
List:     python ExpenseTracker/ExpenseTracker.py list --month 2026-01
Report:   python ExpenseTracker/ExpenseTracker.py report --month 2026-01
Budget:   python ExpenseTracker/ExpenseTracker.py budget food 200
Remove:   python ExpenseTracker/ExpenseTracker.py remove 3
Export:   python ExpenseTracker/ExpenseTracker.py export expenses.csv
"""
import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATABASE = Path(__file__).with_name("expenses.db")


def to_cents(text):
    """Money is stored in cents. Floats would slowly lose pennies."""
    try:
        amount = Decimal(str(text).replace("$", "").replace(",", ""))
        cents = amount * 100
        if not amount.is_finite() or cents <= 0 or cents != cents.to_integral_value():
            raise InvalidOperation
    except InvalidOperation:
        raise ValueError(f"{text!r} isn't an amount like 12.50") from None
    return int(cents)


def money(cents):
    return f"${cents / 100:,.2f}"


def to_month(text):
    try:
        return datetime.strptime(text, "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise ValueError(f"{text!r} isn't a month like 2026-01") from None


class Tracker:
    def __init__(self, path=DATABASE):
        self.db = sqlite3.connect(path)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS expenses "
                "(id INTEGER PRIMARY KEY, day TEXT NOT NULL, category TEXT NOT NULL, cents INTEGER NOT NULL, note TEXT NOT NULL)"
            )
            self.db.execute("CREATE TABLE IF NOT EXISTS budgets (category TEXT PRIMARY KEY, cents INTEGER NOT NULL)")

    def close(self):
        self.db.close()

    # The ? marks keep what you type apart from the SQL, so it can't change the query.
    def add(self, amount, category, note="", day=None):
        category = category.strip().lower()
        if not category:
            raise ValueError("Give it a category, like food")
        day = date.fromisoformat(day) if day else date.today()
        with self.db:
            return self.db.execute(
                "INSERT INTO expenses (day, category, cents, note) VALUES (?, ?, ?, ?)",
                (day.isoformat(), category, to_cents(amount), note.strip()),
            ).lastrowid

    def remove(self, number):
        with self.db:
            return self.db.execute("DELETE FROM expenses WHERE id = ?", (number,)).rowcount > 0

    def set_budget(self, category, amount):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO budgets VALUES (?, ?)", (category.strip().lower(), to_cents(amount)))

    def list(self, month=None):
        return self.db.execute(
            "SELECT id, day, category, cents, note FROM expenses WHERE day LIKE ? ORDER BY day, id",
            (f"{to_month(month)}-%" if month else "%",),
        ).fetchall()

    def report(self, month):
        """Return (category, spent, budget or None), biggest first."""
        return self.db.execute(
            "SELECT e.category, SUM(e.cents), b.cents FROM expenses e LEFT JOIN budgets b ON b.category = e.category "
            "WHERE e.day LIKE ? GROUP BY e.category ORDER BY SUM(e.cents) DESC, e.category",
            (f"{to_month(month)}-%",),
        ).fetchall()

    def export(self, path):
        rows = self.list()
        with open(path, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["id", "day", "category", "amount", "note"])
            for number, day, category, cents, note in rows:
                # A note that starts with = could run as a formula in Excel.
                safe = "'" + note if note[:1] in ("=", "+", "-", "@") else note
                writer.writerow([number, day, category, f"{cents / 100:.2f}", safe])
        return len(rows)


def show_report(rows, month):
    if not rows:
        return f"Nothing in {month}."
    total = sum(spent for _, spent, _ in rows)
    lines = [f"{month}: {money(total)}", ""]
    for category, spent, budget in rows:
        line = f"{category[:14]:14} {money(spent):>11} {'#' * max(1, round(spent / total * 25))}"
        if budget:
            left = budget - spent
            line += f"  {money(left)} left" if left >= 0 else f"  {money(-left)} over budget"
        lines.append(line)
    return "\n".join(lines)


def read_command():
    parser = argparse.ArgumentParser(description="Keep track of what you spend")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add")
    add.add_argument("amount")
    add.add_argument("category")
    add.add_argument("note", nargs="?", default="")
    add.add_argument("--day", help="like 2026-01-31, today if you leave it out")
    commands.add_parser("list").add_argument("--month")
    commands.add_parser("report").add_argument("--month", default=date.today().strftime("%Y-%m"))
    commands.add_parser("remove").add_argument("number", type=int)
    commands.add_parser("export").add_argument("file")
    budget = commands.add_parser("budget")
    budget.add_argument("category")
    budget.add_argument("amount")
    return parser, parser.parse_args()


def main():
    parser, chosen = read_command()
    with closing(Tracker()) as tracker:
        try:
            if chosen.command == "add":
                number = tracker.add(chosen.amount, chosen.category, chosen.note, chosen.day)
                print(f"Added number {number}.")
            elif chosen.command == "list":
                for number, day, category, cents, note in tracker.list(chosen.month):
                    print(f"{number:4}  {day}  {money(cents):>10}  {category:12} {note}")
            elif chosen.command == "report":
                print(show_report(tracker.report(chosen.month), chosen.month))
            elif chosen.command == "remove":
                print("Removed." if tracker.remove(chosen.number) else "There is no expense with that number.")
            elif chosen.command == "budget":
                tracker.set_budget(chosen.category, chosen.amount)
                print("Budget saved.")
            else:
                print(f"Saved {tracker.export(chosen.file)} expenses to {chosen.file}.")
        except (ValueError, OSError) as problem:
            parser.error(str(problem))


if __name__ == "__main__":
    main()
