extends GameTest
## The player's home models (assets/story/buildings/home/, built by
## scripts/story/blender/build_home.py) keep the building contract: the outside has its hinged Door
## and its Glow glass and fits the home's footprint limit, the inside is the 9 x 7 m room with its
## door gap and every node the game fills later, building.json matches the models, both models
## stay within their triangle and material budgets, and the inside wears its painted textures.

const HOME: String = "res://assets/story/buildings/home/"
## The contract's limits for the home.
const FOOTPRINT_LIMIT: Vector2 = Vector2(6.0, 4.5)
const OUTSIDE_TRIANGLES: int = 12000
const INSIDE_TRIANGLES: int = 30000
const MATERIALS: int = 6
## How far round TitanSpot1 (seen from above) the bed's cushion is looked for: its middle, where a titan stands.
const BED_TOP_REACH: float = 0.15
const ROOM: Vector2 = Vector2(9.0, 7.0)
const WALL_HEIGHT: float = 3.0
const BADGES: int = 8
## How wide the gap in the room's front must stay clear (m), and how close the tamer may come to
## a block before it would stand in it (half its width, m).
const DOOR_GAP: float = 1.0
const TAMER_HALF: float = 0.3
## The tamer's height, and how far from a wall a thing may stand out and still count as on it (m).
const TAMER_HEIGHT: float = 1.6
const WALL_FLAT: float = 0.15

var facts: Dictionary


func run() -> void:
	facts = _facts()
	check(not facts.is_empty(), "building.json loads as an object")
	var outside: Node3D = _model("outside.glb")
	var inside: Node3D = _model("inside.glb")
	if facts.is_empty() or outside == null or inside == null:
		for model: Node3D in [outside, inside]:
			if model != null:
				model.free()
		return
	facts_have_every_key()
	outside_fits_the_footprint(outside)
	outside_has_its_door_and_glow(outside)
	inside_is_the_room(inside)
	inside_has_every_spot(inside)
	blocks_cover_the_furniture(inside)
	models_keep_their_budgets(outside, inside)
	inside_is_painted(inside)
	titan_rests_on_its_bed(inside)
	outside.free()
	inside.free()


func _facts() -> Dictionary:
	var text: String = FileAccess.get_file_as_string(HOME + "building.json")
	var parsed: Variant = JSON.parse_string(text)
	return parsed if parsed is Dictionary else {}


func _model(file: String) -> Node3D:
	var scene: PackedScene = load(HOME + file) as PackedScene
	check(scene != null, "%s loads" % file)
	return scene.instantiate() as Node3D if scene != null else null


func facts_have_every_key() -> void:
	for key: String in ["footprint", "door", "room", "blocks", "spots"]:
		check(facts.has(key), "building.json has %s" % key)
	check(_spots().has("npc") and _spots().has("counter"), "building.json has the npc and counter spots (an object)")
	check(_vec2(facts.get("room", [])) == ROOM, "building.json's room is 9 x 7 (got %s)" % [facts.get("room")])


func outside_fits_the_footprint(outside: Node3D) -> void:
	var foot: Array = facts.get("footprint", [])
	check(foot.size() == 3, "the footprint is [x, height, z] (got %s)" % [foot])
	if foot.size() != 3:
		return
	check(float(foot[0]) <= FOOTPRINT_LIMIT.x and float(foot[2]) <= FOOTPRINT_LIMIT.y,
		"the footprint %s stays within the home's limit %s" % [foot, FOOTPRINT_LIMIT])
	var box: AABB = _bounds(outside)
	# The origin is the middle of the footprint on the ground: the model reaches as far each way.
	var half := Vector2(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z))
	check(half.x * 2.0 <= float(foot[0]) + 0.01 and half.y * 2.0 <= float(foot[2]) + 0.01,
		"the cottage (x %.2f..%.2f, z %.2f..%.2f) stays inside its footprint %s" % [box.position.x, box.end.x, box.position.z, box.end.z, foot])
	check(absf(box.end.y - float(foot[1])) < 0.05, "the footprint's height %.2f is the cottage's (%.2f)" % [float(foot[1]), box.end.y])
	check(absf(box.position.y) < 0.2, "the cottage stands on the ground (lowest point %.2f)" % box.position.y)
	var door: Vector2 = _vec2(facts.get("door", []))
	# The door is in the front wall: well south of the middle, and behind the porch's front edge.
	check(door.y > half.y * 0.25 and door.y < box.end.z and absf(door.x) < half.x,
		"the door (%s) is in the cottage's south (+z) front, not past its porch (z %.2f)" % [door, box.end.z])


