extends StarGateKit
## Nothing that moves in Story Mode floats: each has the soft dark patch on the ground under it (SoftPatches; the wild
## titans their own, TitanFigure.stand_on_ground). Two checks look for whatever has none, so something new that moves is
## found too: every body with bones, and every mesh that goes anywhere while the world runs. And the patch does as it
## should: it lies on the ground, leans with a slope, is long under the bike, fades and shrinks under a leap and is gone
## high up or over a gap, is fainter where the sun's shadow lies too, and all of them are one draw.

## What has bones or moves and needs no patch: the town gate's doors and the star gates' (they turn or sink in their frames),
## titans asleep in their beds and seated on the gym's benches, what floats and shines by itself (the falling star, a
## shell's pearl), the train on its bed behind the hedge, the clouds and the sky, water, and the things too light to shade the ground.
const WITHOUT: Array[String] = ["/Gate/", "/StarGate/", "TitanSpot", "/Fan", "/Stars/", "/Shells/", "/Lanterns/", "Cloud", "Sky", "/Sea", "/River", "/Tide", "/Jet", "/Train/", "/Smoke",
	"/Pool", "Flame", "Dust", "Puff", "Rotor", "/Clock", "Hand", "/Rustle/", "/Deer", "RoomShell", "/Door", "/Houses/", "Flag", "/Water", "Hearth", "Turns", "GroundMarks", "Spark"]
## Everybody beyond the gates met; and what is done there (the Garden's gate asks for it, elsewhere it would be over).
const ALL_MET: Array[String] = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry", "cove_prize",
		"shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "deep_told", "deep_found", "garnet_met", "deep_calm", "deep_prize", "garden_told", "garden_found", "twyla_met"]
const DONE: Array[String] = ["lit", "dry", "calm", "awake", "prize"]
## How far something may be from the middle of the patch under it (m), over half the patch's own size.
const NEAR: float = 0.5


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	file = "user://tests/soft-patches-%d.json" % OS.get_process_id()
	the_strength_leaves_the_suns_shadow_room()
	await go_to(GamePlaces.HEARTHFIELD, Vector2(0.0, 6.0))
	await the_tamers_lies_on_the_ground()
	await it_is_long_under_the_bike()
	await everyone_here_has_one("Hearthfield")
	await the_animals_have_theirs()
	await a_villain_and_a_visitor_get_one()
	await the_staff_in_a_room_have_one()
	await go_to(SHELF, Vector2(-0.6, -3.4))
	await everyone_here_has_one("Thunder Shelf")
	await the_wind_carries_it_off_the_ground()
	await go_to(DEEP, Vector2(-5.0, -3.4))
	await everyone_here_has_one("Ember Deep")
	await a_pushed_crystal_takes_it_along()
	for id: String in ["shellport", GARDEN]:
		await go_to(id, Vector2(0.0, 4.0) if id == "shellport" else Vector2(-1.6, -1.0))
		await everyone_here_has_one(id)
	clear()
	finish()


func patches() -> SoftPatches:
	return screen().get_node("World/GroundMarks/SoftPatches") as SoftPatches


## Every patch laid this frame: [its transform, its strength].
func laid() -> Array[Array]:
	var out: Array[Array] = []
	for i: int in patches().count:
		out.append([patches().spot_of(i), patches().strength_of(i)])
	return out


## Story Mode on a finished save, the tamer at `spot` (from the place's middle), by day.
func go_to(area: String, spot: Vector2) -> void:
	# Everyone met: nobody starts to talk.
	var data: Dictionary = finished_save(["seen_opening"] + (ALL_MET if area == GARDEN else ALL_MET.filter(func(flag: String) -> bool: return not flag.get_slice("_", 1) in DONE)))
	for tip: String in ["move", "bike", "grass", "catch", "heal", "shop", "bag", "after_game"]:
		data["flags"].append("tip_" + tip)
	var at: Vector3 = Vector3(spot.x, 0.0, spot.y) if area == GamePlaces.HEARTHFIELD else PlaceMaps.world(area, spot)
	data["place"] = {"area": area, "room": "", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0}
	await open_again(data)
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	day.time = 0.5
	day.apply()
	await steps(20)
	await until(func() -> bool: return not story().busy(), "%s is calm" % area)
	check(travel().area == area, "the tamer is in %s" % area)


