"""Tests for parts side by side and for adding them up (tests/check.sh runs them; the made-up game is in check_kit.py)."""

import json
import pathlib
import subprocess
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import check_parts  # noqa: E402  (needs the tests folder on the path first)
from check_kit import GAME, CheckCase  # noqa: E402


class SideBySide(CheckCase):
    def test_parts_share_one_import_and_everything_else_waits(self) -> None:
        self.game.commit(five='touch "$FAKE/waiting"; until [ -e "$FAKE/go" ]; do sleep 0.05; done; echo TEST PASS\n')
        first = self.game.part_of("test", "tests/test_five.gd")
        others = [part for part in (1, 2, 3) if part != first]
        run = self.game.start("--part", f"{first}/3")
        self.addCleanup((self.game.fake / "go").touch)
        self.game.wait_for("waiting")
        imports = (self.game.fake / "calls").read_text(encoding="utf-8").count("--import\n")
        self.assert_run(["--part", f"{others[0]}/3"], 0, "ok   import (made by the part already running here)", "\nPASS\n")
        self.assertEqual((self.game.fake / "calls").read_text(encoding="utf-8").count("--import\n"), imports)
        self.assert_run(["--part", f"{first}/3"], 2, f"part {first}/3 is already running here")
        self.assert_run(["--part", "1/2"], 2, "another number of parts are running here")
        self.assert_run([], 2, "another check is running here")
        self.assert_run(["--add-up", "3"], 1, f"part {first}/3 is missing")
        (self.game.fake / "go").touch()
        output, _ = run.communicate(timeout=30)
        self.assertEqual(run.returncode, 0, output)
        self.assert_run(["--part", f"{others[1]}/3"], 0, "ok   import\n")
        self.assert_run(["--add-up", "3"], 0, "\nPASS\n")

    def test_a_part_waits_for_the_import_of_another(self) -> None:
        (self.game.fake / "import-slow").touch()
        first = self.game.start("--part", "1/3")
        self.game.wait_for("importing")
        second = self.game.start("--part", "2/3")
        with self.assertRaises(subprocess.TimeoutExpired):
            second.communicate(timeout=1)
        (self.game.fake / "import-slow").unlink()
        for run, said in ((first, "ok   import\n"), (second, "ok   import")):
            output, _ = run.communicate(timeout=30)
            self.assertIn(said, output)
            self.assertEqual(run.returncode, 0, output)

    def test_no_part_joins_another_commit(self) -> None:
        self.game.commit(five='touch "$FAKE/waiting"; until [ -e "$FAKE/go" ]; do sleep 0.05; done; echo TEST PASS\n')
        first = self.game.part_of("test", "tests/test_five.gd")
        run = self.game.start("--part", f"{first}/3")
        self.addCleanup((self.game.fake / "go").touch)
        self.game.wait_for("waiting")
        self.game.commit()
        self.assert_run(["--part", f"{first % 3 + 1}/3"], 2, "parts of another commit or another number of parts are running here")
        (self.game.fake / "go").touch()
        output, _ = run.communicate(timeout=30)
        self.assertIn("FAIL another commit was checked out during the run", output)
        self.assertEqual(run.returncode, 1)
        self.assertFalse(self.game.record(first).exists())

    def test_no_part_joins_a_whole_run_or_a_failed_import(self) -> None:
        self.game.commit(five='touch "$FAKE/waiting"; until [ -e "$FAKE/go" ]; do sleep 0.05; done; echo TEST PASS\n')
        first = self.game.part_of("test", "tests/test_five.gd")
        # A good part before: what it left must not vouch for the import that fails below.
        self.assert_run(["--part", f"{first % 3 + 1}/3"], 0)
        for args, why in (([], "another check is running here"), (["--part", f"{first}/3"], "the import of the part running here failed")):
            with self.subTest(args=args):
                if args:
                    (self.game.fake / "import-broken").touch()
                run = self.game.start(*args)
                self.game.wait_for("waiting")
                self.assert_run(["--part", f"{first % 3 + 1}/3"], 2, why)
                (self.game.fake / "go").touch()
                run.communicate(timeout=30)
                (self.game.fake / "go").unlink()
                (self.game.fake / "waiting").unlink()


