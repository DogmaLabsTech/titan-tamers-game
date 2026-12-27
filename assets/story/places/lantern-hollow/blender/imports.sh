#!/usr/bin/env bash
# Gives every model of Lantern Hollow and the star gate an .import that runs the town pieces' import script
# (scripts/story/piece_import.gd: vertex colours, "Glow", "Glass"), then lets Godot import them. Run from the repo
# root after a Blender build.
set -euo pipefail
for glb in assets/story/places/lantern-hollow/*.glb assets/story/star-gate/*.glb; do
	imp="$glb.import"
	if [ ! -f "$imp" ]; then
		sed -e "s#res://assets/story/places/hearth/caboose.glb#res://$glb#" \
			-e '/^uid=/d' -e '/^path=/d' -e '/^dest_files=/d' \
			assets/story/places/hearth/caboose.glb.import > "$imp"
	fi
done
godot --headless --path . --audio-driver Dummy --import 2>&1 | grep -E 'ERROR|error' || true
