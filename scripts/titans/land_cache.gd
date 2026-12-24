class_name LandCache
extends RefCounted
## Keeps the last few worked-out pieces of ground (LookGround's mesh points, the fight's lawn and flowers), so a
## second fight in the same place opens without working them out again. The land has a shape (LookLand.set_shape),
## and everything on it comes from fixed seeds: the same shape and the same numbers always give the same piece.
## Only numbers are kept, never nodes, meshes or materials: each stage paints its own.

## Pieces kept at once: a place's field and its town take about five.
const KEEP: int = 16

static var _kept: Dictionary = {}


## What `make` gives, worked out once for each `what` (a name and the numbers it depends on) and shape of the land.
## Shared: read it, never change it.
static func get_or_make(what: Array, make: Callable) -> Variant:
	var key: Array = [LookLand.shape(), what]
	var piece: Variant = _kept.get(key)
	if piece == null:
		piece = make.call()
	# The one used last goes to the end; the one not used for longest is let go first.
	_kept.erase(key)
	_kept[key] = piece
	if _kept.size() > KEEP:
		_kept.erase(_kept.keys()[0])
	return piece


## How many pieces are kept now, and forgetting them all (tests).
static func count() -> int:
	return _kept.size()


static func clear() -> void:
	_kept.clear()
