"""Tests for one run of the full check, whole or a part (tests/check.sh runs them; the made-up game is in check_kit.py)."""

import os
import pathlib
import signal
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from check_kit import GAME, TESTS, WHOLE_RUN, CheckCase  # noqa: E402  (needs the tests folder on the path first)


class WholeRun(CheckCase):
    def test_says_what_it_always_said_and_takes_uncommitted_work(self) -> None:
        self.game.write("scripts/b.gd", "# changed, not committed\n")
        self.assertEqual(self.assert_run([], 0), WHOLE_RUN)
        self.game.write("tests/test_zero.gd", "echo TEST PASS\n")
        self.assert_run([], 0, "ok   tests/test_zero.gd", "\nPASS\n")

    def test_never_opens_the_players_save(self) -> None:
        self.assert_run([], 0)
        folders = {line.split(" ")[0] for line in (self.game.fake / "calls").read_text(encoding="utf-8").splitlines()}
        self.assertEqual(len(folders), 1)
        folder = pathlib.Path(folders.pop())
        self.assertTrue(folder.is_relative_to(self.game.root / ".godot" / "check"), folder)
        self.assertFalse(folder.parent.exists(), "it is thrown away at the end")
        self.assertEqual(list((self.folder / "home").iterdir()), [])

    def test_every_failure_is_named_and_none_hides_the_next(self) -> None:
        limit = (self.game.root / "tests/check.sh").read_text(encoding="utf-8")
        self.assertIn("GODOT_SECONDS=120\n", limit)
        self.game.write("tests/check.sh", limit.replace("GODOT_SECONDS=120\n", "GODOT_SECONDS=3\n"))
        self.game.write("scripts/a.gd", "BROKEN\n")
        self.game.write("scenes/menu.tscn", "an old menu\n")
        self.game.write("tests/test_five.gd", "echo 'ERROR: FAILED: planted'; exit 1\n")
        self.game.write("tests/test_four.gd", "echo no verdict\n")
        self.game.write("tests/test_one.gd", "echo TEST PASS; sleep 20\n")
        self.assert_run([], 1, "FAIL scripts/a.gd\nSCRIPT ERROR: Parse Error: planted in scripts/a.gd\nok   scripts/b.gd",
                        "FAIL scenes/menu.tscn is out of date: run godot --headless --script scenes/build_menu.gd",
                        "FAIL tests/test_five.gd (phase 1)", "FAIL tests/test_four.gd (phase 1)",
                        "FAIL tests/test_one.gd (phase 1)\nTEST PASS\ncheck.sh: stopped after 3 s",
                        "ok   tests/test_two.gd", "\nFAILED\n")

    def test_a_scene_that_cannot_be_compared_fails(self) -> None:
        self.game.write("tools/normalize_scene.py", "raise SystemExit(1)\n")
        self.assert_run([], 1, "FAIL scenes/menu.tscn is out of date", "\nFAILED\n")

    def test_phases_and_a_test_that_reads_its_input(self) -> None:
        self.game.write("tests/test_five.gd", "cat; case $* in *'--phase 3') ;; *) echo TEST NEXT PHASE ;; esac; echo TEST PASS\n")
        self.game.write("tests/test_four.gd", "echo TEST NEXT PHASE; echo TEST PASS\n")
        self.assert_run([], 1, "ok   tests/test_five.gd", "FAIL tests/test_four.gd (asks for more than 5 phases)",
                        "ok   tests/test_two.gd")

    def test_fails_when_a_result_went_missing(self) -> None:
        self.game.write("tests/test_two.gd", ": >.godot/check/run-*/results; echo TEST PASS\n")
        self.assert_run([], 1, "FAIL test tests/test_one.gd was not checked", "\nFAILED\n")

    def test_fails_when_there_is_nothing_of_a_kind(self) -> None:
        for name in TESTS:
            (self.game.root / f"tests/test_{name}.gd").unlink()
        self.assert_run([], 1, "FAIL there is no test to check", "\nFAILED\n")

    def test_refuses_an_order_it_does_not_know(self) -> None:
        for args in (["--part"], ["--part", "4/3"], ["--part", "0/3"], ["--part", "1"], ["--add-up"], ["--add-up", "0"],
                     ["--part", "1/3", "x"], ["everything"], [""]):
            with self.subTest(args=args):
                self.assert_run(args, 2, "check.sh: use it with nothing")


