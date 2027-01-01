class_name BuddyWalk
extends RefCounted
## A stretch beside the tamer every so often. Lay a second track only where both can walk.

const BESIDE: float = 1.25

var _metres: float = 0.0
var _across := Vector3.ZERO


func track(tamer: Tamer, step: Vector3, together: bool) -> Vector3:
	var feet: Vector3 = tamer.global_position
	step.y = 0.0
	_metres = fmod(_metres + step.length(), 24.0)
	var aim := Vector3.ZERO
	if together and _metres > 1.5 and _metres < 11.0:
		aim = step.normalized().cross(Vector3.UP) * BESIDE
	_across = _across.move_toward(aim, step.length() * 0.6)
	if not _across.is_zero_approx():
		var spot: Vector3 = ground(tamer, _across)
		if spot != Vector3.INF:
			return spot
		_across = Vector3.ZERO
	return feet


## As it comes alongside it leaves fewer steps between them.
func gap() -> float:
	return Buddy.GAP * (1.0 - _across.length() / BESIDE)


## Room all the way across, and dry ground there.
static func ground(tamer: Tamer, by: Vector3) -> Vector3:
	if tamer.test_move(tamer.global_transform, by):
		return Vector3.INF
	var at: Vector3 = tamer.global_position + by
	var ray := PhysicsRayQueryParameters3D.create(at + Vector3.UP * 0.4, at + Vector3.DOWN * 0.4)
	ray.exclude = [tamer.get_rid()]
	var hit: Dictionary = tamer.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty() or GroundKind.at(at) == GroundKind.WATER or GroundMarks.in_water(at):
		return Vector3.INF
	return hit.position
