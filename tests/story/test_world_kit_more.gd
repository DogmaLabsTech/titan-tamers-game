extends PlacesKit
## More of the world kit (docs/world-kit.md), on the made-up place "zorblax"
## (WorldKitDemo): an edge model is laid along the hedge lines and blocks as the hedge did, an edge
## of "none" draws nothing and still blocks, a clock landmark's hands tell the day's time and a
## landmark with "spin" turns, an own prop's "Glow" windows light up at night, the signposts read
## their miles from GamePlaces' one table (and a place's own words), and the day's morning mist stays
## Hearthfield's unless a place's light asks for it. Made-up saves only.

const ID: String = WorldKitDemo.ID
## A copy of the made-up place with no edge drawn.
const BARE: String = "zorbare"


func run() -> void:
	var watch: ErrorWatch = ErrorWatch.start()
	await visit_the_kit()
	no_error_lines(watch)


func visit_the_kit() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/world-kit-more-save.json" % checkout
	write(SAVE)
	PlaceMaps.add_test_place(ID, WorldKitDemo.data())
	var bare: Dictionary = WorldKitDemo.data()
	bare["edge"] = "none"
	PlaceMaps.add_test_place(BARE, bare)
	edge_problems()
	miles_table()
	await router.go("story")
	await settle()
	await steps(4)
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	travel().go_now(ID)
	await steps(3)
	check(travel().area == ID and travel().place != null, "the made-up place is built (%s)" % travel().area)
	if travel().place != null:
		await edge_is_the_wall_model()
		await landmarks_move(day)
		own_windows_glow(day)
		signpost_words()
		travel().go_now(BARE)
		await steps(3)
		await edge_of_none()
		mist_stays_home(day)
		travel().go_now("shellport")
		await steps(3)
		signpost_miles()
	travel().go_now(GamePlaces.HEARTHFIELD)
	await steps(2)
	PlaceMaps.remove_test_place(ID)
	PlaceMaps.remove_test_place(BARE)
	clear()


func spot(at: Vector2) -> Vector3:
	return PlaceMaps.world(travel().area, at)


## True when the tamer, pushed from `from` towards `to`, gets within half a metre of it.
func push(from: Vector2, to: Vector2) -> bool:
	tamer().place_at(spot(from))
	await steps(2)
	var target: Vector3 = spot(to)
	for k: int in 240:
		var at: Vector3 = tamer().global_position
		var gap := Vector2(target.x - at.x, target.z - at.z)
		if gap.length() < 0.5:
			break
		tamer().held = true
		tamer().held_push = gap.normalized()
		await physics_frame
	tamer().held = false
	tamer().held_push = Vector2.ZERO
	var end: Vector3 = tamer().global_position
	return Vector2(target.x - end.x, target.z - end.z).length() < 0.5


## The town's east edge stops the tamer walking out of it.
func edge_blocks(what: String) -> void:
	check(not await push(Vector2(14.0, 3.0), Vector2(18.0, 3.0)), "%s: the edge blocks the tamer" % what)
	check(PlaceMaps.contains(travel().area, tamer().global_position), "%s: the tamer stays in the place" % what)


func edge_problems() -> void:
	check(" ".join(PlaceKit.problems({"edge": "brick"})).contains("no edge called 'brick'"), "an unknown edge is named")
	check(" ".join(PlaceKit.problems({"edge": {"step": 2.0}})).contains("edge: needs 'model'"), "an edge model needs its model")
	check(" ".join(PlaceKit.problems({"edge": {"model": "res://zorblax/none.glb"}})).contains("no model at"), "a missing edge model is named")
	check(" ".join(PlaceKit.problems({"edge": {"model": WorldKitDemo.WALL, "hight": 1.0}})).contains("edge: unknown key 'hight'"), "a typo in the edge is named")
	for kind: String in ["hedge", "rock", "none"]:
		check(PlaceKit.problems({"edge": kind}).is_empty(), "edge '%s' is known" % kind)
	check(PlaceKit.edge_kind({"edge": {"step": 2.0}}) == "hedge", "an edge model without its model is built as a hedge, not a broken place")