class Parts(CheckCase):
    def run_parts(self) -> None:
        for part in (1, 2, 3):
            self.assert_run(["--part", f"{part}/3"], 0, "\nPASS\n")

    def test_parts_add_up_to_everything_and_take_in_a_new_test(self) -> None:
        self.run_parts()
        self.assert_run(["--add-up", "3"], 0, "10 of 10 scripts", "1 of 1 builders", "1 of 1 menu start", "6 of 6 tests",
                        "1 of 1 tool tests", "\nPASS\n")
        self.game.commit(seven="echo TEST PASS\n")
        self.assert_run(["--add-up", "3"], 1, "part 1/3 was run on commit", "test tests/test_seven.gd was not checked")
        self.run_parts()
        self.assert_run(["--add-up", "3"], 0, "11 of 11 scripts", "7 of 7 tests", "\nPASS\n")

    def test_a_failing_test_in_each_part_is_named(self) -> None:
        by_part = {self.game.part_of("test", f"tests/test_{name}.gd"): name for name in TESTS}
        self.assertEqual(sorted(by_part), [1, 2, 3])
        for part, name in by_part.items():
            with self.subTest(part=part):
                self.game.commit(**{other: "echo TEST PASS\n" for other in TESTS} | {name: "echo planted; exit 1\n"})
                self.assert_run(["--part", f"{part}/3"], 1, f"FAIL tests/test_{name}.gd (phase 1)", "\nFAILED\n")
                self.assert_run(["--add-up", "3"], 1, f"FAIL test tests/test_{name}.gd (see the output of part {part}/3)")

    def test_a_part_needs_exactly_the_commit(self) -> None:
        self.game.write("scripts/a.gd", "# changed\n")
        self.game.write("scripts/new.gd", "\n")
        output = self.assert_run(["--part", "1/3"], 2, "scripts/a.gd", "scripts/new.gd")
        self.assertNotIn("== Import", output)
        self.game.git("checkout", "scripts/a.gd")
        (self.game.root / "scripts/new.gd").unlink()
        self.game.write(".git/info/exclude", "hidden.png\n")
        self.game.write("assets/hidden.png", "\n")
        self.assert_run(["--part", "1/3"], 2, "not as in the commit: assets/hidden.png")
        (self.game.root / "assets/hidden.png").unlink()
        self.game.write("scripts/dist/made.gd", "\n")
        self.game.write(".gitignore", GAME[".gitignore"] + "dist/\n")
        self.game.commit()
        self.assert_run(["--part", "1/3"], 2, "git ignores these", "scripts/dist/made.gd")

    def test_a_refused_part_keeps_its_record(self) -> None:
        self.assert_run(["--part", "1/3"], 0)
        self.game.write("scripts/a.gd", "# changed\n")
        self.assert_run(["--part", "1/3"], 2)
        self.assertTrue(self.game.record(1).exists())

    def test_a_file_changed_and_put_back_during_the_run_spoils_the_part(self) -> None:
        self.game.commit(five="echo x >>data/titans.json; echo '{}' >data/titans.json; echo TEST PASS\n")
        part = self.game.part_of("test", "tests/test_five.gd")
        self.assert_run(["--part", f"{part}/3"], 1, "written during the run: data/titans.json", "\nFAILED\n")
        self.assertFalse(self.game.record(part).exists())

    def test_a_file_added_during_the_run_spoils_the_part(self) -> None:
        self.game.commit(five="echo new >assets/new.txt; echo TEST PASS\n")
        part = self.game.part_of("test", "tests/test_five.gd")
        self.assert_run(["--part", f"{part}/3"], 1, "FAIL these files are not as in the commit: assets/new.txt", "\nFAILED\n")
        self.assertFalse(self.game.record(part).exists())

    def test_the_import_may_only_write_import_files(self) -> None:
        self.assert_run(["--part", "1/3"], 0)
        (self.game.fake / "import-touches").touch()
        self.assert_run(["--part", "1/3"], 1, "FAIL these files were written during the run: project.godot\n")

    def test_a_file_only_the_import_makes_stops_the_part_there(self) -> None:
        (self.game.fake / "import-makes").touch()
        output = self.assert_run(["--part", "1/3"], 2, "after the import these files are not as in the commit: scripts/a.gd.uid")
        self.assertNotIn("== Scripts", output)

    def test_a_part_that_cannot_read_its_files_leaves_no_record(self) -> None:
        (self.game.fake / "import-breaks-git").touch()
        output = self.assert_run(["--part", "1/3"], 2, "check_parts: git status failed: planted")
        self.assertNotIn("== Scripts", output)
        self.assertFalse(self.game.record(1).exists())

    def test_a_stopped_part_leaves_no_record(self) -> None:
        part = self.game.part_of("test", "tests/test_five.gd")
        self.assert_run(["--part", f"{part}/3"], 0)
        self.assertTrue(self.game.record(part).exists())
        self.game.commit(five='touch "$FAKE/waiting"; sleep 3\n')
        run = self.game.start("--part", f"{part}/3")
        self.game.wait_for("waiting")
        os.killpg(run.pid, signal.SIGTERM)
        run.communicate(timeout=30)
        self.assertFalse(self.game.record(part).exists())
        self.assertEqual(list((self.game.root / ".godot/check").glob("run-*")), [])
        self.assert_run(["--add-up", "3"], 1, f"part {part}/3 is missing: run tests/check.sh --part {part}/3")

    def test_a_failed_import_is_not_added_up(self) -> None:
        for broken, said in (("first-import-broken", "FAIL first import"), ("import-broken", "FAIL import")):
            with self.subTest(broken=broken):
                (self.game.fake / broken).touch()
                self.assert_run(["--part", "1/3"], 1, said)
                self.assert_run(["--add-up", "3"], 1, "part 1/3 could not import the game")

if __name__ == "__main__":
    unittest.main()
