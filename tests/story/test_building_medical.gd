extends GameTest
## The Medical Center's models (assets/story/buildings/medical/, made by
## scripts/story/blender/build_medical.py) keep the building contract: the outside stands on the
## ground in its 6.6 x 6.0 m footprint with its door at the front, a "Door" mesh turning on its hinge
## and glowing glass; the inside is a 9 x 7 m room with 3 m walls round the middle of its floor, with
## a TitanSpot on every bed, Npc behind the check-in desk and Counter in front of it; building.json
## agrees with the models; both keep their triangle and material budgets and draw their vertex
## colours; a titan on any bed rests on its cushion; the inside is painted (baked textures, the
## home's look); and the healer is one person-sized skinned mesh facing the room, with a looping idle.

const FOLDER: String = "res://assets/story/buildings/medical/"
## The contract's largest footprint for the Medical Center (x by z) and the room.
const FOOTPRINT_MAX: Vector2 = Vector2(6.6, 6.0)
const ROOM: Vector2 = Vector2(9.0, 7.0)
const WALL_HEIGHT: float = 3.0
## Budgets: triangles and materials per model.
const OUTSIDE_TRIANGLES: int = 12000
const INSIDE_TRIANGLES: int = 30000
const MAX_MATERIALS: int = 6
## How many beds the ward has, and the names the game looks up.
const BEDS: int = 4
const GLOW_NAME: String = "Glow"
## The tamer's half width: a spot it must reach stays this far out of every block.
const TAMER_RADIUS: float = 0.3
## A bed's cushion top is the highest point of the model within this reach of its TitanSpot.
const BED_TOP_REACH: float = 0.15
## The healer's skeleton has the tamer's bone names (scripts/story/blender/build_medical.py).
const HEALER_BONES: Array[String] = ["hips", "chest", "head", "upper_arm.L", "hand.R", "foot.L"]

var info: Dictionary = {}


func run() -> void:
	var text: String = FileAccess.get_file_as_string(FOLDER + "building.json")
	var parsed: Variant = JSON.parse_string(text)
	check(parsed is Dictionary, "building.json is a JSON object")
	if not parsed is Dictionary:
		return
	info = parsed
	json_has_every_field()
	var outside: Node3D = load_model("outside.glb")
	var inside: Node3D = load_model("inside.glb")
	var healer: Node3D = load_model("healer.glb")
	if outside != null:
		outside_keeps_the_contract(outside)
		keeps_budgets(outside, "outside", OUTSIDE_TRIANGLES)
		outside.free()
	if inside != null:
		inside_keeps_the_contract(inside)
		blocks_fit_the_room(inside)
		keeps_budgets(inside, "inside", INSIDE_TRIANGLES)
		titans_rest_on_their_beds(inside)
		inside_is_painted(inside)
		inside.free()
	if healer != null:
		healer_is_a_person(healer)
		healer_moves(healer)
		healer.free()


func load_model(file: String) -> Node3D:
	var packed: PackedScene = load(FOLDER + file) as PackedScene
	check(packed != null, "%s loads" % file)
	return packed.instantiate() as Node3D if packed != null else null


func json_has_every_field() -> void:
	for key: String in ["footprint", "door", "room", "blocks", "spots"]:
		check(info.has(key), "building.json has %s" % key)
	check(info.get("footprint", []).size() == 3, "footprint is [x, height, z]")
	check(info.get("door", []).size() == 2, "door is [x, z]")
	check(info.get("room", []) == [ROOM.x, ROOM.y], "room is [9, 7] (got %s)" % [info.get("room")])
	var spots: Dictionary = info.get("spots", {})
	check(spots.has("npc") and spots.has("counter"), "spots name npc and counter")
	for block: Variant in info.get("blocks", []):
		var size: int = (block as Array).size() if block is Array else 0
		check(size == 4 or (size == 5 and float(block[4]) >= 0.0 and float(block[4]) <= minf(float(block[2]), float(block[3])) / 2.0), "each block is [cx, cz, w, d] or [cx, cz, w, d, corner radius] (got %s)" % [block])