class AddingUp(CheckCase):
    """What must not add up. The records are made here, as three good parts would leave them."""

    def setUp(self) -> None:
        super().setUp()
        commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.game.root, env=self.game.env, check=True,
                                capture_output=True, text=True, timeout=30).stdout.strip()
        ids = subprocess.run(["git", "hash-object", *check_parts.CHECKERS], cwd=self.game.root, env=self.game.env, check=True,
                             capture_output=True, text=True, timeout=30).stdout.split()
        names = sorted(name for name in GAME if name.endswith(".gd"))
        items = [("script", name) for name in names] + [("builder", "scenes/build_menu.gd"), ("menu", "project.godot")]
        items += [("test", name) for name in names if name.startswith("tests/")]
        items += [("tool", "tests/test_tools.py")]
        self.game.record(1).parent.mkdir(parents=True)
        for part in (1, 2, 3):
            results = [[*item, "ok", 1] for item in check_parts.deal(items, part, 3)]
            self.save(part, {"part": part, "parts": 3, "commit": commit, "checkers": dict(zip(check_parts.CHECKERS, ids)),
                             "began": 0.0, "ended": 60.0, "import": "ok", "results": results})
        self.assert_run(["--add-up", "3"], 0, "\nPASS\n")

    def read(self, part: int) -> dict:
        return json.loads(self.game.record(part).read_text(encoding="utf-8"))

    def save(self, part: int, record: dict) -> None:
        self.game.record(part).write_text(json.dumps(record), encoding="utf-8")

    def assert_fails(self, *said: str) -> None:
        self.assertNotIn("\nPASS", self.assert_run(["--add-up", "3"], 1, *said, "\nFAILED\n"))

    def test_a_missing_part(self) -> None:
        self.game.record(2).unlink()
        self.assert_fails("FAIL part 2/3 is missing: run tests/check.sh --part 2/3")

    def test_a_part_of_another_commit(self) -> None:
        self.save(2, self.read(2) | {"commit": "0" * 40})
        self.assert_fails("FAIL part 2/3 was run on commit 00000000, and this is")

    def test_changed_or_added_files(self) -> None:
        self.game.write("scripts/a.gd", "# changed\n")
        self.game.write("docs/new.md", "new\n")
        self.assert_fails("not as in the commit: scripts/a.gd, docs/new.md")

    def test_a_changed_check(self) -> None:
        for name in check_parts.CHECKERS:
            with self.subTest(name=name):
                before = (self.game.root / name).read_text(encoding="utf-8")
                self.game.write(name, before + "# changed\n")
                self.assert_fails(f"not as in the commit: {name}", f"{name} is not the commit's",
                                  "part 1/3 was run by another version of tests/check.sh or tests/check_parts.py")
                # Even when git is told not to look.
                self.game.git("update-index", "--assume-unchanged", name)
                self.assert_fails(f"FAIL {name} is not the commit's")
                self.game.git("update-index", "--no-assume-unchanged", name)
                self.game.write(name, before)

    def test_a_file_git_is_told_not_to_look_at(self) -> None:
        for order in ("assume-unchanged", "skip-worktree"):
            with self.subTest(order=order):
                self.game.git("update-index", f"--{order}", "tests/test_five.gd")
                self.assert_fails("FAIL git is told not to look for changes in tests/test_five.gd")
                self.game.git("update-index", f"--no-{order}", "tests/test_five.gd")

    def test_a_record_by_another_version_of_the_check(self) -> None:
        self.save(3, self.read(3) | {"checkers": {name: "0" * 40 for name in check_parts.CHECKERS}})
        self.assert_fails("FAIL part 3/3 was run by another version of tests/check.sh or tests/check_parts.py")

    def test_an_item_left_out_checked_twice_or_failed(self) -> None:
        record = self.read(1)
        first, *rest = record["results"]
        name = f"{first[0]} {first[1]}"
        for results, said in ((rest, f"FAIL {name} was not checked"), ([first, first, *rest], f"FAIL {name} was checked 2 times"),
                              ([[*first[:2], "fail", 1], *rest], f"FAIL {name} (see the output of part 1/3)\n9 of 10 scripts"),
                              ([["test", "tests/test_gone.gd", "ok", 1], first, *rest], "tests/test_gone.gd was checked but is not in")):
            with self.subTest(said=said):
                self.save(1, record | {"results": results})
                self.assert_fails(said)
        self.save(1, record | {"results": [[*first[:2], "fail", 1], *rest]})
        self.assert_fails(f"FAIL part 1/3: {len(rest) + 1} checks, 1 of them failed, in 1 min", "ok   part 2/3: ")

    def test_a_record_of_another_part_or_a_damaged_one(self) -> None:
        self.save(1, self.read(3))
        self.game.record(2).write_text("{", encoding="utf-8")
        self.assert_fails("FAIL part 1/3 has the record of part 3/3", "FAIL part 2/3 has a record that cannot be read")


class Dealing(unittest.TestCase):
    def test_every_item_is_in_exactly_one_part(self) -> None:
        items = [("test", str(number)) for number in range(20)]
        for parts in range(1, 8):
            dealt = [check_parts.deal(items, part, parts) for part in range(1, parts + 1)]
            self.assertEqual(sorted(sum(dealt, [])), sorted(items))
            self.assertLessEqual(max(map(len, dealt)) - min(map(len, dealt)), 1)

if __name__ == "__main__":
    unittest.main()
