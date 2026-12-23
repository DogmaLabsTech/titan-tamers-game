#!/usr/bin/env python3
"""Deals the full check out in parts and adds the parts up again (used by tests/check.sh, not by hand).

What there is to check comes from check.sh as a list with one item a line: its kind, a tab, its file. A part gets every
Nth item: neighbours in the list take about as long, so the parts stay even as files are added, and one commit always
gives the same parts. A part leaves a record of what it really ran, on which commit. Adding up trusts the records only
when they are all there, all from the commit that is checked out now with nothing changed, and name every item once.

  begin <part> <parts> <items> <todo> <begun>         writes this part's items and how the files look now
  imported <begun>                                    after the import: takes in the files only it may write again
  end <todo> <results> <begun> <import> <record>      writes the record, unless a file changed meanwhile
  complete <todo> <results>                           fails unless the results name every item once
  add-up <parts> <items> <records folder>             says whether the parts together pass
"""

import collections
import json
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
# The check itself. A record made by another version of these proves nothing.
CHECKERS = ["tests/check.sh", "tests/check_parts.py"]
PASSING = ("ok", "warn", "skip")
KINDS = {"script": "scripts", "builder": "builders", "menu": "menu start", "test": "tests", "tool": "tool tests",
         "titans": "titan data"}
SHOWN = 20

Item = tuple[str, str]
Result = tuple[str, str, str, int]


class NotSure(Exception):
    """Something this needs could not be read, so there is no verdict."""


