"""Checks that every project still works.  Run it:  python -m unittest discover tests"""
import csv
import importlib.util
import random
import tempfile
import unittest
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / name / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TinyBrainTest(unittest.TestCase):
    def test_it_learns(self):
        project = load("TinyBrain")
        brain = project.TinyBrain()
        before = project.score(brain, 2, tries=200)
        project.train(brain, rounds=60)
        self.assertLess(before, 0.4)
        self.assertEqual(project.score(brain, 0, tries=100), 1)
        self.assertGreater(project.score(brain, 2, tries=200), 0.9)


class SpamFilterTest(unittest.TestCase):
    def setUp(self):
        self.project = load("SpamFilter")

    def test_guesses(self):
        spam_filter = self.project.trained()
        self.assertGreater(spam_filter.spam_chance("Claim your free prize now, click here"), 0.9)
        self.assertLess(spam_filter.spam_chance("Can you review the assignment before class?"), 0.2)

    def test_unknown_words_change_nothing(self):
        self.assertAlmostEqual(self.project.trained().spam_chance("zzz qqq"), 0.5)

    def test_needs_both_kinds(self):
        with self.assertRaises(RuntimeError):
            self.project.SpamFilter().spam_chance("hello")


class SnakeTest(unittest.TestCase):
    def setUp(self):
        self.project = load("SnakeAI")

    def test_wall_ends_the_game(self):
        game = self.project.Snake(6, 6, seed=1)
        game.food = (0, 0)
        for _ in range(6):
            game.step()
        self.assertFalse(game.alive)

    def test_following_the_tail_is_allowed(self):
        game = self.project.Snake(6, 6, seed=1)
        game.body, game.food = deque([(1, 1), (1, 2), (2, 2), (2, 1)]), (5, 5)
        game.direction = self.project.RIGHT
        game.step()
        self.assertTrue(game.alive)

    def test_ai_plays_well(self):
        scores = [self.project.autoplay(seed, 8, 6).score for seed in range(5)]
        self.assertGreater(sum(scores) / len(scores), 30)


class TicTacToeTest(unittest.TestCase):
    def test_never_loses(self):
        """Play every game a person could play, going first or second."""
        project = load("TicTacToe")

        def play(board, turn):
            if project.winner(board) or not project.free_spots(board):
                self.assertNotEqual(project.winner(board), "X", board)
                return
            spots = project.free_spots(board) if turn == "X" else [project.best_move(board, "O")]
            for spot in spots:
                play(project.place(board, spot, turn), project.other(turn))

        play(project.EMPTY, "X")
        play(project.EMPTY, "O")

    def test_takes_the_win(self):
        self.assertEqual(load("TicTacToe").best_move("OO XX    ", "O"), 2)


class MazeTest(unittest.TestCase):
    def test_path_is_real_and_shortest(self):
        project = load("MazeSolver")
        for seed in range(15):
            maze = project.make_maze(8, 6, seed)
            end = (11, 15)
            path, _ = project.solve(maze, (1, 1), end)
            self.assertTrue(all(maze[r][c] == project.OPEN for r, c in path))
            self.assertTrue(all(abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1 for a, b in zip(path, path[1:])))
            self.assertEqual(len(path) - 1, self.count_steps(maze, end))

    @staticmethod
    def count_steps(maze, end):
        """A simple search to compare with."""
        far, queue = {(1, 1): 0}, deque([(1, 1)])
        while queue:
            r, c = queue.popleft()
            for spot in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                if maze[spot[0]][spot[1]] == " " and spot not in far:
                    far[spot] = far[(r, c)] + 1
                    queue.append(spot)
        return far[end]

    def test_no_way_through(self):
        self.assertIsNone(load("MazeSolver").solve([list(" # ")], (0, 0), (0, 2))[0])


class SiteCheckerTest(unittest.TestCase):
    def test_finds_problems(self):
        project = load("SiteChecker")
        good = ('<html lang="en"><head><title>Home</title><meta name="viewport" content="x">'
                '<meta name="description" content="Hi"></head><body><h1>Hi</h1><img src="a.png" alt="">')
        pages = {
            "https://a.test/": good + '<a href="/gone#top">x</a><a href="mailto:me@a.test">m</a><a href="https://b.test/">b</a><a href="/bad">c</a>',
            "https://a.test/bad": "<html><body><img src='cat.png'>",
        }
        opened = []

        def get(url):
            opened.append(url)
            return (200, {}, pages[url], 0.1, url) if url in pages else (404, {}, "", 0.1, url)

        report = project.check_site("https://a.test/", get=get, pause=0)
        self.assertEqual(sorted(opened), ["https://a.test/", "https://a.test/bad", "https://a.test/gone"])
        self.assertEqual(report["https://a.test/gone"], ["Error 404 (linked from https://a.test/)"])
        self.assertEqual(len(report["https://a.test/"]), 4)  # only the four headers
        self.assertIn("No title", report["https://a.test/bad"])
        self.assertTrue(any("cat.png" in problem for problem in report["https://a.test/bad"]))


