#!/usr/bin/env bash
# The drawing budget of every place's game-camera views (docs/world-kit.md, "Budget"): fails when one is over
# 245 draw calls or 132,000 triangles at noon, dusk or night, at 1366x1024 or 1920x1080.
# Not part of tests/check.sh (it draws on a hidden screen, about 6 to 9 minutes a place). From the repo root:
#   tests/check_budget.sh [<place id>...]        (every place by default)
# Prints each place's worst case per view. Needs xvfb-run; never opens a window on a real screen.
set -uo pipefail
cd "$(dirname "$0")/.."
command -v xvfb-run >/dev/null || { echo "check_budget: xvfb-run is needed" >&2; exit 2; }
# The logs and the throw-away user data, the same folder every run (ignored by git, as check.sh's).
data="$PWD/.godot/check/budget"
mkdir -p "$data"
places=("$@")
[ ${#places[@]} -gt 0 ] || places=(hearthfield shellport cinder-hollow galecrest starfall-summit)
failed=0
for place in "${places[@]}"; do
	log="$data/$place.log"
	env -u WAYLAND_DISPLAY XDG_DATA_HOME="$data" timeout 1500 xvfb-run -a -s "-screen 0 1920x1080x24" \
		sh -c 'godot "$@"; echo "GODOT EXIT $?"' sh --display-driver x11 --rendering-driver opengl3 --audio-driver Dummy --path . \
		--script tests/story/capture_place.gd -- "$place" --check --no-stills >"$log" 2>&1
	# The game's own exit code: xvfb-run fails now and then when its screen is gone before it can close it.
	status=$(sed -n 's/^GODOT EXIT //p' "$log" | tail -n 1)
	grep '^WORST' "$log"
	if [ "${status:-none}" != 0 ] || ! grep -q '^WORST' "$log"; then
		echo "FAILED: $place (exit ${status:-none}, log $log)"
		failed=1
	fi
done
[ $failed -eq 0 ] && echo "budget: every view is inside 245 draw calls and 132,000 triangles"
exit $failed