func edge_is_the_wall_model() -> void:
	var place: PlaceArea = travel().place
	var walls: ModelRows = place.get_node_or_null("Edges/Walls") as ModelRows
	check(walls != null, "the wall model is drawn along the edges")
	if walls == null:
		return
	var hedges: Array[Array] = PlaceMaps.hedges()
	var expected: int = 0
	for hedge: Array in hedges:
		var size: Vector3 = hedge[1]
		expected += maxi(roundi(maxf(size.x, size.z) / 2.0), 1)
	var row: MultiMeshInstance3D = walls.get_child(0) as MultiMeshInstance3D
	check(row.multimesh.instance_count == expected, "one wall every 2 m along every line (%d, want %d)" % [row.multimesh.instance_count, expected])
	# The headless renderer keeps no MultiMesh transforms: the copies are checked as PlaceKit lays them.
	var east: Array = hedges[2]
	var copies: Array[Array] = PlaceKit.edge_copies(place.data["edge"], east[0], east[1])
	var first: Transform3D = copies[0][1]
	var tall: float = PlaceKit.model_box(WorldKitDemo.WALL).size.y * first.basis.get_scale().y
	check(is_equal_approx(snappedf(tall, 0.001), WorldKitDemo.WALL_HEIGHT), "each wall stands its height (%.3f m)" % tall)
	check(first.basis.x.normalized().is_equal_approx(Vector3.BACK) or first.basis.x.normalized().is_equal_approx(Vector3.FORWARD), "a wall's length runs along its line (%s)" % first.basis.x)
	var length: float = (east[1] as Vector3).z
	check(is_equal_approx(first.origin.z, (east[0] as Vector3).z - length / 2.0 + length / copies.size() / 2.0) and first.origin.y == 0.0, "the walls fill the line from end to end, on the ground (%s)" % first.origin)
	var hedge_meshes: int = 0
	for body: Node in place.get_node("Edges").get_children():
		if body is StaticBody3D and body.get_node_or_null("Mesh") != null:
			hedge_meshes += 1
	check(hedge_meshes == 0, "no hedge is drawn under the walls")
	await edge_blocks("wall model")


func edge_of_none() -> void:
	var edges: Node = travel().place.get_node("Edges")
	var bodies: int = 0
	var drawn: int = 0
	for child: Node in edges.get_children():
		if child is StaticBody3D:
			bodies += 1
			if child.get_node_or_null("Mesh") != null:
				drawn += 1
		else:
			drawn += 1
	check(bodies == PlaceMaps.hedges().size() and drawn == 0, "edge 'none': every line's box, nothing drawn (%d boxes, %d drawn)" % [bodies, drawn])
	await edge_blocks("edge none")


func landmarks_move(day: DayCycle) -> void:
	var place: PlaceArea = travel().place
	var motion: LandmarkMotion = place.motion
	check(motion != null and motion.spins.size() == 1 and motion.clocks.size() == 1, "one landmark turns and one is a clock")
	if motion == null or motion.spins.is_empty() or motion.clocks.is_empty():
		return
	var model: Node3D = motion.spins[0][0] as Node3D
	var holder: Node3D = model.get_parent() as Node3D
	var before: float = model.rotation.y
	motion._process(0.5)
	var turned: float = angle_difference(before, model.rotation.y)
	check(is_equal_approx(snappedf(turned, 0.0001), snappedf(deg_to_rad(WorldKitDemo.SPIN * 0.5), 0.0001)), "the spinning landmark turns its spin's degrees a second (%.3f rad in 0.5 s)" % turned)
	check(holder.rotation.y == 0.0, "about its own pivot, its holder still")
	var clock: Node3D = place.landmarks.get_child(1).get_node("Model") as Node3D
	var hour: Node3D = clock.find_child("HourHand0", true, false) as Node3D
	var minute: Node3D = clock.find_child("MinuteHand0", true, false) as Node3D
	day.time = 0.25
	day.apply()
	await wait_frames(2)
	check(motion.clocks[0].shown_minute() == 360, "the clock follows the day's time (shows minute %d at 6:00)" % motion.clocks[0].shown_minute())
	check(hour.basis.is_equal_approx(Basis(Vector3.BACK, -PI)), "at six the hour hand points down (%s)" % hour.basis)
	check(minute.basis.is_equal_approx(Basis.IDENTITY), "and the minute hand up (%s)" % minute.basis)
	day.time = 0.5 + 15.0 / 1440.0
	day.apply()
	await wait_frames(2)
	check(motion.clocks[0].shown_minute() == 735, "at 12:15 it shows minute 735 (%d)" % motion.clocks[0].shown_minute())
	check(minute.basis.is_equal_approx(Basis(Vector3.BACK, -PI / 2.0)), "the minute hand points at three (%s)" % minute.basis)
	var face := Node3D.new()
	var hand := Node3D.new()
	hand.name = "HourHand0"
	hand.basis = Basis.from_scale(Vector3(0.9, 0.9, 0.9))
	face.add_child(hand)
	var hands: ClockHands = ClockHands.of(face)
	hands.show_time(0.25)
	check(hand.basis.is_equal_approx(Basis(Vector3.BACK, -PI) * Basis.from_scale(Vector3(0.9, 0.9, 0.9))), "a hand keeps its own size as it turns (%s)" % hand.basis)
	face.free()
	# A hand under a node turned a quarter round y still turns about its face's normal (face 1: +x).
	var tower := Node3D.new()
	var quarter := Node3D.new()
	quarter.rotation.y = PI / 2.0
	tower.add_child(quarter)
	var nested := Node3D.new()
	nested.name = "MinuteHand1"
	quarter.add_child(nested)
	var tower_hands: ClockHands = ClockHands.of(tower)
	tower_hands.show_time(15.0 / 1440.0)
	var axis_in_tower: Vector3 = (quarter.basis * nested.basis * Vector3.UP).normalized()
	check(axis_in_tower.is_equal_approx(Vector3.FORWARD) or axis_in_tower.is_equal_approx(Vector3.BACK), "a nested hand points at three in its face's plane (%s)" % axis_in_tower)
	check(is_zero_approx(axis_in_tower.x), "it stays flat on its face (%s)" % axis_in_tower)
	tower.free()


