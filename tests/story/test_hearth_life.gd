extends WildTestKit
## Hearthfield's life and finish: its own deeper grass with soft mowing stripes in the
## town and the park alike; amber windows that keep their frames at night; the props' shadows in the town's
## merged squares; the train that comes with the horn and goes again; the pigeons that fly off and land; the
## deer that graze, look up, trot away and come back; the park's statue; boards the game's camera can read.

const NOON: float = 0.5
const NIGHT: float = 0.92
const STEP: float = 1.0 / 30.0


func run() -> void:
	# Checks what stands between the high camera and the tamer, so it opens with that one.
	FollowCamera.opens_with = FollowCamera.HIGH
	deer_spots_are_clear()
	flocks_land_on_the_paths()
	deer_never_run_at_the_tamer()
	what_stands_by_the_rails_clears_them()
	valley_meets_the_ground()
	if not await open_story():
		return
	await settle()
	day().held = true
	day().time = NOON
	day().apply()
	await wait_frames(2)
	grass_is_hearth_own()
	valley_stands_round_the_town()
	boards_are_big_enough()
	props_shadows_are_merged()
	await faded_props_cast_no_second_shadow()
	flag_poles_stand_on_their_roofs()
	await boards_and_flags_hide_with_what_holds_them()
	windows_glow_amber()
	train_passes_and_goes()
	train_stays_away_with_the_town()
	pigeons_fly_off_and_land()
	pigeons_never_jump()
	deer_look_up_and_trot_off()
	await butterflies_sleep_at_night()
	life_is_cheap()


func life() -> HearthLife:
	return world().get_node("HearthLife") as HearthLife


func day() -> DayCycle:
	return world().get_node("DayCycle") as DayCycle


func sounds() -> HearthSounds:
	return world().get_node("HearthSounds") as HearthSounds


## Moves the life on by `seconds`, in steps of STEP (not the clock: the same every run).
func live(seconds: float) -> void:
	for i: int in ceili(seconds / STEP):
		life()._process(STEP)


func put_tamer(at: Vector2) -> void:
	tamer().place_at(Vector3(at.x, WildLayout.floor_height(at.x, at.y) + 0.05, at.y))


## Each deer's two spots and the straight way between them keep off what stands in the park.
func deer_spots_are_clear() -> void:
	for i: int in HearthLife.DEER.size():
		var from: Vector2 = HearthLife.DEER[i][0]
		var to: Vector2 = HearthLife.DEER[i][1]
		check(from.distance_to(to) > HearthLife.DEER_SHY * 0.75, "deer %d trots a good way off (%.1f m)" % [i, from.distance_to(to)])
		for k: int in 21:
			var at: Vector2 = from.lerp(to, k / 20.0)
			check(WildLayout.inside(at, 0.8), "deer %d stays in the park at %s" % [i, at])
			check(WildLayout.path_distance(at) > WildLayout.PATH_WIDTH / 2.0 + 0.6, "deer %d keeps off the path at %s" % [i, at])
			check(WildLayout.river_at(at).x > WildLayout.RIVER_OUTER, "deer %d keeps out of the river at %s" % [i, at])
			for tree: Vector2 in WildLayout.TREES:
				check(at.distance_to(tree) > WildLayout.TREE_RADIUS + 0.4, "deer %d keeps off the tree at %s" % [i, tree])
			for prop: Array in WildLayout.PROPS + WildLayout.PARK_PROPS:
				if WildLayout.blocks_of(str(prop[0])).is_empty():
					continue
				var reach: float = WildLayout.prop_reach([prop[0], Vector3.ZERO, prop[2], prop[3]])
				check(at.distance_to(prop[1]) > reach + 0.2, "deer %d keeps off the %s at %s (at %s)" % [i, prop[0], prop[1], at])


func deer_never_run_at_the_tamer() -> void:
	for i: int in HearthLife.DEER.size():
		var home: Vector2 = HearthLife.DEER[i][0]
		var other: Vector2 = HearthLife.DEER[i][1]
		var way: Vector2 = (other - home).normalized()
		check(HearthLife.deer_may_run(home, other, home - way * 2.0), "deer %d runs from a tamer behind it" % i)
		check(HearthLife.deer_may_run(home, other, home + way.orthogonal() * 2.0), "deer %d runs from a tamer beside it" % i)
		check(not HearthLife.deer_may_run(home, other, home + way * 2.0), "deer %d does not run through a tamer in its way" % i)
		check(not HearthLife.deer_may_run(other, home, other - way * 3.0), "nor back through one that followed it")


