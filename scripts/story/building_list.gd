class_name BuildingList
extends RefCounted
## The buildings the tamer can walk into (home, shop, medical, gym), each read from its
## `assets/story/buildings/<name>/building.json` (the building contract: metres, Godot axes, the door
## facing +z). A building whose folder is not there yet gets a plain placeholder of the contract's
## sizes, so the doors and rooms work before the models do.
##
## A block is [cx, cz, w, d] on the room's floor, or [cx, cz, w, d, r] with its corners rounded to
## radius r (r = w / 2 = d / 2 is a round block: a table, a pillar, a nest), so round furniture
## blocks round and the tamer slides round its edge instead of catching on a corner.
##
## Each room stands in the same scene as the town (no loading), far south of it (ROOMS_Z), one beside
## the other (ROOM_SPACING apart): the camera never sees the town from there, nor a room from the town.

const NAMES: Array[String] = ["home", "shop", "medical", "gym"]
## Buildings that stand in one place only: their rooms are not in the story scene but built when the tamer comes to that place
## (the daycare: DaycareLife). Their rooms stand on the first one's other side,
## so a save made in one still fits when a name joins either list at its end.
const LATER: Array[String] = ["daycare"]
const FOLDER: String = "res://assets/story/buildings/%s/"
## A room's usual floor, as the contract gives it (x by z, metres; the gym's hall is deeper,
## room_size) and its walls' height.
const ROOM: Vector2 = Vector2(9.0, 7.0)
const WALL_HEIGHT: float = 3.0
## How wide the gap in the middle of a room's front is, where the tamer walks in and out.
const DOOR_GAP: float = 1.6
## Where the rooms stand: the middle of the first room's floor, and how far apart along x.
const ROOMS_Z: float = 150.0
const ROOM_SPACING: float = 30.0
const FIRST_ROOM_X: float = -45.0
## Everything this far south is inside a room (GroundKind calls it wood; the town ends at z 45).
const ROOMS_FROM_Z: float = ROOMS_Z - 20.0

## The contract's placeholder for each building (what its building.json will hold): the largest
## footprint, a door on the front, a few blocks for furniture and where the person and counter stand.
const PLACEHOLDERS: Dictionary[String, Dictionary] = {
	"home": {
		"footprint": [6.0, 4.5, 4.5], "door": [0.0, 2.25], "room": [9, 7],
		"blocks": [[-3.2, -2.6, 2.2, 1.4], [3.0, -2.9, 2.4, 0.8], [2.8, 1.2, 1.4, 1.4]],
		"spots": {"npc": [-1.5, -1.0], "counter": [-1.5, 0.0]},
	},
	"shop": {
		"footprint": [6.5, 4.5, 4.5], "door": [0.0, 2.25], "room": [9, 7],
		"blocks": [[0.0, -1.6, 4.0, 0.8], [-3.8, -1.0, 1.0, 3.0], [3.8, -1.0, 1.0, 3.0]],
		"spots": {"npc": [0.0, -2.4], "counter": [0.0, -0.8]},
	},
	"medical": {
		"footprint": [6.6, 5.0, 6.0], "door": [0.0, 3.0], "room": [9, 7],
		"blocks": [[-3.2, -1.8, 1.4, 2.2], [3.2, -1.8, 1.4, 2.2], [0.0, -2.2, 2.6, 0.8]],
		"spots": {"npc": [0.0, -2.9], "counter": [0.0, -1.4]},
	},
	"gym": {
		"footprint": [8.5, 6.0, 8.0], "door": [0.0, 4.0], "room": [9, 12],
		"blocks": [[0.0, -5.45, 3.4, 0.9], [-4.05, -5.35, 0.7, 0.7], [4.05, -5.35, 0.7, 0.7]],
		"spots": {"npc": [0.0, -5.18], "counter": [0.0, -4.2]},
	},
	"daycare": {
		"footprint": [4.2, 5.1, 5.0], "door": [0.0, 1.75], "room": [9, 7],
		"blocks": [[-3.3, 0.75, 1.84, 0.82]],
		"spots": {"npc": [-3.3, -0.15], "counter": [-3.3, 1.75]},
	},
}

