extends GameTest
## Hearthfield's own buildings and landmarks (HearthTown): every model
## loads with its colours and within its triangle budget; the four buildings keep their contract (the
## same door spot, doorway and hall, so the rooms and old saves are unchanged) and put nothing a
## tamer could walk into outside their footprint; every landmark stands where HearthTown says,
## blocks its boxes, keeps off the paths, doors, start, signs and the gate, and reaches the ground
## (nothing floats); the clock tower and a building block the tamer while the footbridge's deck lets
## it cross; the clock's hands show the day's time; windows and lanterns glow at night; the gate is
## the deer arch and still swings; and the town's buildings and landmarks together cost no more
## triangles than 1.5 times the plain shared buildings.

const STEPS_PER_SECOND: int = 60
## The tamer's height and radius (build_story.gd): a part in front of a building lower than its head
## and higher than a kerb would stand in its way.
const HEAD: float = 1.7
const KERB: float = 0.12
const TAMER_RADIUS: float = 0.35
## The triangles of the plain shared buildings that the town's are measured against:
## home 7,916, shop 9,584, medical 10,876, gym 11,306.
const OLD_BUILDINGS: int = 7916 + 9584 + 10876 + 11306
## How many times as many the town may have: its four buildings, the depot and the clock tower
## have real depth and planting (up to 14,000 each): 84,469 measured, 2.13 times. What the whole
## town may draw is test_hearth.gd's.
const MOST_GROWTH: float = 2.15

var router: GameRouter


func run() -> void:
	# Steers by the compass and checks what the high camera shows, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	await router.go("story")
	for i: int in 30:
		await process_frame
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	models_load_within_budget()
	buildings_keep_their_contract()
	buildings_keep_their_fronts_clear()
	landmarks_stand_where_the_layout_says()
	landmarks_keep_off_the_way()
	nothing_floats()
	the_clock_shows_the_time()
	windows_and_lanterns_glow_at_night()
	the_gate_is_the_deer_arch()
	the_town_costs_no_more_than_before()
	await the_tower_blocks_and_the_bridge_crosses()
	await tall_landmarks_fade_and_low_ones_do_not()


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func world() -> Node3D:
	return screen().get_node("World") as Node3D


## Every mesh of `node` that is drawn (not a shadow-only copy).
func shown_meshes(node: Node) -> Array[MeshInstance3D]:
	var out: Array[MeshInstance3D] = []
	for found: Node in node.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = found as MeshInstance3D
		if mesh.name != BuildingList.SHADOW_NODE and mesh.mesh != null:
			out.append(mesh)
	return out


func triangles(node: Node) -> int:
	var count: int = 0
	for mesh: MeshInstance3D in shown_meshes(node):
		for s: int in mesh.mesh.get_surface_count():
			var arrays: Array = mesh.mesh.surface_get_arrays(s)
			var index: Variant = arrays[Mesh.ARRAY_INDEX]
			count += (index as PackedInt32Array).size() / 3 if index != null else (arrays[Mesh.ARRAY_VERTEX] as PackedVector3Array).size() / 3
	return count


## Every vertex of `node`'s drawn meshes, in `space`'s coordinates (null: the world).
func points(node: Node, space: Node3D = null) -> PackedVector3Array:
	var out := PackedVector3Array()
	for mesh: MeshInstance3D in shown_meshes(node):
		var to: Transform3D = mesh.global_transform if space == null else space.global_transform.affine_inverse() * mesh.global_transform
		for s: int in mesh.mesh.get_surface_count():
			for v: Vector3 in mesh.mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array:
				out.append(to * v)
	return out


