extends WildTestKit
## The wild area behind the gate: the tamer can walk the whole dirt path on the rolling ground; the
## hedges and the cliff keep it inside; it stops at the pond's edge; tall grass bends where the tamer
## stands; the camera keeps the tamer on screen all over the area at both sizes; the pieces are
## where WildLayout puts them (props, blockers, trees, the water, the grass).

## The tamer must be at least this share of the screen's height (as in town, test_town_world.gd).
const TAMER_MIN_HEIGHT: float = 0.04
const GRID_STEP: float = 1.5


func run() -> void:
	# Steers by the compass, which holds while the camera never turns, and checks what it shows.
	FollowCamera.opens_with = FollowCamera.HIGH
	if not await open_story():
		return
	pieces_are_in_place()
	path_stays_clear()
	await walks_the_whole_path()
	await never_leaves_the_area()
	await stops_at_the_pond()
	await tall_grass_bends_by_the_tamer()
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		camera_frames_the_wild(size)
	root.size = BASE_SIZE


func pieces_are_in_place() -> void:
	var ground: WildGround = world().get_node_or_null("WildGround") as WildGround
	check(ground != null, "the wild area has its ground")
	if ground == null:
		return
	var shape: ConcavePolygonShape3D = (ground.get_node("Shape") as CollisionShape3D).shape as ConcavePolygonShape3D
	check(shape != null and shape.get_faces().size() > 1000, "the rolling ground has its collision")
	var water: MeshInstance3D = ground.water()
	var look: ShaderMaterial = (water.mesh as PrimitiveMesh).material as ShaderMaterial
	check(look != null and look.shader.resource_path.ends_with("pond_water.gdshader"), "the pond's water uses the water shader")
	var shader_code: String = (load(WildGround.GROUND_SHADER) as Shader).code
	check(shader_code.contains("path_points[%d]" % WildGround.SHADER_PATH_POINTS) and shader_code.contains("tall_grass[%d]" % WildGround.SHADER_GRASS_PATCHES), "WildGround knows the ground shader's array sizes")
	check(WildLayout.PATH.size() <= WildGround.SHADER_PATH_POINTS, "the ground shader paints every path point (%d)" % WildLayout.PATH.size())
	check(WildLayout.TALL_GRASS.size() <= WildGround.SHADER_GRASS_PATCHES, "the ground shader darkens under every tall grass patch (%d)" % WildLayout.TALL_GRASS.size())
	check(absf(water.global_position.y - WildLayout.WATER_LEVEL) < 0.05, "the water lies at the water level")
	var props: PropRows = world().get_node("WildProps") as PropRows
	var counts: Dictionary[String, int] = {}
	for spot: Array in WildLayout.prop_spots():
		counts[spot[0]] = counts.get(spot[0], 0) + 1
	for model: String in WildLayout.MODELS:
		check(counts.has(model), "a %s stands in the wild area" % model)
		# A BY_SIDE model is drawn in a row per side (RowUndergrowthWest, ...).
		var drawn: int = 0
		for row: Node in props.get_children():
			if row is MultiMeshInstance3D and (row.name == PropRows.row_name(model) or (model in PropRows.BY_SIDE[PropRows.WILD] and row.name.begins_with(PropRows.row_name(model)))):
				drawn += (row as MultiMeshInstance3D).multimesh.instance_count
		check(drawn == counts.get(model, 0), "every %s is drawn (%d of %d)" % [model, drawn, counts.get(model, 0)])
	var blockers: int = 0
	var blocking: int = 0
	for spot: Array in WildLayout.prop_spots():
		if not WildLayout.prop_block(spot).is_empty():
			blocking += 1
	for child: Node in props.get_children():
		if child is StaticBody3D:
			blockers += 1
	check(blockers == blocking and blocking > 5, "every rock and log blocks (%d of %d)" % [blockers, blocking])
	check(world().get_node("WildTrees").get_child_count() == WildLayout.TREES.size(), "the big trees stand at the edges")
	# The forest is drawn with every other tree (StoryTrees, World/TreeRows: the style's tree with its
	# cheap far tree; test_town_pieces checks the rows).
	var forest: Vector2i = StoryTrees.group_range(StoryTrees.FOREST)
	var trees: int = forest.y
	check(world().get_node_or_null("TreeRows") is StoryTrees and forest.x + trees == StoryTrees.spots().size()
		and trees == WildLayout.forest_spots().size() and trees > WildLayout.FOREST.size(),
		"the forest round the area is drawn, near trees too (%d trees)" % trees)
	var cover: Node = world().get_node("WildCover")
	check(cover.get_child_count() > 0 and WildCover.scatter().size() > 1500, "short grass grows in the wild area (%d tufts)" % WildCover.scatter().size())
	var grass: TallGrass = world().get_node("TallGrass") as TallGrass
	check(grass.get_child_count() == WildLayout.TALL_GRASS.size(), "every tall grass patch is drawn")
	var stray: int = 0
	for spot: Transform3D in WildCover.scatter():
		if WildLayout.on_path(flat(spot.origin)):
			stray += 1
	check(stray == 0, "no short grass tuft grows on the path (%d)" % stray)


