"""The made-up game for the tests of the full check (tests/test_check.py, tests/test_check_parts.py).

Each test runs the real check.sh in a small made-up game in a temporary folder, with a stand-in for Godot that takes no time:
it "checks" a script by looking for the word BROKEN, and it runs a made-up test file as a shell script.
"""

import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
GODOT = """#!/usr/bin/env bash
echo "$XDG_DATA_HOME $*" >>"$FAKE/calls"
script= previous=
for word; do
	if [ "$previous" = --script ]; then script=$word; fi
	previous=$word
done
case "$*" in
*--import)
	# As the real one does in a fresh copy: the same text, written again.
	if [ ! -d .godot/imported ]; then
		echo imported >assets/x.png.import
		if [ -e "$FAKE/first-import-broken" ]; then echo "ERROR: Error importing 'x.png'"; fi
	fi
	mkdir -p .godot/imported
	if [ -e "$FAKE/import-touches" ]; then touch project.godot; fi
	if [ -e "$FAKE/import-slow" ]; then 
		touch assets/x.png.import-half "$FAKE/importing"
		until [ ! -e "$FAKE/import-slow" ]; do sleep 0.05; done
		rm assets/x.png.import-half
	fi
	if [ -e "$FAKE/import-makes" ]; then echo made >scripts/a.gd.uid; fi
	if [ -e "$FAKE/import-breaks-git" ]; then touch "$FAKE/git-broken"; fi
	if [ -e "$FAKE/import-broken" ]; then echo "ERROR: Error importing 'x.png'"; fi ;;
*--check-only*) if grep -q BROKEN "$script"; then echo "SCRIPT ERROR: Parse Error: planted in $script"; fi ;;
*--quit-after*) echo TT_READY ;;
*'-- --check')
	sed -n 's/^# //p' "$script" >.godot/check/menu.tscn
	echo "CHECK COPY res://scenes/menu.tscn res://.godot/check/menu.tscn" ;;
*) . "./$script" ;;
esac
"""
GIT = f"""#!/bin/sh
if [ -e "$FAKE/git-broken" ]; then echo planted >&2; exit 1; fi
exec {shutil.which("git")} "$@"
"""
TESTS = ["one", "two", "three", "four", "five", "six"]
GAME = {
    ".gitignore": ".godot/\n__pycache__/\n*.log\n",
    "project.godot": "\n",
    "assets/x.png.import": "imported\n",
    "data/titans.json": "{}\n",
    "scripts/a.gd": "\n",
    "scripts/b.gd": "\n",
    "tools/t.gd": "\n",
    "scenes/build_menu.gd": "# a menu\n",
    "scenes/menu.tscn": "a menu\n",
    "tests/test_tools.py": "import unittest\n\n\nclass Nothing(unittest.TestCase):\n    def test_nothing(self) -> None:\n        pass\n",
    **{f"tests/test_{name}.gd": "echo TEST PASS\n" for name in TESTS},
}
COPIED = ["tests/check.sh", "tests/check_parts.py", "tools/normalize_scene.py"]
WHOLE_RUN = """
== Import
ok   import

== Scripts parse and type-check
ok   scenes/build_menu.gd
ok   scripts/a.gd
ok   scripts/b.gd
ok   tests/test_five.gd
ok   tests/test_four.gd
ok   tests/test_one.gd
ok   tests/test_six.gd
ok   tests/test_three.gd
ok   tests/test_two.gd
ok   tools/t.gd

== Scene builders work
ok   scenes/build_menu.gd

== Game starts on its menu
ok   menu loaded

== Tests
ok   tests/test_five.gd
ok   tests/test_four.gd
ok   tests/test_one.gd
ok   tests/test_six.gd
ok   tests/test_three.gd
ok   tests/test_two.gd

== Tool tests
ok   tests/test_tools.py

PASS
"""


class Game:
    """A made-up game in a folder of its own, with its own git and its own Godot."""

    def __init__(self, folder: pathlib.Path) -> None:
        self.root = folder / "game"
        self.fake = folder / "fake"
        self.env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        self.env.pop("XDG_DATA_HOME", None)
        self.env |= {
            "HOME": str(folder / "home"), "FAKE": str(self.fake), "PATH": f"{self.fake}:{os.environ['PATH']}",
            "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_AUTHOR_NAME": "Zorblax", "GIT_AUTHOR_EMAIL": "zorblax@example.invalid",
            "GIT_COMMITTER_NAME": "Zorblax", "GIT_COMMITTER_EMAIL": "zorblax@example.invalid",
        }

    def make(self) -> None:
        self.fake.mkdir(parents=True)
        (self.fake.parent / "home").mkdir()
        for name, text in GAME.items():
            self.write(name, text)
        for name in COPIED:
            (self.root / name).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / name, self.root / name)
        self.program("godot", GODOT)
        self.program("git", GIT)
        self.git("init", "--quiet")
        self.commit()

    def program(self, name: str, text: str) -> None:
        (self.fake / name).write_text(text, encoding="utf-8")
        (self.fake / name).chmod(0o755)

    def write(self, name: str, text: str) -> None:
        (self.root / name).parent.mkdir(parents=True, exist_ok=True)
        (self.root / name).write_text(text, encoding="utf-8")

    def git(self, *args: str) -> None:
        subprocess.run(["git", *args], cwd=self.root, env=self.env, check=True, capture_output=True, timeout=30)

    def commit(self, **files: str) -> None:
        """Commits everything, after writing the given tests: one="..." is tests/test_one.gd."""
        for name, text in files.items():
            self.write(f"tests/test_{name}.gd", text)
        self.git("add", "--all")
        self.git("commit", "--quiet", "--allow-empty", "--message", "made up")

    def check(self, *args: str) -> tuple[int, str]:
        run = subprocess.run(["tests/check.sh", *args], cwd=self.root, env=self.env, capture_output=True, text=True, timeout=50)
        return run.returncode, run.stdout + run.stderr

    def start(self, *args: str) -> "subprocess.Popen[str]":
        return subprocess.Popen(["tests/check.sh", *args], cwd=self.root, env=self.env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, start_new_session=True)

    def wait_for(self, name: str) -> None:
        deadline = time.monotonic() + 30
        while not (self.fake / name).exists():
            if time.monotonic() > deadline:
                raise AssertionError(f"{name} never came")
            time.sleep(0.02)

    def record(self, part: int) -> pathlib.Path:
        return self.root / f".godot/check/parts/{part}-of-3.json"

    def part_of(self, kind: str, file: str) -> int:
        """Which of three parts gets this item, by the list check.sh makes in the made-up game."""
        files = sorted(name for name in [*GAME, "tests/check.sh"] if name.endswith(".gd"))
        tests = sorted(f"tests/test_{name}.gd" for name in TESTS)
        items = [("script", name) for name in files] + [("builder", "scenes/build_menu.gd"), ("menu", "project.godot")]
        items += [("test", name) for name in tests]
        return items.index((kind, file)) % 3 + 1


class CheckCase(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory(prefix="tt-check-")
        self.addCleanup(folder.cleanup)
        self.folder = pathlib.Path(folder.name)
        self.game = self.new_game()

    def new_game(self) -> Game:
        game = Game(self.folder)
        game.make()
        return game

    def assert_run(self, args: list[str], code: int, *said: str) -> str:
        got, output = self.game.check(*args)
        for line in said:
            self.assertIn(line, output)
        self.assertEqual(got, code, output)
        return output
