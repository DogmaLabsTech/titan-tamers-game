class_name GrassPush
extends RefCounted
## What pushes the short grass tufts aside (GroundCover in town, WildCover in the wild area): the
## tamer's feet on foot, the two wheels on the bike, and a "wake" that eases after them, so grass the
## tamer has just passed is still pressed and rises again over a moment instead of snapping up.
## Each cover keeps one, steps it every frame and hands it to its tuft material
## (assets/story/shaders/grass_tuft.gdshader: `pushers`, `push_strength`). bend_at() mirrors the
## shader's sum, so the tests can read the bend without a screen. Keep the two the same.

## The shader holds this many pushers.
const SLOTS: int = 4
## Grass bends within this distance (metres, on the ground) of the feet and of a wheel.
const FOOT_RADIUS: float = 0.6
const WHEEL_RADIUS: float = 0.45
## How far a tuft's tip is pushed at full bend (metres; the tufts are about 0.25 m tall).
const BEND: float = 0.17
## The wake eases after the feet (or the back wheel) at this rate (1/s) and pushes this much.
const WAKE_RATE: float = 3.0
const WAKE_SHARE: float = 0.7
## Further than this from the wake in one frame, the tamer was put there, not walked (metres).
const JUMP: float = 3.0
## An unused slot: nowhere near anything, pushing nothing.
const IDLE_PUSHER: Vector4 = Vector4(0.0, -100.0, 0.0, 1.0)

var tamer: Tamer
## [x, y, z, radius] per slot, and how hard each pushes (0 to 1).
var pushers: Array[Vector4] = []
var strengths: PackedFloat32Array = []
var _wake: Vector3
var _wake_placed: bool = false


func _init(walker: Tamer) -> void:
	tamer = walker
	_clear()


func _clear() -> void:
	# Filled in place: the same arrays every frame, no new ones.
	if pushers.size() != SLOTS:
		pushers.resize(SLOTS)
		strengths.resize(SLOTS)
	pushers.fill(IDLE_PUSHER)
	strengths.fill(0.0)


## Moves the pushers to where the tamer (and its bike) is drawn now.
func step(delta: float) -> void:
	_clear()
	if tamer == null:
		return
	var feet: Vector3 = tamer.drawn_position()
	var trailing: Vector3 = feet
	if tamer.is_riding():
		var front: Vector3 = _on_ground(tamer.bike().wheel(true).global_position, feet.y)
		trailing = _on_ground(tamer.bike().wheel(false).global_position, feet.y)
		_place(0, front, WHEEL_RADIUS, 1.0)
		_place(1, trailing, WHEEL_RADIUS, 1.0)
	else:
		_place(0, feet, FOOT_RADIUS, 1.0)
	# First frame, or the tamer was put somewhere new (not walked there): the wake starts at it.
	if not _wake_placed or _wake.distance_to(trailing) > JUMP:
		_wake = trailing
		_wake_placed = true
	_wake = _wake.lerp(trailing, 1.0 - exp(-WAKE_RATE * delta))
	_place(2, _wake, WHEEL_RADIUS if tamer.is_riding() else FOOT_RADIUS, WAKE_SHARE)


func apply(material: ShaderMaterial) -> void:
	# Copies: the renderer may read the material on its own thread while step() refills these.
	material.set_shader_parameter("pushers", pushers.duplicate())
	material.set_shader_parameter("push_strength", strengths.duplicate())
	material.set_shader_parameter("bend", BEND)


func _place(slot: int, at: Vector3, radius: float, strength: float) -> void:
	pushers[slot] = Vector4(at.x, at.y, at.z, radius)
	strengths[slot] = strength


static func _on_ground(at: Vector3, ground_y: float) -> Vector3:
	return Vector3(at.x, ground_y, at.z)


## How a tuft rooted at `root` is pushed (x, z on the ground): away from each pusher, the closer the
## more, added up and held to length 1. Times BEND it is how far the tip moves.
static func bend_at(root: Vector3, at: Array[Vector4], strength: PackedFloat32Array) -> Vector2:
	var push := Vector2.ZERO
	for i: int in at.size():
		var p: Vector4 = at[i]
		var away := Vector2(root.x - p.x, root.z - p.z)
		var near: float = 1.0 - smoothstep(0.0, p.w, away.length())
		near *= 1.0 - smoothstep(0.5, 1.5, absf(root.y - p.y))
		push += (away + Vector2(0.0001, 0.0)).normalized() * near * strength[i]
	return push / push.length() if push.length() > 1.0 else push
