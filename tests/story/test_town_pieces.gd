extends GameTest
## The town's pieces: every tree spot shows the style's tree (StoryTrees) with its cheap far tree
## (the level of detail), each piece draws its vertex colours (scripts/story/piece_import.gd), every
## house blocks the tamer from all four sides, trees fade when they stand between the camera and the
## tamer, trees and bushes sway (bushes only above the ground), and every bush stands clear of the
## way and blocks if tall.

const LOD_KIT: GDScript = preload("res://tests/titans/look_lod_kit.gd")

const STEPS_PER_SECOND: int = 60

var router: GameRouter


func run() -> void:
	# Checks the distances and shadows as the places are built: the low camera changes them while it is on.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	tree_lists_use_known_kinds()
	every_tree_spot_has_a_style_tree()
	tree_shadows_reach_the_screen_top()
	pieces_draw_their_colours()
	pieces_fit_their_boxes()
	trees_sway_in_the_wind()
	only_trunks_stand_below_the_sway()
	bush_numbers_match_the_model()
	every_bush_stands_clear()
	await every_tall_bush_blocks()
	await every_house_blocks_from_every_side()
	await trees_fade()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3) -> void:
	screen().tamer().place_at(feet)
	screen().camera().snap()
	await steps(3)


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


## The model under a tree spot's node: inside the hedge it is the body's "Model" child, outside the
## node is the model itself.
func tree_model(node: Node) -> Node:
	return node.get_node("Model") if node.has_node("Model") else node


func tree_lists_use_known_kinds() -> void:
	for kind: String in TownPieces.INNER_TREES + TownPieces.OUTER_TREES:
		check(kind in TownPieces.TREE_KINDS, "%s (in INNER_TREES or OUTER_TREES) is listed in TownPieces.TREE_KINDS" % kind)


## The model's bounds, from all its meshes (a house's door too).
func model_bounds(model: String) -> AABB:
	var node: Node = (load(TownPieces.path(model)) as PackedScene).instantiate()
	var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
	var bounds: AABB = (meshes[0] as MeshInstance3D).transform * (meshes[0] as MeshInstance3D).get_aabb()
	for found: Node in meshes:
		bounds = bounds.merge((found as MeshInstance3D).transform * (found as MeshInstance3D).get_aabb())
	node.free()
	return bounds


## How far the model's points below `height` reach from its middle along x and along z.
func spread_below(model: String, height: float) -> Vector2:
	var spread := Vector2.ZERO
	for at: Vector3 in points_of(model):
		if at.y < height:
			spread = Vector2(maxf(spread.x, absf(at.x)), maxf(spread.y, absf(at.z)))
	return spread


## Every point of the model's meshes, in the model's own space.
func points_of(model: String) -> PackedVector3Array:
	var node: Node = (load(TownPieces.path(model)) as PackedScene).instantiate()
	var out: PackedVector3Array = []
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = found as MeshInstance3D
		for i: int in mesh.mesh.get_surface_count():
			for point: Vector3 in mesh.mesh.surface_get_arrays(i)[Mesh.ARRAY_VERTEX]:
				out.append(mesh.transform * point)
	node.free()
	return out


## How far the model's points below `height` reach from its middle on the ground.
func reach_below(model: String, height: float) -> float:
	var reach: float = 0.0
	for at: Vector3 in points_of(model):
		if at.y < height:
			reach = maxf(reach, Vector2(at.x, at.z).length())
	return reach


