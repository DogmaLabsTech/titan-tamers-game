#!/usr/bin/env bash
# Builds every Cinder Hollow model in headless Blender, from the repo root:
#   assets/story/places/cinder-hollow/blender/build_all.sh [builder ...]
# builders: props landmarks marks houses hats signs scenes (all when none is named; the trees are scripts/story/blender/build_trees.py's). Stops at the first
# builder that fails (a model over its triangle budget fails its builder). Then run Godot's
# --import, blender/no_shadows.py (the .import settings that keep the lights, hands, hills and flat
# ground out of the shadow passes) and --import again when it changed anything.
set -euo pipefail
here="assets/story/places/cinder-hollow"
scratch="${TMPDIR:-/tmp}/hollow-blend"
mkdir -p "$scratch"
builders=("$@")
if [ ${#builders[@]} -eq 0 ]; then
	builders=(props landmarks marks houses hats signs scenes)
fi
for b in "${builders[@]}"; do
	out="$here/$b"
	if [ "$b" = houses ]; then out="$here/buildings"; fi	# the four enterable ones, out of the shared house_kit
	if [ "$b" = marks ]; then out="$here/landmarks"; fi	# the landmarks that are buildings, out of it too
	echo "== $b"
	log="$scratch/build_$b.log"
	status=0
	blender -b --factory-startup --python-exit-code 1 -P "$here/blender/build_$b.py" -- \
		--out "$out" --blend-dir "$scratch" > "$log" 2>&1 || status=$?
	grep -E 'PIECE|HOUSE|OVER|Error' "$log" || true
	if [ "$status" -ne 0 ]; then
		echo "build_$b.py failed (exit $status); its log: $log" >&2
		exit 1
	fi
done