## Every mesh under `model`, each with its transform in the model's space.
func meshes(model: Node3D) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		out.append(found as MeshInstance3D)
	return out


func in_model(model: Node3D, node: Node3D) -> Transform3D:
	var t: Transform3D = node.transform
	var up: Node = node.get_parent()
	while up != null and up != model:
		t = (up as Node3D).transform * t
		up = up.get_parent()
	return t


func bounds(model: Node3D) -> AABB:
	var out := AABB()
	var first: bool = true
	for mesh: MeshInstance3D in meshes(model):
		var box: AABB = in_model(model, mesh) * mesh.get_aabb()
		out = box if first else out.merge(box)
		first = false
	return out


## Every point of the model's meshes at heights between `low` and `high`, in the model's space.
func points(model: Node3D, low: float, high: float) -> PackedVector3Array:
	var out: PackedVector3Array = []
	for mesh: MeshInstance3D in meshes(model):
		var t: Transform3D = in_model(model, mesh)
		for i: int in mesh.mesh.get_surface_count():
			for p: Vector3 in mesh.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				var at: Vector3 = t * p
				if at.y >= low and at.y <= high:
					out.append(at)
	return out


func outside_keeps_the_contract(model: Node3D) -> void:
	var box: AABB = bounds(model)
	var reach := Vector2(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z))
	check(reach.x <= FOOTPRINT_MAX.x / 2.0 + 0.001 and reach.y <= FOOTPRINT_MAX.y / 2.0 + 0.001,
		"the outside stays in its %.1f x %.1f m footprint round its middle (reaches %.3f and %.3f m)" % [FOOTPRINT_MAX.x, FOOTPRINT_MAX.y, reach.x, reach.y])
	check(absf(box.position.y) < 0.01, "the outside stands on the ground (lowest point %.3f m)" % box.position.y)
	var footprint: Array = info.get("footprint", [0, 0, 0])
	check(float(footprint[0]) <= FOOTPRINT_MAX.x and float(footprint[2]) <= FOOTPRINT_MAX.y,
		"building.json's footprint is within the limit (%s)" % [footprint])
	check(absf(float(footprint[0]) - reach.x * 2.0) < 0.02 and absf(float(footprint[2]) - reach.y * 2.0) < 0.02 and absf(float(footprint[1]) - box.end.y) < 0.02,
		"building.json's footprint matches the model (%s, model %.2f x %.2f x %.2f)" % [footprint, reach.x * 2.0, box.end.y, reach.y * 2.0])
	var door: MeshInstance3D = model.find_child("Door", true, false) as MeshInstance3D
	check(door != null, "the outside has a Door mesh")
	if door != null:
		var leaf: AABB = door.get_aabb()
		# On its hinge: the leaf runs from its origin along +x, its outside to the south.
		check(absf(leaf.position.x) < 0.02 and leaf.size.x > 0.8, "the door's origin is its hinge, the leaf running along +x (from %.3f, %.2f m wide)" % [leaf.position.x, leaf.size.x])
		check(leaf.position.z > -0.01 and leaf.size.z < 0.25, "the door's leaf lies flat on the hinge's south side (z %.3f, %.3f deep)" % [leaf.position.z, leaf.size.z])
		var hinge: Vector3 = in_model(model, door).origin
		var door_at: Array = info.get("door", [0.0, 0.0])
		check(hinge.z > reach.y - 0.35, "the door is at the front, facing +z (hinge at z %.2f, front %.2f)" % [hinge.z, reach.y])
		check(absf(hinge.x + leaf.size.x / 2.0 - float(door_at[0])) < 0.05 and absf(hinge.z - float(door_at[1])) < 0.2,
			"building.json's door is the doorway's middle (%s, door middle %.2f, %.2f)" % [door_at, hinge.x + leaf.size.x / 2.0, hinge.z])
		# The door swings in its full way into the hall without touching the building.
		var swing: AABB = AABB(hinge + Vector3(0.0, 0.1, -leaf.size.x), Vector3(leaf.size.x, 1.2, leaf.size.x - 0.05))
		var hit: int = faces_in(model, swing)
		check(hit == 0, "nothing stands where the door swings open (%d faces in the way)" % hit)
	check(has_glow(model), "the outside's window glass is on the %s material" % GLOW_NAME)


