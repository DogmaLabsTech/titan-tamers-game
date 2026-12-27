class_name LandCorner
extends Node3D
## One corner of Glimmerland (LandLook): its field, and up to MOST of the player's titans of its type living on it, each on
## a spot of its own. TitanLand shows one corner at a time; the others are out of the tree (each has its own sky and sun).

## So many titans on one field at a time: more would be a crowd nobody can pick from, and slow on a handheld.
const MOST: int = 10
## Where they live (x, z), the middle and the front first. Small ones get the front, giants the back.
const SPOTS: Array[Vector2] = [Vector2(0.3, 1.2), Vector2(-3.9, 0.7), Vector2(4.2, 0.9), Vector2(-1.7, -2.4), Vector2(2.3, -2.6),
	Vector2(-5.7, -2.9), Vector2(6.0, -2.6), Vector2(-0.2, -6.0), Vector2(-4.1, -6.2), Vector2(4.4, -6.3)]
## From this many on, small ones and giants are sorted front to back; how far a spot may move to be clear (m).
const NUDGES: Array[Vector2] = [Vector2.ZERO, Vector2(0.7, 0.0), Vector2(-0.7, 0.0), Vector2(0.0, 0.7), Vector2(0.0, -0.7),
	Vector2(1.2, 0.5), Vector2(-1.2, 0.5), Vector2(0.9, -1.0), Vector2(-0.9, -1.0)]

var type: String = ""
## Where the player looks from.
var eye: Vector3
var titans: Array[LandTitan] = []
var _solids: Array[AABB] = []


## Builds the field into this node (in the tree), to be seen from `view`.
func build(of_type: String, view: Transform3D, fov: float) -> void:
	type = of_type
	name = "Corner_" + type
	eye = view.origin
	var look: Dictionary = LandLook.of(type)
	var marks: Array[String] = []
	marks.assign(look.get("marks", []))
	var views: Array[Transform3D] = [view]
	var stage: FightStage = FightStage.add_field(self, str(look["place"]), look, marks, views, fov)
	_solids = stage.solids
	if look.has("sky"):
		var sky := stage.env.sky.sky_material as ShaderMaterial
		for i: int in 3:
			sky.set_shader_parameter([&"top_colour", &"middle_colour", &"horizon_colour"][i], look["sky"][i])


## Puts these titans down, in place of the ones before.
func fill(fighters: Array[Fighter]) -> void:
	clear()
	var here: Array[Fighter] = fighters.slice(0, MOST)
	here.sort_custom(func(a: Fighter, b: Fighter) -> bool: return LandTitan.height_of(a.species) < LandTitan.height_of(b.species))
	var spots: Array[Vector2] = SPOTS.slice(0, here.size())
	spots.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.y > b.y)
	for i: int in here.size():
		var one: LandTitan = LandTitan.make(here[i], self, _clear_spot(spots[i]))
		titans.append(one)
		add_child(one)


func clear() -> void:
	for one: LandTitan in titans:
		remove_child(one)
		one.queue_free()
	titans.clear()


func titan(uid: String) -> LandTitan:
	for one: LandTitan in titans:
		if one.fighter.uid == uid:
			return one
	return null


## The ground's height under a spot.
func ground(at: Vector2) -> float:
	return LookGround.surface_height(at)


func _clear_spot(wanted: Vector2) -> Vector2:
	for step: Vector2 in NUDGES:
		if is_clear(wanted + step, wanted + step, 0.7):
			return wanted + step
	return wanted


## Whether something `reach` (m) round can go straight from one spot to another past the stones and trees.
func is_clear(from: Vector2, to: Vector2, reach: float) -> bool:
	for solid: AABB in _solids:
		var box := Rect2(solid.position.x, solid.position.z, solid.size.x, solid.size.z).grow(reach)
		for k: int in 5:
			if box.has_point(from.lerp(to, k / 4.0)):
				return false
	return true