## The path stays clear of the pond, trees, blocking props and tall grass, and inside the edges.
func path_stays_clear() -> void:
	var half: float = WildLayout.PATH_WIDTH / 2.0
	var along: float = 0.0
	for i: int in WildLayout.PATH.size() - 1:
		var a: Vector2 = WildLayout.PATH[i]
		var b: Vector2 = WildLayout.PATH[i + 1]
		var length: float = a.distance_to(b)
		var t: float = 0.0
		while t <= length:
			var at: Vector2 = a.lerp(b, t / length)
			var where: String = "the path at (%.1f, %.1f)" % [at.x, at.y]
			if at.y < WildLayout.SOUTH - 0.5:
				check(wild_walkable(at), "%s is walkable" % where)
				for patch: Array in WildLayout.TALL_GRASS:
					var size: Vector2 = patch[1]
					check(not Rect2((patch[0] as Vector2) - size / 2.0, size).grow(half).has_point(at), "%s keeps out of the tall grass" % where)
			t += 0.5
		along += length
	check(along > 60.0, "the path is long enough to explore (%.0f m)" % along)


## Steers the tamer along the path's middle line from the gate to its end; it reaches every bend,
## on the ground or the bridge's deck (never sinking or flying), in about the time walking that far
## takes.
func walks_the_whole_path() -> void:
	await place(0.0, TownLayout.GATE_POSITION.z + 3.0)
	var highest_gap: Array[float] = [0.0]
	var on_ground := func(at: Vector3) -> void:
		highest_gap[0] = maxf(highest_gap[0], absf(at.y - WildLayout.floor_height(at.x, at.z)))
	var reached: int = 0
	for point: Vector2 in WildLayout.PATH:
		var limit: float = flat(tamer().global_position).distance_to(point) / Tamer.SPEED * 1.6 + 1.0
		if await walk_to(point, limit, 0.6, on_ground):
			reached += 1
		else:
			check(false, "the tamer reaches the path's bend at %s (stuck at %s)" % [point, tamer().global_position])
	await steps(20)
	check(reached == WildLayout.PATH.size(), "the tamer walked the whole path (%d of %d bends)" % [reached, WildLayout.PATH.size()])
	check(highest_gap[0] < 0.25, "on the rolling ground the tamer stays on it (biggest gap %.2f m)" % highest_gap[0])


## Walks 2.5 s towards every edge (west and east hedges, the cliff, the corners) from 3 m inside;
## the tamer never gets past them and never falls.
func never_leaves_the_area() -> void:
	var inner: float = WildLayout.SIDE - TownLayout.HEDGE_THICKNESS / 2.0
	var walks: Array[Array] = [
		[Vector2(-inner + 3.0, -30.0), Vector2.LEFT], [Vector2(inner - 3.0, -36.0), Vector2.RIGHT],
		[Vector2(-8.0, WildLayout.NORTH + 3.0), Vector2.UP], [Vector2(8.0, WildLayout.NORTH + 3.0), Vector2.UP],
		[Vector2(-inner + 3.0, WildLayout.NORTH + 5.5), Vector2(-1.0, -1.0)],
		[Vector2(inner - 3.0, WildLayout.NORTH + 3.5), Vector2(1.0, -1.0)],
		[Vector2(-inner + 2.0, -20.5), Vector2(-1.0, 0.3)], [Vector2(inner - 2.0, -20.5), Vector2(1.0, 0.3)],
	]
	for leg: Array in walks:
		var start: Vector2 = leg[0]
		check(wild_walkable(start), "the edge walk starts on open ground at %s" % start)
		await place(start.x, start.y)
		var worst: Array[float] = [0.0, 0.0]
		var watch := func(at: Vector3) -> void:
			worst[0] = maxf(worst[0], absf(at.x))
			worst[1] = minf(worst[1], at.z)
		worst[1] = 0.0
		await walk(leg[1], int(STEPS_PER_SECOND * 2.5), watch)
		var at: Vector3 = tamer().global_position
		check(worst[0] < inner and worst[1] > WildLayout.NORTH, "walking %s from %s the tamer stays inside (reached x %.2f, z %.2f)" % [leg[1], start, worst[0], worst[1]])
		check(at.y > WildLayout.height(at.x, at.z) - 0.2, "and stays on the ground (y %.2f)" % at.y)
	check(not WildLayout.inside(Vector2(0.0, WildLayout.NORTH - 0.5)), "past the cliff is outside the area")