## How many of the outside's faces (not the door's) reach into `box`: each triangle near it is
## sampled on a grid across its face, so a big face whose corners are all outside still counts.
func faces_in(model: Node3D, box: AABB) -> int:
	var count: int = 0
	var steps: int = 12
	for mesh: MeshInstance3D in meshes(model):
		if mesh.name == "Door":
			continue
		var faces: PackedVector3Array = mesh.mesh.get_faces()
		var t: Transform3D = in_model(model, mesh)
		for k: int in range(0, faces.size(), 3):
			var a: Vector3 = t * faces[k]
			var b: Vector3 = t * faces[k + 1]
			var c: Vector3 = t * faces[k + 2]
			var near := AABB(a, Vector3.ZERO).expand(b).expand(c)
			if not near.grow(0.001).intersects(box):
				continue
			var inside: bool = false
			for i: int in steps + 1:
				for j: int in steps + 1 - i:
					if box.has_point(a + (b - a) * (float(i) / steps) + (c - a) * (float(j) / steps)):
						inside = true
			if inside:
				count += 1
	return count


func has_glow(model: Node3D) -> bool:
	for mesh: MeshInstance3D in meshes(model):
		for i: int in mesh.mesh.get_surface_count():
			var material: Material = mesh.mesh.surface_get_material(i)
			if material != null and material.resource_name == GLOW_NAME:
				return true
	return false


func spot(model: Node3D, name: String) -> Node3D:
	var found: Node3D = model.find_child(name, true, false) as Node3D
	check(found != null, "the inside has the empty node %s" % name)
	return found