func the_strength_leaves_the_suns_shadow_room() -> void:
	check(SoftPatches.strength_at(4.0, true, 16.0) < SoftPatches.strength_at(4.0, false, 16.0) - 0.05, "fainter where the sun's own shadow lies")
	check(is_equal_approx(SoftPatches.strength_at(17.0, true, 16.0), SoftPatches.ALONE), "in full past where the sun's shadows end")
	check(is_equal_approx(SoftPatches.strength_at(4.0, true, 0.0), SoftPatches.ALONE), "and with no shadows at all")
	# The darkest spot of the ground: in the sun's shadow and in the middle of the patch. It keeps some of its colour.
	var left: float = (1.0 - DayCycle.SHADOW_DAY * 0.6) * (1.0 - SoftPatches.WITH_SHADOW)
	check(left > 0.2, "the two together leave the ground some light (%.2f)" % left)


## The laid patch whose middle is nearest to `at`: [its transform, its strength], or [] when none is laid.
func nearest(at: Vector3) -> Array:
	var best: Array = []
	for one: Array in laid():
		if best.is_empty() or flat(one).distance_to(Vector2(at.x, at.z)) < flat(best).distance_to(Vector2(at.x, at.z)):
			best = one
	return best


func flat(one: Array) -> Vector2:
	var at: Vector3 = (one[0] as Transform3D).origin
	return Vector2(at.x, at.z)


func the_tamers_lies_on_the_ground() -> void:
	var walker: Tamer = screen().tamer()
	for spot: Vector2 in [Vector2(0.0, 6.0), Vector2(-7.0, -32.0), Vector2(11.0, -32.0), Vector2(3.0, -21.0)]:
		await stand(Vector3(spot.x, WildLayout.height(spot.x, spot.y) + 0.02, spot.y))
		await steps(40)
		var one: Array = nearest(walker.drawn_position())
		var lies: Transform3D = one[0]
		var ground: float = WildLayout.height(lies.origin.x, lies.origin.z)
		check(flat(one).distance_to(Vector2(walker.global_position.x, walker.global_position.z)) < 0.06, "at %s it lies under the tamer (%s)" % [spot, lies.origin])
		check(absf(lies.origin.y - ground - SoftPatches.LIFT) < 0.05, "at %s on the ground (%.3f over it)" % [spot, lies.origin.y - ground])
		var up: Vector3 = SoftPatches.lean_at(walker.global_position)
		check(lies.basis.y.normalized().dot(up) > 0.975, "and leans with it (%s, the ground %s)" % [lies.basis.y.normalized(), up])
	await stand(Vector3(0.0, 0.0, 6.0))
	await steps(10)
	# A leap: fainter and smaller the higher, then gone.
	var before: Array = nearest(walker.drawn_position())
	var sizes: Array[float] = [(before[0] as Transform3D).basis.x.length()]
	var strengths: Array[float] = [before[1]]
	walker.held = true
	for up: float in [0.4, 0.8]:
		walker.carried_to = Vector3(0.0, up, 6.0)
		await steps(4)
		var one: Array = nearest(walker.drawn_position())
		check(absf((one[0] as Transform3D).origin.y - SoftPatches.LIFT) < 0.03, "%.1f m up it stays on the ground" % up)
		sizes.append((one[0] as Transform3D).basis.x.length())
		strengths.append(one[1])
	check(sizes[0] > sizes[1] and sizes[1] > sizes[2], "smaller the higher the tamer is (%s)" % [sizes])
	check(strengths[0] > strengths[1] and strengths[1] > strengths[2], "and fainter (%s)" % [strengths])
	walker.carried_to = Vector3(0.0, 2.0, 6.0)
	await steps(4)
	var high: Array = nearest(walker.drawn_position())
	check(high.is_empty() or flat(high).distance_to(Vector2(0.0, 6.0)) > 1.0, "gone high up")
	walker.carried_to = null
	walker.held = false
	await steps(60)


