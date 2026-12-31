extends GameTest
## The town around the pieces: the props stand clear of paths, houses, trees and each other and
## block the tamer; they and the grass tufts are drawn; soft shadows are on only while Story Mode
## is open; and the camera keeps the tamer on screen while no house covers more than about a
## third of it, all over the town and along the walk tour's route, at 1366x1024 and 1920x1080.
## A house's share is the screen area inside its model's outline (the convex outline of its points);
## the box round its footprint is measured and printed too (it overstates the buildings' domes and
## roofs). A building scaled up still fails.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## The most of the screen one house may cover (about a third).
const MOST_COVERED: float = 0.34
## The tamer must be at least this share of the screen's height (easy to see).
const TAMER_MIN_HEIGHT: float = 0.04
## How far apart the camera check's spots are, all over the town.
const GRID_STEP: float = 1.5
## The tamer's capsule radius (scenes/story/build_story.gd).
const TAMER_RADIUS: float = 0.35

## How much bigger the planted too-big building is (about the base of the gym's 8 m becoming 13 m).
const TOO_BIG: float = 1.6

var router: GameRouter
## Per house: its model's outline points in the town (the corners of each mesh's convex hull).
var outline_points: Array[PackedVector3Array] = []
## Per house: the worst share seen by the outline and by the box, and where (for print_shares).
var worst_outline: PackedFloat64Array = []
var worst_box: PackedFloat64Array = []


func run() -> void:
	# Steers by the compass and holds houses to a third of the high camera's picture. The low one may stand by a wall that
	# fills half of it, behind the tamer, who stays in full view; test_shoulder_walls checks that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	check(not StoryScreen.shadows_soft, "soft shadows are off before Story Mode opens")
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	check(StoryScreen.shadows_soft, "soft shadows are on in Story Mode")
	sun_covers_only_the_view()
	props_stand_clear()
	props_are_drawn()
	grass_is_scattered()
	await blocking_props_stop_the_tamer()
	collect_outlines()
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		camera_frames_every_spot(size)
		await camera_frames_the_walk(size)
		print_shares(size)
		a_too_big_building_fails(size)
	root.size = BASE_SIZE
	router.back()
	await settle()
	check(router.current == GameRouter.MENU, "Back goes to the menu")
	await router.go("dex")
	await settle()
	check(StoryScreen.shadows_soft, "other screens keep Story Mode's shadows: switching them throws every program away")
	await router.go(GameRouter.MENU)
	await settle()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


## The sun's shadows cover what the camera sees, in two blended splits (sharp near, no seam).
func sun_covers_only_the_view() -> void:
	var sun: DirectionalLight3D = screen().get_node("World/Sun") as DirectionalLight3D
	check(sun.shadow_enabled, "the sun casts shadows")
	check(sun.directional_shadow_blend_splits, "the shadow splits blend into each other")
	check(sun.directional_shadow_max_distance <= 50.0, "shadows cover only what the camera sees (%.0f m)" % sun.directional_shadow_max_distance)
	check(sun.shadow_blur >= 1.0, "shadow edges are blurred (%.1f)" % sun.shadow_blur)


## What a prop may not overlap, as boxes on the ground (houses, the gate, the hedges).
func solid_boxes() -> Array[AABB]:
	var out: Array[AABB] = []
	for i: int in TownLayout.HOUSES.size():
		out.append(TownLayout.house_box(i))
	out.append(AABB(TownLayout.GATE_POSITION - TownLayout.GATE_SIZE / 2.0, TownLayout.GATE_SIZE))
	for hedge: Array in TownLayout.hedges():
		var size: Vector3 = hedge[1]
		out.append(AABB((hedge[0] as Vector3) - size / 2.0, size))
	return out


func ground_rect(box: AABB) -> Rect2:
	return Rect2(Vector2(box.position.x, box.position.z), Vector2(box.size.x, box.size.z))


## True when a circle on the ground touches a rectangle.
func circle_touches(rect: Rect2, middle: Vector2, radius: float) -> bool:
	var nearest := Vector2(clampf(middle.x, rect.position.x, rect.end.x), clampf(middle.y, rect.position.y, rect.end.y))
	return nearest.distance_to(middle) < radius