func inside_keeps_the_contract(model: Node3D) -> void:
	var box: AABB = bounds(model)
	var floor_points: PackedVector3Array = points(model, -0.05, 0.05)
	check(floor_points.size() > 0, "the floor's top is at height 0")
	var walls: PackedVector3Array = points(model, WALL_HEIGHT - 0.01, WALL_HEIGHT + 0.2)
	check(walls.size() > 0 and box.end.y <= WALL_HEIGHT + 0.2, "the walls are 3 m tall (top at %.2f m)" % box.end.y)
	check(absf(box.get_center().x) < 0.05, "the room is centred across its floor (middle at x %.3f)" % box.get_center().x)
	# The back and side walls stand round the 9 x 7 m floor; at the front only the low kerb.
	var back: int = 0
	var left: int = 0
	var right: int = 0
	var front: int = 0
	for p: Vector3 in points(model, 2.0, WALL_HEIGHT + 0.2):
		if p.z <= -ROOM.y / 2.0 + 0.01:
			back += 1
		if p.x <= -ROOM.x / 2.0 + 0.01:
			left += 1
		if p.x >= ROOM.x / 2.0 - 0.01:
			right += 1
		# Only the side walls (and their trim, which overhangs 6 cm inwards) may reach past the front.
		if p.z > ROOM.y / 2.0 + 0.01 and absf(p.x) < ROOM.x / 2.0 - 0.2:
			front += 1
	check(back > 0 and left > 0 and right > 0, "back and side walls stand at the room's edges (%d, %d, %d points up high)" % [back, left, right])
	check(front == 0, "there is no front wall (%d points up high past the front)" % front)
	var gap: int = 0
	for p: Vector3 in points(model, 0.05, WALL_HEIGHT):
		if absf(p.x) < 0.9 and p.z > ROOM.y / 2.0 - 0.6:
			gap += 1
	check(gap == 0, "the door gap in the middle of the front is clear (%d points in it)" % gap)
	var blocks: Array = info.get("blocks", [])
	for i: int in BEDS:
		var bed: Node3D = spot(model, "TitanSpot%d" % (i + 1))
		if bed != null:
			check(inside_a_block(Vector2(bed.position.x, bed.position.z), blocks, 0.0), "TitanSpot%d is on a bed (inside a block)" % (i + 1))
			check(bed.position.y > 0.2 and bed.position.y < 0.6, "TitanSpot%d sits on the bed's cushion (%.2f m up)" % [i + 1, bed.position.y])
	check(model.find_child("TitanSpot%d" % (BEDS + 1), true, false) == null, "there are exactly %d titan spots" % BEDS)
	var spots: Dictionary = info.get("spots", {})
	for pair: Array in [["Npc", "npc"], ["Counter", "counter"]]:
		var node: Node3D = spot(model, pair[0])
		if node == null or not spots.has(pair[1]):
			continue
		var json_at: Array = spots[pair[1]]
		check(Vector2(node.position.x, node.position.z).distance_to(Vector2(json_at[0], json_at[1])) < 0.01,
			"building.json's %s spot is the %s node (%s, node %.2f, %.2f)" % [pair[1], pair[0], json_at, node.position.x, node.position.z])
		check(not inside_a_block(Vector2(node.position.x, node.position.z), blocks, TAMER_RADIUS), "%s stands clear of every block" % pair[0])
		check(absf(node.position.x) < ROOM.x / 2.0 - TAMER_RADIUS and absf(node.position.z) < ROOM.y / 2.0 - TAMER_RADIUS, "%s stands in the room" % pair[0])
	var npc: Node3D = model.find_child("Npc", true, false) as Node3D
	var counter: Node3D = model.find_child("Counter", true, false) as Node3D
	if npc != null and counter != null:
		# The healer and the tamer face each other across one block (the check-in desk), close enough to talk.
		var between: Vector2 = (Vector2(npc.position.x, npc.position.z) + Vector2(counter.position.x, counter.position.z)) / 2.0
		check(inside_a_block(between, blocks, 0.0), "a desk stands between Npc and Counter")
		check(npc.position.distance_to(counter.position) < 2.5, "Npc and Counter are close enough to talk (%.2f m)" % npc.position.distance_to(counter.position))
	check(has_glow(model), "the inside's bed lamps are on the %s material" % GLOW_NAME)


func inside_a_block(p: Vector2, blocks: Array, margin: float) -> bool:
	for block: Array in blocks:
		if absf(p.x - float(block[0])) <= float(block[2]) / 2.0 + margin and absf(p.y - float(block[1])) <= float(block[3]) / 2.0 + margin:
			return true
	return false


## Each block stands in the room or its front kerb, holds furniture (the model has points inside it,
## above the floor), and fits round it: the furniture standing in a block does not reach out of it.
func blocks_fit_the_room(model: Node3D) -> void:
	var blocks: Array = info.get("blocks", [])
	check(blocks.size() >= BEDS + 2, "building.json lists the beds and the desks as blocks (%d blocks)" % blocks.size())
	var furniture: PackedVector3Array = points(model, 0.06, WALL_HEIGHT)
	for block: Array in blocks:
		var cx: float = block[0]
		var cz: float = block[1]
		var half := Vector2(float(block[2]), float(block[3])) / 2.0
		check(absf(cx) + half.x <= ROOM.x / 2.0 + 0.31 and absf(cz) + half.y <= ROOM.y / 2.0 + 0.25, "block %s stands in the room" % [block])
		var inside: int = 0
		for p: Vector3 in furniture:
			if absf(p.x - cx) <= half.x and absf(p.z - cz) <= half.y:
				inside += 1
		check(inside > 0, "block %s holds furniture" % [block])
	# The furniture on the floor (the middle of the room, away from the walls and the rug) is all in blocks.
	var loose: int = 0
	var example := Vector3.ZERO
	for p: Vector3 in points(model, 0.2, 1.6):
		var in_room: bool = absf(p.x) < ROOM.x / 2.0 - 0.1 and p.z > -ROOM.y / 2.0 + 0.1 and p.z < ROOM.y / 2.0
		if in_room and not inside_a_block(Vector2(p.x, p.z), blocks, 0.02):
			loose += 1
			example = p
	check(loose == 0, "every piece of furniture stands in a block (%d points outside, e.g. %s)" % [loose, example])