class SecretScannerTest(unittest.TestCase):
    # Fake keys, put together here so other scanners don't complain about this file.
    KEY = "AIza" + "Sy" + "aB3dE5gH7jK9mN1pQ3rS5tU7vW9xY1zA3"

    def test_finds_and_hides(self):
        found = load("SecretScanner").scan_line(f'const key = "{self.KEY}"')
        self.assertEqual(found, [("Google API key", "AIza********")])

    def test_link_password_and_named_secret(self):
        scan_line = load("SecretScanner").scan_line
        self.assertEqual(scan_line("postgres://bob:" + "hunter2abc@db.test/app")[0][0], "Password in a link")
        self.assertEqual(scan_line("CLOUD_SECRET=" + "k3Jd8sLq2ZpX9")[0][0], "Possible secret")

    def test_ignores_normal_code(self):
        scan_line = load("SecretScanner").scan_line
        for line in ("token = get_token(user)", "API_KEY=your-key-here", "password: process.env.PASSWORD",
                     'secret = "changeme123"', "const token = request.headers.token"):
            self.assertEqual(scan_line(line), [], line)

    def test_skips_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            for place in ("node_modules", "src"):
                Path(folder, place).mkdir()
                Path(folder, place, "a.js").write_text(self.KEY)
            self.assertEqual(len(load("SecretScanner").scan(Path(folder))), 1)


class LogReaderTest(unittest.TestCase):
    def test_summary(self):
        project = load("LogReader")
        summary = project.Summary()
        for line in project.demo_lines(300):
            summary.add(line)
        summary.add("this is not a log line")
        self.assertEqual((summary.visits, summary.unread), (300, 1))
        self.assertEqual(list(summary.suspects), ["198.51.100.23"])
        self.assertIn("/old-page", summary.missing)
        self.assertIn("Top pages", summary.text())

    def test_empty(self):
        self.assertIn("couldn't read", load("LogReader").Summary().text())


class SubnetTest(unittest.TestCase):
    def setUp(self):
        self.project = load("SubnetHelper")

    def test_explain(self):
        facts = self.project.explain("192.168.1.130/26")
        self.assertEqual(facts["Network"], "192.168.1.128/26")
        self.assertEqual((facts["First device"], facts["Last device"]), ("192.168.1.129", "192.168.1.190"))
        self.assertEqual(self.project.explain("10.0.0.1/32")["Room for"], "1 devices")

    def test_split(self):
        plan = [str(subnet) for _, subnet in self.project.split("10.0.0.0/24", [10, 100, 50])]
        self.assertEqual(plan, ["10.0.0.0/25", "10.0.0.128/26", "10.0.0.192/28"])
        with self.assertRaises(ValueError):
            self.project.split("10.0.0.0/24", [200, 100])

    def test_questions_have_answers(self):
        rng = random.Random(1)
        self.assertTrue(all(answer for _, answer in (self.project.question(rng) for _ in range(50))))


class PasswordTest(unittest.TestCase):
    def setUp(self):
        self.project = load("PasswordChecker")

    def test_strength(self):
        weak, problems = self.project.strength("P@ssw0rd1234")
        self.assertEqual(self.project.verdict(weak), "Very weak")
        self.assertTrue(any("password" in problem for problem in problems))
        self.assertEqual(self.project.verdict(self.project.strength("vT9#kLm2!xQz7&Rw")[0]), "Strong")

    def test_made_passwords(self):
        self.assertEqual(len({self.project.make_password(16) for _ in range(50)}), 50)
        self.assertEqual(len(self.project.make_phrase(5).split("-")), 5)
        with self.assertRaises(ValueError):
            self.project.make_password(4)


class ExpenseTest(unittest.TestCase):
    def setUp(self):
        self.project = load("ExpenseTracker")
        self.tracker = self.project.Tracker(":memory:")
        self.addCleanup(self.tracker.close)

    def test_report_and_budget(self):
        self.tracker.add("0.10", "Food", day="2026-01-05")
        self.tracker.add("0.20", "food", day="2026-01-06")
        self.tracker.add("50", "games", day="2026-02-01")
        self.tracker.set_budget("food", "0.25")
        self.assertEqual(self.tracker.report("2026-01"), [("food", 30, 25)])
        self.assertIn("$0.05 over budget", self.project.show_report(self.tracker.report("2026-01"), "2026-01"))

    def test_bad_input(self):
        for amount in ("abc", "-5", "0", "1.234", "nan"):
            with self.assertRaises(ValueError, msg=amount):
                self.tracker.add(amount, "food")
        with self.assertRaises(ValueError):
            self.tracker.report("January")

    def test_strange_text_is_only_text(self):
        self.tracker.add("5", "food", "'); DROP TABLE expenses; --")
        self.assertEqual(len(self.tracker.list()), 1)

    def test_remove_and_export(self):
        number = self.tracker.add("5", "food", "=1+1")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "out.csv")
            self.assertEqual(self.tracker.export(path), 1)
            with open(path, newline="", encoding="utf-8") as file:
                self.assertEqual(list(csv.reader(file))[1][4], "'=1+1")
        self.assertTrue(self.tracker.remove(number))
        self.assertFalse(self.tracker.remove(number))


if __name__ == "__main__":
    unittest.main()