## Walks into the pond from four sides; the tamer stops at the water's edge every time.
func stops_at_the_pond() -> void:
	var pond: Vector2 = flat(WildLayout.POND_MIDDLE)
	var closest: float = INF
	for side: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		var start: Vector2 = pond - side * (WildLayout.POND_RADIUS + 2.2)
		if not wild_walkable(start):
			start = pond - side * (WildLayout.POND_RADIUS + 1.2)
		check(wild_walkable(start), "the pond walk from %s starts on open ground" % start)
		await place(start.x, start.y)
		var near: Array[float] = [INF]
		var watch := func(at: Vector3) -> void:
			near[0] = minf(near[0], flat(at).distance_to(pond))
		await walk(side, STEPS_PER_SECOND * 2, watch)
		closest = minf(closest, near[0])
		check(near[0] > WildLayout.POND_BLOCK, "walking %s into the pond the tamer stops at the edge (%.2f m from the middle, water to %.2f)" % [side, near[0], WildLayout.POND_RADIUS])
		check(near[0] < WildLayout.POND_RADIUS + 0.3, "it walks right up to the water (%.2f m from the middle)" % near[0])
	check(closest > WildLayout.POND_BLOCK, "the tamer never walks into the pond (closest %.2f m)" % closest)


## With the tamer in a tall grass patch, the shader knows where it stands, the grass at its feet
## bends fully, grass a little away less, and grass beyond the bend radius not at all.
func tall_grass_bends_by_the_tamer() -> void:
	var patch: Array = WildLayout.TALL_GRASS[0]
	var middle: Vector2 = patch[0]
	await place(middle.x, middle.y)
	await wait_frames(3)
	var grass: TallGrass = world().get_node("TallGrass") as TallGrass
	var told: Variant = grass.material().get_shader_parameter("tamer_position")
	check(told is Vector3 and (told as Vector3).distance_to(tamer().drawn_position()) < 0.05, "the tall grass shader is told where the tamer stands (%s, tamer at %s)" % [told, tamer().drawn_position()])
	check(is_equal_approx(float(grass.material().get_shader_parameter("bend_radius")), TallGrass.BEND_RADIUS), "the shader bends within the same radius as the test's copy")
	var bent: int = 0
	var straight: int = 0
	var feet: Vector3 = tamer().global_position
	for spot: Transform3D in TallGrass.patch_spots(0):
		var amount: float = TallGrass.bend_at(spot.origin, feet)
		var away: float = flat(spot.origin).distance_to(flat(feet))
		if away < 0.3:
			check(amount > 0.8, "grass at the tamer's feet bends fully (%.2f)" % amount)
			bent += 1
		elif away > TallGrass.BEND_RADIUS:
			check(amount == 0.0, "grass %.1f m away stands straight (%.2f)" % [away, amount])
			straight += 1
	check(bent > 0 and straight > 50, "the patch has grass at the tamer's feet (%d) and further off (%d)" % [bent, straight])
	await walk(Vector2.RIGHT, STEPS_PER_SECOND / 2)
	await wait_frames(2)
	told = grass.material().get_shader_parameter("tamer_position")
	check(told is Vector3 and (told as Vector3).distance_to(tamer().drawn_position()) < 0.05, "the shader follows the tamer as it walks through the grass")


## The camera's resting place over every walkable spot of the wild area keeps the tamer on screen
## and big enough to see, like in town.
func camera_frames_the_wild(size: Vector2i) -> void:
	var cam: FollowCamera = screen().camera()
	var keep: Transform3D = cam.global_transform
	var target: Tamer = cam.target
	cam.target = null
	var view: Rect2 = cam.get_viewport().get_visible_rect()
	var spots: int = 0
	var bad: int = 0
	var bad_at := Vector3.ZERO
	var x: float = -WildLayout.SIDE
	while x <= WildLayout.SIDE:
		var z: float = WildLayout.SOUTH
		while z >= WildLayout.NORTH:
			if wild_walkable(Vector2(x, z)):
				spots += 1
				var feet: Vector3 = WildLayout.ground_at(x, z)
				cam.global_transform = FollowCamera.place_for(feet)
				var foot: Vector2 = cam.unproject_position(feet + Vector3(0.0, 0.1, 0.0))
				var head: Vector2 = cam.unproject_position(feet + Vector3(0.0, 1.6, 0.0))
				if not view.has_point(foot) or not view.has_point(head) or foot.distance_to(head) < view.size.y * TAMER_MIN_HEIGHT:
					bad += 1
					bad_at = feet
			z -= GRID_STEP
		x += GRID_STEP
	cam.global_transform = keep
	cam.target = target
	check(spots > 200, "at %s the camera check visits the whole wild area (%d spots)" % [size, spots])
	check(bad == 0, "at %s the tamer stays on screen and big enough all over the wild area (%d bad, e.g. %s)" % [size, bad, bad_at])