## The south rail runs clear of the station board's posts and the signal's foot.
func what_stands_by_the_rails_clears_them() -> void:
	var rail: float = HearthScenery.RAIL_Z + HearthScenery.RAIL_GAUGE / 2.0 + 0.04
	var seen: int = 0
	for prop: Array in TownLayout.PROPS:
		var from_middle: float = {"station-sign": 0.05, "signal-post": 0.1}.get(prop[0], -1.0)
		if from_middle < 0.0:
			continue
		seen += 1
		check((prop[1] as Vector3).z - from_middle >= rail - 0.001, "the %s stands off the rail" % prop[0])
		check((prop[1] as Vector3).z + from_middle <= HearthScenery.BANK_FLAT.y + 0.001, "the %s stands on the bank's flat top" % prop[0])
	check(seen == 2, "the station board and the signal stand by the rails")


func flocks_land_on_the_paths() -> void:
	for spot: Vector2 in HearthLife.FLOCK_SPOTS:
		var on: bool = false
		for path: Array in TownLayout.PATHS:
			var middle: Vector3 = path[0]
			var size: Vector2 = path[1]
			on = on or (absf(spot.x - middle.x) < size.x / 2.0 - 0.9 and absf(spot.y - middle.z) < size.y / 2.0 - 0.9)
		check(on, "the flock's spot %s is on a path" % spot)


func valley_meets_the_ground() -> void:
	for at: Vector2 in [Vector2(WildLayout.GROUND_HALF_WIDTH - 1.0, 0.0), Vector2(0.0, TownLayout.GROUND_SIZE / 2.0 - 0.5), Vector2(0.0, WildLayout.GROUND_NORTH + 1.0)]:
		check(HearthScenery.valley_height(at) < 0.0, "the valley starts under the ground's edge at %s" % at)
	check(HearthScenery.valley_height(Vector2(140.0, 20.0)) > 3.0, "and rises into hills further out")


func valley_stands_round_the_town() -> void:
	for side: String in ["West", "East", "North", "South"]:
		var land := world().get_node_or_null("HearthScenery/Valley" + side) as MeshInstance3D
		check(land != null and land.is_visible_in_tree() and land.get_aabb().end.y > 3.0, "hills stand to the %s" % side.to_lower())


func grass_is_hearth_own() -> void:
	var town: ShaderMaterial = (world().get_node("Ground/Grass") as MeshInstance3D).get_active_material(0) as ShaderMaterial
	var wild: ShaderMaterial = (world().get_node("WildGround/Grass0") as MeshInstance3D).material_override as ShaderMaterial
	for key: Array in [[&"grass_dark", HearthGround.GRASS_DARK], [&"grass_light", HearthGround.GRASS_LIGHT], [&"grass_dry", HearthGround.GRASS_DRY]]:
		check(town.get_shader_parameter(key[0]) == key[1], "the town's %s is Hearthfield's" % key[0])
		check(wild.get_shader_parameter(key[0]) == key[1], "the park's %s is the town's, so no seam shows at the gate" % key[0])
	# The other places' lime is far lighter.
	check(HearthGround.GRASS_LIGHT.get_luminance() < Color(0.6, 0.76, 0.18).get_luminance() * 0.8, "the lawn is deeper than the shared lime")
	for cover: String in ["GroundCover", "WildCover"]:
		for patch: Node in world().get_node(cover).get_children():
			if String(patch.name).begins_with("Tufts"):
				check((patch as MultiMeshInstance3D).multimesh.mesh == HearthGround.tuft_mesh(), "%s/%s grows Hearthfield's blades" % [cover, patch.name])
	# The mowing stripes melt into each other: the shader takes the fade, and it is wide and faint.
	var known: Array = town.shader.get_shader_uniform_list().map(func(u: Dictionary) -> String: return u["name"])
	check("mow_soft" in known and is_equal_approx(town.get_shader_parameter(&"mow_soft"), HearthGround.MOW_SOFT), "the ground shader fades the mowing stripes")
	check(HearthGround.MOW_SOFT >= 0.4 and HearthGround.MOW_STRENGTH <= 0.05, "the stripes are soft and faint")