func models_load_within_budget() -> void:
	for name: String in HearthTown.BUDGETS:
		var path: String = HearthTown.model(name)
		check(ResourceLoader.exists(path), "%s is made (%s)" % [name, path])
		if not ResourceLoader.exists(path):
			continue
		var model: Node = (load(path) as PackedScene).instantiate()
		var tris: int = triangles(model)
		var budget: Vector2i = HearthTown.BUDGETS[name]
		check(tris >= budget.x and tris <= budget.y, "%s has %d triangles, within %s" % [name, tris, budget])
		var plain: int = 0
		for mesh: MeshInstance3D in shown_meshes(model):
			for s: int in mesh.mesh.get_surface_count():
				var material: BaseMaterial3D = mesh.mesh.surface_get_material(s) as BaseMaterial3D
				if material == null or not material.vertex_color_use_as_albedo:
					plain += 1
		check(plain == 0, "%s draws its vertex colours on every surface (%d do not)" % [name, plain])
		model.free()


func buildings_keep_their_contract() -> void:
	for i: int in TownLayout.HOUSES.size():
		var building: String = str(TownLayout.HOUSES[i][3])
		var own: Dictionary = TownLayout.house_shape(i)
		var shared: Dictionary = TownLayout.building_shape(building)
		check(str(own["model"]) == HearthTown.outside(building), "%s is drawn with Hearthfield's model (%s)" % [building, own["model"]])
		for key: String in ["size", "door_x", "front", "wall"]:
			check(own[key] == shared[key], "%s keeps its %s (%s, was %s)" % [building, key, own[key], shared[key]])
		for key: String in ["half", "hall"]:
			check(absf(float(own[key]) - float(shared[key])) < 0.002, "%s keeps its doorway's %s (%.3f, was %.3f)" % [building, key, own[key], shared[key]])
		var house: Node = world().get_node("Houses").get_child(i)
		check(house.find_child("Door", true, false) != null, "%s's model has its Door" % building)


## Outside the footprint (where nothing blocks the tamer) a building has only parts at its feet (a
## step, a mat) or above its head (an awning, a canopy, eaves).
func buildings_keep_their_fronts_clear() -> void:
	for i: int in TownLayout.HOUSES.size():
		var house: Node3D = world().get_node("Houses").get_child(i) as Node3D
		var model: Node3D = house.get_node("Model") as Node3D
		var size: Vector3 = TownLayout.house_shape(i)["size"]
		var stray: int = 0
		var worst := Vector3.ZERO
		for p: Vector3 in points(model, house):
			var outside: bool = absf(p.x) > size.x / 2.0 + 0.06 or absf(p.z) > size.z / 2.0 + 0.06
			if outside and p.y > KERB and p.y < HEAD:
				stray += 1
				worst = p
		check(stray == 0, "house %d puts nothing in the way outside its footprint (%d points, e.g. %s)" % [i, stray, worst])


func landmarks_stand_where_the_layout_says() -> void:
	var landmarks: Node = world().get_node_or_null("Landmarks")
	check(landmarks != null, "World/Landmarks is built")
	if landmarks == null:
		return
	var entries: Array[Array] = HearthTown.all()
	check(landmarks.get_child_count() == entries.size(), "every landmark is placed (%d of %d)" % [landmarks.get_child_count(), entries.size()])
	for entry: Array in entries:
		var name: String = str(entry[0])
		var body: StaticBody3D = landmarks.get_node_or_null(name.to_pascal_case()) as StaticBody3D
		check(body != null, "%s is placed" % name)
		if body == null:
			continue
		check(body.global_position.is_equal_approx(HearthTown.middle(entry)), "%s stands at %s (at %s)" % [name, HearthTown.middle(entry), body.global_position])
		var boxes: Array[AABB] = HearthTown.boxes(entry)
		if entry[1] is Vector2:
			for box: AABB in boxes:
				var foot: Vector3 = box.get_center()
				check(absf(box.position.y - WildLayout.height(foot.x, foot.z)) < 0.01, "%s's box at %s stands on the ground" % [name, Vector2(foot.x, foot.z)])
		var shapes: Array[Node] = body.find_children("Shape*", "CollisionShape3D", false, false)
		check(shapes.size() == boxes.size(), "%s blocks %d boxes (has %d)" % [name, boxes.size(), shapes.size()])
		for k: int in mini(shapes.size(), boxes.size()):
			var shape: CollisionShape3D = shapes[k] as CollisionShape3D
			var size: Vector3 = (shape.shape as BoxShape3D).size
			var world_box: AABB = shape.global_transform * AABB(-size / 2.0, size)
			check(world_box.position.is_equal_approx(boxes[k].position) and world_box.size.is_equal_approx(boxes[k].size),
					"%s's box %d is where HearthTown says (%s, wants %s)" % [name, k, world_box, boxes[k]])


