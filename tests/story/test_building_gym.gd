extends GameTest
## The first gym's models keep the building contract (assets/story/buildings/gym/, made by
## scripts/story/blender/build_gym.py): outside.glb within its footprint (8.5 by 8.0 m), centred on
## its origin, standing on the ground, with a hinged "Door" at its front and its fire in "Glow";
## inside.glb a 9 by 12 m hall with 3 m walls, no front wall and a clear door gap, and its empty
## nodes (Badge1..Badge8, Member1..2, Aside1..2, Npc, Counter), its two gates (four leaves on their
## hinges, made open), the fires on their posts and a mark for each gym type (GymLife moves and shows
## them); nothing but flat mats on the straight way from the door to the Counter;
## building.json matching both (the footprint
## measured, the spots where the nodes are, every block over real furniture and all furniture inside
## a block); the tamer can walk from the door round the furniture to the Counter, next to the leader;
## the triangle and material budgets; the trim's colour in one "Accent" material and the gym type's in
## one "Type"; and the vertex colours drawn (scripts/story/piece_import.gd ran on import). The inside
## is painted (baked textures) and the members stand on their mats; the leader, Hazel, is made like the tamer:
## one skinned mesh with the tamer's bones, an idle and a painted texture, facing the room.

const FOLDER: String = "res://assets/story/buildings/gym/"
## A gym's centrepiece, all its parts; four stand in the hall.
const PIECE_BUDGET: int = 4500
const LIMIT_X: float = 8.5
const LIMIT_Z: float = 8.0
const OUTSIDE_TRIANGLES: int = 12000
## The hall has 32,935: panelled walls, a moulding all round and six high windows (the wild and the towns draw
## several times that).
const INSIDE_TRIANGLES: int = 33000
const LEADER_TRIANGLES: int = 18000
const MOST_MATERIALS: int = 6
const ROOM: Vector2 = Vector2(9.0, 12.0)
const WALL_HEIGHT: float = 3.0
## Half the width of the door gap in the room's front (the kerbs start at 1.1 m).
const DOOR_GAP_HALF: float = 1.0
## Furniture is anything standing taller than this off the floor (fences, posts, pillars, bowls, dais).
const FURNITURE_FROM: float = 0.3
## The tamer's radius (its capsule in scenes/story/story.tscn): the walk check keeps it this far from
## every block and wall.
const TAMER_RADIUS: float = 0.35
## The walk check's grid step (metres).
const WALK_STEP: float = 0.05
## The Counter is where the player talks to the leader (the Npc): at most this far apart (metres).
const TALK_REACH: float = 1.0
## How close the measured footprint must be to building.json's (metres).
const SLACK: float = 0.02
## What the tinted materials are made in (build_gym.py's NAVY and TYPE_GREEN: nature's, GymLife.LOOKS).
const TINTS: Dictionary[String, Color] = {"Accent": Color("2b3566"), "Type": Color("5f8a3e"), "Third": Color("96232f")}
## The straight way from the door to the Counter: this far either side of the middle nothing stands
## higher than a mat (m).
const WAY_HALF: float = 0.75
const MAT_HIGH: float = 0.05
const GLOW_NAME: String = "Glow"
## The leader's skeleton has the tamer's bone names (scripts/story/blender/keeper_kit.py).
const LEADER_BONES: Array[String] = ["hips", "chest", "head", "upper_arm.L", "hand.R", "foot.L"]
## The empty nodes inside.glb must have.
const INSIDE_NODES: Array[String] = ["Npc", "Counter", "Member1", "Member2", "Aside1", "Aside2",
	"Gate1Left", "Gate1Right", "Gate2Left", "Gate2Right", "Flame1Left", "Flame1Right", "Flame2Left", "Flame2Right", "Done1", "Done2", "Cape",
	"Badge1", "Badge2", "Badge3", "Badge4", "Badge5", "Badge6", "Badge7", "Badge8"]

var info: Dictionary