func outside_has_its_door_and_glow(outside: Node3D) -> void:
	var door := outside.find_child("Door", true, false) as MeshInstance3D
	check(door != null, "the outside has a Door mesh")
	var door_at: Vector2 = _vec2(facts.get("door", []))
	if door != null:
		# The origin is on the hinge: the doorway's west side, the door running east from it.
		var leaf: AABB = door.mesh.get_aabb()
		check(absf(door.position.z - door_at.y) < 0.15, "the door's hinge (z %.2f) is in the front wall (z %.2f)" % [door.position.z, door_at.y])
		check(door.position.x < door_at.x and leaf.position.x > -0.01 and absf(door.position.x + leaf.get_center().x - door_at.x) < 0.05,
			"the door's hinge (x %.2f) is at the doorway's west side, the door reaching east over its middle (x %.2f)" % [door.position.x, door_at.x])
	var glow: int = 0
	for name: String in _material_names(outside):
		if name == "Glow":
			glow += 1
	check(glow == 1, "the outside's window glass and lantern use one material named Glow (found %d)" % glow)


func inside_is_the_room(inside: Node3D) -> void:
	var box: AABB = _bounds(inside)
	check(box.size.x >= ROOM.x and box.size.x <= ROOM.x + 1.0 and box.size.z >= ROOM.y and box.size.z <= ROOM.y + 1.0,
		"the room is 9 x 7 m inside its walls (bounds %.2f x %.2f)" % [box.size.x, box.size.z])
	check(absf(box.get_center().x) < 0.05, "the room's origin is the middle of its floor across (x %.2f)" % box.get_center().x)
	# The floor's planks (their tops at 0.02 m) run 7 m from front to back, centred on the origin.
	var floor_z := Vector2(INF, -INF)
	for p: Vector3 in _points(inside):
		if absf(p.y - 0.02) < 0.003 and absf(p.x) < ROOM.x / 2.0 - 0.1:
			floor_z = Vector2(minf(floor_z.x, p.z), maxf(floor_z.y, p.z))
	check(absf(floor_z.x + ROOM.y / 2.0) < 0.05 and absf(floor_z.y - ROOM.y / 2.0) < 0.05,
		"the floor runs from z -3.5 to 3.5 (got %.2f to %.2f)" % [floor_z.x, floor_z.y])
	check(absf(box.end.y - WALL_HEIGHT) < 0.25, "the walls stand 3 m (top %.2f)" % box.end.y)
	# No front wall: nothing taller than a low sill along the front, nothing at all in the door gap.
	var front_tall: int = 0
	var in_gap: int = 0
	for p: Vector3 in _points(inside):
		if p.z > ROOM.y / 2.0 - 0.05 and absf(p.x) < ROOM.x / 2.0 - 0.1 and p.y > 0.5:
			front_tall += 1
		if p.z > ROOM.y / 2.0 - 0.3 and absf(p.x) < DOOR_GAP / 2.0 and p.y > 0.06:
			in_gap += 1
	check(front_tall == 0, "the room has no front wall (%d points over 0.5 m along the front)" % front_tall)
	check(in_gap == 0, "the door gap in the front's middle is clear (%d points in it)" % in_gap)