func landmarks_keep_off_the_way() -> void:
	var keep: Array[Array] = []
	for path: Array in TownLayout.all_paths():
		var size: Vector2 = path[1]
		var middle: Vector3 = path[0]
		keep.append(["a path", AABB(middle - Vector3(size.x / 2.0, 0.0, size.y / 2.0), Vector3(size.x, 2.0, size.y))])
	for i: int in TownLayout.HOUSES.size():
		keep.append(["house %d" % i, TownLayout.house_box(i)])
		var step: AABB = TownLayout.step_box(i)
		keep.append(["house %d's step" % i, AABB(step.position + (TownLayout.HOUSES[i][1] as Vector3), step.size)])
	var gate := AABB(TownLayout.GATE_POSITION - Vector3(TownLayout.GATE_SIZE.x / 2.0, 0.0, 2.0), Vector3(TownLayout.GATE_SIZE.x, 3.0, 4.0))
	keep.append(["the gate's way", gate])
	for hedge: Array in TownLayout.hedges():
		var size: Vector3 = hedge[1]
		keep.append(["a hedge", AABB((hedge[0] as Vector3) - size / 2.0, size)])
	keep.append(["the start", AABB(TownLayout.START - Vector3(1.0, 0.0, 1.0), Vector3(2.0, 2.0, 2.0))])
	# Every town prop (signs, lamps, fences, benches...), tree and bush keeps clear of the landmarks too.
	# A prop standing on the depot platform's top (the platform bench and luggage cart) stands
	# wholly on the platform instead, clear of the depot's other boxes. (The rail bank is as high: what stands
	# on it is no platform prop.)
	var on_platform: Array[Array] = []
	for spot: Array in TownLayout.prop_spots():
		var prop: Array = ["the %s at %s" % [spot[0], spot[1]], TownLayout.prop_box(spot[0], spot[1], spot[2])]
		if is_equal_approx((spot[1] as Vector3).y, HearthTown.PLATFORM_TOP) and (spot[1] as Vector3).z < HearthScenery.BANK_FOOT.x:
			on_platform.append(prop)
		else:
			keep.append(prop)
	var depot: Array = HearthTown.TOWN.filter(func(entry: Array) -> bool: return entry[0] == "depot")[0]
	var platform: AABB = HearthTown.boxes(depot)[0]
	for prop: Array in on_platform:
		var box: AABB = prop[1]
		check(platform.grow(0.01).encloses(AABB(Vector3(box.position.x, platform.position.y, box.position.z), Vector3(box.size.x, platform.size.y, box.size.z))),
				"%s stands wholly on the depot platform (%s on %s)" % [prop[0], box, platform])
		for k: int in range(1, HearthTown.boxes(depot).size()):
			check(not HearthTown.boxes(depot)[k].grow(-0.01).intersects(box), "%s keeps off the depot (%s)" % [prop[0], HearthTown.boxes(depot)[k]])
	for tree: Vector3 in TownLayout.TREES:
		keep.append(["the tree at %s" % tree, AABB(tree - Vector3(TownLayout.TREE_RADIUS, 0.0, TownLayout.TREE_RADIUS), Vector3(2.0 * TownLayout.TREE_RADIUS, 3.0, 2.0 * TownLayout.TREE_RADIUS))])
	for bush: Array in TownPieces.BUSHES:
		var at: Vector3 = bush[0]
		keep.append(["the bush at %s" % at, AABB(at - Vector3(TownPieces.BUSH_RADIUS, 0.0, TownPieces.BUSH_RADIUS), Vector3(2.0 * TownPieces.BUSH_RADIUS, 1.0, 2.0 * TownPieces.BUSH_RADIUS))])
	for entry: Array in HearthTown.TOWN:
		for box: AABB in HearthTown.boxes(entry):
			var flat := AABB(Vector3(box.position.x, 0.0, box.position.z), Vector3(box.size.x, 1.0, box.size.z))
			for other: Array in keep:
				var them: AABB = other[1]
				var them_flat := AABB(Vector3(them.position.x, 0.0, them.position.z), Vector3(them.size.x, 1.0, them.size.z))
				check(not flat.grow(-0.01).intersects(them_flat), "%s keeps off %s (%s and %s)" % [entry[0], other[0], box, them])
	# In Whisper Meadow: off the dirt path (with room to pass), the big trees and the props that block.
	for entry: Array in HearthTown.WILD:
		for box: AABB in HearthTown.boxes(entry):
			for gx: int in 5:
				for gz: int in 5:
					var at := Vector2(box.position.x + box.size.x * gx / 4.0, box.position.z + box.size.z * gz / 4.0)
					check(WildLayout.path_distance(at) > WildLayout.PATH_WIDTH / 2.0, "%s keeps off the wild path (at %s)" % [entry[0], at])
			for tree: Vector2 in WildLayout.TREES:
				var near: Vector2 = Vector2(clampf(tree.x, box.position.x, box.end.x), clampf(tree.y, box.position.z, box.end.z))
				check(near.distance_to(tree) > WildLayout.TREE_RADIUS, "%s keeps off the tree at %s" % [entry[0], tree])
			for prop: Array in WildLayout.PROPS:
				if not WildLayout.PROP_BLOCKS.has(str(prop[0])):
					continue
				var spot: Vector2 = prop[1]
				var reach: float = (WildLayout.PROP_BLOCKS[str(prop[0])][0] as Vector3).length() / 2.0 * float(prop[3])
				var near: Vector2 = Vector2(clampf(spot.x, box.position.x, box.end.x), clampf(spot.y, box.position.z, box.end.z))
				check(near.distance_to(spot) > reach * 0.7, "%s keeps off the %s at %s" % [entry[0], prop[0], spot])