func keeps_budgets(model: Node3D, what: String, triangles: int) -> void:
	var count: int = 0
	var materials: Dictionary[String, bool] = {}
	for mesh: MeshInstance3D in meshes(model):
		for i: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(i)
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			count += (index.size() if index.size() > 0 else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
			var material: BaseMaterial3D = mesh.mesh.surface_get_material(i) as BaseMaterial3D
			check(material != null and material.vertex_color_use_as_albedo, "%s (%s, surface %d) draws its vertex colours" % [what, mesh.name, i])
			if material != null:
				materials[material.resource_name] = true
	check(count <= triangles, "the %s has at most %d triangles (%d)" % [what, triangles, count])
	check(materials.size() <= MAX_MATERIALS, "the %s has at most %d materials (%d: %s)" % [what, MAX_MATERIALS, materials.size(), materials.keys()])
	print("%s: %d triangles, %d materials" % [what, count, materials.size()])


func healer_is_a_person(model: Node3D) -> void:
	var box: AABB = bounds(model)
	check(meshes(model).size() == 1, "the healer is one mesh")
	check(box.end.y > 1.5 and box.end.y < 2.0 and absf(box.position.y) < 0.01, "the healer stands on the ground, person-sized (%.2f m)" % box.end.y)
	check(box.size.x < 1.0 and box.size.z < 1.0, "the healer fits a person's spot (%.2f x %.2f m)" % [box.size.x, box.size.z])


## Each TitanSpot sits on its bed's cushion top (the highest point of the model just round it), so
## a titan's feet rest on it, never sunk into it nor floating.
func titans_rest_on_their_beds(model: Node3D) -> void:
	var all: PackedVector3Array = points(model, 0.0, WALL_HEIGHT)
	for i: int in BEDS:
		var bed: Node3D = model.find_child("TitanSpot%d" % (i + 1), true, false) as Node3D
		if bed == null:
			continue  # inside_keeps_the_contract says so.
		var at: Vector3 = in_model(model, bed).origin
		var top: float = -INF
		for p: Vector3 in all:
			if Vector2(p.x - at.x, p.z - at.z).length() <= BED_TOP_REACH:
				top = maxf(top, p.y)
		check(top > 0.1, "bed %d has a cushion under its TitanSpot (top %.3f)" % [i + 1, top])
		check(absf(at.y - top) <= 0.02, "a titan's feet rest on bed %d's cushion: TitanSpot%d at %.3f m, the cushion's top %.3f m" % [i + 1, i + 1, at.y, top])


## The inside is painted like the home's (scripts/story/blender/room_paint.py): every surface takes
## its colour from a baked texture that loaded (one Godot cannot read leaves the room white),
## multiplied by white vertex colours; the bed lamps' surface still glows.
func inside_is_painted(model: Node3D) -> void:
	var surfaces: int = 0
	var glows: int = 0
	for m: MeshInstance3D in meshes(model):
		for s: int in m.mesh.get_surface_count():
			surfaces += 1
			var mat := m.mesh.surface_get_material(s) as BaseMaterial3D
			check(mat != null, "%s surface %d has a material" % [m.name, s])
			if mat == null:
				continue
			var tex: Texture2D = mat.albedo_texture
			check(tex != null and tex.get_width() >= 1024, "%s's %s has its painted texture (got %s)" % [m.name, mat.resource_name, tex])
			if tex != null:
				var light_spread: float = spread(tex)
				check(light_spread > 0.2, "%s's %s texture is painted, not blank (light spread %.2f)" % [m.name, mat.resource_name, light_spread])
			var arrays: Array = m.mesh.surface_get_arrays(s)
			var uvs: Variant = arrays[Mesh.ARRAY_TEX_UV]
			var uv_box := Rect2()
			if uvs is PackedVector2Array and not (uvs as PackedVector2Array).is_empty():
				uv_box = Rect2((uvs as PackedVector2Array)[0], Vector2.ZERO)
				for uv: Vector2 in uvs as PackedVector2Array:
					uv_box = uv_box.expand(uv)
			check(uv_box.size.x > 0.0 and Rect2(-0.001, -0.001, 1.002, 1.002).encloses(uv_box), "%s's %s has UVs on its texture (got %s)" % [m.name, mat.resource_name, uv_box])
			var colours: Variant = arrays[Mesh.ARRAY_COLOR]
			var white: bool = colours is PackedColorArray and not (colours as PackedColorArray).is_empty()
			if white:
				for c: Color in colours as PackedColorArray:
					if not c.is_equal_approx(Color.WHITE):
						white = false
						break
			check(white, "%s's %s has white vertex colours (the texture shows as painted)" % [m.name, mat.resource_name])
			if mat.resource_name == GLOW_NAME:
				glows += 1
				check(mat.emission_enabled, "the inside's Glow surface glows")
	check(surfaces >= 2, "the inside has its room and its furniture surfaces (got %d)" % surfaces)
	check(glows == 1, "the inside has one Glow surface (the bed lamps; got %d)" % glows)


## How far apart the lightest and darkest of 256 points on a grid over the texture are (0 to 1).
func spread(tex: Texture2D) -> float:
	var img: Image = tex.get_image()
	if img == null:
		return 0.0
	if img.is_compressed():
		img.decompress()
	var low: float = 1.0
	var high: float = 0.0
	for i: int in 16:
		for j: int in 16:
			var l: float = img.get_pixel(int((i + 0.5) * img.get_width() / 16.0), int((j + 0.5) * img.get_height() / 16.0)).get_luminance()
			low = minf(low, l)
			high = maxf(high, l)
	return high - low


## The healer is made like the tamer: a skeleton with the tamer's bone names, a looping "idle" for
## RoomLife to play, its painted texture, and it faces the room's front (+z).
func healer_moves(model: Node3D) -> void:
	var skeleton: Skeleton3D = null
	for found: Node in model.find_children("*", "Skeleton3D", true, false):
		skeleton = found as Skeleton3D
	check(skeleton != null, "the healer has a skeleton")
	if skeleton != null:
		for bone: String in HEALER_BONES:
			check(skeleton.find_bone(bone) >= 0, "the healer's skeleton has the bone %s" % bone)
	var players: Array[Node] = model.find_children("*", "AnimationPlayer", true, false)
	check(players.size() == 1 and (players[0] as AnimationPlayer).has_animation("idle"), "the healer has an idle to play")
	if players.size() == 1 and (players[0] as AnimationPlayer).has_animation("idle"):
		var idle: Animation = (players[0] as AnimationPlayer).get_animation("idle")
		check(absf(idle.length - 4.0) < 0.05, "the healer's idle lasts 4 s, 120 frames at 30 a second (%.2f s)" % idle.length)
	var mesh: MeshInstance3D = meshes(model)[0] if meshes(model).size() > 0 else null
	if mesh != null:
		var mat := mesh.mesh.surface_get_material(0) as BaseMaterial3D
		check(mat != null and mat.albedo_texture != null, "the healer wears its painted texture")
	if skeleton != null and skeleton.find_bone("foot.L") >= 0:
		# A foot bone runs from the ankle to the toes (its y axis), so it points the way the healer faces.
		var foot: Transform3D = in_model(model, skeleton) * skeleton.get_bone_global_rest(skeleton.find_bone("foot.L"))
		var toes: Vector3 = foot.basis.y.normalized()
		check(toes.z > 0.9, "the healer faces the room's front, +z (its foot points %s)" % toes)