func inside_has_every_spot(inside: Node3D) -> void:
	var cards: int = 0
	while inside.find_child("Card%d" % (cards + 1), true, false) != null:
		cards += 1
	check(cards >= 1, "the card wall has Card1.. nodes (found %d)" % cards)
	check(inside.find_child("Card0", true, false) == null, "cards count from Card1")
	for i: int in range(1, BADGES + 1):
		check(inside.find_child("Badge%d" % i, true, false) != null, "the badge board has Badge%d" % i)
	check(inside.find_child("Badge%d" % (BADGES + 1), true, false) == null, "the badge board has exactly 8 badges")
	check(inside.find_child("TitanSpot1", true, false) != null, "the titan bed has TitanSpot1")
	for name: String in ["Npc", "Counter"]:
		var spot := inside.find_child(name, true, false) as Node3D
		check(spot != null, "the room has a %s node" % name)
		if spot == null:
			continue
		var want: Vector2 = _vec2(_spots().get(name.to_lower(), []))
		check(Vector2(spot.position.x, spot.position.z).distance_to(want) < 0.01,
			"%s stands where building.json says (%s, node at %s)" % [name, want, spot.position])
	for i: int in range(1, cards + 1):
		var card := inside.find_child("Card%d" % i, true, false) as Node3D
		check(card.position.z < -ROOM.y / 2.0 + 0.2 and card.position.y > 0.5, "Card%d hangs on the back wall (at %s)" % [i, card.position])


func blocks_cover_the_furniture(inside: Node3D) -> void:
	var blocks: Array = facts.get("blocks", [])
	check(blocks.size() >= 4, "building.json lists the room's furniture blocks (got %d)" % blocks.size())
	var rects: Array[Rect2] = []
	for b: Variant in blocks:
		var shaped: bool = b is Array and BuildingList.valid({"footprint": [1, 1, 1], "door": [0, 0], "room": [9, 7], "blocks": [b], "spots": {"npc": [0, 0], "counter": [0, 0]}})
		check(shaped, "a block is [cx, cz, w, d] or [cx, cz, w, d, corner radius] (got %s)" % [b])
		if not shaped:
			continue
		var r := Rect2(float(b[0]) - float(b[2]) / 2.0, float(b[1]) - float(b[3]) / 2.0, float(b[2]), float(b[3]))
		check(r.size.x > 0.0 and r.size.y > 0.0, "block %s has a size" % [b])
		check(Rect2(-ROOM / 2.0, ROOM).encloses(r), "block %s lies inside the room" % [b])
		rects.append(r)
	# Every block holds furniture (something above the floor stands in it).
	var points: PackedVector3Array = _points(inside)
	for r: Rect2 in rects:
		var held: int = 0
		for p: Vector3 in points:
			if p.y > 0.15 and r.has_point(Vector2(p.x, p.z)):
				held += 1
		check(held > 20, "block %s holds furniture (%d points)" % [r, held])
	# And everything the tamer could bump into is in a block: anything at its height standing out
	# from the walls (a wall's own trims, frames and pictures lie flat on it, the rug on the floor).
	var loose: Array[Vector3] = []
	for p: Vector3 in points:
		var off_wall: bool = absf(p.x) < ROOM.x / 2.0 - WALL_FLAT and p.z > -ROOM.y / 2.0 + WALL_FLAT and p.z < ROOM.y / 2.0 - 0.3
		if off_wall and p.y > 0.1 and p.y < TAMER_HEIGHT and not rects.any(func(r: Rect2) -> bool: return r.has_point(Vector2(p.x, p.z))):
			loose.append(p)
	check(loose.is_empty(), "every piece of furniture at the tamer's height is in a block (%d points outside, first %s)" % [loose.size(), loose.slice(0, 3)])
	# The titan bed is blocked; where people stand and the way in are not.
	var titan := inside.find_child("TitanSpot1", true, false) as Node3D
	if titan != null:
		check(rects.any(func(r: Rect2) -> bool: return r.has_point(Vector2(titan.position.x, titan.position.z))), "a block covers the titan bed")
	var free: Dictionary[String, Vector2] = {
		"the npc spot": _vec2(_spots().get("npc", [])),
		"the counter spot": _vec2(_spots().get("counter", [])),
		"the way in": Vector2(0.0, ROOM.y / 2.0 - 0.5),
	}
	for what: String in free:
		var at: Vector2 = free[what]
		check(not rects.any(func(r: Rect2) -> bool: return r.grow(TAMER_HALF).has_point(at)), "no block stands on %s %s" % [what, at])


