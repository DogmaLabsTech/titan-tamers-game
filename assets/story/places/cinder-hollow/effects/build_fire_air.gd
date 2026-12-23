extends SceneBuilder
## Makes fire_air.tscn (what Cinder Hollow's fires send up: fire_air.gd) with the fires' spots read from
## the place's data (the braziers, the camp's fire ring, the mill's stacks, the gym's chimney), so a moved one
## keeps its sparks and smoke once this is run again:
##   godot --headless --audio-driver Dummy --path . --script assets/story/places/cinder-hollow/effects/build_fire_air.gd
## tests/story/test_hollow_night.gd fails when place.gd and the scene no longer agree.

const HERE: String = "res://assets/story/places/cinder-hollow/"
const ID: String = "cinder-hollow"
const AIR: GDScript = preload("res://assets/story/places/cinder-hollow/effects/fire_air.gd")
## Where a brazier's flame starts, and the camp's fire ring from its scene's spot (blender/build_scenes.py).
const BRAZIER_TOP: float = 1.2
const CAMP_FIRE := Vector3(0.0, 0.3, 0.6)
## The tops in the models' own space (build_landmarks.py's mill, build_buildings.py's gym).
const MILL_TOPS: Array[Vector3] = [Vector3(-3.5, 14.2, -4.5), Vector3(3.5, 14.2, -4.5)]
const GYM_TOP := Vector3(-3.199, 11.2, -3.1245)


func _initialize() -> void:
	var air := Node3D.new()
	air.name = "FireAir"
	air.set_script(AIR)
	air.set(&"fires", low_fires())
	air.set(&"stacks", smoking_tops())
	save_scene(air, HERE + "effects/fire_air.tscn")


static func low_fires() -> PackedVector3Array:
	var out := PackedVector3Array()
	for entry: Variant in PlaceMaps.of(ID)["props"]:
		if not entry is Dictionary:
			continue
		match str(entry["model"]).get_file():
			"brazier.glb":
				out.append(on_entry(entry, Vector3(0.0, BRAZIER_TOP, 0.0)))
			"camp.glb":
				out.append(on_entry(entry, CAMP_FIRE))
	return out


static func smoking_tops() -> PackedVector3Array:
	var out := PackedVector3Array()
	for mark: Dictionary in PlaceMaps.of(ID)["landmarks"]:
		if str(mark["model"]).get_file() == "mill.glb":
			for top: Vector3 in MILL_TOPS:
				out.append(on_entry(mark, top))
	for house: Array in PlaceMaps.of(ID)["houses"]:
		if house[0] == "gym":
			out.append(on_entry({"at": house[1]}, GYM_TOP))
	return out


## Where `point` of a place entry's model lies from the place's middle (its spot, turn and scale).
static func on_entry(entry: Dictionary, point: Vector3) -> Vector3:
	var at: Vector2 = entry["at"]
	var turned: Vector3 = (point * float(entry.get("scale", 1.0))).rotated(Vector3.UP, deg_to_rad(float(entry.get("turn", 0.0))))
	return Vector3(at.x, 0.0, at.y) + turned
