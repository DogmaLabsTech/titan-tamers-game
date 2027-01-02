class_name QuestRoom
extends RefCounted
## The rooms only the secret quests lead to: a hidden storehouse, a snoring cave, the Hush's own hideout. Each is a floor with
## walls like the buildings' rooms (its model is assets/story/quests/room-<id>.glb), far south of the town in the same scene,
## and known to BuildingList as a hidden one, so the doors, the camera and the light treat it as any room
## (BuildingDoors.go_through). A quest's things stand in it with "room": <id>, their spots from the middle of its floor.
## Built when the first quest that wants it does; the game saves the spot before its door, never one inside.

## Id -> its floor (x by z, m) and what blocks in it ([x, z, wide, deep], or with a fifth number round corners).
const ROOMS: Dictionary[String, Dictionary] = {
	"storehouse": {"size": Vector2(9.6, 15.6), "blocks": [[-2.7, -0.6, 4.2, 2.3], [2.7, -0.6, 4.2, 2.3], [2.4, 3.6, 0.9, 0.9],
			[-4.1, 6.6, 0.5, 0.5], [4.1, -6.9, 0.5, 0.5]]},
	"den": {"size": Vector2(10.0, 20.0), "blocks": [[-3.15, 4.4, 3.7, 0.9], [3.15, 4.4, 3.7, 0.9], [-3.15, 0.2, 3.7, 0.9], [3.15, 0.2, 3.7, 0.9],
			[-4.55, 8.6, 0.9, 1.4], [4.4, 8.9, 1.0, 1.2], [-4.6, 3.0, 0.7, 0.7], [4.5, 5.6, 0.7, 0.7], [-4.5, -9.2, 0.8, 0.8], [4.5, -9.3, 0.8, 0.8]]},
	"hideout": {"size": Vector2(11.0, 14.0), "blocks": [[-5.1, -2.5, 0.8, 4.4], [5.1, -2.5, 0.8, 4.4], [-5.1, 2.8, 0.8, 4.2], [5.1, 2.8, 0.8, 4.2],
			[-5.1, 0.2, 0.4, 0.4], [5.1, 0.2, 0.4, 0.4], [-5.1, 5.6, 0.4, 0.4], [5.1, 5.6, 0.4, 0.4], [-3.3, -5.6, 2.0, 1.0], [3.4, -5.7, 1.2, 1.2], [4.6, -5.5, 0.9, 0.9]]},
}
const MODEL: String = "res://assets/story/quests/room-%s.glb"
const FIRST: Vector3 = Vector3(-60.0, 0.0, 240.0)
const APART: float = 60.0
const TALL: float = 3.0
const THICK: float = 0.3
## The dusk round a room, as round the buildings' (build_story.gd's ROOM_DARK).
const DARK: Color = Color(0.165, 0.13, 0.196)
const DARK_TALL: float = 26.0
const LAMP: Color = Color(1.0, 0.86, 0.66)


static func origin(id: String) -> Vector3:
	return FIRST + Vector3(APART * ROOMS.keys().find(id), 0.0, 0.0)


## The name BuildingDoors and BuildingList know it by.
static func name_of(id: String) -> String:
	return "quest_" + id


## Room `id` in the story's world, built the first time.
static func node(id: String, story: StoryLife) -> Node3D:
	var rooms: Node3D = story.screen.get_node("World/Rooms") as Node3D
	var there: Node3D = rooms.get_node_or_null(name_of(id)) as Node3D
	if there != null:
		return there
	var size: Vector2 = ROOMS[id]["size"]
	BuildingList.hidden[name_of(id)] = {"name": name_of(id), "room": [size.x, size.y], "blocks": ROOMS[id]["blocks"], "origin": origin(id),
			"spots": {"npc": [0.0, 0.0], "counter": [0.0, 0.0]}, "footprint": [1.0, 1.0, 1.0], "door": [0.0, 0.0], "placeholder": false,
			"inside": MODEL % id, "outside": ""}
	var room: Node3D = _build(id, size)
	rooms.add_child(room)
	story._light(room, story.screen.get_node("World") as Node3D)
	return room


static func _build(id: String, size: Vector2) -> Node3D:
	var room := Node3D.new()
	room.name = name_of(id)
	room.position = origin(id)
	var half: Vector2 = size / 2.0
	var gap: float = BuildingList.DOOR_GAP / 2.0
	var side: float = half.x - gap
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	ground.add_child(_box(Vector3(size.x + 24.0, 2.0, size.y + 24.0), Vector3(0.0, -1.0, 0.0)))
	var dark := MeshInstance3D.new()
	# A box round it all, seen from its inside: where a wall near the camera turns see-through there is dusk, never the sea.
	var round_it := BoxMesh.new()
	round_it.size = Vector3(size.x + 34.0, DARK_TALL, size.y + 34.0)
	var dusk := StandardMaterial3D.new()
	dusk.albedo_color = DARK
	dusk.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	dusk.cull_mode = BaseMaterial3D.CULL_FRONT
	round_it.material = dusk
	dark.mesh = round_it
	dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dark.position.y = DARK_TALL / 2.0 - 0.02
	ground.add_child(dark)
	room.add_child(ground)
	var walls := StaticBody3D.new()
	walls.name = "Walls"
	walls.add_child(_box(Vector3(size.x + 2.0 * THICK, TALL, THICK), Vector3(0.0, TALL / 2.0, -half.y - THICK / 2.0)))
	for way: float in [-1.0, 1.0]:
		walls.add_child(_box(Vector3(THICK, TALL, size.y), Vector3(way * (half.x + THICK / 2.0), TALL / 2.0, 0.0)))
		walls.add_child(_box(Vector3(side + THICK, TALL, THICK), Vector3(way * (gap + side / 2.0 + THICK / 2.0), TALL / 2.0, half.y + THICK / 2.0)))
	room.add_child(walls)
	var blocks := StaticBody3D.new()
	blocks.name = "Blocks"
	for b: Array in ROOMS[id]["blocks"]:
		blocks.add_child(_box(Vector3(float(b[2]), 2.0, float(b[3])), Vector3(float(b[0]), 1.0, float(b[1]))))
	room.add_child(blocks)
	var model: Node3D = (load(MODEL % id) as PackedScene).instantiate() as Node3D
	model.name = "Model"
	LookToon.apply(model)
	BuildingList.cheap_shadows(model)
	room.add_child(model)
	for i: int in 2:
		var lamp := OmniLight3D.new()
		lamp.name = "Lamp%d" % (i + 1)
		lamp.position = Vector3(0.0, 2.6, size.y * (0.25 if i == 0 else -0.25))
		lamp.omni_range = 9.0
		lamp.light_energy = 0.7
		lamp.light_color = LAMP
		room.add_child(lamp)
	return room


static func _box(size: Vector3, middle: Vector3) -> CollisionShape3D:
	var out := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	out.shape = shape
	out.position = middle
	return out
