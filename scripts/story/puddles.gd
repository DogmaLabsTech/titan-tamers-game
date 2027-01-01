class_name Puddles
extends RefCounted
## Where a shoe or a tyre throws up drops. As in weather_ground.gdshaderinc, the same low spots fill first,
## sooner on stone than on grass. Use the middle height of the paint (the top of a stone changes the edge
## by about a centimetre). Only asked at a step or a turn of the wheels, never across the whole ground.


static func depth(at: Vector3, kind: StringName, wet: float, up: Vector3) -> float:
	if wet <= 0.0 or kind == GroundKind.WATER or kind == GroundKind.WOOD:
		return 0.0
	var p := Vector2(at.x, at.z)
	if _painted(at, p):
		return wet
	var hard: float = 1.0 if kind == GroundKind.COBBLE else 0.7 if kind == GroundKind.DIRT else 0.0
	var low: float = _noise(p * 0.42 + Vector2.ONE * 17.0) * 0.8 + _noise(p * 1.3 + Vector2.ONE * 3.0) * 0.2 - 0.006
	var full: float = lerpf(0.86, lerpf(0.68, 0.6, hard), wet * wet)
	return wet * smoothstep(full, full + 0.035, low) * smoothstep(0.985, 0.997, up.y)


## The puddles painted into the paths themselves (HearthGround and PlaceKit.marks).
static func _painted(at: Vector3, p: Vector2) -> bool:
	var place: String = PlaceMaps.place_at(at)
	if place.is_empty():
		for pool: Vector4 in HearthGround.PUDDLES:
			if ((p - Vector2(pool.x, pool.y)) / Vector2(pool.z, pool.w)).length() < 0.92:
				return true
	else:
		var local: Vector3 = at - PlaceMaps.origin(place)
		var ground: Dictionary = PlaceMaps.of(place).get("ground", {})
		for mark: Dictionary in ground.get("marks", []):
			if mark.get("water", false):
				var offset: Vector2 = Vector2(local.x, local.z) - (mark.at as Vector2)
				if (offset.rotated(deg_to_rad(mark.get("turn", 0.0))) / (mark["size"] as Vector2)).length() < 0.42:
					return true
	return false


## town_soft_noise, town_hash2 and town_hash (town_noise.gdshaderinc). Keep the products in Vector2
## so they round to the same single precision as the ground's.
static func _noise(p: Vector2) -> float:
	var cell: Vector2 = p.floor()
	var f: Vector2 = p - cell
	var u: Vector2 = f * f * f * (f * (f * 6.0 - Vector2.ONE * 15.0) + Vector2.ONE * 10.0)
	var a: float = _slope(cell, f)
	var b: float = _slope(cell + Vector2.RIGHT, f - Vector2.RIGHT)
	var c: float = _slope(cell + Vector2.DOWN, f - Vector2.DOWN)
	var d: float = _slope(cell + Vector2.ONE, f - Vector2.ONE)
	return clampf(lerpf(lerpf(a, b, u.x), lerpf(c, d, u.x), u.y) * 1.4 + 0.5, 0.0, 1.0)


static func _slope(cell: Vector2, offset: Vector2) -> float:
	var h: float = _hash(cell)
	return (Vector2(h, _hash(cell + Vector2.ONE * h * 19.19)) * 2.0 - Vector2.ONE).dot(offset)


static func _hash(p: Vector2) -> float:
	p *= Vector2(123.34, 456.21)
	p -= p.floor()
	p += Vector2.ONE * p.dot(p + Vector2.ONE * 45.32)
	var value: float = (p * Vector2(p.y, p.x)).x
	return value - floorf(value)