func it_is_long_under_the_bike() -> void:
	var walker: Tamer = screen().tamer()
	await press_key(KEY_B)
	await steps(60)
	check(walker.is_riding(), "the tamer rides")
	var lies: Transform3D = nearest(walker.drawn_position())[0]
	check(lies.basis.z.length() > 1.6 and lies.basis.z.length() > 2.0 * lies.basis.x.length(), "the patch is as long as the bike (%.2f by %.2f m)" % [lies.basis.x.length(), lies.basis.z.length()])
	var ahead: Vector3 = Basis(Vector3.UP, walker.drawn_yaw()) * Vector3.FORWARD
	check(absf(lies.basis.z.normalized().dot(ahead)) > 0.99, "along the way it goes")
	await press_key(KEY_B)
	await steps(60)


## Every body with bones and every mesh that goes anywhere has a patch under it, all of them in one draw.
func everyone_here_has_one(where: String) -> void:
	var world: Node = screen().get_node("World")
	var bodies: int = 0
	for found: Node in world.find_children("*", "Skeleton3D", true, false):
		var bones := found as Skeleton3D
		if not bones.is_visible_in_tree() or needs_none(bones) or not in_view(bones.global_position):
			continue
		bodies += 1
		check(has_patch(bones.global_position, bones), "%s: a patch under %s" % [where, world.get_path_to(bones)])
	check(bodies > 0, "%s: someone is there (%d)" % [where, bodies])
	# The world runs for a while: what is somewhere else now?
	var stood: Dictionary[int, Vector3] = {}
	for found: Node in world.find_children("*", "MeshInstance3D", true, false):
		var mesh := found as MeshInstance3D
		if mesh.is_visible_in_tree() and mesh.mesh != null and mesh.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and not needs_none(mesh):
			stood[mesh.get_instance_id()] = middle_of(mesh)
	await steps(150)
	var moved: int = 0
	for id: int in stood:
		if not is_instance_id_valid(id):
			continue
		var mesh := instance_from_id(id) as MeshInstance3D
		if not mesh.is_visible_in_tree() or middle_of(mesh).distance_to(stood[id]) < 0.08:
			continue
		if not in_view(mesh.global_position):
			continue
		moved += 1
		check(has_patch(middle_of(mesh), mesh), "%s: %s moves and has a patch" % [where, world.get_path_to(mesh)])
	check(patches().multimesh.visible_instance_count == patches().count and patches().count < SoftPatches.MOST,
			"%s: one draw holds all %d (%d meshes moved)" % [where, patches().count, moved])
	check(patches().cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "and throws no shadow itself")


## Before the camera and near enough for a patch to be drawn.
func in_view(at: Vector3) -> bool:
	var eye: Transform3D = screen().camera().global_transform
	return at.distance_to(eye.origin) < SoftPatches.FAR - SoftPatches.FAR_FADE and (at - eye.origin).dot(-eye.basis.z) > 0.0


func needs_none(node: Node) -> bool:
	var path: String = "/" + str(screen().get_node("World").get_path_to(node)) + "/"
	return WITHOUT.any(func(part: String) -> bool: return path.contains(part))


func middle_of(mesh: MeshInstance3D) -> Vector3:
	return mesh.global_transform * mesh.get_aabb().get_center()


## Whether a patch lies under `at`: one of SoftPatches', or the own one of the titan that `part` belongs to.
func has_patch(at: Vector3, part: Node) -> bool:
	var up: Node = part
	while up != null:
		if up is TitanFigure:
			return (up as TitanFigure).contact != null and (up as TitanFigure).contact.is_visible_in_tree()
		up = up.get_parent()
	return laid().any(func(one: Array) -> bool:
		var turned: Basis = (one[0] as Transform3D).basis
		return flat(one).distance_to(Vector2(at.x, at.z)) < NEAR + maxf(turned.x.length(), turned.z.length()) * 0.5)