func run() -> void:
	var text: String = FileAccess.get_file_as_string(FOLDER + "building.json")
	var parsed: Variant = JSON.parse_string(text)
	check(parsed is Dictionary, "building.json is a JSON object (got %s)" % type_string(typeof(parsed)))
	if not parsed is Dictionary:
		return
	info = parsed
	if not json_has_its_shape():
		return
	var outside: Node3D = load_model("outside.glb")
	var inside: Node3D = load_model("inside.glb")
	var leader: Node3D = load_model("leader.glb")
	if outside == null or inside == null or leader == null:
		return
	outside_keeps_the_contract(outside)
	inside_keeps_the_contract(inside)
	blocks_cover_the_furniture(inside)
	inside_is_painted(inside)
	members_stand_on_their_mats(inside)
	the_way_is_straight_and_clear(inside)
	gates_close_the_way(inside)
	each_type_has_its_mark(inside)
	props_fit_their_corners()
	leader_is_a_person(leader)
	for model: Node3D in [outside, inside, leader]:
		model.free()


## True when building.json has every field, each the right length and all numbers (else the checks
## below would stop on a script error instead of naming what is wrong).
func json_has_its_shape() -> bool:
	var ok: bool = true
	for field: Array in [["footprint", 3], ["door", 2], ["room", 2]]:
		ok = numbers(info.get(field[0]), field[1], "building.json's \"%s\"" % field[0]) and ok
	var blocks: Variant = info.get("blocks")
	check(blocks is Array and not (blocks as Array).is_empty(), "building.json has a list of blocks")
	if blocks is Array:
		for block: Variant in blocks:
			# [cx, cz, w, d], or with rounded corners [cx, cz, w, d, corner radius] (BuildingList).
			var count: int = 5 if block is Array and (block as Array).size() == 5 else 4
			var shaped: bool = numbers(block, count, "a block [cx, cz, w, d(, corner radius)]")
			if shaped and count == 5:
				shaped = float(block[4]) >= 0.0 and float(block[4]) <= minf(float(block[2]), float(block[3])) / 2.0
				check(shaped, "a block's corner radius is at most half its width and depth (got %s)" % [block])
			ok = shaped and ok
	else:
		ok = false
	var spots: Variant = info.get("spots")
	check(spots is Dictionary, "building.json has its spots")
	if spots is Dictionary:
		for spot: String in ["npc", "counter"]:
			ok = numbers((spots as Dictionary).get(spot), 2, "building.json's %s spot" % spot) and ok
	else:
		ok = false
	return ok


func numbers(value: Variant, count: int, what: String) -> bool:
	var ok: bool = value is Array and (value as Array).size() == count
	if ok:
		for n: Variant in value:
			ok = ok and (n is float or n is int)
	check(ok, "%s is %d numbers (got %s)" % [what, count, value])
	return ok


func load_model(file: String) -> Node3D:
	var scene: PackedScene = load(FOLDER + file) as PackedScene
	check(scene != null, "%s loads" % file)
	return scene.instantiate() as Node3D if scene != null else null


## Every mesh under `model` with its transform relative to `model`.
func meshes_of(model: Node3D) -> Array[MeshInstance3D]:
	var found: Array[MeshInstance3D] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		found.append(node as MeshInstance3D)
	return found


func relative(model: Node3D, node: Node3D) -> Transform3D:
	var t: Transform3D = node.transform
	var up: Node = node.get_parent()
	while up != null and up != model:
		t = (up as Node3D).transform * t
		up = up.get_parent()
	return t


## Every point of every mesh under `model`, in `model`'s space.
func points_of(model: Node3D) -> PackedVector3Array:
	var points := PackedVector3Array()
	for mesh_node: MeshInstance3D in meshes_of(model):
		var t: Transform3D = relative(model, mesh_node)
		for s: int in mesh_node.mesh.get_surface_count():
			for p: Vector3 in mesh_node.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				points.append(t * p)
	return points


func bounds_of(points: PackedVector3Array) -> AABB:
	check(not points.is_empty(), "the model has points")
	if points.is_empty():
		return AABB()
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	return box