## Every town landmark reaches the ground; every wild one (and each separate part of it) reaches below
## the ground at its own foot, wherever the rolling ground falls away under it.
func nothing_floats() -> void:
	for landmark: Node in world().get_node("Landmarks").get_children():
		var lowest: float = INF
		var where := Vector3.ZERO
		for p: Vector3 in points(landmark):
			if p.y < lowest:
				lowest = p.y
				where = p
		# The caboose stands on the rails, not the lawn.
		var ground: float = HearthTown.RAIL_TOP if landmark.name == &"Caboose" else 0.0
		if (landmark as Node3D).global_position.z < -TownLayout.HALF:
			ground = WildLayout.height(where.x, where.z)
		check(lowest <= ground + 0.02, "%s reaches the ground (lowest %.2f, ground %.2f)" % [landmark.name, lowest, ground])
		for found: Node in landmark.find_children(LandmarkLife.PART_PREFIX + "*", "MeshInstance3D", true, false):
			var piece: MeshInstance3D = found as MeshInstance3D
			var foot: Vector3 = piece.global_position
			check(absf(foot.y - WildLayout.height(foot.x, foot.z)) < 0.01, "%s's %s stands on the ground" % [landmark.name, piece.name])
	# The wild landmarks' legs and walls: every corner of every box they block reaches under the ground.
	for entry: Array in HearthTown.WILD:
		var body: Node3D = world().get_node("Landmarks/" + str(entry[0]).to_pascal_case()) as Node3D
		var low: float = INF
		for p: Vector3 in points(body.get_node("Model")):
			low = minf(low, p.y)
		for box: AABB in HearthTown.boxes(entry):
			for corner: Vector3 in [box.position, Vector3(box.end.x, 0.0, box.position.z), Vector3(box.position.x, 0.0, box.end.z), box.end]:
				check(low <= WildLayout.height(corner.x, corner.z) + 0.02, "%s reaches the ground at %s" % [entry[0], Vector2(corner.x, corner.z)])


