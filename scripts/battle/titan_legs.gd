class_name TitanLegs
extends SkeletonModifier3D
## A fighter's legs and tail, bent after its move is played (TitanFigure._live): it folds its legs and sinks between them
## to brace, to jump and when it is worn out, draws them up under itself in the air, and lets its tail hang or wags it.
## Laid over whatever move plays, before the head is turned (TitanGaze).

## How far a leg bends at the hip when it is folded all the way, and when it is drawn up (radians); the knee twice that.
const FOLD: float = 0.85
const TUCK: float = 0.95
const TAIL: String = "tail.1"
## A leg bent less than this at rest (a share of its length) counts as straight; the first bend (radians) comes in gently.
const STRAIGHT: float = 0.04
const EASE_IN: float = 0.15
## In a crouch no leg gets shorter than this (a share of how high its hip stands): a move that has it drawn up already folds it no
## further, or its foot would go into the belly.
const SHORTEST: float = 0.6

## The drawn titan (TitanFigure.body): the way its front looks.
var body: Node3D
## 0 to 1 each: folded with the feet where they stand, drawn up into the air. The tail down and to a side (radians).
var fold: float = 0.0
var tuck: float = 0.0
var tail_down: float = 0.0
var tail_side: float = 0.0
## What of its skin is no shin and no foot (bone -> points as that bone sees them), and the height (world y) none of it may go under in a
## crouch for a spring or a landing: a pup coming down on its hindquarters sits on the ground, not in it. `sits`: how much of a
## crouch this is (0 to 1; 0: nobody looks), so it comes and goes softly.
var belly: Dictionary = {}
var floor_y: float = 0.0
var sits: float = 0.0
## Each leg's bones, hip, knee and foot, and which way its knee goes (1 back: a front leg; -1 to the front; _take_sides
## has the last word).
var _legs: Array[PackedInt32Array] = []
var _sided: bool = false
var _tail: int = -1


## True when there is a leg or a tail to move.
func find_bones(skeleton: Skeleton3D) -> bool:
	_legs.clear()
	_sided = false
	_tail = skeleton.find_bone(TAIL)
	for kind: Array in [["upperarm", "forearm", ["frontpaw"], 1], ["thigh", "shin", ["hindpaw", "foot"], -1], ["midthigh", "midshin", ["midpaw"], -1]]:
		for side: String in [".L", ".R"]:
			var hip: int = skeleton.find_bone(kind[0] + side)
			var knee: int = skeleton.find_bone(kind[1] + side)
			for foot: String in kind[2]:
				var end: int = skeleton.find_bone(foot + side)
				if hip >= 0 and knee >= 0 and end >= 0:
					_legs.append(PackedInt32Array([hip, knee, end, kind[3]]))
	return has_legs() or _tail >= 0


func has_legs() -> bool:
	return not _legs.is_empty()


## Whether a leg starts at `bone` (`knee`: its lower half).
func starts_leg(bone: int, knee: bool = false) -> bool:
	return _legs.any(func(leg: PackedInt32Array) -> bool: return leg[1 if knee else 0] == bone)


## How far (the skeleton's units) a body sinks between legs `folded` this far, as it stands at rest.
func sinks(folded: float) -> float:
	var skeleton: Skeleton3D = get_skeleton()
	if skeleton == null or _legs.is_empty():
		return 0.0
	var to_bones: Basis = skeleton.global_transform.basis.orthonormalized().inverse() * body.global_transform.basis.orthonormalized()
	var sunk: float = 0.0
	for leg: PackedInt32Array in _legs:
		var reach: Vector2 = _reach(skeleton.get_bone_global_rest(leg[0]).origin, skeleton.get_bone_global_rest(leg[1]).origin,
			skeleton.get_bone_global_rest(leg[2]).origin, to_bones * Vector3.UP, to_bones * Vector3.RIGHT, leg[3])
		sunk += (reach.dot(Vector2.from_angle(FOLD * folded)) - reach.x) / _legs.size()
	return maxf(sunk, 0.0)