## Rooms that are no building's: a secret quest's (QuestRoom puts them in). Name -> as building() gives one, with "origin" too
## (the middle of its floor, in the world).
static var hidden: Dictionary[String, Dictionary] = {}
## Read once per run: name -> the building (see load_building()).
static var _cache: Dictionary[String, Dictionary] = {}
## A building's detailed models cast their shadows from a copy at their lowest detail (cheap_shadows).
const SHADOW_NODE: String = "Shadow"
const SHADOW_LOD_BIAS: float = 0.001

static var _door_widths: Dictionary[String, float] = {}
## model_door_width's, by the model's path.
static var _model_door_widths: Dictionary[String, float] = {}


## Is there a building called `name` at all (in every town, or in one)?
static func knows(name: String) -> bool:
	return NAMES.has(name) or LATER.has(name)


## Every building, in NAMES order.
static func all() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for name: String in NAMES:
		out.append(building(name))
	return out


## One building: its building.json (or its placeholder), plus "name", "outside" and "inside" (the
## model paths, empty while the model is not there yet) and "placeholder" (true without a json).
static func building(name: String) -> Dictionary:
	if hidden.has(name):
		return hidden[name]
	if not _cache.has(name):
		_cache[name] = load_building(name)
	return _cache[name]


static func load_building(name: String) -> Dictionary:
	var folder: String = FOLDER % name
	var data: Dictionary = (PLACEHOLDERS[name] as Dictionary).duplicate(true)
	var placeholder: bool = true
	var json_path: String = folder + "building.json"
	if FileAccess.file_exists(json_path):
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(json_path))
		if parsed is Dictionary and valid(parsed):
			data = parsed
			placeholder = false
		else:
			push_error("BuildingList: %s does not follow the building contract; using a placeholder" % json_path)
	data["name"] = name
	data["placeholder"] = placeholder
	data["outside"] = folder + "outside.glb" if ResourceLoader.exists(folder + "outside.glb") else ""
	data["inside"] = folder + "inside.glb" if ResourceLoader.exists(folder + "inside.glb") else ""
	return data


## True when `data` has every field of the contract, each the right shape.
static func valid(data: Dictionary) -> bool:
	if not (_numbers(data.get("footprint"), 3) and _numbers(data.get("door"), 2) and _numbers(data.get("room"), 2)):
		return false
	if not data.get("blocks") is Array:
		return false
	for block: Variant in data["blocks"]:
		if not (_numbers(block, 4) or _numbers(block, 5)):
			return false
		if (block as Array).size() == 5 and not (float(block[4]) >= 0.0 and float(block[4]) <= minf(float(block[2]), float(block[3])) / 2.0):
			return false
	var spots: Variant = data.get("spots")
	return spots is Dictionary and _numbers(spots.get("npc"), 2) and _numbers(spots.get("counter"), 2)


static func _numbers(value: Variant, count: int) -> bool:
	if not value is Array or (value as Array).size() != count:
		return false
	for n: Variant in value:
		if not (n is float or n is int):
			return false
	return true


## The middle of building `name`'s room floor, in the world.
static func room_origin(name: String) -> Vector3:
	if hidden.has(name):
		return hidden[name]["origin"]
	var place: int = NAMES.find(name) if NAMES.has(name) else -1 - LATER.find(name)
	return Vector3(FIRST_ROOM_X + place * ROOM_SPACING, 0.0, ROOMS_Z)


## The furniture boxes of a building's room the tamer cannot walk through, from the room's middle:
## each a Rect2 on the floor (x, z).
static func blocks(name: String) -> Array[Rect2]:
	var out: Array[Rect2] = []
	for block: Array in building(name)["blocks"]:
		var size := Vector2(float(block[2]), float(block[3]))
		out.append(Rect2(Vector2(float(block[0]), float(block[1])) - size / 2.0, size))
	return out


