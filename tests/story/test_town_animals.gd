extends PlacesKit
## The four towns' small animals, on a version 1 save with nothing about them. The tamer walks up
## to the gulls. The other animals' short runs and hops are stepped by hand, as in test_hearth_life.

var day: DayCycle
var animals: TownAnimals


func visit_or_walk() -> void:
	var plain := PlaceArea.new()
	plain.id = "shellport"
	check(TownAnimals.make(plain) == null, "no animals without the town's props")
	plain.free()
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	file = "user://tests/town-animals/save.json"
	write(SAVE)
	await router.go("story")
	await settle()
	day = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	check(life().party.coins == 900 and travel().place == null, "the old save opens in Hearthfield")
	check(screen().find_child("TownAnimals", true, false) == null, "Hearthfield keeps its own animals")
	await travel_by_panel("shellport", _by_key.bind(KEY_ENTER))
	await visit("shellport", ["Gulls", "Crabs"], [])
	await walk_to_gulls()
	scatters()
	await visit("cinder-hollow", ["Lizard"], ["Moths"])
	scatters()
	await visit("galecrest", ["HillBirds", "Leaves"], ["Leaves"])
	scatters()
	await visit("starfall-summit", ["Bees", "Hare"], ["Hare"])
	scatters()
	travel().go_now(GamePlaces.HEARTHFIELD)
	await wait_frames(3)
	check(not is_instance_valid(animals), "the last town takes its animals away")
	clear()


func visit(id: String, by_day: Array, by_night: Array) -> void:
	if travel().area != id:
		travel().go_now(id)
	await wait_frames(3)
	animals = travel().place.get_node("TownAnimals") as TownAnimals
	check(animals.find_children("*", "CollisionObject3D", true, false).is_empty(), "%s: no animal blocks or meets the tamer" % id)
	check(animals.get_child_count() == 2, "%s: just two rows" % id)
	await shows(0.5, by_day)
	await shows(0.92, by_night)
	Weather.force(Weather.kind_of(id))
	await shows(0.5, by_night if id != "cinder-hollow" else [])
	await shows(0.92, by_night if id != "cinder-hollow" else [])
	Weather.force("")
	await shows(0.5, by_day)


func shows(hour: float, wanted: Array) -> void:
	day.time = hour
	day.apply()
	await wait_frames(2)
	var seen: Array = []
	var faces: int = 0
	for child: Node in animals.get_children():
		var row := child as MultiMeshInstance3D
		var mesh := row.multimesh.mesh as ArrayMesh
		check(row.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "%s casts no shadow" % row.name)
		check(mesh.get_surface_count() == 1, "%s is one draw" % row.name)
		if row.is_visible_in_tree():
			seen.append(str(row.name))
			var copies: int = row.multimesh.instance_count
			faces += int(mesh.get_faces().size() / 3.0) * copies
			if row == animals._feet:
				faces += 8 * copies  # SoftPatches' divided square.
			if row == animals._leaves:
				var leaf: Transform3D = animals.leaf_pose(1)
				animals._process(0.2)
				check(leaf.origin.distance_to(animals.leaf_pose(1).origin) > 0.1, "the wind carries the leaves")
			if row == animals._insects:
				var insect: Transform3D = animals.insect_pose(0)
				animals._process(0.2)
				check(insect.origin.distance_to(animals.insect_pose(0).origin) > 0.1, "%s circle" % row.name)
	seen.sort()
	wanted.sort()
	check(seen == wanted, "%s at %.2f in %s: %s (wanted %s)" % [travel().area, hour, day.weather.kind, seen, wanted])
	check(faces <= 2000, "%s: %d triangles at most" % [travel().area, faces])


func walk_to_gulls() -> void:
	tamer().place_at(PlaceMaps.world("shellport", Vector2(-10.1, 10.1)))
	await steps(4)
	check(animals._flight == 0.0, "both gulls stand on the posts")
	Input.action_press(StoryControls.LEFT)
	await until(func() -> bool: return animals._flight > 0.0, "the gulls leave as the tamer walks up", 90)
	Input.action_release(StoryControls.LEFT)
	check(tamer().global_position.x < PlaceMaps.origin("shellport").x - 10.5, "the tamer moved")
	await shows(0.5, ["Crabs", "Gulls"])
	check(animals._gulls.multimesh.mesh == animals._glide, "the wings are spread in flight")
	for i: int in 60:
		animals._process(1.0 / 30.0)
	check(animals._flight == TownAnimals.FLIGHT and animals._gulls.multimesh.mesh == animals._rest, "the gulls settle with folded wings")


func scatters() -> void:
	var home: Vector3 = animals._homes[0]
	var other: Vector3 = animals._ends[0]
	var way: Vector3 = (other - home).normalized()
	tamer().place_at(animals.position + home - way)
	var high: float = 0.0
	for i: int in 30:
		animals._process(1.0 / 30.0)
		var pose: Transform3D = animals._poses[0]
		high = maxf(high, pose.origin.y - home.y)
		if travel().area == "shellport" and i == 8:
			check(absf(pose.basis.x.dot(way)) < 0.1, "a crab scuttles sideways")
	check(animals._poses[0].origin.distance_to(other) < 0.02, "%s moves away" % animals._feet.name)
	if travel().area in ["galecrest", "starfall-summit"]:
		check(high > 0.2, "%s hops" % animals._feet.name)
	tamer().place_at(PlaceMaps.start(travel().area))
	for i: int in 36:
		animals._process(1.0 / 30.0)
	check(animals._poses[0].origin.distance_to(home) < 0.02, "%s comes back" % animals._feet.name)