func _process_modification_with_delta(_delta: float) -> void:
	var skeleton: Skeleton3D = get_skeleton()
	if skeleton == null or not is_instance_valid(body):
		return
	var to_bones: Basis = skeleton.global_transform.basis.orthonormalized().inverse() * body.global_transform.basis.orthonormalized()
	var bend: float = FOLD * fold + TUCK * tuck
	if has_legs() and absf(bend) > 0.001:
		var up: Vector3 = to_bones * Vector3.UP
		var across: Vector3 = to_bones * Vector3.RIGHT
		if not _sided:
			_take_sides(skeleton, up, across)
		var reach: PackedVector2Array = []
		var rise: float = 0.0
		for leg: PackedInt32Array in _legs:
			reach.append(_reach(skeleton.get_bone_global_pose(leg[0]).origin, skeleton.get_bone_global_pose(leg[1]).origin,
				skeleton.get_bone_global_pose(leg[2]).origin, up, across, leg[3]))
			rise += (reach[-1].dot(Vector2.from_angle(bend)) - reach[-1].x) / _legs.size()
		if sits > 0.0:
			var most: float = rise
			for i: int in _legs.size():
				most = minf(most, maxf(-reach[i].x - SHORTEST * _stands_high(skeleton, i, up), 0.0))
			rise = lerpf(rise, most, sits)
		var lifted: float = 0.0
		for i: int in _legs.size():
			# Front and hind legs stand bent by their own amounts: each folds as far as lifts its foot as high as the others'.
			var leg: PackedInt32Array = _legs[i]
			var own: float = _bend_for(reach[i], rise) * smoothstep(0.0, EASE_IN, bend)
			lifted += (reach[i].dot(Vector2.from_angle(own)) - reach[i].x) / _legs.size()
			_turn(skeleton, leg[0], to_bones, Vector3.RIGHT, own * leg[3])
			_turn(skeleton, leg[1], to_bones, Vector3.RIGHT, -2.0 * own * leg[3])
			_turn(skeleton, leg[2], to_bones, Vector3.RIGHT, own * leg[3])
		# What folding took off the legs, the whole titan sinks by: its feet stay where they stood.
		var root: Transform3D = skeleton.get_bone_global_pose(0)
		root.origin -= up * maxf(lifted, 0.0) * clampf(FOLD * fold / bend, 0.0, 1.0)
		skeleton.set_bone_global_pose(0, root)
	if sits > 0.0:
		_sit_on_ground(skeleton)
	if _tail >= 0:
		if absf(tail_down) > 0.001:
			_turn(skeleton, _tail, to_bones, Vector3.RIGHT, -tail_down)
		if absf(tail_side) > 0.001:
			_turn(skeleton, _tail, to_bones, Vector3.UP, tail_side)


## How high hip `i` stands over its foot at rest.
func _stands_high(skeleton: Skeleton3D, i: int, up: Vector3) -> float:
	return (skeleton.get_bone_global_rest(_legs[i][0]).origin - skeleton.get_bone_global_rest(_legs[i][2]).origin).dot(up)


## Raises the whole titan onto what of its belly would be under the ground.
func _sit_on_ground(skeleton: Skeleton3D) -> void:
	var low: float = INF
	for bone: int in belly:
		for point: Vector3 in (skeleton.global_transform * skeleton.get_bone_global_pose(bone)) * (belly[bone] as PackedVector3Array):
			low = minf(low, point.y)
	if low < floor_y:
		var root: Transform3D = skeleton.get_bone_global_pose(0)
		root.origin += skeleton.global_transform.basis.inverse() * Vector3(0.0, (floor_y - low) * sits, 0.0)
		skeleton.set_bone_global_pose(0, root)


## Each knee folds the way it already stands bent: the other way it would have to snap straight through first. A leg that
## stands nearly straight keeps its kind's way.
func _take_sides(skeleton: Skeleton3D, up: Vector3, across: Vector3) -> void:
	_sided = true
	for i: int in _legs.size():
		var leg: PackedInt32Array = _legs[i]
		var stands: Vector2 = _reach(skeleton.get_bone_global_rest(leg[0]).origin, skeleton.get_bone_global_rest(leg[1]).origin,
			skeleton.get_bone_global_rest(leg[2]).origin, up, across, 1)
		if absf(stands.y) > STRAIGHT * stands.length():
			leg[3] = 1 if stands.y > 0.0 else -1
			_legs[i] = leg


## How high a foot is over its hip when the leg is bent by b towards `side`: x cos b + y sin b.
static func _reach(hip: Vector3, knee: Vector3, foot: Vector3, up: Vector3, across: Vector3, side: int) -> Vector2:
	var upper: Vector3 = knee - hip
	var lower: Vector3 = foot - knee
	return Vector2((upper + lower).dot(up), side * across.cross(upper - lower).dot(up))


## The bend that lifts a foot with this `reach` by `rise`: always the one further into the fold, so it never jumps
## from one frame to the next.
static func _bend_for(reach: Vector2, rise: float) -> float:
	if reach.length() < 0.0001:
		return 0.0
	return fposmod(reach.angle(), TAU) - acos(clampf((reach.x + rise) / reach.length(), -1.0, 1.0))


## Turns `bone` with all that hangs on it by `angle` round `axis` of the titan's own frame.
static func _turn(skeleton: Skeleton3D, bone: int, to_bones: Basis, axis: Vector3, angle: float) -> void:
	var pose: Transform3D = skeleton.get_bone_global_pose(bone)
	pose.basis = Basis((to_bones * axis).normalized(), angle) * pose.basis
	skeleton.set_bone_global_pose(bone, pose)