## Each block's corner radius (0 for a square-cornered box), in blocks() order.
static func corners(name: String) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	for block: Array in building(name)["blocks"]:
		out.append(float(block[4]) if block.size() == 5 else 0.0)
	return out


## How far `spot` (on the floor) is from the block `rect` with corners rounded to `corner` (negative
## inside it).
static func block_gap(rect: Rect2, corner: float, spot: Vector2) -> float:
	var q: Vector2 = (spot - rect.get_center()).abs() - (rect.size / 2.0 - Vector2(corner, corner))
	return Vector2(maxf(q.x, 0.0), maxf(q.y, 0.0)).length() + minf(maxf(q.x, q.y), 0.0) - corner


## True when `spot` (in the world) is in one of the rooms' part of the world.
static func in_rooms(spot: Vector3) -> bool:
	return spot.z > ROOMS_FROM_Z


## A building's room floor (x by z, metres): its building.json's "room" (the contract: 9 by 7; the
## gym's, a hall with two battles before the leader's, 9 by 12).
static func room_size(name: String) -> Vector2:
	var room: Array = building(name)["room"]
	return Vector2(float(room[0]), float(room[1]))


## How wide building `name`'s front door is (its outside.glb's "Door" mesh, built from its hinge
## along +x), or 0 without a model. Read once per run.
static func door_width(name: String) -> float:
	if _door_widths.has(name):
		return _door_widths[name]
	var outside: String = building(name)["outside"]
	var width: float = 0.0 if outside.is_empty() else model_door_width(outside)
	_door_widths[name] = width
	return width


## How wide the "Door" mesh of the model at `path` is (0, with an error, without one). Read once per
## run.
static func model_door_width(path: String) -> float:
	if _model_door_widths.has(path):
		return _model_door_widths[path]
	var width: float = 0.0
	var model: Node = (load(path) as PackedScene).instantiate()
	var door: MeshInstance3D = model.find_child("Door", true, false) as MeshInstance3D
	if door == null:
		push_error("BuildingList: %s has no Door mesh" % path)
	else:
		width = door.get_aabb().size.x
	model.free()
	_model_door_widths[path] = width
	return width


## Every unskinned mesh under `root` stops casting a shadow and gets a child copy that only casts one,
## drawn at its lowest detail (the import's LODs): the buildings' detailed models drawn into every
## shadow pass would cost more triangles than the whole town (165k against 86k on a walk through it), and the
## copy's shadow looks the same at the town's distance. Skinned meshes (people, titans) are left as
## they are: a copy would not move with them. `detail`: the copy's lod_bias, `from`: meshes of fewer triangles are left
## as they are. Returns how many meshes it changed.
static func cheap_shadows(root: Node, detail: float = SHADOW_LOD_BIAS, from: int = 0) -> int:
	var changed: int = 0
	for found: Node in root.find_children("*", "MeshInstance3D", true, false):
		var shown: MeshInstance3D = found as MeshInstance3D
		if shown.name == SHADOW_NODE or shown.mesh == null or shown.skin != null:
			continue
		if shown.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			continue
		if from > 0 and triangles_of(shown.mesh) < from:
			continue
		var shadow := MeshInstance3D.new()
		shadow.name = SHADOW_NODE
		shadow.mesh = shown.mesh
		shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
		shadow.lod_bias = detail
		shown.add_child(shadow)
		shown.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		changed += 1
	return changed


static func triangles_of(mesh: Mesh) -> int:
	var count: int = 0
	var own: ArrayMesh = mesh as ArrayMesh
	for i: int in own.get_surface_count() if own != null else 0:
		var corners: int = own.surface_get_array_index_len(i)
		count += (corners if corners > 0 else own.surface_get_array_len(i)) / 3
	return count