func models_keep_their_budgets(outside: Node3D, inside: Node3D) -> void:
	var out_tris: int = _triangles(outside)
	var in_tris: int = _triangles(inside)
	check(out_tris > 0 and out_tris <= OUTSIDE_TRIANGLES, "the outside has %d triangles (at most %d)" % [out_tris, OUTSIDE_TRIANGLES])
	check(in_tris > 0 and in_tris <= INSIDE_TRIANGLES, "the inside has %d triangles (at most %d)" % [in_tris, INSIDE_TRIANGLES])
	var out_mats: int = _material_names(outside).size()
	var in_mats: int = _material_names(inside).size()
	check(out_mats <= MATERIALS, "the outside uses %d materials (at most %d)" % [out_mats, MATERIALS])
	check(in_mats <= MATERIALS, "the inside uses %d materials (at most %d)" % [in_mats, MATERIALS])


## TitanSpot1 is where a titan's feet go (RoomLife stands the titan's model on it): on the top of the
## bed's cushion, not sunk into it or floating over it. The cushion's top is the highest point of the
## model within BED_TOP_REACH of the spot, seen from above.
func titan_rests_on_its_bed(inside: Node3D) -> void:
	var spot := inside.find_child("TitanSpot1", true, false) as Node3D
	if spot == null:
		return  # inside_has_every_spot says so.
	var at: Vector3 = _to_model(inside, spot).origin
	var top: float = -INF
	for p: Vector3 in _points(inside):
		if Vector2(p.x - at.x, p.z - at.z).length() <= BED_TOP_REACH:
			top = maxf(top, p.y)
	check(top > 0.1, "the titan bed has a cushion under TitanSpot1 (top %.3f)" % top)
	check(absf(at.y - top) <= 0.02, "a titan's feet rest on the cushion: TitanSpot1 at %.3f m, the cushion's top %.3f m" % [at.y, top])


## The inside is painted like the titans and the items (build_home.py, "the inside's paint"): every
## surface takes its colour from a baked texture that loaded (a texture Godot cannot read leaves
## the room white), multiplied by white vertex colours; the glow surface still glows.
func inside_is_painted(inside: Node3D) -> void:
	var surfaces: int = 0
	var glows: int = 0
	for m: MeshInstance3D in _meshes(inside):
		for s: int in m.mesh.get_surface_count():
			surfaces += 1
			var mat := m.mesh.surface_get_material(s) as BaseMaterial3D
			check(mat != null, "%s surface %d has a material" % [m.name, s])
			if mat == null:
				continue
			var tex: Texture2D = mat.albedo_texture
			check(tex != null and tex.get_width() >= 1024, "%s's %s has its painted texture (got %s)" % [m.name, mat.resource_name, tex])
			if tex != null:
				check(_spread(tex) > 0.2, "%s's %s texture is painted, not blank (light spread %.2f)" % [m.name, mat.resource_name, _spread(tex)])
			var uvs: Variant = m.mesh.surface_get_arrays(s)[Mesh.ARRAY_TEX_UV]
			var uv_box := Rect2()
			if uvs is PackedVector2Array and not (uvs as PackedVector2Array).is_empty():
				uv_box = Rect2((uvs as PackedVector2Array)[0], Vector2.ZERO)
				for uv: Vector2 in uvs as PackedVector2Array:
					uv_box = uv_box.expand(uv)
			# The room and the furniture spread over their whole texture; the desk's screen (Glow) is one
			# small box, so only its UVs being there, on the texture, counts.
			var spread_uvs: bool = uv_box.size.x > 0.2 and uv_box.size.y > 0.2
			if mat.resource_name == "Glow":
				spread_uvs = uv_box.size.x > 0.0 and Rect2(0.0, 0.0, 1.0, 1.0).encloses(uv_box)
			check(spread_uvs, "%s's %s has UVs over its texture (got %s)" % [m.name, mat.resource_name, uv_box])
			var colours: Variant = m.mesh.surface_get_arrays(s)[Mesh.ARRAY_COLOR]
			var white: bool = colours is PackedColorArray and not (colours as PackedColorArray).is_empty()
			if white:
				for c: Color in colours as PackedColorArray:
					if not c.is_equal_approx(Color.WHITE):
						white = false
						break
			check(white, "%s's %s has white vertex colours (the texture shows as painted)" % [m.name, mat.resource_name])
			if mat.resource_name == "Glow":
				glows += 1
				check(mat.emission_enabled, "the inside's Glow surface glows")
	check(surfaces >= 2, "the inside has its room and its furniture surfaces (got %d)" % surfaces)
	check(glows == 1, "the inside has one Glow surface (the desk's screen; got %d)" % glows)