## The box round each triangle under `model`, in `model`'s space (a wall made of a few big triangles
## shows here even when none of its corners is near the place looked at).
func triangle_boxes(model: Node3D) -> Array[AABB]:
	var boxes: Array[AABB] = []
	for mesh_node: MeshInstance3D in meshes_of(model):
		var t: Transform3D = relative(model, mesh_node)
		for s: int in mesh_node.mesh.get_surface_count():
			var arrays: Array = mesh_node.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			if index.is_empty():
				index = PackedInt32Array(range(points.size()))
			for i: int in range(0, index.size() - 2, 3):
				var box := AABB(t * points[index[i]], Vector3.ZERO)
				box = box.expand(t * points[index[i + 1]]).expand(t * points[index[i + 2]])
				boxes.append(box)
	return boxes


## How many triangles reach into `region` (touching its edge does not count).
func triangles_in(boxes: Array[AABB], region: AABB) -> int:
	var count: int = 0
	for box: AABB in boxes:
		if box.intersects(region):
			count += 1
	return count


func triangles_of(model: Node3D) -> int:
	var count: int = 0
	for mesh_node: MeshInstance3D in meshes_of(model):
		for s: int in mesh_node.mesh.get_surface_count():
			var arrays: Array = mesh_node.mesh.surface_get_arrays(s)
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			count += (index.size() if not index.is_empty() else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
	return count


## The distinct materials under `model`, by name.
func materials_of(model: Node3D) -> Dictionary[String, Array]:
	var found: Dictionary[String, Array] = {}
	for mesh_node: MeshInstance3D in meshes_of(model):
		for s: int in mesh_node.mesh.get_surface_count():
			var material: Material = mesh_node.mesh.surface_get_material(s)
			var name: String = material.resource_name if material != null else "<none>"
			if not found.has(name):
				found[name] = []
			if not found[name].has(material):
				found[name].append(material)
	return found


## `type_colour`: the model keeps the gym's type colour in one "Accent" material (the leader has
## none: she is painted like the tamer).
func budgets(file: String, model: Node3D, most_triangles: int, type_colour: bool = true) -> void:
	var triangles: int = triangles_of(model)
	check(triangles > 0 and triangles <= most_triangles, "%s has at most %d triangles (has %d)" % [file, most_triangles, triangles])
	var materials: Dictionary[String, Array] = materials_of(model)
	check(materials.size() <= MOST_MATERIALS, "%s has at most %d materials (has %s)" % [file, MOST_MATERIALS, materials.keys()])
	if type_colour:
		check(materials.has("Accent") and materials["Accent"].size() == 1,
			"%s keeps its type colour in one Accent material (has %s)" % [file, materials.keys()])
	if materials.has("Palette"):
		var palette := materials["Palette"][0] as BaseMaterial3D
		check(palette != null and palette.vertex_color_use_as_albedo,
			"%s draws its vertex colours (piece_import.gd is its import script)" % file)


func outside_keeps_the_contract(outside: Node3D) -> void:
	budgets("outside.glb", outside, OUTSIDE_TRIANGLES)
	var box: AABB = bounds_of(points_of(outside))
	check(box.size.x <= LIMIT_X and box.size.z <= LIMIT_Z,
		"outside.glb fits its %.1f by %.1f m footprint (is %.2f by %.2f)" % [LIMIT_X, LIMIT_Z, box.size.x, box.size.z])
	var middle: Vector3 = box.get_center()
	check(absf(middle.x) < SLACK and absf(middle.z) < SLACK, "outside.glb's origin is the middle of its footprint (the middle is at %s)" % middle)
	check(box.position.y > -0.05 and box.position.y <= 0.0, "outside.glb stands on the ground (lowest point %.3f)" % box.position.y)
	var footprint: Array = info.get("footprint", [0, 0, 0])
	check(absf(float(footprint[0]) - box.size.x) < SLACK and absf(float(footprint[1]) - box.end.y) < SLACK + 0.05
		and absf(float(footprint[2]) - box.size.z) < SLACK,
		"building.json's footprint %s is the model's (%.2f, %.2f, %.2f)" % [footprint, box.size.x, box.end.y, box.size.z])
	check(float(footprint[0]) <= LIMIT_X and float(footprint[2]) <= LIMIT_Z, "building.json's footprint %s is within %.1f by %.1f" % [footprint, LIMIT_X, LIMIT_Z])
	# The door: its own mesh, its origin on its hinge (the leaf reaches +x from it), at the front.
	var door := outside.find_child("Door", true, false) as MeshInstance3D
	check(door != null, "outside.glb has a Door mesh")
	if door != null:
		var leaf: AABB = door.get_aabb()
		check(absf(leaf.position.x) < 0.03 and leaf.size.x > 1.0, "the Door's origin is on its hinge, the leaf reaching across from it (leaf %s)" % leaf)
		var hinge: Vector3 = relative(outside, door).origin
		check(box.end.z - hinge.z < 0.8, "the Door is at the front, facing +z (hinge z %.2f, front %.2f)" % [hinge.z, box.end.z])
		var spot: Array = info.get("door", [0, 0])
		var gap_middle: float = hinge.x + leaf.size.x / 2.0
		# The door spot is the doorway's front: the hinge sits at the back of the arch's frame, a little
		# in from it.
		check(absf(float(spot[0]) - gap_middle) < 0.05 and float(spot[1]) > hinge.z and float(spot[1]) - hinge.z < 0.3,
			"building.json's door %s is the doorway (middle x %.2f, hinge z %.2f)" % [spot, gap_middle, hinge.z])
		check(absf(float(spot[0])) < SLACK, "the door is on the arena's middle line (x %.3f)" % float(spot[0]))
		check(relative(outside, door).basis.is_equal_approx(Basis.IDENTITY), "the Door stands shut, unturned")
	var materials: Dictionary[String, Array] = materials_of(outside)
	check(materials.has("Glow"), "outside.glb's fire is in a Glow material (has %s)" % [materials.keys()])
	if materials.has("Glow"):
		var glow := materials["Glow"][0] as BaseMaterial3D
		check(glow != null and glow.emission_enabled, "the Glow material shines (piece_import.gd set it up)")


func inside_keeps_the_contract(inside: Node3D) -> void:
	budgets("inside.glb", inside, INSIDE_TRIANGLES)
	for node_name: String in INSIDE_NODES:
		check(inside.find_child(node_name, true, false) != null, "inside.glb has an empty node %s" % node_name)
	check(inside.find_child("Badge9", true, false) == null, "inside.glb has eight badge spots, not more")
	var room: Array = info.get("room", [])
	check(room.size() == 2 and Vector2(float(room[0]), float(room[1])) == ROOM, "building.json's room is %s (got %s)" % [ROOM, room])
	var points: PackedVector3Array = points_of(inside)
	var box: AABB = bounds_of(points)
	check(absf(box.get_center().x) < SLACK, "inside.glb is centred across (middle x %.3f)" % box.get_center().x)
	check(box.end.y >= WALL_HEIGHT and box.end.y < WALL_HEIGHT + 0.25, "inside.glb's walls are %.1f m (top %.2f)" % [WALL_HEIGHT, box.end.y])
	var floor_top: float = -1.0
	for p: Vector3 in points:
		if absf(p.x) < ROOM.x / 2.0 - 0.1 and absf(p.z) < ROOM.y / 2.0 - 0.1 and p.y <= 0.001:
			floor_top = maxf(floor_top, p.y)
	check(absf(floor_top) < 0.005, "inside.glb's origin is on the floor (floor top %.3f)" % floor_top)
	var boxes: Array[AABB] = triangle_boxes(inside)
	# The back wall: a triangle across the middle, up to the wall's top, at the room's back.
	var wall_back: float = -INF
	for box_of: AABB in boxes:
		if box_of.position.x < 0.0 and box_of.end.x > 0.0 and box_of.end.y >= WALL_HEIGHT - 0.05 and box_of.position.y < 0.5:
			wall_back = maxf(wall_back, box_of.end.z)
	check(absf(wall_back + ROOM.y / 2.0) < 0.05, "inside.glb's back wall stands at the room's back (its face at z %.2f)" % wall_back)
	var front := AABB(Vector3(-ROOM.x / 2.0 + 0.1, 0.5, ROOM.y / 2.0 - 0.1), Vector3(ROOM.x - 0.2, 3.0, 1.0))
	var front_wall: int = triangles_in(boxes, front)
	check(front_wall == 0, "inside.glb has no front wall (%d triangles over 0.5 m at the front)" % front_wall)
	var gap := AABB(Vector3(-DOOR_GAP_HALF, 0.05, ROOM.y / 2.0 - 0.1), Vector3(2.0 * DOOR_GAP_HALF, 3.5, 1.0))
	var in_gap: int = triangles_in(boxes, gap)
	check(in_gap == 0, "inside.glb's door gap is clear (%d triangles in it)" % in_gap)
	var spots: Dictionary = info.get("spots", {})
	var npc := Vector2(float(spots["npc"][0]), float(spots["npc"][1]))
	var counter := Vector2(float(spots["counter"][0]), float(spots["counter"][1]))
	check(npc.distance_to(counter) <= TALK_REACH, "the Counter %s is next to the Npc %s, to talk to them (%.2f m apart)" % [counter, npc, npc.distance_to(counter)])
	for spot: String in ["npc", "counter"]:
		var node := inside.find_child(spot.capitalize(), true, false) as Node3D
		var at: Array = spots.get(spot, [])
		if node != null and at.size() == 2:
			var origin: Vector3 = relative(inside, node).origin
			check(Vector2(origin.x, origin.z).distance_to(Vector2(float(at[0]), float(at[1]))) < 0.01,
				"building.json's %s spot %s is where the %s node stands (%s)" % [spot, at, node.name, origin])
		else:
			check(false, "building.json has a %s spot and inside.glb its node" % spot)


func block_rects() -> Array[Rect2]:
	var rects: Array[Rect2] = []
	for block: Variant in info.get("blocks", []):
		var b: Array = block
		rects.append(Rect2(float(b[0]) - float(b[2]) / 2.0, float(b[1]) - float(b[3]) / 2.0, float(b[2]), float(b[3])))
	return rects


func blocks_cover_the_furniture(inside: Node3D) -> void:
	var rects: Array[Rect2] = block_rects()
	check(not rects.is_empty(), "building.json lists the hall's blocks")
	var room := Rect2(-ROOM / 2.0, ROOM)
	var used: Array[bool] = []
	used.resize(rects.size())
	used.fill(false)
	var loose: Array[Vector3] = []
	var points: PackedVector3Array = points_of(inside)
	for p: Vector3 in points:
		# Furniture: tall, on the floor, inside the walls (wall-hung boards and banners sit at the back).
		if p.y < FURNITURE_FROM or absf(p.x) > ROOM.x / 2.0 - 0.15 or absf(p.z) > ROOM.y / 2.0 - 0.15:
			continue
		var covered: bool = false
		for i: int in rects.size():
			if rects[i].grow(0.02).has_point(Vector2(p.x, p.z)):
				covered = true
				used[i] = true
		if not covered and loose.size() < 5:
			loose.append(p)
	check(loose.is_empty(), "every piece of furniture stands in a block (not in one: %s)" % [loose])
	for i: int in rects.size():
		var kept: bool = GymLife.CORNERS.any(func(at: Vector2) -> bool: return rects[i].get_center().distance_to(at) < 0.01)
		check(used[i] or kept, "block %s stands over furniture, or keeps a corner for the gym's own things" % rects[i])
		check(room.encloses(rects[i]), "block %s is inside the room" % rects[i])
	var counter: Array = info["spots"]["counter"]
	var reached: float = walk_from_the_door(rects, Vector2(float(counter[0]), float(counter[1])))
	check(reached <= WALK_STEP, "the tamer (radius %.2f m) can walk from the door round the furniture to the Counter %s (gets within %.2f m)" % [TAMER_RADIUS, counter, reached])


## Walks a grid over the room from the door gap, keeping the tamer's middle TAMER_RADIUS clear of
## every block and wall (the door gap's kerbs too); returns how close it gets to `goal`.
func walk_from_the_door(rects: Array[Rect2], goal: Vector2) -> float:
	var half_x: float = ROOM.x / 2.0 - TAMER_RADIUS
	var back: float = -ROOM.y / 2.0 + TAMER_RADIUS
	var front: float = ROOM.y / 2.0 + 0.5
	var columns: int = int(ceil(2.0 * half_x / WALK_STEP)) + 1
	var rows: int = int(ceil((front - back) / WALK_STEP)) + 1
	var grown: Array[Rect2] = []
	for r: Rect2 in rects:
		grown.append(r.grow(TAMER_RADIUS))
	var free := func(c: int, r: int) -> bool:
		var at := Vector2(-half_x + c * WALK_STEP, back + r * WALK_STEP)
		# Past the room's front wall line only through the door gap.
		if at.y > ROOM.y / 2.0 - TAMER_RADIUS and absf(at.x) > DOOR_GAP_HALF + 0.1 - TAMER_RADIUS:
			return false
		for g: Rect2 in grown:
			if g.has_point(at):
				return false
		return true
	var seen: Dictionary[Vector2i, bool] = {}
	var start := Vector2i(columns / 2, rows - 1)
	var todo: Array[Vector2i] = [start]
	seen[start] = true
	var best: float = INF
	while not todo.is_empty():
		var cell: Vector2i = todo.pop_back()
		best = minf(best, Vector2(-half_x + cell.x * WALK_STEP, back + cell.y * WALK_STEP).distance_to(goal))
		for step: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
			var next: Vector2i = cell + step
			if next.x < 0 or next.y < 0 or next.x >= columns or next.y >= rows or seen.has(next):
				continue
			seen[next] = true
			if free.call(next.x, next.y):
				todo.append(next)
	return best


## The inside is painted like the home's (scripts/story/blender/room_paint.py): every surface takes
## its colour from a baked texture that loaded (one Godot cannot read leaves the room white), with UVs
## on it, multiplied by white vertex colours; the Accent and Type surfaces' base colours are the trim's
## and the type's (their texture holds only light and shade); only the fires glow.
func inside_is_painted(model: Node3D) -> void:
	var surfaces: int = 0
	var glows: int = 0
	for m: MeshInstance3D in meshes_of(model):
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
			if TINTS.has(mat.resource_name):
				var tint: Color = mat.albedo_color
				var wanted: Color = TINTS[mat.resource_name]
				check(Vector3(tint.r - wanted.r, tint.g - wanted.g, tint.b - wanted.b).length() < 0.02,
					"the %s surface's colour is %s (got %s)" % [mat.resource_name, wanted.to_html(false), tint.to_html(false)])
			elif mat.resource_name != GLOW_NAME:
				check(mat.albedo_color.is_equal_approx(Color.WHITE), "%s's %s takes its colour from its texture only (albedo %s)" % [m.name, mat.resource_name, mat.albedo_color])
			if mat.resource_name == GLOW_NAME:
				glows += 1
				check(mat.emission_enabled and m.name.begins_with("Flame"), "only the fires glow (%s)" % m.name)
	check(surfaces >= 3, "the inside has its room, furniture and trim surfaces (got %d)" % surfaces)
	check(glows == 6, "the inside has six fires, on its gates' four posts and by the leader (got %d)" % glows)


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


## Each gym member stands on their mat in the middle of the way, south of their gate, and has a place
## to step to beside it, off the carpet and clear of every block.
func members_stand_on_their_mats(model: Node3D) -> void:
	for i: int in 2:
		var spot := model.find_child("Member%d" % (i + 1), true, false) as Node3D
		var aside := model.find_child("Aside%d" % (i + 1), true, false) as Node3D
		var gate := model.find_child("Gate%dLeft" % (i + 1), true, false) as Node3D
		if spot == null or aside == null or gate == null:
			continue  # inside_keeps_the_contract says so.
		var at: Vector3 = relative(model, spot).origin
		var top: float = top_under(model, Vector2(at.x, at.z), 0.3)
		check(absf(at.x) < SLACK and at.z > relative(model, gate).origin.z + TAMER_RADIUS, "member %d stands in the middle, before their gate (%s)" % [i + 1, at])
		check(top > 0.0 and absf(at.y - top) <= 0.01, "member %d's feet rest on the mat (at %.3f m, the mat's top %.3f m)" % [i + 1, at.y, top])
		var beside: Vector3 = relative(model, aside).origin
		check(absf(beside.x) > WAY_HALF + 2.0 * TAMER_RADIUS, "member %d steps right off the carpet (%s)" % [i + 1, beside])
		check(block_rects().all(func(r: Rect2) -> bool: return not r.grow(TAMER_RADIUS).has_point(Vector2(beside.x, beside.z))), "with room to stand (%s)" % beside)


## From the door to the Counter nothing on the carpet is higher than a mat, and no block reaches it.
func the_way_is_straight_and_clear(model: Node3D) -> void:
	var counter: float = float(info["spots"]["counter"][1])
	var way := AABB(Vector3(-WAY_HALF, MAT_HIGH, counter), Vector3(2.0 * WAY_HALF, 1.8, ROOM.y / 2.0 - counter))
	var over: int = triangles_in(triangle_boxes(model), way)
	check(over == 0, "nothing stands on the way from the door to the leader (%d triangles over %.2f m)" % [over, MAT_HIGH])
	var flat := Rect2(way.position.x, way.position.z, way.size.x, way.size.z)
	for r: Rect2 in block_rects():
		check(not r.intersects(flat), "block %s is off the way" % r)


## Each gym's own things fit in the corners the room keeps free for them, inside their blocks.
func props_fit_their_corners() -> void:
	for corner: Vector2 in GymLife.CORNERS:
		check(block_rects().any(func(r: Rect2) -> bool: return r.get_center().distance_to(corner) < 0.01), "the corner at %s has its block" % corner)
	var pieces := (load(GymLife.PIECES) as PackedScene).instantiate() as Node3D
	for type: String in GymLife.LOOKS:
		var piece: String = GymLife.LOOKS[type]["piece"]
		var count: int = 0
		var reach: float = 0.0
		var low: float = 1.0
		for name: String in [piece, piece + "Turns"]:
			var part := pieces.find_child(name, true, false) as MeshInstance3D
			if part == null:
				check(name != piece, "the %s gym's centrepiece is there" % type)
				continue
			check(name == piece or GymLife.PIECE_TURN.has(piece), "%s has its turn" % name)
			for s: int in part.mesh.get_surface_count():
				count += (part.mesh.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			for at: Vector3 in part.mesh.get_faces():
				var spot: Vector3 = part.transform * at
				reach = maxf(reach, Vector2(spot.x, spot.z).length())
				low = minf(low, spot.y)
		check(absf(low) < 0.02, "the %s centrepiece stands on its plinth (%.3f m)" % [type, low])
		check(count > 0 and count <= PIECE_BUDGET, "the %s centrepiece is within %d triangles (%d)" % [type, PIECE_BUDGET, count])
		check(reach * GymLife.PIECE_SIZE.max() <= 0.66, "the %s centrepiece stands in its corner (reaches %.2f m)" % [type, reach * GymLife.PIECE_SIZE.max()])
	pieces.free()


## The leaves hang on their posts' side of the way, made open; turned as GymLife turns them shut, each
## pair meets in the middle and leaves no gap the tamer could pass.
func gates_close_the_way(model: Node3D) -> void:
	for i: int in 2:
		for side: String in GymLife.SHUT_TURN:
			var leaf := model.find_child("Gate%d%s" % [i + 1, side], true, false) as MeshInstance3D
			if leaf == null:
				continue
			var hinge: Transform3D = relative(model, leaf)
			check(absf(angle_difference(hinge.basis.get_euler().y, deg_to_rad(GymLife.OPEN_TURN[side]))) < 0.01, "gate %d's %s leaf is made open" % [i + 1, side])
			var turned := Transform3D(Basis(Vector3.UP, deg_to_rad(GymLife.SHUT_TURN[side])), hinge.origin)
			var box: AABB = turned * leaf.get_aabb()
			var inner: float = absf(box.end.x if side == "Left" else box.position.x)
			check(inner < 0.05 and box.size.z < 0.2, "shut, gate %d's %s leaf reaches the middle (%.3f m short)" % [i + 1, side, inner])
			check(box.end.y > 0.6 and box.end.y < 1.2, "gate %d is low enough to see over (%.2f m)" % [i + 1, box.end.y])


## One mark's mesh for each gym type, all in the same places.
func each_type_has_its_mark(model: Node3D) -> void:
	for gym: String in GameGyms.ORDER:
		var type: String = str(GameGyms.of(gym)["type"])
		check(GymLife.LOOKS.has(type), "the %s gym has its look" % type)
		var mark := model.find_child(str(GymLife.LOOKS[type]["emblem"]), true, false) as MeshInstance3D
		check(mark != null and mark.mesh != null, "the hall has the %s mark" % type)


## The height of the highest triangle of `model` right over the floor point `xz`, under `below`.
func top_under(model: Node3D, xz: Vector2, below: float) -> float:
	var top: float = -INF
	for mesh_node: MeshInstance3D in meshes_of(model):
		var t: Transform3D = relative(model, mesh_node)
		for s: int in mesh_node.mesh.get_surface_count():
			var arrays: Array = mesh_node.mesh.surface_get_arrays(s)
			var points: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX]
			if index.is_empty():
				index = PackedInt32Array(range(points.size()))
			for i: int in range(0, index.size() - 2, 3):
				var a: Vector3 = t * points[index[i]]
				var b: Vector3 = t * points[index[i + 1]]
				var c: Vector3 = t * points[index[i + 2]]
				# Upright triangles (walls, sides) have no height over a point; skip them.
				if is_zero_approx((b - a).cross(c - a).y):
					continue
				if not Geometry2D.point_is_inside_triangle(xz, Vector2(a.x, a.z), Vector2(b.x, b.z), Vector2(c.x, c.z)):
					continue
				var hit: Variant = Plane(a, b, c).intersects_ray(Vector3(xz.x, below, xz.y), Vector3.DOWN)
				if hit is Vector3:
					top = maxf(top, (hit as Vector3).y)
	return top


## Hazel is made like the tamer: one mesh on a skeleton with the tamer's bone names, a looping
## "idle" for RoomLife to play, her painted texture; a grown-up's height, standing on her origin,
## facing the room's front (+z).
func leader_is_a_person(leader: Node3D) -> void:
	budgets("leader.glb", leader, LEADER_TRIANGLES, false)
	var box: AABB = bounds_of(points_of(leader))
	check(meshes_of(leader).size() == 1, "the leader is one mesh")
	check(box.position.y > -0.01 and box.position.y < 0.01 and box.size.y > 1.5 and box.size.y < 2.1,
		"leader.glb stands on its origin, about a grown-up's height (%s)" % box)
	check(box.size.x < 1.0 and box.size.z < 1.0, "the leader fits a person's spot (%.2f x %.2f m)" % [box.size.x, box.size.z])
	var skeleton: Skeleton3D = null
	for found: Node in leader.find_children("*", "Skeleton3D", true, false):
		skeleton = found as Skeleton3D
	check(skeleton != null, "the leader has a skeleton")
	if skeleton != null:
		for bone: String in LEADER_BONES:
			check(skeleton.find_bone(bone) >= 0, "the leader's skeleton has the bone %s" % bone)
	var players: Array[Node] = leader.find_children("*", "AnimationPlayer", true, false)
	var has_idle: bool = players.size() == 1 and (players[0] as AnimationPlayer).has_animation("idle")
	check(has_idle, "the leader has an idle to play")
	if has_idle:
		var idle: Animation = (players[0] as AnimationPlayer).get_animation("idle")
		check(absf(idle.length - 4.0) < 0.05, "the leader's idle lasts 4 s, 120 frames at 30 a second (%.2f s)" % idle.length)
	var meshes: Array[MeshInstance3D] = meshes_of(leader)
	if not meshes.is_empty():
		var mat := meshes[0].mesh.surface_get_material(0) as BaseMaterial3D
		check(mat != null and mat.albedo_texture != null, "the leader wears her painted texture")
	if skeleton != null and skeleton.find_bone("foot.L") >= 0:
		# A foot bone runs from the ankle to the toes (its y axis), so it points the way she faces.
		var foot: Transform3D = relative(leader, skeleton) * skeleton.get_bone_global_rest(skeleton.find_bone("foot.L"))
		var toes: Vector3 = foot.basis.y.normalized()
		check(toes.z > 0.9, "the leader faces the room's front, +z (her foot points %s)" % toes)