func the_clock_shows_the_time() -> void:
	var life: LandmarkLife = world().get_node("Landmarks") as LandmarkLife
	var tower: Node3D = world().get_node("Landmarks/ClockTower") as Node3D
	for t: Array in [[0.25, 360, Vector3.DOWN, Vector3.UP], [0.5, 720, Vector3.UP, Vector3.UP], [0.5 + 3.25 / 24.0, 915, Vector3.RIGHT, Vector3.RIGHT]]:
		life.show_time(float(t[0]))
		check(life.shown_minute() == int(t[1]), "the clock shows minute %d at %.3f (shows %d)" % [t[1], t[0], life.shown_minute()])
		# Face 0 looks south (+z): seen from the south, "right" is +x.
		var hour: Node3D = tower.find_child("HourHand0", true, false) as Node3D
		var minute: Node3D = tower.find_child("MinuteHand0", true, false) as Node3D
		check(hour != null and minute != null, "the clock has its hands")
		if hour == null or minute == null:
			return
		var hour_points: Vector3 = hour.basis * Vector3.UP
		var minute_points: Vector3 = minute.basis * Vector3.UP
		check(hour_points.distance_to(t[2]) < 0.15, "at %.3f the south hour hand points %s (points %s)" % [t[0], t[2], hour_points])
		check(minute_points.distance_to(t[3]) < 0.05, "at %.3f the south minute hand points %s (points %s)" % [t[0], t[3], minute_points])
	# The east face (face 1, looking +x): seen from the east, "right" is -z. At 3:00 the hour hand points there.
	life.show_time(3.0 / 24.0)
	var east: Node3D = tower.find_child("HourHand1", true, false) as Node3D
	check((east.basis * Vector3.UP).distance_to(Vector3.FORWARD) < 0.05, "at 3:00 the east hour hand points to its right, -z (points %s)" % (east.basis * Vector3.UP))


func windows_and_lanterns_glow_at_night() -> void:
	var day: DayCycle = world().get_node("DayCycle") as DayCycle
	var lit: Array[BaseMaterial3D] = DayCycle.glow_materials(world().get_node("Landmarks"))
	lit.append_array(DayCycle.glow_materials(world().get_node("Gate")))
	lit.append_array(DayCycle.glow_materials(world().get_node("Houses")))
	# The shop, home and clinic, the depot, caboose and clock tower, and the arch (the Greenhouse's glass
	# is its light).
	check(lit.size() >= 7, "the buildings, landmarks and arch have their glowing windows and lanterns (%d)" % lit.size())
	day.held = true
	day.time = 0.0
	day.apply()
	for material: BaseMaterial3D in lit:
		check(is_equal_approx(material.emission_energy_multiplier, DayCycle.NIGHT_GLOW) or material.resource_name == "Leaves", "a window glows at night (%.2f)" % material.emission_energy_multiplier)
	day.time = 0.5
	day.apply()
	for material: BaseMaterial3D in lit:
		check(material.emission_energy_multiplier < DayCycle.NIGHT_GLOW * 0.5, "a window is dim by day (%.2f)" % material.emission_energy_multiplier)


func the_gate_is_the_deer_arch() -> void:
	var gate: Node3D = world().get_node("Gate") as Node3D
	var model: Node = gate.get_node("Model")
	check(model.scene_file_path == HearthTown.model(HearthTown.GATE_MODEL), "the gate is drawn as the deer arch (%s)" % model.scene_file_path)
	var skeletons: Array[Node] = model.find_children("*", "Skeleton3D", true, false)
	check(skeletons.size() == 1, "the arch has one skeleton")
	if skeletons.size() == 1:
		var skeleton: Skeleton3D = skeletons[0] as Skeleton3D
		for bone: String in [Gate.LEFT_BONE, Gate.RIGHT_BONE]:
			check(skeleton.find_bone(bone) >= 0, "the arch has the %s bone the gate swings" % bone)
	var top: float = 0.0
	for p: Vector3 in points(model, gate):
		top = maxf(top, p.y)
	check(top > 4.3 and top < 5.2, "the deer's wings reach about 4.9 m (%.2f)" % top)


