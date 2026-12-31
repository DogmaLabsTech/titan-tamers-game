class_name DaycareRoom
extends RefCounted
## Builds the daycare's room when the tamer comes to its town (DaycareLife): the model (assets/story/buildings/daycare), its
## walls and furniture to bump into, a dark floor round it and its lamp, as scenes/story/build_story.gd does for the rooms
## every town has. Its place and measures are BuildingList's.

const NAME: String = "daycare"
const WALL: float = 0.3
const DARK: Color = Color(0.165, 0.13, 0.196)
const LAMP_AT: Vector3 = Vector3(0.0, 2.6, 0.0)
const LAMP_COLOUR: Color = Color(1.0, 0.86, 0.66)


static func build() -> Node3D:
	var building: Dictionary = BuildingList.building(NAME)
	var room := Node3D.new()
	room.name = NAME.capitalize()
	room.position = BuildingList.room_origin(NAME)
	var size: Vector2 = BuildingList.room_size(NAME)
	room.add_child(_ground(size))
	room.add_child(_walls(size))
	room.add_child(_furniture())
	var inside: String = str(building["inside"])
	if not inside.is_empty():
		var model: Node3D = (load(inside) as PackedScene).instantiate() as Node3D
		model.name = "Model"
		room.add_child(model)
		BuildingList.cheap_shadows(model)
	var lamp := OmniLight3D.new()
	lamp.name = "Lamp"
	lamp.position = LAMP_AT
	lamp.omni_range = 9.0
	lamp.light_energy = 0.8
	lamp.light_color = LAMP_COLOUR
	room.add_child(lamp)
	for spot: String in ["npc", "counter"]:
		if room.find_child(spot.capitalize(), true, false) == null:
			var marker := Marker3D.new()
			marker.name = spot.capitalize()
			marker.position = Vector3(float(building["spots"][spot][0]), 0.0, float(building["spots"][spot][1]))
			room.add_child(marker)
	return room


static func _shape(shape: Shape3D, middle: Vector3) -> CollisionShape3D:
	var out := CollisionShape3D.new()
	out.shape = shape
	out.position = middle
	return out


static func _box(size: Vector3, middle: Vector3) -> CollisionShape3D:
	var box := BoxShape3D.new()
	box.size = size
	return _shape(box, middle)


## The floor to stand on, and a dark one a hair under the room's own, so nothing past its walls shows.
static func _ground(size: Vector2) -> StaticBody3D:
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	var round_it: Vector2 = size + Vector2(20.0, 24.0)
	ground.add_child(_box(Vector3(round_it.x, 2.0, round_it.y), Vector3(0.0, -1.0, 0.0)))
	var dark := MeshInstance3D.new()
	dark.name = "Mesh"
	var plane := PlaneMesh.new()
	plane.size = round_it
	var paint := StandardMaterial3D.new()
	paint.albedo_color = DARK
	paint.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	plane.material = paint
	dark.mesh = plane
	dark.position.y = -0.02
	dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ground.add_child(dark)
	return ground


static func _walls(size: Vector2) -> StaticBody3D:
	var half: Vector2 = size / 2.0
	var h: float = BuildingList.WALL_HEIGHT
	var gap: float = BuildingList.DOOR_GAP / 2.0
	var beside: float = half.x - gap + WALL
	var walls := StaticBody3D.new()
	walls.name = "Walls"
	walls.add_child(_box(Vector3(size.x + 2.0 * WALL, h, WALL), Vector3(0.0, h / 2.0, -half.y - WALL / 2.0)))
	for side: float in [-1.0, 1.0]:
		walls.add_child(_box(Vector3(WALL, h, size.y), Vector3(side * (half.x + WALL / 2.0), h / 2.0, 0.0)))
		walls.add_child(_box(Vector3(beside, h, WALL), Vector3(side * (gap + beside / 2.0), h / 2.0, half.y + WALL / 2.0)))
	return walls


## A box for each block of building.json; one with rounded corners is a cylinder (round) or a box with one at each corner.
static func _furniture() -> StaticBody3D:
	var body := StaticBody3D.new()
	body.name = "Blocks"
	var blocks: Array[Rect2] = BuildingList.blocks(NAME)
	var corners: PackedFloat32Array = BuildingList.corners(NAME)
	var tall: float = 2.0
	for i: int in blocks.size():
		var middle := Vector3(blocks[i].get_center().x, tall / 2.0, blocks[i].get_center().y)
		var size: Vector2 = blocks[i].size
		var corner: float = minf(corners[i], minf(size.x, size.y) / 2.0)
		if corner <= 0.0:
			body.add_child(_box(Vector3(size.x, tall, size.y), middle))
			continue
		var inner: Vector2 = (size / 2.0 - Vector2(corner, corner)).max(Vector2.ZERO)
		if inner.x > 0.001:
			body.add_child(_box(Vector3(2.0 * inner.x, tall, size.y), middle))
		if inner.y > 0.001:
			body.add_child(_box(Vector3(size.x, tall, 2.0 * inner.y), middle))
		var done: Array[Vector2] = []
		for sx: float in [-1.0, 1.0]:
			for sz: float in [-1.0, 1.0]:
				var at := Vector2(snappedf(sx * inner.x, 0.001), snappedf(sz * inner.y, 0.001))
				if done.has(at):
					continue
				done.append(at)
				var round_one := CylinderShape3D.new()
				round_one.radius = corner
				round_one.height = tall
				body.add_child(_shape(round_one, middle + Vector3(at.x, 0.0, at.y)))
	return body
