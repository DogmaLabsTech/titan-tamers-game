#!/bin/sh
# Turns the pictures of build_shop_set.py, build_gems.py (and build_binder.py) in <folder> into the game's files in assets/pack/.
# From the repo root: sh scripts/pack/blender/pack_pictures.sh <folder>
set -e
from=$1
to=assets/pack
for name in shop-back shop-counter shop-sign binder-cover binder-ring; do
	[ -f "$from/$name.png" ] && magick "$from/$name.png" -strip -quality 90 -define webp:alpha-quality=95 -define webp:method=6 "$to/$name.webp"
done
for gem in "$from"/gem-*.png; do
	[ -f "$gem" ] && magick "$gem" -strip -define png:compression-level=9 "$to/$(basename "$gem")"
done
exit 0