func props_stand_clear() -> void:
	var spots: Array[Array] = TownLayout.prop_spots()
	var rects: Array[Rect2] = []
	for spot: Array in spots:
		rects.append(ground_rect(TownLayout.prop_box(spot[0], spot[1], spot[2])))
	var paths: Array[Rect2] = []
	for path: Array in TownLayout.all_paths():
		var size: Vector2 = path[1]
		paths.append(Rect2(Vector2((path[0] as Vector3).x, (path[0] as Vector3).z) - size / 2.0, size).grow(TownLayout.KERB_WIDTH))
	var inner: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0
	var start := Vector2(TownLayout.START.x, TownLayout.START.z)
	for i: int in spots.size():
		# A prop that blocks nothing (the rose arch over the gym's door path) may stand over a path.
		if not TownLayout.prop_blocks(spots[i][0]):
			continue
		var what: String = "%s at %s" % [spots[i][0], spots[i][1]]
		var rect: Rect2 = rects[i]
		check(Rect2(-inner, -inner, inner * 2.0, inner * 2.0).encloses(rect), "the %s stands inside the hedge" % what)
		for solid: AABB in solid_boxes():
			check(not ground_rect(solid).intersects(rect), "the %s keeps off houses, the gate and the hedge" % what)
		for path: Rect2 in paths:
			check(not path.intersects(rect), "the %s keeps off the paths" % what)
		for tree: Vector3 in TownLayout.TREES:
			check(not circle_touches(rect, Vector2(tree.x, tree.z), TownLayout.TREE_RADIUS), "the %s keeps clear of the tree at %s" % [what, tree])
		for j: int in range(i + 1, spots.size()):
			# Fence pieces in one row meet end to end.
			var touching_fence: bool = spots[i][0] == "fence" and spots[j][0] == "fence"
			if not TownLayout.prop_blocks(spots[j][0]):
				continue
			check(touching_fence or not rect.intersects(rects[j]), "the %s and the %s at %s do not overlap" % [what, spots[j][0], spots[j][1]])
		# The tests walk 3 m round the start; nothing stands there.
		check(not circle_touches(rect, start, 3.5), "the %s keeps the start clear" % what)


