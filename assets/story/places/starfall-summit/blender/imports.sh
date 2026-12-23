#!/usr/bin/env bash
# Gives every model in assets/story/places/starfall-summit/ an .import that runs Starfall Summit's import script
# (assets/story/places/starfall-summit/summit_import.gd: the town pieces' import, plus the thin fog, no shadow
# for the fog, the sparks, the clouds and what lies flat, and the cloud sea lit only by the sun and moon), then lets Godot import them. The stars'
# cold glow is their star-blue vertex colour (STARGLOW, summit_kit.py), not an import step. Run from the repo root after a Blender build.
set -euo pipefail
dir=assets/story/places/starfall-summit
script="res://$dir/summit_import.gd"
for glb in "$dir"/*.glb; do
	imp="$glb.import"
	if [ ! -f "$imp" ]; then
		sed -e "s#res://assets/story/places/hearth/caboose.glb#res://$glb#" \
			-e '/^uid=/d' -e '/^path=/d' -e '/^dest_files=/d' \
			assets/story/places/hearth/caboose.glb.import > "$imp"
	fi
	line="import_script/path=\"$script\""
	if ! grep -qxF "$line" "$imp"; then
		sed -e "s#^import_script/path=.*#$line#" "$imp" > "$imp.tmp" && mv "$imp.tmp" "$imp"
	fi
done
godot --headless --path . --audio-driver Dummy --import 2>&1 | grep -E 'ERROR|error' || true