## Each tree stays inside SeeThrough's crown box (or it could hide the tamer without fading) and,
## below the tamer's head, inside its blocking circle; each house stays inside its fade box; the gate
## stays inside its collision box and the hedge gap.
func pieces_fit_their_boxes() -> void:
	var head: float = 1.6
	# The town's trees (the biggest of them): below the tamer's head only the trunk and its roots,
	# inside the blocking circle, and the crown (SeeThrough fades by its box) starts above the head.
	var biggest: float = 0.0
	var range_town: Vector2i = StoryTrees.group_range(StoryTrees.TOWN)
	for i: int in range_town.y:
		biggest = maxf(biggest, StoryTrees.spots()[range_town.x + i].basis.get_scale().x)
	var meshes: Dictionary = LookProps.meshes()
	var tree_low: float = 0.0
	for mesh: Mesh in [meshes.Tree_Trunk, meshes.Tree_Crown, meshes.Tree_FarTrunk, meshes.Tree_FarCrown]:
		for s: int in mesh.get_surface_count():
			for point: Vector3 in mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX]:
				var at: Vector3 = point * biggest
				if at.y < head:
					tree_low = maxf(tree_low, Vector2(at.x, at.z).length())
	check(tree_low <= TownLayout.TREE_RADIUS, "below head height a town tree stays inside its blocking circle (%.2f m, circle %.2f m)" % [tree_low, TownLayout.TREE_RADIUS])
	var crown: AABB = (meshes.Tree_Crown as Mesh).get_aabb()
	check(crown.position.y * biggest >= head, "a town tree's crown starts above the tamer's head (%.2f m)" % (crown.position.y * biggest))
	for model: String in ["house-red", "house-blue"]:
		var house: AABB = model_bounds(model)
		var half: Vector3 = TownLayout.HOUSE_SIZE / 2.0 + Vector3.ONE * SeeThrough.HOUSE_MARGIN
		var out_x: float = maxf(-house.position.x, house.end.x)
		var out_z: float = maxf(-house.position.z, house.end.z)
		check(out_x <= half.x + 0.01 and out_z <= half.z + 0.01, "%s stays inside its fade box (%.2f x %.2f m from the middle, box %.2f x %.2f)" % [model, out_x, out_z, half.x, half.z])
		check(house.end.y <= SeeThrough.HOUSE_TOP, "%s is no taller than its fade box (%.2f m)" % [model, house.end.y])
		# Below the eaves everything (porch, bushes, sills) stays on the footprint, the collision box.
		var low: Vector2 = spread_below(model, 2.5)
		check(low.x <= TownLayout.HOUSE_SIZE.x / 2.0 + 0.01 and low.y <= TownLayout.HOUSE_SIZE.z / 2.0 + 0.01, "below the eaves %s stays on its footprint (%.2f x %.2f m from the middle)" % [model, low.x, low.y])
	# The gate's collision box stands round the gate's foot (build_story.gd), so the model must sit
	# inside that box, not only be as small as it.
	var gate: AABB = model_bounds(TownPieces.GATE)
	var gate_box := AABB(Vector3(-TownLayout.GATE_SIZE.x / 2.0, 0.0, -TownLayout.GATE_SIZE.z / 2.0), TownLayout.GATE_SIZE)
	var fits_across: bool = gate.position.x >= gate_box.position.x - 0.01 and gate.end.x <= gate_box.end.x + 0.01
	var fits_deep: bool = gate.position.z >= gate_box.position.z - 0.01 and gate.end.z <= gate_box.end.z + 0.01
	check(fits_across, "the gate stands inside its wall box across (x %.2f to %.2f m, box %.2f to %.2f)" % [gate.position.x, gate.end.x, gate_box.position.x, gate_box.end.x])
	check(fits_deep, "the gate stands inside its wall box front to back (z %.2f to %.2f m, box %.2f to %.2f)" % [gate.position.z, gate.end.z, gate_box.position.z, gate_box.end.z])
	check(gate.position.y >= -0.01, "the gate stands on the ground, not below it (%.2f m)" % gate.position.y)


func every_tree_spot_has_a_style_tree() -> void:
	var spots: Array[Transform3D] = StoryTrees.spots()
	var feet: Array[Vector3] = []
	feet.append_array(TownLayout.TREES)
	feet.append_array(TownLayout.OUTER_TREES)
	feet.append_array(WildLayout.tree_feet())
	for spot: Array in WildLayout.forest_spots():
		feet.append(spot[1] + Vector3(0.0, 0.05, 0.0))
	check(spots.size() == feet.size(), "every tree spot has a tree (%d spots, %d trees)" % [feet.size(), spots.size()])
	var off: float = 0.0
	for i: int in mini(spots.size(), feet.size()):
		var flat: Vector3 = spots[i].origin - feet[i]
		off = maxf(off, Vector2(flat.x, flat.z).length())
		check(flat.y <= 0.0 and flat.y > -0.1, "tree %d stands a little into the ground (%.2f m)" % [i, flat.y])
	check(off < 0.001, "each tree stands on its spot (furthest off %.3f m)" % off)
	var town: Vector2i = StoryTrees.group_range(StoryTrees.TOWN)
	var wild: Vector2i = StoryTrees.group_range(StoryTrees.WILD)
	check(town == Vector2i(0, TownLayout.TREES.size()) and wild.y == WildLayout.TREES.size(), "the groups are in order (town %s, wild %s)" % [town, wild])
	var rows: StoryTrees = screen().get_node("World/TreeRows") as StoryTrees
	var issues: PackedStringArray = LOD_KIT.tree_issues(rows.rows(), spots, Vector2.ZERO, false)
	check(issues.is_empty(), "every tree is drawn as the cheap far tree only, near rows left out: %s" % ", ".join(issues))