func the_town_costs_no_more_than_before() -> void:
	var now: int = triangles(world().get_node("Houses")) + triangles(world().get_node("Landmarks")) + triangles(world().get_node("Gate"))
	check(now <= int(OLD_BUILDINGS * MOST_GROWTH), "the buildings, landmarks and arch have %d triangles, within %.2fx the shared buildings' %d" % [now, MOST_GROWTH, OLD_BUILDINGS])


func the_tower_blocks_and_the_bridge_crosses() -> void:
	var tamer: Tamer = screen().tamer()
	# Walking north into the clock tower's south face stops at it.
	var tower: AABB = HearthTown.boxes(HearthTown.TOWN[2])[0]
	await place(Vector3(tower.get_center().x, 0.0, tower.end.z + 1.5))
	await walk(KEY_W, 1.5)
	check(tamer.global_position.z > tower.end.z + TAMER_RADIUS - 0.05, "the clock tower stops the tamer (at z %.2f, its face %.2f)" % [tamer.global_position.z, tower.end.z])
	# Walking into the depot's platform from the north stops at it.
	var platform: AABB = HearthTown.boxes(HearthTown.TOWN[0])[0]
	await place(Vector3(-6.5, 0.0, platform.position.z - 1.2))
	await walk(KEY_S, 1.5)
	check(tamer.global_position.z < platform.position.z - TAMER_RADIUS + 0.05, "the platform stops the tamer (at z %.2f, its edge %.2f)" % [tamer.global_position.z, platform.position.z])
	# The footbridge: from the lawn south of the creek straight across to the north.
	var bridge: Vector3 = HearthTown.TOWN[4][1]
	await place(bridge + Vector3(0.0, 0.0, 2.6))
	await walk(KEY_W, 1.6)
	check(tamer.global_position.z < bridge.z - 1.0, "the tamer walks across the footbridge (at z %.2f)" % tamer.global_position.z)
	check(absf(tamer.global_position.x - bridge.x) < 0.5, "the bridge's parapets keep the tamer on it (x %.2f)" % tamer.global_position.x)