def git(*args: str) -> str:
    run = subprocess.run(["git", "--no-optional-locks", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
    if run.returncode != 0:
        raise NotSure(f"git {args[0]} failed: {run.stderr.strip()}")
    return run.stdout


def read_items(path: str) -> list[Item]:
    items = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        kind, file = line.split("\t")
        items.append((kind, file))
    return items


def read_results(path: str) -> list[Result]:
    results = []
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        kind, file, result, seconds = line.split("\t")
        results.append((kind, file, result, int(seconds)))
    return results


def deal(items: list[Item], part: int, parts: int) -> list[Item]:
    return items[part - 1::parts]


def few(names: list[str]) -> str:
    more = f" and {len(names) - SHOWN} more" if len(names) > SHOWN else ""
    return ", ".join(names[:SHOWN]) + more


def tracked_files() -> list[str]:
    return [name for name in git("ls-files", "-z").split("\0") if name]


def not_as_committed() -> list[str]:
    """Why the files here are not the commit's: changed, added or missing ones."""
    changed = [line[3:] for line in git("status", "--porcelain", "--untracked-files=no").splitlines()]
    # Only the .gitignore files in the commit may hide a file, not this computer's own ignore lists.
    added = git("ls-files", "--others", "--exclude-per-directory=.gitignore", "-z").split("\0")
    different = changed + [name for name in added if name]
    problems = [f"these files are not as in the commit: {few(different)}"] if different else []
    # H is a file git compares; it can be told to leave one alone, and then says nothing about it.
    unseen = [line[2:] for line in git("ls-files", "-v").splitlines() if not line.startswith("H ")]
    if unseen:
        problems.append(f"git is told not to look for changes in {few(unseen)}")
    here = git("hash-object", *CHECKERS).split()
    committed = git("rev-parse", *[f"HEAD:{name}" for name in CHECKERS]).split()
    problems += [f"{name} is not the commit's" for name, a, b in zip(CHECKERS, here, committed) if a != b]
    return problems


def checkers_now() -> dict[str, str]:
    return dict(zip(CHECKERS, git("hash-object", *CHECKERS).split()))


def look_of_files() -> dict[str, list[int]]:
    """Size and change times of every file in git. An edit that is put back still moves them."""
    looks = {}
    for name in tracked_files():
        try:
            info = os.lstat(ROOT / name)
            looks[name] = [info.st_size, info.st_mtime_ns, info.st_ctime_ns]
        except FileNotFoundError:
            looks[name] = []
    return looks


def coverage_problems(wanted: list[Item], ran: list[Item]) -> list[str]:
    want, got = collections.Counter(wanted), collections.Counter(ran)
    problems = [f"{kind} {file} was not checked" for kind, file in want if (kind, file) not in got]
    for (kind, file), times in got.items():
        if (kind, file) not in want:
            problems.append(f"{kind} {file} was checked but is not in the list")
        elif times != want[(kind, file)]:
            problems.append(f"{kind} {file} was checked {times} times")
    return problems


def say_problems(problems: list[str]) -> int:
    for problem in problems:
        print(f"FAIL {problem}")
    return 1 if problems else 0


def begin(part: int, parts: int, items_file: str, todo_file: str, begun_file: str) -> int:
    items = read_items(items_file)
    problems = not_as_committed()
    unknown = sorted({file for _, file in items} - set(tracked_files()))
    if unknown:
        problems.append(f"git ignores these, so they are not in the commit: {few(unknown)}")
    if problems:
        for problem in problems:
            print(f"check.sh: a part needs exactly what is committed, but {problem}", file=sys.stderr)
        return 2
    mine = deal(items, part, parts)
    pathlib.Path(todo_file).write_text("".join(f"{kind}\t{file}\n" for kind, file in mine), encoding="utf-8")
    begun = {"part": part, "parts": parts, "commit": git("rev-parse", "HEAD").strip(), "checkers": checkers_now(),
             "began": time.time(), "files": look_of_files()}
    pathlib.Path(begun_file).write_text(json.dumps(begun), encoding="utf-8")
    return 0


def imported(begun_file: str) -> int:
    """The first import in a fresh copy writes every .import file again, the same as it was. One that comes out different,
    or a file the import had to make (an .import or .uid nobody committed), stops the part here: it could only fail."""
    problems = not_as_committed()
    if problems:
        for problem in problems:
            print(f"check.sh: a part needs exactly what is committed, but after the import {problem}", file=sys.stderr)
        return 2
    path = pathlib.Path(begun_file)
    begun = json.loads(path.read_text(encoding="utf-8"))
    begun["files"] |= {name: look for name, look in look_of_files().items() if name.endswith(".import")}
    path.write_text(json.dumps(begun), encoding="utf-8")
    return 0


def end(todo_file: str, results_file: str, begun_file: str, import_result: str, record_file: str) -> int:
    begun = json.loads(pathlib.Path(begun_file).read_text(encoding="utf-8"))
    results = read_results(results_file)
    before, now = begun.pop("files"), look_of_files()
    touched = sorted(name for name in before.keys() | now.keys() if before.get(name) != now.get(name))
    problems = not_as_committed()
    if touched:
        problems.append(f"these files were written during the run: {few(touched)}")
    if git("rev-parse", "HEAD").strip() != begun["commit"]:
        problems.append("another commit was checked out during the run")
    if problems:
        return say_problems([*problems, "so this part counts for nothing: run it again and leave the files alone"])
    record = {**begun, "ended": time.time(), "import": import_result, "results": results}
    unfinished = pathlib.Path(record_file + ".new")
    unfinished.write_text(json.dumps(record, indent=1), encoding="utf-8")
    unfinished.replace(record_file)
    return say_problems(coverage_problems(read_items(todo_file), [(r[0], r[1]) for r in results]))


def record_problem(record: dict, part: int, parts: int, commit: str, checkers: dict[str, str]) -> str:
    """Why this record cannot count, or nothing."""
    if (record["part"], record["parts"]) != (part, parts):
        return f"has the record of part {record['part']}/{record['parts']}"
    if record["commit"] != commit:
        return f"was run on commit {record['commit'][:8]}, and this is {commit[:8]}"
    if record["checkers"] != checkers:
        return "was run by another version of tests/check.sh or tests/check_parts.py"
    if record["import"] != "ok":
        return "could not import the game"
    return ""


def add_up(parts: int, items_file: str, records_folder: str) -> int:
    items = read_items(items_file)
    commit, checkers = git("rev-parse", "HEAD").strip(), checkers_now()
    failed = say_problems(not_as_committed())
    print(f"== The {parts} part(s) on commit {commit[:8]}")
    ran: list[tuple[int, Result]] = []
    for part in range(1, parts + 1):
        try:
            record = json.loads((pathlib.Path(records_folder) / f"{part}-of-{parts}.json").read_text(encoding="utf-8"))
            problem = record_problem(record, part, parts, commit, checkers)
            results = [(str(kind), str(file), str(result), int(s)) for kind, file, result, s in record["results"]]
            minutes = (record["ended"] - record["began"]) / 60
        except FileNotFoundError:
            problem, results = f"is missing: run tests/check.sh --part {part}/{parts}", []
        except (ValueError, KeyError, TypeError) as error:
            problem, results = f"has a record that cannot be read ({error!r})", []
        if problem:
            failed |= say_problems([f"part {part}/{parts} {problem}"])
            continue
        slowest = max(results, key=lambda r: r[3], default=("", "nothing", "", 0))
        bad = sum(result[2] not in PASSING for result in results)
        print(f"{'FAIL' if bad else 'ok  '} part {part}/{parts}: {len(results)} checks{f', {bad} of them failed,' if bad else ''} "
              f"in {minutes:.0f} min, longest {slowest[1]} ({slowest[3]} s)")
        ran += [(part, result) for result in results]

    print("\n== Everything there is to check")
    failed |= say_problems(coverage_problems(items, [(r[0], r[1]) for _, r in ran]))
    warnings = 0
    for part, (kind, file, result, _) in ran:
        if result == "warn":
            warnings += 1
        if result != "ok":
            word = {"warn": "WARN", "skip": "skip"}.get(result, "FAIL")
            print(f"{word} {kind} {file} (see the output of part {part}/{parts})")
        if result not in PASSING:
            failed = 1
    passed = {(kind, file) for _, (kind, file, result, _) in ran if result in PASSING}
    skipped = collections.Counter(kind for _, (kind, _, result, _) in ran if result == "skip")
    for kind in dict.fromkeys(kind for kind, _ in items):
        files = [item for item in items if item[0] == kind]
        skips = f" ({skipped[kind]} skipped)" if skipped[kind] else ""
        print(f"{sum(item in passed for item in files)} of {len(files)} {KINDS.get(kind, kind)}{skips}")

    print()
    print("FAILED" if failed else f"PASS with {warnings} WARNING(S) above" if warnings else "PASS")
    return failed


def main(args: list[str]) -> int:
    match args:
        case ["begin", part, parts, items, todo, begun]:
            return begin(int(part), int(parts), items, todo, begun)
        case ["imported", begun]:
            return imported(begun)
        case ["end", todo, results, begun, import_result, record]:
            return end(todo, results, begun, import_result, record)
        case ["complete", todo, results]:
            return say_problems(coverage_problems(read_items(todo), [(r[0], r[1]) for r in read_results(results)]))
        case ["add-up", parts, items, records]:
            return add_up(int(parts), items, records)
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (NotSure, OSError, subprocess.TimeoutExpired) as problem:
        print(f"check_parts: {problem}", file=sys.stderr)
        sys.exit(2)