## The trees' shadow rows (LookLod.SHADOW_TO, plus each patch's reach) cover the farthest ground on
## screen: the top corners at 16:9 with the camera pulled back for the bike (FollowCamera.PULL_BIKE),
## so no tree's shadow pops in on screen. They stay inside the sun's shadow distance (past it no
## shadow is drawn at all, so drawing them further only costs). Not covered on purpose: a wider
## screen (21:9 on the bike reaches about 42.5 m, where the sun's shadow has already faded out from
## 37.8 m) and a tree just off the top edge throwing its shadow onto the screen (each row's reach
## adds a few metres past SHADOW_TO).
func tree_shadows_reach_the_screen_top() -> void:
	var camera: Camera3D = screen().get_node("World/Camera") as Camera3D
	var sun: DirectionalLight3D = screen().get_node("World/Sun") as DirectionalLight3D
	var eye: Vector3 = FollowCamera.eye_for(Vector3.ZERO, FollowCamera.PULL_BIKE)
	var view: Basis = Transform3D(Basis(), eye).looking_at(FollowCamera.LOOK_AT, Vector3.UP).basis
	var up: float = tan(deg_to_rad(camera.fov / 2.0))
	var farthest: float = 0.0
	for side: float in [-1.0, 1.0]:
		var ray: Vector3 = view * Vector3(side * up * 16.0 / 9.0, up, -1.0)
		farthest = maxf(farthest, (ray * (-eye.y / ray.y)).length())
	check(LookLod.SHADOW_TO >= farthest, "tree shadows are drawn to %.1f m, the screen's far corners on the bike are %.1f m away" % [LookLod.SHADOW_TO, farthest])
	check(LookLod.SHADOW_TO <= sun.directional_shadow_max_distance, "tree shadows stop inside the sun's %.0f m of shadow (%.1f m)" % [sun.directional_shadow_max_distance, LookLod.SHADOW_TO])


## Each piece is one mesh with one surface whose material takes its colour from the vertex colours;
## without that the whole town draws white. A house is the exception, three draw calls: its body has
## a second surface for the glowing glass, and its door is a mesh of its own (so it can swing).
func pieces_draw_their_colours() -> void:
	var models: Array[String] = ["house-red", "house-blue", TownPieces.GATE, TownPieces.BUSH]
	models.append_array(TownPieces.TREE_KINDS)
	for model: String in models:
		var packed: PackedScene = load(TownPieces.path(model)) as PackedScene
		check(packed != null, "%s loads" % model)
		if packed == null:
			continue
		var node: Node = packed.instantiate()
		var meshes: Array[Node] = node.find_children("*", "MeshInstance3D", true, false)
		var is_house: bool = model.begins_with("house")
		check(meshes.size() == (2 if is_house else 1), "%s is %s (got %d meshes)" % [model, "a body and a door" if is_house else "one mesh", meshes.size()])
		var surfaces: int = 0
		for found: Node in meshes:
			var mesh: Mesh = (found as MeshInstance3D).mesh
			surfaces += mesh.get_surface_count()
			for i: int in mesh.get_surface_count():
				var material: BaseMaterial3D = mesh.surface_get_material(i) as BaseMaterial3D
				check(material != null and material.vertex_color_use_as_albedo, "%s (%s, surface %d) draws its vertex colours" % [model, found.name, i])
		check(surfaces == (3 if is_house else 1), "%s costs %d draw calls (got %d)" % [model, 3 if is_house else 1, surfaces])
		node.free()