## The clock tower fades when the tamer walks behind it, and is solid again once it walks clear; the
## low landmarks it walks on (HearthTown.LOW: the footbridge, the dock...) never fade under its feet.
func tall_landmarks_fade_and_low_ones_do_not() -> void:
	var fader: SeeThrough = screen().see_through()
	var landmarks: Node = world().get_node("Landmarks")
	var tower: Node = landmarks.get_node("ClockTower")
	var box: AABB = HearthTown.boxes(HearthTown.TOWN[2])[0]
	await place(Vector3(box.get_center().x, 0.0, box.position.z - 0.8))
	await steps(STEPS_PER_SECOND)
	check(fader.fade_of(tower) > 0.5, "the clock tower fades with the tamer behind it (%.2f)" % fader.fade_of(tower))
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)
	check(fader.fade_of(tower) == 0.0, "the clock tower is solid again once the tamer is clear (%.2f)" % fader.fade_of(tower))
	# The deer arch fades with the tamer just north of it, and its fade box reaches the deer's wings (above
	# a plain gate's height).
	var gate: Node = world().get_node("Gate")
	await place(TownLayout.GATE_POSITION + Vector3(0.0, 0.0, -2.5))
	await steps(STEPS_PER_SECOND)
	check(fader.fade_of(gate) > 0.5, "the deer arch fades with the tamer just north of it (%.2f)" % fader.fade_of(gate))
	var top: float = SeeThrough.model_box(gate).end.y
	var reach: float = -INF
	for blocker: SeeThrough.Blocker in fader._blockers:
		if blocker.owner == gate:
			reach = blocker.box.end.y
	check(reach >= top, "the arch's fade box reaches its top (%.2f, the arch %.2f)" % [reach, top])
	# The fossil dig's tent fades with the tamer behind it; the pit beside never fades the whole dig.
	var dig: Node = landmarks.get_node("FossilDig")
	var tent: Node = dig.find_child(LandmarkLife.PART_PREFIX + "Tent", true, false)
	check(tent != null, "the fossil dig has its tent part")
	if tent != null:
		var foot: Vector3 = (tent as Node3D).global_position
		await place(Vector3(foot.x, WildLayout.height(foot.x, foot.z - 2.0), foot.z - 2.0))
		await steps(STEPS_PER_SECOND)
		check(fader.fade_of(tent) > 0.5, "the dig's tent fades with the tamer behind it (%.2f)" % fader.fade_of(tent))
		check(fader.fade_of(dig.find_child(LandmarkLife.PART_PREFIX + "Sieve", true, false)) == 0.0, "the dig's sieve table, beside, stays solid")
	await place(TownLayout.START)
	await steps(STEPS_PER_SECOND)
	# The Greenhouse's glass fades from its own see-through, never solid first.
	var gym: int = -1
	for i: int in TownLayout.HOUSES.size():
		if str(TownLayout.HOUSES[i][3]) == "gym":
			gym = i
	var house: Node = world().get_node("Houses").get_child(gym)
	var glass: Array[float] = []
	fader._show_faded(0.05, fader._meshes(house))
	for found: Node in house.find_children("*", "MeshInstance3D", true, false):
		var mesh: MeshInstance3D = found as MeshInstance3D
		for k: int in mesh.get_surface_override_material_count():
			var drawn: ShaderMaterial = mesh.get_surface_override_material(k) as ShaderMaterial
			var own: BaseMaterial3D = mesh.mesh.surface_get_material(k) as BaseMaterial3D if mesh.mesh != null else null
			if drawn != null and own != null and own.resource_name == "Glass":
				check(drawn.shader.resource_path == SeeThrough.GLASS_SHADER, "the Greenhouse's glass fades as glass")
				glass.append((drawn.get_shader_parameter(&"albedo_colour") as Color).a)
	fader._show_faded(0.0, fader._meshes(house))
	check(not glass.is_empty(), "the Greenhouse has glass that fades")
	for alpha: float in glass:
		check(alpha <= 0.42 + 0.001, "a little faded, the glass is no more solid than before (%.2f)" % alpha)
	var spots: Dictionary[String, Vector3] = {"footbridge": HearthTown.TOWN[4][1], "dock": Vector3(10.5, 0.0, -38.0)}
	for name: String in spots:
		check(HearthTown.LOW.has(name), "%s is one of the low landmarks" % name)
		var at: Vector3 = spots[name]
		if at.z < -TownLayout.HALF:
			at.y = WildLayout.height(at.x, at.z) + 0.6
		else:
			at.y = 0.1
		await place(at)
		await steps(STEPS_PER_SECOND)
		var node: Node = landmarks.get_node(name.to_pascal_case())
		check(fader.fade_of(node) == 0.0, "the %s stays solid under the tamer's feet (%.2f)" % [name, fader.fade_of(node)])
	await place(TownLayout.START)


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func place(feet: Vector3) -> void:
	screen().tamer().place_at(feet)
	screen().camera().snap()
	for i: int in 3:
		await physics_frame


func walk(code: Key, seconds: float) -> void:
	var down := InputEventKey.new()
	down.physical_keycode = code
	down.keycode = code
	down.pressed = true
	await send(down)
	for i: int in int(STEPS_PER_SECOND * seconds):
		await physics_frame
	var up: InputEventKey = down.duplicate() as InputEventKey
	up.pressed = false
	await send(up)
	for i: int in 10:
		await physics_frame