# ---------------------------------------------------------------- helpers

## How far apart the lightest and darkest of 256 points on a grid over the texture are (0 to 1):
## about 0 for a blank or one-colour image.
func _spread(tex: Texture2D) -> float:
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

func _spots() -> Dictionary:
	var spots: Variant = facts.get("spots", {})
	return spots if spots is Dictionary else {}


func _vec2(v: Variant) -> Vector2:
	return Vector2(float(v[0]), float(v[1])) if v is Array and (v as Array).size() == 2 else Vector2(INF, INF)


func _meshes(model: Node) -> Array[MeshInstance3D]:
	var found: Array[MeshInstance3D] = []
	for node: Node in model.find_children("*", "MeshInstance3D", true, false):
		found.append(node as MeshInstance3D)
	return found


## Every vertex of the model, in the model's space (the instance is not in the tree, so the
## transforms are walked up by hand).
func _points(model: Node3D) -> PackedVector3Array:
	var out := PackedVector3Array()
	for m: MeshInstance3D in _meshes(model):
		var xf: Transform3D = _to_model(model, m)
		for s: int in m.mesh.get_surface_count():
			for v: Vector3 in m.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				out.append(xf * v)
	return out


func _to_model(model: Node3D, node: Node3D) -> Transform3D:
	var xf := Transform3D.IDENTITY
	var n: Node = node
	while n != model and n is Node3D:
		xf = (n as Node3D).transform * xf
		n = n.get_parent()
	return xf


func _bounds(model: Node3D) -> AABB:
	var points: PackedVector3Array = _points(model)
	check(not points.is_empty(), "%s has meshes" % model.name)
	if points.is_empty():
		return AABB()
	var box := AABB(points[0], Vector3.ZERO)
	for p: Vector3 in points:
		box = box.expand(p)
	return box


func _triangles(model: Node) -> int:
	var count: int = 0
	for m: MeshInstance3D in _meshes(model):
		for s: int in m.mesh.get_surface_count():
			var arrays: Array = m.mesh.surface_get_arrays(s)
			var index: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
			count += (index.size() if index.size() > 0 else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size()) / 3
	return count


## The names of the distinct materials the model's surfaces use.
func _material_names(model: Node) -> Array[String]:
	var names: Array[String] = []
	for m: MeshInstance3D in _meshes(model):
		for s: int in m.mesh.get_surface_count():
			var mat: Material = m.mesh.surface_get_material(s)
			var name: String = mat.resource_name if mat != null else "(none)"
			if not name in names:
				names.append(name)
	return names
