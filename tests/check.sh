#!/usr/bin/env bash
# The game's automatic check: every script parses and type-checks, the scene builders work, the
# game starts on its menu, every test passes.
# Run from anywhere:
#   tests/check.sh              everything (over an hour)
#   tests/check.sh --part 1/3   one of three parts, for a commit with nothing changed or added since
#   tests/check.sh --add-up 3   after all three: PASS only when together they checked everything, on this commit
# Needs `godot` 4.7, python3, git and flock on PATH.
# Exit code: 0 passed, 1 failed, 2 not run (the message says why: another check runs here, or a part's files are not the commit's).
# It never changes tracked files (builders write into .godot/check/, ignored) and never opens the player's save.
# New builders (scenes/**/build_*.gd) and tests (tests/**/test_*.gd, tests/**/test_*.py) are found on their own.
set -uo pipefail

cd "$(dirname "$0")/.." || exit 1

refuse() { echo "check.sh: $*" >&2; exit 2; }

mode=whole
part=0
parts=0
if [ $# -eq 2 ] && [ "$1" = --part ] && [[ "$2" =~ ^([1-9][0-9]?)/([1-9][0-9]?)$ ]] \
	&& [ "${BASH_REMATCH[1]}" -le "${BASH_REMATCH[2]}" ]; then
	mode=part
	part=${BASH_REMATCH[1]}
	parts=${BASH_REMATCH[2]}
elif [ $# -eq 2 ] && [ "$1" = --add-up ] && [[ "$2" =~ ^[1-9][0-9]?$ ]]; then
	mode=add-up
	parts=$2
elif [ $# -ne 0 ]; then
	refuse "use it with nothing, with --part 1/3 (part 1 of 3), or with --add-up 3"
fi

fail=0
import=ok
GODOT_SECONDS=120
CHECK_DIR=.godot/check
mkdir -p "$CHECK_DIR/parts" || exit 1
work=$(mktemp -d "$PWD/$CHECK_DIR/run-XXXXXX") || exit 1
trap 'rm -rf "$work"' EXIT
log=$work/log
items=$work/items
todo=$work/todo
results=$work/results
: >"$log"
: >"$results"
# Every Godot run reads the save as it starts. This makes that an empty folder, never the player's.
export XDG_DATA_HOME=$work/user
mkdir "$XDG_DATA_HOME"

step() { printf '\n== %s\n' "$1"; }

# Runs a command for at most so many seconds, its output in $log. It gets no input: the loops below read their lists there.
limited() {
	local seconds=$1 code
	shift
	timeout "$seconds" "$@" >"$log" 2>&1 </dev/null
	code=$?
	[ "$code" -ne 124 ] || echo "check.sh: stopped after $seconds s (it hangs, or this computer is too busy)" >>"$log"
	return "$code"
}

# A Godot run fails when it exits non-zero (124 = timed out) or its log shows an error line.
# Only the engine's own exit-leak lines are ignored; they are harmless on headless exit.
LEAK_LINES='RID allocations of type .* leaked|ObjectDB instances leaked|resources still in use at exit|Leaked instance'
run_godot() {
	limited "$GODOT_SECONDS" godot --headless --path . "$@"
	local code=$?
	if grep -E 'SCRIPT ERROR|^ERROR|Parse Error' "$log" | grep -v -E "$LEAK_LINES" >/dev/null; then
		code=1
	fi
	return "$code"
}

# All there is to check, a line each: what kind it is, a tab, its file. The same order on every computer.
list_items() {
	find scripts scenes tests tools -name '*.gd' | in_order script \
		&& find scenes -name 'build_*.gd' | in_order builder \
		&& printf 'menu\tproject.godot\n' \
		&& find tests -name 'test_*.gd' | in_order test \
		&& find tests -name 'test_*.py' | in_order tool
}
in_order() { LC_ALL=C sort | sed "s/^/$1\t/"; }

# The files of one kind that this run has to check.
todo() { awk -F '\t' -v kind="$1" '$1 == kind { print $2 }' "$todo"; }

# Writes down that something was checked: its kind, its file, ok, warn, skip or fail, and the seconds since `SECONDS=0`.
# A run passes only when this names everything it had to check.
note() {
	printf '%s\t%s\t%s\t%s\n' "$1" "$2" "$3" "$SECONDS" >>"$results"
	if [ "$3" = fail ]; then fail=1; fi
}

import_game() {
	# A fresh copy has no import cache, and the theme asks for its font before the font is imported: one pass first.
	# Its theme errors are expected; a file that cannot be imported is not, and the next pass does not say so again.
	if [ ! -d .godot/imported ]; then
		run_godot --import
		if grep -E 'Error importing|FreeType' "$log"; then echo "FAIL first import"; import=fail; fail=1; fi
	fi
	if run_godot --import; then echo "ok   import"; else echo "FAIL import"; cat "$log"; import=fail; fail=1; fi
}

# Two parts can run side by side, but an import rewrites files that every Godot run reads. So the first part imports
# while no other check runs, and a part that starts later uses that import. A whole run always runs alone.
# `turn` is held from before a part looks at the files until that is settled, `running` for the whole run (shared by the
# parts).
import_in_turn() {
	local sharing=$CHECK_DIR/sharing us="$commit $parts"
	if flock -n "$running"; then
		rm -rf "$sharing"
		import_game
		if [ "$mode" = part ]; then
			if [ "$import" = ok ]; then echo "$us" >"$sharing"; fi
			flock -s "$running"
		fi
	elif [ "$mode" = part ] && flock -n -s "$running"; then
		[ -f "$sharing" ] || refuse "the import of the part running here failed; wait for that part to end"
		[ "$(cat "$sharing")" = "$us" ] \
			|| refuse "parts of another commit or another number of parts are running here ($(cat "$sharing")); wait for them"
		echo "ok   import (made by the part already running here)"
	else
		refuse "another check is running here, and a whole run needs the folder to itself (one that was stopped can take 2 minutes to end)"
	fi
	flock -u "$turn"
}

if ! list_items >"$items"; then echo "FAIL the files to check could not be listed"; printf '\nFAILED\n'; exit 1; fi
for kind in script builder test tool; do
	if ! grep -q "^$kind"$'\t' "$items"; then echo "FAIL there is no $kind to check"; printf '\nFAILED\n'; exit 1; fi
done

if [ "$mode" = add-up ]; then
	python3 tests/check_parts.py add-up "$parts" "$items" "$CHECK_DIR/parts"
	code=$?
	if [ "$code" -gt 1 ]; then printf '\nFAILED\n'; fi
	exit "$code"
fi

exec {turn}>"$CHECK_DIR/turn.lock" {running}>"$CHECK_DIR/running.lock"
commit=none
if [ "$mode" = part ]; then
	record=$CHECK_DIR/parts/$part-of-$parts.json
	exec {this_part}>"$record.lock"
	flock -n "$this_part" || refuse "part $part/$parts is already running here (one that was stopped can take 2 minutes to end)"
fi
flock -w 300 "$turn" || refuse "another check has been importing here for 5 minutes; try again when it is done"
if [ "$mode" = part ]; then
	python3 tests/check_parts.py begin "$part" "$parts" "$items" "$todo" "$work/begun.json" || exit 2
	commit=$(git rev-parse HEAD) || exit 2
else
	cp "$items" "$todo"
fi

step "Import"
import_in_turn
if [ "$mode" = part ]; then
	# From here on this part runs, so an earlier record of it no longer counts, even if it is stopped halfway.
	rm -f "$record"
	python3 tests/check_parts.py imported "$work/begun.json" || exit 2
fi

step "Scripts parse and type-check"
while IFS= read -r script; do
	SECONDS=0
	if run_godot --check-only --script "$script"; then
		echo "ok   $script"; note script "$script" ok
	else
		echo "FAIL $script"; cat "$log"; note script "$script" fail
	fi
done < <(todo script)

# Both must be readable: two failures would look the same.
same_scene() {
	python3 tools/normalize_scene.py "$1" >"$work/built" \
		&& python3 tools/normalize_scene.py "$2" >"$work/committed" \
		&& cmp -s "$work/built" "$work/committed"
}

step "Scene builders work"
while IFS= read -r builder; do
	SECONDS=0
	result=ok
	if run_godot --script "$builder" -- --check; then
		echo "ok   $builder"
		# The committed file must be what the builder makes now (ids aside): else it was not re-built.
		while read -r _ _ committed built; do
			if ! same_scene "${built#res://}" "${committed#res://}"; then
				echo "FAIL ${committed#res://} is out of date: run godot --headless --script $builder"; result=fail
			fi
		done < <(grep '^CHECK COPY ' "$log")
	else
		echo "FAIL $builder"; cat "$log"; result=fail
	fi
	note builder "$builder" "$result"
done < <(todo builder)

step "Game starts on its menu"
while IFS= read -r project; do
	SECONDS=0
	if run_godot --quit-after 120 && grep -q '^TT_READY$' "$log"; then
		echo "ok   menu loaded"; note menu "$project" ok
	else
		echo "FAIL game did not reach its menu"; cat "$log"; note menu "$project" fail
	fi
done < <(todo menu)

step "Tests"
# A test that calls next_phase() (it prints TEST NEXT PHASE) is run again in a new process, as
# after a quit and restart, with -- --phase 2, 3, ...
while IFS= read -r test; do
	SECONDS=0
	phase=1
	while :; do
		if run_godot --script "$test" -- --phase "$phase" && grep -q '^TEST PASS$' "$log"; then
			if grep -q '^TEST NEXT PHASE$' "$log"; then
				if [ "$phase" -ge 5 ]; then
					echo "FAIL $test (asks for more than 5 phases)"; note test "$test" fail; break
				fi
				phase=$((phase + 1))
				continue
			fi
			echo "ok   $test"; note test "$test" ok
		else
			echo "FAIL $test (phase $phase)"; cat "$log"; note test "$test" fail
		fi
		break
	done
done < <(todo test)

step "Tool tests"
while IFS= read -r tool; do
	SECONDS=0
	if limited 60 python3 -m unittest "$tool"; then
		echo "ok   $tool"; note tool "$tool" ok
	else
		echo "FAIL $tool"; cat "$log"; note tool "$tool" fail
	fi
done < <(todo tool)

echo
if [ "$mode" = part ]; then
	python3 tests/check_parts.py end "$todo" "$results" "$work/begun.json" "$import" "$record" || fail=1
	echo "This was part $part of $parts. When all are done: tests/check.sh --add-up $parts"
else
	python3 tests/check_parts.py complete "$todo" "$results" || fail=1
fi
if [ "$fail" -ne 0 ]; then echo "FAILED"; else echo "PASS"; fi
exit "$fail"