func own_windows_glow(day: DayCycle) -> void:
	var rows: ModelRows = travel().place.own_props
	var glows: Array[BaseMaterial3D] = rows.glow_materials() if rows != null else []
	check(not glows.is_empty(), "the own prop's \"Glow\" windows are kept (not toon-shaded)")
	if glows.is_empty():
		return
	day.time = 0.0
	day.apply()
	check(is_equal_approx(glows[0].emission_energy_multiplier, DayCycle.NIGHT_GLOW), "they glow at night (%.2f)" % glows[0].emission_energy_multiplier)
	day.time = 0.5
	day.apply()
	check(is_equal_approx(glows[0].emission_energy_multiplier, DayCycle.DAY_GLOW), "and are dim at noon (%.2f)" % glows[0].emission_energy_multiplier)
	day.time = 0.0
	day.apply()
	day.watch_place(null)
	check(is_equal_approx(glows[0].emission_energy_multiplier, DayCycle.DAY_GLOW), "leaving the place at night leaves its windows dim (%.2f)" % glows[0].emission_energy_multiplier)
	day.watch_place(travel().place.get_node("Props") as PropRows, travel().place)
	day.time = 0.5
	day.apply()
	var plain := ModelRows.new()
	plain.copies = [[WorldKitDemo.WALL, Transform3D.IDENTITY, Color.WHITE]]
	root.add_child(plain)
	check(plain.glow_materials().is_empty(), "a model without \"Glow\" has none to light")
	plain.free()


## The miles between the places, the same both ways.
func miles_table() -> void:
	var want: Array[Array] = [[GamePlaces.HEARTHFIELD, "shellport", 4], [GamePlaces.HEARTHFIELD, GamePlaces.FERNWICK, 20],
		["shellport", "starfall-summit", 8], ["cinder-hollow", "galecrest", 10], ["galecrest", GamePlaces.FERNWICK, 5],
		["starfall-summit", "galecrest", 26], ["starfall-summit", GamePlaces.FERNWICK, 30]]
	for row: Array in want:
		check(GamePlaces.miles(row[0], row[1]) == row[2], "%s to %s is about %d miles (%d)" % [row[0], row[1], row[2], GamePlaces.miles(row[0], row[1])])
	for a: String in GamePlaces.ORDER:
		for b: String in GamePlaces.ORDER:
			if a != b:
				check(GamePlaces.miles(a, b) == GamePlaces.miles(b, a) and GamePlaces.miles(a, b) > 0, "%s and %s are as far either way" % [a, b])
	check(GamePlaces.miles_words("cinder-hollow", "galecrest") == "Galecrest, about 10 miles", "the words say the name and the miles (%s)" % GamePlaces.miles_words("cinder-hollow", "galecrest"))
	check(GamePlaces.miles_words(ID, "galecrest") == "Galecrest", "a place the table does not know shows the name alone")


