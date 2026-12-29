"""Reads a web server log and tells you what happened.

Run it:      python LogReader/LogReader.py /var/log/nginx/access.log
Try a demo:  python LogReader/LogReader.py --demo
Works with the usual Nginx and Apache "combined" format, and with .gz files.
"""
import argparse
import gzip
import random
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone

LINE = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<request>[^"]*)" (?P<status>\d{3}) (?P<size>\d+|-)'
    r'(?: "(?P<from>[^"]*)" "(?P<agent>[^"]*)")?'
)
# Addresses that robots try when they look for a weak site.
SUSPICIOUS = re.compile(r"(?i)wp-login|xmlrpc|\.env|\.git/|phpmyadmin|\.\./|%2e%2e|union(?:\+|%20)select|<script|%3cscript")
BOT = re.compile(r"(?i)bot|crawl|spider|curl|python|scan")


def read_line(line):
    """Turn one log line into a dictionary, or None if it isn't one."""
    match = LINE.match(line)
    if not match:
        return None
    entry = match.groupdict()
    try:
        entry["time"] = datetime.strptime(entry["time"], "%d/%b/%Y:%H:%M:%S %z")
    except ValueError:
        return None
    parts = entry["request"].split()
    entry["path"] = parts[1] if len(parts) > 1 else entry["request"]
    entry["status"] = int(entry["status"])
    entry["size"] = 0 if entry["size"] == "-" else int(entry["size"])
    entry["agent"] = entry["agent"] or ""
    return entry


class Summary:
    def __init__(self):
        self.visits = self.unread = self.bytes = self.bots = 0
        self.pages, self.missing, self.statuses, self.hours = Counter(), Counter(), Counter(), Counter()
        self.people = set()
        self.suspects = defaultdict(Counter)

    def add(self, line):
        entry = read_line(line)
        if entry is None:
            self.unread += bool(line.strip())
            return
        self.visits += 1
        self.bytes += entry["size"]
        self.statuses[f"{entry['status'] // 100}xx"] += 1
        self.hours[entry["time"].hour] += 1
        path = entry["path"].split("?")[0]
        if SUSPICIOUS.search(entry["path"]):
            self.suspects[entry["ip"]][path] += 1
        elif entry["status"] == 404:
            self.missing[path] += 1
        elif entry["status"] < 400:
            self.pages[path] += 1
        if BOT.search(entry["agent"]):
            self.bots += 1
        else:
            self.people.add(entry["ip"])

    def text(self):
        if not self.visits:
            return "I couldn't read any lines. Is this an access log?"
        out = [
            f"Requests: {self.visits:,}   Different visitors: {len(self.people):,}   Bots: {self.bots / self.visits:.0%}",
            f"Data sent: {self.bytes / 1_000_000:.1f} MB",
            "Answers: " + ", ".join(f"{code} {n:,}" for code, n in sorted(self.statuses.items())),
        ]
        for title, counter in (("Top pages", self.pages), ("Broken addresses (404)", self.missing)):
            if counter:
                out += ["", title] + [f"  {n:6,}  {path[:70]}" for path, n in counter.most_common(5)]
        out += ["", "Busy hours"]
        most = max(self.hours.values())
        for hour in sorted(self.hours):
            out.append(f"  {hour:02}:00 {'#' * max(1, round(self.hours[hour] / most * 30))} {self.hours[hour]:,}")
        if self.suspects:
            out += ["", "Someone was looking for weak spots"]
            worst = sorted(self.suspects.items(), key=lambda item: -sum(item[1].values()))[:5]
            out += [f"  {ip}  {sum(paths.values())} tries, like {paths.most_common(1)[0][0][:50]}" for ip, paths in worst]
        if self.unread:
            out += ["", f"Skipped {self.unread:,} lines I couldn't read."]
        return "\n".join(out)


def demo_lines(count=600, seed=3):
    """Made-up traffic. The addresses are reserved for examples, so they belong to nobody."""
    rng = random.Random(seed)
    now = datetime(2026, 1, 5, 8, tzinfo=timezone.utc)
    for _ in range(count):
        now += timedelta(seconds=rng.randint(5, 120))
        kind = rng.random()
        ip, agent = f"192.0.2.{rng.randint(1, 80)}", "Mozilla/5.0"
        path, status = rng.choice(["/", "/", "/", "/about", "/contact", "/blog/first-post"]), 200
        if kind < 0.05:
            ip, path, status, agent = "198.51.100.23", rng.choice(["/wp-login.php", "/.env", "/.git/config"]), 404, "scanner"
        elif kind < 0.1:
            path, status = "/old-page", 404
        elif kind < 0.2:
            agent = "Googlebot/2.1"
        yield f'{ip} - - [{now:%d/%b/%Y:%H:%M:%S %z}] "GET {path} HTTP/1.1" {status} {rng.randint(400, 40000)} "-" "{agent}"'


def main():
    options = argparse.ArgumentParser(description="Summarise a web server log")
    options.add_argument("file", nargs="?")
    options.add_argument("--demo", action="store_true", help="use made-up traffic")
    chosen = options.parse_args()
    summary = Summary()
    if chosen.demo:
        lines = demo_lines()
    elif chosen.file:
        opener = gzip.open if chosen.file.endswith(".gz") else open
        try:
            with opener(chosen.file, "rt", encoding="utf-8", errors="replace") as log:
                for line in log:  # one at a time, so huge logs are fine
                    summary.add(line)
        except OSError as problem:
            sys.exit(f"Couldn't open the log: {problem}")
        lines = []
    else:
        options.error("give me a log file, or use --demo")
    for line in lines:
        summary.add(line)
    print(summary.text())


if __name__ == "__main__":
    main()