func the_animals_have_theirs() -> void:
	var animals: HearthLife = screen().get_node("World/HearthLife") as HearthLife
	await stand(Vector3(0.0, 0.0, 3.0))
	await steps(10)
	for i: int in HearthLife.PIGEONS:
		var bird: Vector3 = animals.pigeon_pose(i).origin
		if bird.y < 0.1:
			check(flat(nearest(bird)).distance_to(Vector2(bird.x, bird.z)) < 0.05, "pigeon %d has its own" % i)
	# Up they go: no patch is left under a bird over the roofs.
	await stand(Vector3(animals.flock_at().x, 0.0, animals.flock_at().y + 1.0))
	await until(func() -> bool: return animals.pigeons_flying() and animals.pigeon_pose(0).origin.y > 2.0, "the pigeons fly off", 200)
	var over: Vector3 = animals.pigeon_pose(0).origin
	var under: Array = nearest(over)
	check(under.is_empty() or flat(under).distance_to(Vector2(over.x, over.z)) > 0.01 or float(under[1]) < 0.1, "and theirs fade away under them")
	await stand(Vector3(HearthLife.DEER[0][0].x, 0.3, HearthLife.DEER[0][0].y + 9.0))
	await steps(10)
	for i: int in HearthLife.DEER.size():
		check(flat(nearest(Vector3(animals.deer_at(i).x, 0.0, animals.deer_at(i).y))).distance_to(animals.deer_at(i)) < 0.05, "deer %d has its own" % i)


## Someone who comes later: a villain (a titan's own model) and a person made while the story runs.
func a_villain_and_a_visitor_get_one() -> void:
	await stand(Vector3(0.0, 0.0, 14.0))
	await steps(30)
	for id: String in ["hackeen_1", "juno"]:
		var figure: StoryFigure = story().make_figure(id, story().book.who(id))
		screen().get_node("World").add_child(figure)
		figure.stand_at(Vector2(1.5, 9.5))
		await steps(4)
		var one: Array = nearest(figure.global_position)
		check(flat(one).distance_to(Vector2(1.5, 9.5)) < 0.05, "%s has one as soon as they stand there" % id)
		figure.stand_at(Vector2(1.5, 8.0))
		await steps(2)
		check(flat(nearest(figure.global_position)).distance_to(Vector2(1.5, 8.0)) < 0.05, "it goes along")
		figure.visible = false
		await steps(2)
		check(flat(nearest(figure.global_position)).distance_to(Vector2(1.5, 8.0)) > 0.3, "and goes with them")
		figure.queue_free()
		await steps(2)


func the_staff_in_a_room_have_one() -> void:
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	doors.start_inside("shop", BuildingDoors.room_arrival("shop"), PI)
	await steps(20)
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	var keeper: Node3D = rooms.keeper_of("Shop")
	check(keeper != null and flat(nearest(keeper.global_position)).distance_to(Vector2(keeper.global_position.x, keeper.global_position.z)) < 0.05, "the shop's keeper has one")
	var feet: Vector3 = screen().tamer().drawn_position()
	check(flat(nearest(feet)).distance_to(Vector2(feet.x, feet.z)) < 0.06, "and the tamer in the shop")


## From rock to rock over nothing: no patch hangs in the air.
func the_wind_carries_it_off_the_ground() -> void:
	var winds: WindStones = travel().place.winds
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var flown: int = winds.flights
	await walk_to(PlaceMaps.world(SHELF, PlaceMaps.of(SHELF)["winds"][0][0]), "into the first ring", func() -> bool: return winds.flights > flown)
	await until(func() -> bool: return winds.flights > flown and float(winds.flight["time"]) > float(winds.flight["lasts"]) * 0.5, "the wind takes the tamer half way over", 300)
	var feet: Vector3 = screen().tamer().drawn_position()
	var one: Array = nearest(feet)
	check(not winds.flight.is_empty() and (one.is_empty() or flat(one).distance_to(Vector2(feet.x, feet.z)) > 0.6), "nothing hangs under the tamer over the gap")
	await until(func() -> bool: return winds.flight.is_empty(), "set down", 400)
	await steps(20)
	feet = screen().tamer().drawn_position()
	check(flat(nearest(feet)).distance_to(Vector2(feet.x, feet.z)) < 0.06, "it is back where the wind sets the tamer down")


func a_pushed_crystal_takes_it_along() -> void:
	var crystals: PushCrystals = travel().place.crystals
	crystals._stand(0, 1.5)
	await steps(3)
	var at: Vector3 = (crystals.things[0]["node"] as Node3D).global_position
	check(flat(nearest(at)).distance_to(Vector2(at.x, at.z)) < 0.05, "the crystal's goes where it is pushed")