## The made-up place's own words stand on its signpost and in its travel panel.
func signpost_words() -> void:
	var label: Label3D = travel().place.get_node("SignWords") as Label3D
	check(label != null and label.billboard == BaseMaterial3D.BILLBOARD_ENABLED and label.line_spacing > 0.0, "the signpost's lines face the camera, apart from each other")
	check(label.text == "Signpost\n" + WorldKitDemo.SIGN_WORDS[0], "the signpost shows the place's own words (%s)" % label.text.c_escape())
	travel().open_panel()
	check(travel().road_lines()[0] == WorldKitDemo.SIGN_WORDS[0] and travel().road.text.begins_with(WorldKitDemo.SIGN_WORDS[0]), "and its panel too (%s)" % travel().road.text.c_escape())
	travel().close_panel()
	check(" ".join(PlaceKit.problems({"signpost": {"words": [3]}})).contains("signpost: words"), "words that are not words are named")
	check(" ".join(PlaceKit.problems({"signpost": {"word": ["zorb"]}})).contains("signpost: unknown key 'word'"), "a typo in the signpost is named")
	check(" ".join(PlaceKit.problems({"signpost": {"words": ["zorb", "quix", "blub"]}})).contains("at most 2 lines"), "too many lines for the panel are named")


## Shellport's panel: every other open place with its miles from there, closed ones without, and
## Fernwick's line; Hearthfield's panel reads the same table from its end.
func signpost_miles() -> void:
	var badges: Array[String] = life().party.badges.duplicate()
	life().party.badges.assign(["first"])
	travel().open_panel()
	var home: Button = travel().choices.get_node("Hearthfield") as Button
	var hollow: Button = travel().choices.get_node("CinderHollow") as Button
	check(home.text == "Hearthfield, about 4 miles", "an open place shows its miles (%s)" % home.text)
	check(hollow.text == "Cinder Hollow (closed)", "a closed one shows no miles (%s)" % hollow.text)
	check(travel().road.text == "Fernwick, about 24 miles", "and the road's far end, Fernwick, with its miles (%s)" % travel().road.text)
	var area := Rect2(Vector2.ZERO, screen().size)
	check(area.encloses(travel().panel.get_global_rect()), "the panel fits on the screen (%s)" % travel().panel.get_global_rect())
	travel().close_panel()
	life().party.badges.assign(badges)
	travel().open_panel()
	check((travel().choices.get_node("Galecrest") as Button).text == "Galecrest, about 18 miles", "with every badge Galecrest shows its miles too")
	travel().close_panel()


## At the morning's thickest mist: a place without fog keys keeps the plain haze, one whose light has
## "mist" 1 takes all of the day's, and Hearthfield keeps its own.
func mist_stays_home(day: DayCycle) -> void:
	var env: Environment = (screen().get_node("World/WorldEnvironment") as WorldEnvironment).environment
	var misty: float = 0.0
	for k: int in 100:
		if float(DayCycle.values_at(k / 100.0).mist) > float(DayCycle.values_at(misty).mist):
			misty = k / 100.0
	var day_mist: float = DayCycle.values_at(misty).mist
	check(day_mist > 1.5, "the day has its morning mist (%.2f at %.2f)" % [day_mist, misty])
	day.time = misty
	day.set_mood({}, {})
	check(is_equal_approx(env.fog_density, DayCycle.haze_of(1.0).x) and is_equal_approx(env.fog_depth_begin, DayCycle.haze_of(1.0).y), "a place without fog keys has the plain haze in the morning (%.3f)" % env.fog_density)
	day.set_mood({}, {"mist": 1.0})
	check(is_equal_approx(env.fog_density, DayCycle.haze_of(day_mist).x), "one whose light has mist 1 takes the day's mist (%.3f)" % env.fog_density)
	day.set_mood({}, {"mist": 0.5})
	check(is_equal_approx(env.fog_density, DayCycle.haze_of(lerpf(1.0, day_mist, 0.5)).x), "mist 0.5 takes half of it (%.3f)" % env.fog_density)
	day.watch_place(null)
	day.set_mood({}, {})
	check(is_equal_approx(env.fog_density, DayCycle.haze_of(day_mist).x), "Hearthfield keeps its morning mist (%.3f)" % env.fog_density)
	day.watch_place(travel().place.get_node("Props") as PropRows, travel().place)
	day.set_mood({}, {})
	day.time = 0.5
	day.apply()