## Walks at each house from the north, south, east and west, 1 m off its middle line: the tamer stops
## at the wall and never gets inside the footprint.
func every_house_blocks_from_every_side() -> void:
	# Garden fences, flower beds (World/Props) and bushes stand near some houses and would stop the
	# tamer before the wall; this check is about the house alone, so their blockers are off while it runs.
	var prop_blockers: Array[CollisionObject3D] = []
	var near: Array[Node] = screen().get_node("World/Props").get_children()
	near.append_array(screen().get_node("World/Bushes").get_children())
	for child: Node in near:
		if child is CollisionObject3D:
			prop_blockers.append(child as CollisionObject3D)
	var layers: Array[int] = []
	for blocker: CollisionObject3D in prop_blockers:
		layers.append(blocker.collision_layer)
		blocker.collision_layer = 0
	await physics_frame
	var sides: Array[Array] = [[Vector3.BACK, KEY_W], [Vector3.FORWARD, KEY_S], [Vector3.LEFT, KEY_D], [Vector3.RIGHT, KEY_A]]
	for i: int in TownLayout.HOUSES.size():
		var box: AABB = TownLayout.house_box(i)
		var middle: Vector3 = box.get_center()
		middle.y = 0.0
		for side: Array in sides:
			var out: Vector3 = side[0]
			var reach: float = absf(out.x) * box.size.x / 2.0 + absf(out.z) * box.size.z / 2.0
			var across := Vector3(out.z, 0.0, out.x)
			var from: Vector3 = middle + out * (reach + 2.0) - across
			var inside: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0
			if absf(from.x) > inside or absf(from.z) > inside:
				# A wall backed against the hedge (the gym's north): no room to stand between them.
				var wall: float = absf((middle + out * reach).dot(out))
				check(inside - wall < 2.0 * 0.35, "house %d's %s wall leaves no room before the hedge (%.2f m)" % [i, out, inside - wall])
				continue
			await place(from)
			var deepest: float = INF
			await send(key(side[1], true))
			for step: int in STEPS_PER_SECOND * 3 / 2:
				await physics_frame
				deepest = minf(deepest, (screen().tamer().global_position - middle).dot(out) - reach)
			await send(key(side[1], false))
			await steps(10)
			var gap: float = (screen().tamer().global_position - middle).dot(out) - reach
			check(deepest >= 0.3, "house %d blocks from %s (came within %.2f m of the wall)" % [i, out, deepest])
			check(gap < 0.6, "the tamer walked right up to house %d from %s (%.2f m off)" % [i, out, gap])
	for n: int in prop_blockers.size():
		prop_blockers[n].collision_layer = layers[n]
	await physics_frame


## A tree in town and a big tree in the wild fade with the tamer just north of them (every copy of
## it, near and far), and are solid again once the tamer walks clear.
func trees_fade() -> void:
	var fader: SeeThrough = screen().see_through()
	var rows: StoryTrees = screen().get_node("World/TreeRows") as StoryTrees
	for group: Array in [["Trees", StoryTrees.TOWN, TownLayout.TREES[0]], ["WildTrees", StoryTrees.WILD, WildLayout.tree_feet()[0]]]:
		var node: Node = screen().get_node("World/%s/Tree0" % group[0])
		var index: int = StoryTrees.group_range(str(group[1])).x
		await place(group[2] + Vector3(0.0, 0.0, -(TownLayout.TREE_RADIUS + 0.5)))
		await steps(STEPS_PER_SECOND)
		check(fader.fade_of(node) > 0.5 and is_equal_approx(rows.faded(index), fader.fade_of(node)),
			"a %s tree in front of the tamer fades (%.2f, drawn %.2f)" % [group[1], fader.fade_of(node), rows.faded(index)])
		await place(TownLayout.START)
		await steps(STEPS_PER_SECOND)
		check(fader.fade_of(node) == 0.0 and rows.faded(index) == 0.0, "the %s tree is solid again once the tamer is clear" % group[1])
	var trunks := ((rows.rows().get_child(0) as MultiMeshInstance3D).material_override as ShaderMaterial)
	check(trunks.get_shader_parameter(&"fade_by_instance") == true, "the trees fade copy by copy (fade_by_instance)")


## Every bush draws with its kind's wind material; the trees' crowns sway in their own shader.
func trees_sway_in_the_wind() -> void:
	var pieces: Array[Node] = screen().get_node("World/Bushes").get_children()
	check(screen().get_node("World/Bushes").get_child_count() == TownPieces.BUSHES.size(), "every bush spot has a bush")
	for node: Node in pieces:
		var model: Node = tree_model(node)
		var kind: String = model.scene_file_path.get_file().get_basename()
		for found: Node in model.find_children("*", "MeshInstance3D", true, false):
			var drawn: ShaderMaterial = (found as MeshInstance3D).get_active_material(0) as ShaderMaterial
			var swaying: bool = drawn != null and drawn.shader.resource_path == TownPieces.WIND_SHADER
			check(swaying, "%s (%s) draws with the wind shader" % [node.name, kind])
			if swaying:
				check(drawn == TownPieces.sway_material(kind), "%s shares its kind's one wind material" % node.name)
	var rows: StoryTrees = screen().get_node("World/TreeRows") as StoryTrees
	var crowns := (rows.rows().get_node("FarCrowns0") as MultiMeshInstance3D).material_override as ShaderMaterial
	var names: Array = crowns.shader.get_shader_uniform_list().map(func(u: Dictionary) -> String: return u["name"])
	check(crowns.shader.resource_path in [LookProps.LEAVES_SHADER, LookProps.UNSHADOWED_LEAVES_SHADER] and "sway" in names and "sway_turns" in names,
		"the trees' crowns sway in the leaves shader (%s)" % crowns.shader.resource_path.get_file())