func boards_are_big_enough() -> void:
	for k: int in HearthScenery.BOARDS.size():
		var board: Array = HearthScenery.BOARDS[k]
		var words := world().get_node_or_null("HearthScenery/Board%d/Words" % k) as Label3D
		check(words != null and words.text == str(board[0]), "the %s board has its words" % board[0])
		if words == null:
			continue
		check(words.pixel_size * words.font_size >= 0.3, "the %s board's letters are 0.3 m or taller" % board[0])
		check(words.global_basis.z.y > 0.6, "the %s board leans back to the camera" % board[0])
		check(words.get_aabb().size.x < float(board[2]), "the %s board's words fit it (%.2f on %.2f m)" % [board[0], words.get_aabb().size.x, board[2]])


func props_shadows_are_merged() -> void:
	var props: PropRows = world().get_node("Props") as PropRows
	for child: Node in props.find_children("*", "GeometryInstance3D", false, false):
		check((child as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts its shadow from the town's squares" % child.name)
	# Each prop that casts one stands inside a merged square's box.
	var boxes: Array[AABB] = []
	for child: Node in world().get_node("HearthScenery").get_children():
		if String(child.name).begins_with("TownShadows"):
			boxes.append((child as MeshInstance3D).global_transform * (child as MeshInstance3D).get_aabb())
	var copies: Array[Array] = props.shadow_copies()
	check(copies.size() > 50, "the town's props cast shadows (%d)" % copies.size())
	for copy: Array in copies:
		var at: Vector3 = (copy[1] as Transform3D).origin + Vector3(0.0, 0.1, 0.0)
		check(boxes.any(func(box: AABB) -> bool: return box.grow(0.3).has_point(at)), "the prop at %s has its shadow" % at)
	# At the lowest detail a lamp's shadow is a bare pole: no globes, banner or basket beside it.
	var lamp: ArrayMesh = HearthTown.shadow_mesh(props.model_mesh("lamp-banner"), HearthScenery.PROP_SHADOW_DETAIL)
	check(lamp.surface_get_array_index_len(0) / 3 >= 100, "the lamp post's shadow keeps its shape (%d triangles)" % (lamp.surface_get_array_index_len(0) / 3))
	for house: Node in world().get_node("Houses").get_children():
		check(house.find_child("Door", true, false).get_node_or_null(BuildingList.SHADOW_NODE) == null, "%s's door has no shadow copy" % house.name)


func faded_props_cast_no_second_shadow() -> void:
	var props: PropRows = world().get_node("Props") as PropRows
	props.set_faded("water-tank", 0, 0.5)
	check(props.ghost_of("water-tank", 0).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "a faded prop casts no second shadow")
	props.set_faded("water-tank", 0, 0.0)
	await process_frame


## A line straight down through each pole's foot meets its building's roof at or above the foot.
func flag_poles_stand_on_their_roofs() -> void:
	for flag: Array in HearthLife.FLAGS:
		var foot: Vector3 = flag[0]
		var roof: float = -INF
		for node: Node in world().get_node(str(flag[6])).find_children("*", "MeshInstance3D", true, false):
			var shape := node as MeshInstance3D
			if shape.mesh == null or shape.name == BuildingList.SHADOW_NODE:
				continue
			var into: Transform3D = shape.global_transform.affine_inverse()
			var hit: Dictionary = shape.mesh.generate_triangle_mesh().intersect_segment(into * (foot + Vector3(0.0, 3.0, 0.0)), into * (foot - Vector3(0.0, 5.0, 0.0)))
			if not hit.is_empty():
				roof = maxf(roof, (shape.global_transform * (hit["position"] as Vector3)).y)
		check(roof >= foot.y - 0.01, "%s's flag pole reaches its roof (foot %.2f, roof %.2f)" % [flag[6], foot.y, roof])
		check(roof < foot.y + float(flag[1]) - float(flag[3]) - 0.1, "%s's flag flies clear of its roof" % flag[6])


## With the tamer behind a stall or a building, its board or flag goes with it, and comes back.
func boards_and_flags_hide_with_what_holds_them() -> void:
	for spot: Array in [["HearthScenery/Board1", Vector2(4.58, 1.2)], ["HearthLife/Flag1", Vector2(-8.8, -10.9)]]:
		var shown := world().get_node(str(spot[0])) as Node3D
		put_tamer(Vector2(0.0, 5.0))
		await wait_frames(60)
		check(shown.visible, "%s shows with the tamer away" % spot[0])
		put_tamer(spot[1])
		await wait_frames(60)
		check(not shown.visible, "%s does not cover the tamer behind it" % spot[0])
	put_tamer(Vector2(0.0, 5.0))
	await wait_frames(60)


## The lit windows' strongest colour is lit but not white at night, and warm.
func windows_glow_amber() -> void:
	var windows: int = 0
	for holder: String in ["Houses", "Landmarks"]:
		for node: Node in world().get_node(holder).find_children("*", "MeshInstance3D", true, false):
			var mesh: Mesh = (node as MeshInstance3D).mesh
			if not LampPools.lamps_of(mesh).is_empty():
				continue
			for material: BaseMaterial3D in DayCycle.glow_materials_of(mesh):
				windows += 1
				var light: Color = material.emission.srgb_to_linear() * DayCycle.NIGHT_GLOW
				check(light.r < 1.2, "%s's windows do not blow out at night (%.2f)" % [node.name, light.r])
				check(light.r > 0.6, "%s's windows are still lit at night (%.2f)" % [node.name, light.r])
				check(light.b < light.r * 0.4, "%s's windows glow warm" % node.name)
	check(windows >= 5, "the town has its lit windows (%d)" % windows)


func train_passes_and_goes() -> void:
	put_tamer(Vector2(0.0, 5.0))
	check(not life().train_passing() and not life().train_node().visible, "no train at first")
	sounds().train()
	check(life().train_passing() and life().train_node().visible, "the horn brings the train")
	var before: float = life().train_node().position.x
	live(2.0)
	check(is_equal_approx(life().train_node().position.x - before, 2.0 * HearthLife.TRAIN_SPEED), "it runs east (%.1f m in 2 s)" % (life().train_node().position.x - before))
	check(is_equal_approx(life().train_node().position.z, HearthScenery.MAIN_LINE_Z), "on the main line behind the hedge")
	var left: float = HearthLife.train_time() - 2.0
	live(left - 0.5)
	check(life().train_passing(), "its caboose is still in sight just before the end")
	live(1.0)
	check(not life().train_passing() and not life().train_node().visible, "and then it is gone")
	check(absf(HearthSounds.TRAIN_BLINK - HearthLife.train_time()) < 1.0, "the crossing lights blink as long as it passes (%.1f and %.1f s)" % [HearthSounds.TRAIN_BLINK, HearthLife.train_time()])
	# The model fits its length, and clears the hedge and the bank's walls.
	var box := AABB()
	for node: Node in life().train_node().find_children("*", "MeshInstance3D", true, false):
		box = box.merge((node as MeshInstance3D).get_aabb())
	check(-box.position.x <= HearthLife.TRAIN_LENGTH + 0.1, "the train is as long as it says (%.1f m)" % -box.position.x)
	check(HearthScenery.MAIN_LINE_Z + box.position.z > TownLayout.HALF + TownLayout.HEDGE_THICKNESS / 2.0, "the train clears the south hedge")


## With the town hidden (the tamer in another place) a train under way is gone, and none is sent.
func train_stays_away_with_the_town() -> void:
	life().send_train()
	life().hide()
	life()._process(STEP)
	check(not life().train_passing(), "no train is left half way when the town is hidden")
	life().send_train()
	check(not life().train_passing(), "and none comes while it is")
	life().show()


func pigeons_fly_off_and_land() -> void:
	var first: Vector2 = life().flock_at()
	put_tamer(first + Vector2(0.0, HearthLife.SCARE + 3.0))
	live(0.2)
	check(not life().pigeons_flying() and life().flock_at() == first, "the pigeons peck while the tamer is far off")
	# Two metres off, not in their midst: the player sees them go up before the tamer walks through them.
	put_tamer(first + Vector2(0.0, 2.0))
	live(0.2)
	check(life().pigeons_flying() and life().pigeon_wings().visible, "the tamer sends them up")
	check(life().flock_at().distance_to(first) > HearthLife.SCARE, "to another spot, away from the tamer")
	live(HearthLife.FLIGHT + 1.0)
	check(not life().pigeons_flying() and not life().pigeon_wings().visible, "they land and fold their wings")


## Step by step through a whole flight no pigeon jumps or snaps round.
func pigeons_never_jump() -> void:
	put_tamer(Vector2(0.0, -8.0))
	live(HearthLife.FLIGHT + 1.0)
	put_tamer(life().flock_at() + Vector2(0.0, 2.0))
	var last: Array[Transform3D] = []
	for i: int in HearthLife.PIGEONS:
		last.append(life().pigeon_pose(i))
	var furthest: float = 0.0
	var most_turned: float = 0.0
	var flew: bool = false
	for step: int in ceili((HearthLife.FLIGHT + 1.5) / STEP):
		live(STEP)
		flew = flew or life().pigeons_flying()
		for i: int in HearthLife.PIGEONS:
			var now: Transform3D = life().pigeon_pose(i)
			furthest = maxf(furthest, now.origin.distance_to(last[i].origin))
			most_turned = maxf(most_turned, now.basis.get_rotation_quaternion().angle_to(last[i].basis.get_rotation_quaternion()))
			last[i] = now
	check(flew, "the flock flew")
	check(furthest > 0.05, "the birds moved")
	check(furthest < 0.35, "no pigeon jumps (%.2f m in a step)" % furthest)
	check(most_turned < 0.5, "no pigeon snaps round (%.2f rad in a step)" % most_turned)


func deer_look_up_and_trot_off() -> void:
	var home: Vector2 = HearthLife.DEER[0][0]
	var away: Vector2 = HearthLife.DEER[0][1]
	put_tamer(Vector2(0.0, 5.0))
	live(30.0)
	check(life().deer_at(0).distance_to(home) < 0.1, "the stag grazes at home")
	var grazed: bool = false
	for i: int in 20:
		live(1.0)
		grazed = grazed or life().deer_head_down(0) > 0.95
	check(grazed, "its head goes down to graze")
	put_tamer(home + Vector2(HearthLife.DEER_SHY + 1.5, 0.0))
	live(1.5)
	check(life().deer_head_down(0) < 0.05, "it looks up at the tamer")
	check(life().deer_at(0).distance_to(home) < 0.1, "and stays while the tamer keeps its distance")
	put_tamer(home + Vector2(1.5, 0.0))
	live(4.0)
	check(life().deer_at(0).distance_to(away) < 0.1, "close by, it trots off (to %s)" % life().deer_at(0))
	put_tamer(away.lerp(home, 0.3))
	live(4.0)
	check(life().deer_at(0).distance_to(away) < 0.1, "followed, it stays rather than run through the tamer (%s)" % life().deer_at(0))
	put_tamer(Vector2(0.0, 5.0))
	live(home.distance_to(away) / HearthLife.DEER_WALK + 2.0)
	check(life().deer_at(0).distance_to(home) < 0.1, "and wanders home once the tamer has gone")
	# On its way home when the tamer steps into its way: it never comes near, and gets home later.
	put_tamer(home + Vector2(1.5, 0.0))
	live(4.0)
	put_tamer(Vector2(0.0, 5.0))
	live(2.0)
	check(life().deer_at(0).distance_to(away) > 0.5, "it is on its way home")
	put_tamer(home)
	var nearest: float = INF
	for i: int in 150:
		live(STEP)
		nearest = minf(nearest, life().deer_at(0).distance_to(home))
	check(nearest > HearthLife.DEER_BERTH, "it does not walk into the tamer at its home (%.1f m)" % nearest)
	put_tamer(home.lerp(life().deer_at(0), 0.6))
	live(5.0)
	check(life().deer_at(0).distance_to(away) < 0.1, "met on its way, it turns back (%s)" % life().deer_at(0))
	put_tamer(Vector2(0.0, 5.0))
	live(home.distance_to(away) / HearthLife.DEER_WALK + 2.0)
	check(life().deer_at(0).distance_to(home) < 0.1, "and is home again in the end")


func butterflies_sleep_at_night() -> void:
	var row: Node3D = life().get_node("Butterflies") as Node3D
	live(STEP)
	check(row.visible, "butterflies by day")
	day().time = NIGHT
	day().apply()
	await wait_frames(2)
	check(not row.visible, "none at night")
	day().time = NOON
	day().apply()
	await wait_frames(2)


## Only the deer's bodies cast a shadow, and the whole life is a handful of draws.
func life_is_cheap() -> void:
	var draws: int = 0
	for node: Node in life().find_children("*", "GeometryInstance3D", true, false):
		var shape := node as GeometryInstance3D
		check((shape.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF) == (shape.name != &"Deer"), "%s casts %s shadow" % [shape.name, "a" if shape.name == &"Deer" else "no"])
		if shape.is_visible_in_tree():
			draws += 1
	check(draws <= 12, "what moves is at most 12 draws when no train passes (%d)" % draws)