func props_are_drawn() -> void:
	var counts: Dictionary[String, int] = {}
	for spot: Array in TownLayout.prop_spots():
		counts[spot[0]] = counts.get(spot[0], 0) + 1
	check(counts.size() == TownLayout.PROP_BLOCKS.size() - TownLayout.OTHER_PLACE_MODELS.size(), "every kind of prop stands somewhere in town (but those only the other places use)")
	var props: PropRows = screen().get_node("World/Props") as PropRows
	# The props that neither fade nor glow are merged per square (PropRows.cell_size): each square's
	# mesh holds every copy standing in it (its vertices add up), in the rows' toon shading.
	check(props.cell_size == TownLayout.PROP_CELL, "the town's props are merged per %.0f m square" % TownLayout.PROP_CELL)
	var expected: Dictionary[String, int] = {}
	for spot: Array in TownLayout.prop_spots():
		var model: String = spot[0]
		if not props.is_merged(model):
			continue
		check(props.get_node_or_null(PropRows.row_name(model)) == null, "the %s props have no row of their own" % model)
		var mesh: Mesh = props.model_mesh(model)
		check(mesh != null and mesh.get_surface_count() == 1, "the %s model is one mesh" % model)
		var key: String = PropRows.cell_name(props.cell_of(spot[1]), props.casts_no_shadow(model))
		expected[key] = expected.get(key, 0) + mesh.surface_get_array_len(0)
	check(not expected.is_empty(), "some props are merged")
	for model: String in TownLayout.FLAT_PROPS:
		check(props.casts_no_shadow(model), "the %s (knee high) cast no shadow" % model)
	for key: String in expected:
		var cell: MeshInstance3D = props.get_node_or_null(key) as MeshInstance3D
		check(cell != null, "the square %s is drawn" % key)
		if cell == null:
			continue
		check(cell.mesh.surface_get_array_len(0) == expected[key], "every prop in %s is drawn (%d of %d vertices)" % [key, cell.mesh.surface_get_array_len(0), expected[key]])
		check(cell.material_override == PropRows.toon_material(), "%s shows the props' own colours, toon shaded" % key)
		# Their shadows are HearthScenery's merged squares' (tests/story/test_hearth_life.gd).
		check(cell.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow of its own" % key)
	for model: String in counts:
		if props.is_merged(model):
			continue
		var row: MultiMeshInstance3D = props.get_node_or_null(PropRows.row_name(model)) as MultiMeshInstance3D
		check(row != null, "the %s props are drawn" % model)
		if row == null:
			continue
		check(row.multimesh.mesh != null and row.multimesh.mesh.get_surface_count() == 1, "the %s model is one mesh" % model)
		check(row.multimesh.instance_count == counts[model], "every %s is drawn (%d of %d)" % [model, row.multimesh.instance_count, counts[model]])
		# The lamp posts glow at night: their row draws with the glow shader, which also shows the
		# model's own colours (prop_glow.gdshaderinc).
		if model in PropRows.GLOWS[PropRows.TOWN]:
			var glowing: ShaderMaterial = row.material_override as ShaderMaterial
			check(glowing != null and glowing.shader.resource_path == PropRows.GLOW_SHADER, "the %s props show their own colours and glow" % model)
			continue
		# Toon-shaded (PropRows.toon_material, LookToon) with the model's vertex colours.
		var look: ShaderMaterial = row.material_override as ShaderMaterial
		check(look != null and look == PropRows.toon_material() and look.shader.resource_path == LookToon.SHADER
				and look.get_shader_parameter(&"use_vertex_colour") == true, "the %s props show their own colours" % model)
	var blocks: int = 0
	for child: Node in props.get_children():
		if child is StaticBody3D:
			blocks += 1
	var blocking: int = TownLayout.prop_spots().filter(func(spot: Array) -> bool: return TownLayout.prop_blocks(spot[0])).size()
	check(blocks == blocking, "every prop with a blocking box blocks (%d blockers, %d props)" % [blocks, blocking])


func grass_is_scattered() -> void:
	var cover: Node = screen().get_node("World/GroundCover")
	var tufts: int = 0
	var flowers: int = 0
	var paths: Array[Rect2] = []
	for path: Array in TownLayout.all_paths():
		var size: Vector2 = path[1]
		paths.append(Rect2(Vector2((path[0] as Vector3).x, (path[0] as Vector3).z) - size / 2.0, size).grow(TownLayout.KERB_WIDTH))
	var houses: Array[Rect2] = []
	for i: int in TownLayout.HOUSES.size():
		houses.append(ground_rect(TownLayout.house_box(i)))
	for child: Node in cover.get_children():
		var patch: MultiMeshInstance3D = child as MultiMeshInstance3D
		if patch == null:
			continue
		check(patch.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % patch.name)
		if patch.name.begins_with("Tufts"):
			tufts += patch.multimesh.instance_count
		else:
			flowers += patch.multimesh.instance_count
	# Where they stand (a hidden test screen does not keep MultiMesh positions, so read the list).
	var spots: Array[Transform3D] = GroundCover.scatter()
	check(spots.size() == tufts, "every scattered spot gets a tuft (%d spots, %d tufts)" % [spots.size(), tufts])
	var misplaced: int = 0
	for spot: Transform3D in spots:
		var flat := Vector2(spot.origin.x, spot.origin.z)
		for rect: Rect2 in paths + houses:
			if rect.has_point(flat):
				misplaced += 1
	check(tufts > 2000, "grass tufts cover the ground (%d)" % tufts)
	check(flowers > 100, "wild flowers grow in the grass (%d)" % flowers)
	check(misplaced == 0, "no tuft or flower on a path or in a house (%d)" % misplaced)


## For every kind of prop, the tamer walks north into it from 1 m south and stops at its face (or,
## where the south side is shut, as by the rail bank behind the depot strip's props, south into it
## from 1 m north).
func blocking_props_stop_the_tamer() -> void:
	var tried: Dictionary[String, bool] = {}
	for north: bool in [false, true]:
		for spot: Array in TownLayout.prop_spots():
			if tried.has(spot[0]) or not TownLayout.prop_blocks(spot[0]) or on_the_bank(spot):
				continue
			var box: AABB = TownLayout.prop_box(spot[0], spot[1], spot[2])
			var from := Vector3(box.get_center().x, 0.0, box.position.z - 1.0 if north else box.end.z + 1.0)
			if not walkable(from):
				continue
			tried[spot[0]] = true
			tamer().place_at(from)
			screen().camera().snap()
			await steps(3)
			var walk_key: Key = KEY_S if north else KEY_W
			await send(key(walk_key, true))
			await steps(60)
			await send(key(walk_key, false))
			await steps(20)
			var at: Vector3 = tamer().global_position
			var face: float = box.position.z if north else box.end.z
			var gap: float = face - at.z if north else at.z - face
			check(gap >= 0.3, "the %s at %s stops the tamer (at z %.2f, its face at %.2f)" % [spot[0], spot[1], at.z, face])
			check(gap < 0.6, "the tamer walked right up to the %s (at z %.2f, its face at %.2f)" % [spot[0], at.z, face])
	for model: String in TownLayout.PROP_BLOCKS:
		if model in TownLayout.OTHER_PLACE_MODELS or not TownLayout.prop_blocks(model):
			continue
		var reachable: bool = TownLayout.prop_spots().any(func(spot: Array) -> bool: return spot[0] == model and not on_the_bank(spot))
		check(tried.has(model) or not reachable, "the walk test reached a %s" % model)


## True when a prop stands on Hearthfield's rail bank (the handcar, the buffer stops): the bank blocks
## the tamer before it, so no walk reaches the prop itself.
func on_the_bank(spot: Array) -> bool:
	return (spot[1] as Vector3).z > HearthScenery.BANK_BLOCK_FROM


## True when the tamer can stand at `feet` without touching a house, tree or prop.
func walkable(feet: Vector3) -> bool:
	var flat := Vector2(feet.x, feet.z)
	var inner: float = TownLayout.HALF - TownLayout.HEDGE_THICKNESS / 2.0 - TAMER_RADIUS
	if absf(feet.x) > inner or absf(feet.z) > inner:
		return false
	for solid: AABB in solid_boxes():
		if circle_touches(ground_rect(solid), flat, TAMER_RADIUS):
			return false
	# Hearthfield's rail bank and creek (HearthScenery) block too.
	for edge: Array in HearthScenery.blocks():
		if circle_touches(ground_rect(AABB((edge[0] as Vector3) - (edge[1] as Vector3) / 2.0, edge[1])), flat, TAMER_RADIUS):
			return false
	# And the clothing shop's wagon (ClothesDoor).
	if circle_touches(ground_rect(AABB(ClothesDoor.GROUND[0] - ClothesDoor.GROUND[1] / 2.0, ClothesDoor.GROUND[1] + Vector3.UP)), flat, TAMER_RADIUS):
		return false
	for tree: Vector3 in TownLayout.TREES:
		if flat.distance_to(Vector2(tree.x, tree.z)) < TownLayout.TREE_RADIUS + TAMER_RADIUS:
			return false
	for spot: Array in TownLayout.prop_spots():
		if TownLayout.prop_blocks(spot[0]) and circle_touches(ground_rect(TownLayout.prop_box(spot[0], spot[1], spot[2])), flat, TAMER_RADIUS):
			return false
	return true


## How much of the screen the box covers (its outline on screen, clipped to the screen), 0 to 1.
## Corners behind the camera are left out: the camera looks steeply down, so such a house is
## below the bottom edge of the screen.
func screen_share(cam: Camera3D, box: AABB) -> float:
	var view: Rect2 = cam.get_viewport().get_visible_rect()
	var outline := Rect2()
	var seen: int = 0
	for i: int in 8:
		var corner: Vector3 = box.get_endpoint(i)
		if cam.is_position_behind(corner):
			continue
		var on_screen: Vector2 = cam.unproject_position(corner)
		outline = Rect2(on_screen, Vector2.ZERO) if seen == 0 else outline.expand(on_screen)
		seen += 1
	if seen == 0:
		return 0.0
	return outline.intersection(view).get_area() / view.get_area()


## The box a house's model takes up (walls, roof and chimney), as SeeThrough fades it.
func house_model_box(index: int) -> AABB:
	var margin := Vector3(SeeThrough.HOUSE_MARGIN, 0.0, SeeThrough.HOUSE_MARGIN)
	var footprint: AABB = TownLayout.house_box(index)
	var top: float = maxf(SeeThrough.HOUSE_TOP, footprint.size.y + SeeThrough.HOUSE_MARGIN)
	return AABB(footprint.position - margin, Vector3(footprint.size.x + margin.x * 2.0, top, footprint.size.z + margin.z * 2.0))


## Checks one camera view: the tamer on screen and big enough, no house over MOST_COVERED.
## Returns the largest share a house's outline covers (or 2.0 when the tamer is off screen or too
## small); keeps each house's worst share by outline and by box for print_shares.
func frame_problem(cam: Camera3D, feet: Vector3) -> float:
	var view: Rect2 = cam.get_viewport().get_visible_rect()
	var foot: Vector2 = cam.unproject_position(feet + Vector3(0.0, 0.1, 0.0))
	var head: Vector2 = cam.unproject_position(feet + Vector3(0.0, 1.6, 0.0))
	if not view.has_point(foot) or not view.has_point(head):
		return 2.0
	if foot.distance_to(head) < view.size.y * TAMER_MIN_HEIGHT:
		return 2.0
	var most: float = 0.0
	for i: int in TownLayout.HOUSES.size():
		var share: float = outline_share(cam, outline_points[i])
		worst_outline[i] = maxf(worst_outline[i], share)
		worst_box[i] = maxf(worst_box[i], screen_share(cam, house_model_box(i)))
		most = maxf(most, share)
	return most


## Each house's outline points: the corners of the convex hull of every mesh in its model (door and
## all), in the town. The outline on screen of these is the house's own outline's convex cover.
func collect_outlines() -> void:
	outline_points.clear()
	worst_outline.resize(TownLayout.HOUSES.size())
	worst_box.resize(TownLayout.HOUSES.size())
	var houses: Node = screen().get_node("World/Houses")
	for i: int in TownLayout.HOUSES.size():
		worst_outline[i] = 0.0
		worst_box[i] = 0.0
		var points := PackedVector3Array()
		for found: Node in houses.get_child(i).find_children("*", "MeshInstance3D", true, false):
			var mesh_node: MeshInstance3D = found as MeshInstance3D
			if mesh_node.mesh == null:
				continue
			var hull: ConvexPolygonShape3D = mesh_node.mesh.create_convex_shape(true, false)
			for point: Vector3 in hull.points:
				points.append(mesh_node.global_transform * point)
		check(points.size() >= 8, "house %d has a model to measure (%d outline points)" % [i, points.size()])
		outline_points.append(points)


## The share of the screen inside the outline of `points` (their convex outline, cut to the screen).
func outline_share(cam: Camera3D, points: PackedVector3Array) -> float:
	var view: Rect2 = cam.get_viewport().get_visible_rect()
	var flat := PackedVector2Array()
	for point: Vector3 in points:
		if not cam.is_position_behind(point):
			flat.append(cam.unproject_position(point))
	if flat.size() < 3:
		return 0.0
	var hull: PackedVector2Array = Geometry2D.convex_hull(flat)
	var screen_corners := PackedVector2Array([view.position, Vector2(view.end.x, view.position.y), view.end, Vector2(view.position.x, view.end.y)])
	var area: float = 0.0
	for piece: PackedVector2Array in Geometry2D.intersect_polygons(hull, screen_corners):
		area += absf(polygon_area(piece))
	return area / view.get_area()


static func polygon_area(points: PackedVector2Array) -> float:
	var twice: float = 0.0
	for k: int in points.size():
		var a: Vector2 = points[k]
		var b: Vector2 = points[(k + 1) % points.size()]
		twice += a.x * b.y - b.x * a.y
	return twice / 2.0


## Prints each house's worst share by its outline and by its box.
func print_shares(size: Vector2i) -> void:
	for i: int in TownLayout.HOUSES.size():
		print("SHARE %s %s outline %.3f box %.3f" % [size, TownLayout.HOUSES[i][3], worst_outline[i], worst_box[i]])
		worst_outline[i] = 0.0
		worst_box[i] = 0.0


## The measure still catches a building that really is too big: the gym's outline grown TOO_BIG
## times round its foot, with the tamer just north of it, covers more than MOST_COVERED.
func a_too_big_building_fails(size: Vector2i) -> void:
	var gym: int = -1
	for i: int in TownLayout.HOUSES.size():
		if str(TownLayout.HOUSES[i][3]) == "gym":
			gym = i
	var foot: Vector3 = TownLayout.HOUSES[gym][1]
	var grown := PackedVector3Array()
	for point: Vector3 in outline_points[gym]:
		grown.append(foot + (point - foot) * TOO_BIG)
	var cam: FollowCamera = screen().camera()
	var keep: Transform3D = cam.global_transform
	# Just north of it, so it stands between the camera and the tamer (where a building covers most).
	var depth: float = TownLayout.house_box(gym).size.z * TOO_BIG
	var feet: Vector3 = foot - Vector3(0.0, 0.0, depth / 2.0 + 0.5)
	cam.global_transform = FollowCamera.place_for(feet)
	var real: float = outline_share(cam, outline_points[gym])
	var planted: float = outline_share(cam, grown)
	cam.global_transform = keep
	print("SHARE %s planted gym x%.1f outline %.3f (real gym from there %.3f)" % [size, TOO_BIG, planted, real])
	check(planted > MOST_COVERED, "at %s a gym %.1f times as big would cover too much (%.2f of the screen)" % [size, TOO_BIG, planted])


## Puts the camera where it rests for a tamer at every walkable spot on a grid over the town.
func camera_frames_every_spot(size: Vector2i) -> void:
	var cam: FollowCamera = screen().camera()
	var keep: Transform3D = cam.global_transform
	var target: Tamer = cam.target
	cam.target = null
	var worst: float = 0.0
	var worst_at := Vector3.ZERO
	var spots: int = 0
	var x: float = -TownLayout.HALF
	while x <= TownLayout.HALF:
		var z: float = -TownLayout.HALF
		while z <= TownLayout.HALF:
			var feet := Vector3(x, 0.0, z)
			if walkable(feet):
				spots += 1
				cam.global_transform = FollowCamera.place_for(feet)
				var problem: float = frame_problem(cam, feet)
				if problem > worst:
					worst = problem
					worst_at = feet
			z += GRID_STEP
		x += GRID_STEP
	cam.global_transform = keep
	cam.target = target
	check(spots > 150, "at %s the camera check visits the whole town (%d spots)" % [size, spots])
	check(worst <= MOST_COVERED, "at %s the tamer stays on screen and no house covers over a third of it (worst %.2f with the tamer at %s)" % [size, worst, worst_at])


## Walks the walk tour's route (tests/story/walk_tour.gd) and checks the real camera as it follows.
func camera_frames_the_walk(size: Vector2i) -> void:
	var route: Array = (load("res://tests/story/walk_tour.gd") as GDScript).get_script_constant_map()["ROUTE"]
	tamer().back_to_start()
	await steps(3)
	var cam: FollowCamera = screen().camera()
	var worst: float = 0.0
	var samples: int = 0
	for leg: Array in route:
		for action: StringName in leg[0]:
			Input.action_press(action)
		for i: int in int(float(leg[1]) * 60.0):
			await physics_frame
			if i % 6 == 0:
				samples += 1
				worst = maxf(worst, frame_problem(cam, tamer().drawn_position()))
		for action: StringName in leg[0]:
			Input.action_release(action)
	check(samples > 50, "at %s the walk is sampled along the whole route (%d samples)" % [size, samples])
	check(worst <= MOST_COVERED, "at %s along the walk the tamer stays on screen and no house covers over a third (worst %.2f)" % [size, worst])