## Below the height where a kind starts to bend only its trunk stands (points near the middle), so
## the whole crown sways and the trunk stays still.
func only_trunks_stand_below_the_sway() -> void:
	for kind: String in TownPieces.SWAY:
		var from: float = float(TownPieces.SWAY[kind][0])
		if kind == TownPieces.BUSH:
			check(from <= 0.1, "a bush bends from the ground up (from %.2f m)" % from)
			continue
		var reach: float = reach_below(kind, from)
		check(reach <= 0.4, "below %.2f m the %s is only trunk (reaches %.2f m from the middle)" % [from, kind, reach])


## BUSH_RADIUS and BUSH_HEIGHT (which the clearance and blocking use) are the model's real size.
func bush_numbers_match_the_model() -> void:
	var bounds: AABB = model_bounds(TownPieces.BUSH)
	var reach: float = reach_below(TownPieces.BUSH, INF)
	check(reach <= TownPieces.BUSH_RADIUS and reach > TownPieces.BUSH_RADIUS - 0.1, "the bush reaches %.2f m from its middle (BUSH_RADIUS %.2f)" % [reach, TownPieces.BUSH_RADIUS])
	check(absf(bounds.end.y - TownPieces.BUSH_HEIGHT) < 0.02, "the bush is %.2f m tall (BUSH_HEIGHT %.2f)" % [bounds.end.y, TownPieces.BUSH_HEIGHT])


## How far the circle round `at` (radius `r`, on the ground) stays from the box (negative: overlaps).
func gap_to_box(at: Vector3, r: float, box: AABB) -> float:
	var nearest := Vector2(clampf(at.x, box.position.x, box.end.x), clampf(at.z, box.position.z, box.end.z))
	return Vector2(at.x, at.z).distance_to(nearest) - r


## A flat box on the ground from a path's [middle, size (x, z)], grown by `grow` on every side.
func ground_box(middle: Vector3, size: Vector2, grow: float) -> AABB:
	return AABB(Vector3(middle.x - size.x / 2.0 - grow, 0.0, middle.z - size.y / 2.0 - grow), Vector3(size.x + grow * 2.0, 1.0, size.y + grow * 2.0))


## Everything that blocks the tamer, as boxes on the ground: [what, box], and the trees' circles.
func blockers() -> Array[Array]:
	var out: Array[Array] = []
	for i: int in TownLayout.HOUSES.size():
		out.append(["a house", TownLayout.house_box(i)])
	for spot: Array in TownLayout.prop_spots():
		out.append(["a %s" % spot[0], TownLayout.prop_box(spot[0], spot[1], spot[2])])
	out.append(["the Fusion Lab", ground_box(LabDoor.SPOT, Vector2.ONE * LabDoor.ROUND * 2.0, 0.0)])
	return out


## A side bush `index` can be walked up to in a straight line, nothing else in the way: [out from the
## bush towards the start, the key that walks back in]; empty when no side is clear.
func clear_way_to_bush(index: int, block: float) -> Array:
	const TAMER: float = 0.4
	var at: Vector3 = TownPieces.BUSHES[index][0]
	var sides: Array[Array] = [[Vector3.BACK, KEY_W], [Vector3.FORWARD, KEY_S], [Vector3.RIGHT, KEY_A], [Vector3.LEFT, KEY_D]]
	var boxes: Array[Array] = blockers()
	for side: Array in sides:
		var clear: bool = true
		for n: int in 11:
			var point: Vector3 = at + (side[0] as Vector3) * lerpf(block + TAMER, 2.6, n / 10.0)
			for thing: Array in boxes:
				clear = clear and gap_to_box(point, TAMER, thing[1]) > 0.0
			for tree: Vector3 in TownLayout.TREES:
				clear = clear and Vector2(point.x - tree.x, point.z - tree.z).length() > TAMER + TownLayout.TREE_RADIUS
			for j: int in TownPieces.BUSHES.size():
				var other: Vector3 = TownPieces.BUSHES[j][0]
				if j != index:
					clear = clear and Vector2(point.x - other.x, point.z - other.z).length() > TAMER + TownPieces.BUSH_RADIUS
		if clear:
			return side
	return []


## Each bush keeps at least CLEAR off every path and its border, the space in front of each door (the
## step and where the tamer walks up to it), every prop, house and tree, the hedge, the start and the
## other bushes.
func every_bush_stands_clear() -> void:
	const CLEAR: float = 0.2
	var blocked: Array[Array] = blockers()
	for path: Array in TownLayout.all_paths():
		blocked.append(["a path", ground_box(path[0], path[1], TownLayout.KERB_WIDTH)])
	for i: int in TownLayout.HOUSES.size():
		var house: Array = TownLayout.HOUSES[i]
		var turned: float = deg_to_rad(float(house[2]))
		var door: Vector3 = (house[1] as Vector3) + TownLayout.door_offset(i).rotated(Vector3.UP, turned)
		var out: Vector3 = Vector3.BACK.rotated(Vector3.UP, turned)
		blocked.append(["a door's step", ground_box(door + out * 0.9, Vector2(2.0, 1.8), 0.0)])
	blocked.append(["the start", ground_box(TownLayout.START, Vector2(1.0, 1.0), 0.0)])
	for i: int in TownPieces.BUSHES.size():
		var at: Vector3 = TownPieces.BUSHES[i][0]
		var r: float = TownPieces.BUSH_RADIUS * float(TownPieces.BUSHES[i][1])
		for thing: Array in blocked:
			var gap: float = gap_to_box(at, r, thing[1])
			check(gap >= CLEAR, "bush %d stays clear of %s (%.2f m)" % [i, thing[0], gap])
		for tree: Vector3 in TownLayout.TREES:
			var gap: float = Vector2(at.x - tree.x, at.z - tree.z).length() - r - TownLayout.TREE_RADIUS
			check(gap >= CLEAR, "bush %d stays clear of the tree at %s (%.2f m)" % [i, tree, gap])
		for j: int in range(i + 1, TownPieces.BUSHES.size()):
			var other: Vector3 = TownPieces.BUSHES[j][0]
			var gap: float = Vector2(at.x - other.x, at.z - other.z).length() - r - TownPieces.BUSH_RADIUS * float(TownPieces.BUSHES[j][1])
			check(gap >= CLEAR, "bush %d stays clear of bush %d (%.2f m)" % [i, j, gap])
		var inside: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0 - maxf(absf(at.x), absf(at.z)) - r
		check(inside >= CLEAR, "bush %d stands inside the hedge (%.2f m off it)" % [i, inside])


## Walks at each bush taller than the knee from a clear side: the tamer stops at its leaves and never
## walks through. A bush at or below the knee has no blocker.
func every_tall_bush_blocks() -> void:
	var bushes: Node = screen().get_node("World/Bushes")
	for i: int in TownPieces.BUSHES.size():
		var at: Vector3 = TownPieces.BUSHES[i][0]
		var size: float = float(TownPieces.BUSHES[i][1])
		var tall: bool = TownPieces.BUSH_HEIGHT * size > TownPieces.KNEE
		var body: Node = bushes.get_node("Bush%d" % i)
		check(body.has_node("Shape") == tall, "bush %d %s (%.2f m tall)" % [i, "blocks" if tall else "does not block", TownPieces.BUSH_HEIGHT * size])
		if not tall:
			continue
		var block: float = TownPieces.BUSH_RADIUS * size * TownPieces.BUSH_BLOCK
		var way: Array = clear_way_to_bush(i, block)
		check(not way.is_empty(), "bush %d can be walked up to from some side" % i)
		if way.is_empty():
			continue
		var out: Vector3 = way[0]
		await place(at + out * 2.5)
		var nearest: float = INF
		await send(key(way[1], true))
		for step: int in STEPS_PER_SECOND * 3 / 2:
			await physics_frame
			nearest = minf(nearest, (screen().tamer().global_position - at).dot(out))
		await send(key(way[1], false))
		await steps(5)
		check(nearest >= block, "bush %d stops the tamer at its leaves (came within %.2f m of its middle, blocks at %.2f)" % [i, nearest, block])
		check(nearest < block + 0.6, "the tamer walked right up to bush %d (%.2f m off its middle)" % [i, nearest])
