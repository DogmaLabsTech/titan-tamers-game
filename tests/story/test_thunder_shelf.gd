extends StarGateKit
## Thunder Shelf, the place behind the star gate on Windy Pass, played on a made-up finished save with the first two
## places done. Phase 1: Rowan's message and the goal lead to the ridge; the gate opens, leads to the rocks and home again
## onto its own floor. No rock can be left but by the wind; a wind stone wakes at a touch, saved, and its wind carries the
## tamer over, and back; Nim and Dash. Phase 2 (restarted on the third rock): what was woken is awake; the last stones bring
## the guardian, a big wild Stormzilla, and Nim's prize once. Phase 3: nothing replays; every spot of every rock can be
## walked to, no rim lets go; leaving in mid air is safe; the guardian can be met and caught; lost there, the tamer wakes
## in Galecrest.

const HOME: String = "galecrest"


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/thunder-shelf-save.json" % checkout
	match phase():
		1:
			await through_the_ridge()
			await the_first_winds()
			await the_people()
			await stand(PlaceMaps.world(SHELF, Vector2(-5.0, -17.4)))
			await router.go("menu")  # Leaving Story Mode saves the spot.
			next_phase()
		2:
			await open_again()
			await the_last_winds()
			next_phase()
		_:
			await open_again()
			await after_it()
			clear()
	finish()


func winds() -> WindStones:
	return travel().place.winds


func feet() -> Vector3:
	return screen().tamer().global_position - PlaceMaps.origin(travel().area)


func ring(index: int, end: int) -> Vector2:
	return PlaceMaps.of(SHELF)["winds"][index][end]


func isle() -> int:
	return PlaceIsles.isle_at(PlaceMaps.of(SHELF), Vector2(feet().x, feet().z))


func through_the_ridge() -> void:
	var data: Dictionary = finished_save(["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met",
			"cove_dry", "cove_prize", "beat_kite", "beat_tuck", "beat_breeze", "beat_gusty",
			"tip_move", "tip_bike", "tip_grass", "tip_catch", "tip_heal", "tip_shop", "tip_bag", "tip_after_game"])
	var by_it: Vector3 = StarGate.way_out(HOME) + Vector3(-1.6, 0.0, 5.6)
	data["place"] = {"area": HOME, "room": "", "x": by_it.x, "y": 0.05, "z": by_it.z, "yaw": 0.0}
	await open_again(data)
	check(travel().area == HOME, "on Windy Pass (%s)" % travel().area)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var said: String = await talk_through("Rowan's message")
	check(said.contains("Windy Pass"), "Rowan tells of the third gate (%s)" % said)
	await rest_of_talk("a first tip")
	await calm()
	check(title().contains("Windy Pass"), "and so does the goal (%s)" % title())
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOME)) + PlaceKit.problems(PlaceMaps.of(SHELF))
	check(problems.is_empty(), "both places' data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(SHELF), "fights on the rocks have their own look")
	check(gate().awake() == 5 and not gate().prompt.visible, "five crests awake")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.0), "to the gate")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == SHELF and not travel().travelling(), "the trip through the gate")
	check(travel().area == SHELF and PlaceMaps.contains(SHELF, screen().tamer().global_position), "it leads to Thunder Shelf")
	said = await talk_through("the arrival")
	check(said.contains("Thunder Shelf"), "which says its name (%s)" % said)
	await calm()
	check(title().contains("five wind stones"), "the next goal is the wind stones (%s)" % title())
	await walk_to(gate().global_position + Vector3(0.0, 0.0, 0.2), "home through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == HOME and not travel().travelling(), "the trip home")
	check(screen().tamer().global_position.distance_to(StarGate.way_out(HOME)) < 0.4, "home on the ridge gate's floor (%s)" % feet())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await nothing_replays("the way home")
	check(travel().area == HOME and gate().opened > 0.9, "not straight back in; the gate stands open behind them")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.8), "a step away")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "and in again", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == SHELF and not travel().travelling(), "the second trip")
	await nothing_replays("the second arrival")


## Walks into stone `index`'s ring and is carried over: awake, saved, counted, and down on the other side.
func ride(index: int) -> void:
	var lit: int = winds().count_lit()
	var flown: int = winds().flights
	await walk_to(PlaceMaps.world(SHELF, ring(index, 0)), "into ring %d" % index, func() -> bool: return winds().flights > flown)
	check(winds().count_lit() == lit + 1 and saved_flags().has("thunder-shelf_wind_%d" % index), "a touch wakes stone %d, saved" % index)
	check((winds().things[index]["words"] as Label3D).text == "%d of 5" % (lit + 1), "it counts")
	await until(func() -> bool: return winds().flights > flown, "the wind to come", 300)
	await land(index, 1)


## In the air now: up over the gap, held, then down at `end` of wind `index`, free again.
func land(index: int, end: int) -> void:
	check(screen().tamer().held, "the wind has the tamer")
	var high: float = 0.0
	for k: int in 400:
		high = maxf(high, feet().y)
		if winds().flight.is_empty():
			break
		await physics_frame
	check(high > 1.5, "it lifts them over the gap (%.1f m)" % high)
	await steps(4)
	var at := Vector2(feet().x, feet().z)
	check(at.distance_to(ring(index, end)) < 0.3 and absf(feet().y) < 0.2, "and sets them down on the far ring (%s)" % feet())
	check(not screen().tamer().held and screen().tamer().is_on_floor(), "standing, free to go")
	var flown: int = winds().flights
	await steps(60)
	check(winds().flights == flown, "and leaves them be")


func the_first_winds() -> void:
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	check(winds().things.size() == 5 and winds().count_lit() == 0, "five wind stones, all asleep")
	await stand(PlaceMaps.world(SHELF, Vector2(4.6, -4.4)))
	_stick(Vector2(0.45, -0.9).normalized())
	await steps(200)
	await _let_go()
	check(isle() == 0 and feet().y > -0.1, "the first rock's rim lets nobody off (%s)" % feet())
	await stand(PlaceMaps.start(SHELF))
	await ride(0)
	check(isle() == 1, "on the second rock")
	# And back, and over again: the wind blows both ways.
	for end: int in 2:
		await walk_to(PlaceMaps.world(SHELF, ring(0, 1 - end)).lerp(PlaceMaps.world(SHELF, PlaceMaps.of(SHELF)["isles"][1 - end]["at"]), 0.6), "off the ring")
		var flown: int = winds().flights
		await walk_to(PlaceMaps.world(SHELF, ring(0, 1 - end)), "into it again", func() -> bool: return winds().flights > flown)
		await until(func() -> bool: return winds().flights > flown, "the wind again", 60)
		await land(0, end)
	await walk_to(PlaceMaps.world(SHELF, Vector2(9.4, -14.0)), "over the second rock")
	await ride(1)
	check(isle() == 2, "on the third rock")
	await calm()


func the_people() -> void:
	await stand(PlaceMaps.start(SHELF))
	var said: String = await talk_to_person("nim")
	check(said.contains("I'm Nim"), "Nim says who they are (%s)" % said)
	said = await talk_to_person("nim")
	check(said.contains("five wind stones"), "then what to do (%s)" % said)
	await stand(PlaceMaps.world(SHELF, Vector2(-3.4, -18.9)))
	said = await trainer_spots("dash", SHELF, 2.0)
	check(said.contains("love thunder") and said.contains("fast as lightning"), "Dash has their own lines (%s)" % said)


func the_last_winds() -> void:
	check(travel().area == SHELF and feet().distance_to(Vector3(-5.0, 0.0, -17.4)) < 0.5, "a restart puts the tamer back on the third rock (%s, %s)" % [travel().area, feet()])
	await nothing_replays("a restart on the rocks")
	check(winds().count_lit() == 2 and winds().flights == 0, "the two woken stones are awake (%d)" % winds().count_lit())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var coins: int = party().coins
	var potions: int = party().item_count(GameItems.BIG_POTION)
	for i: int in [2, 3]:
		check(guardian("stormzilla").is_empty(), "no guardian yet")
		await ride(i)
		check(isle() == i + 1, "on rock %d" % (i + 2))
	await walk_to(PlaceMaps.world(SHELF, ring(4, 0)), "into the last ring", func() -> bool: return winds().all_lit())
	check(saved_flags().has("shelf_awake"), "all five are awake, saved")
	var said: String = await talk_through("the guardian comes")
	await calm()
	check(said.contains("Something BIG") and said.contains("Stormzilla"), "the last one brings the guardian (%s)" % said)
	check(not guardian("stormzilla").is_empty(), "it is there")
	check(party().coins == coins + 600 and party().item_count(GameItems.BIG_POTION) == potions + 3 and saved_flags().has("shelf_prize"), "the prize comes, saved")
	check(title().contains("mountain trail"), "then the goal is the next star gate (%s)" % title())
	await until(func() -> bool: return winds().flights > 2 and winds().flight.is_empty(), "the last wind", 500)
	check(isle() == 5, "and the wind takes them to the biggest rock (%s)" % feet())


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:shelf_awake")
	await nothing_replays("its hook again")
	check(party().coins == coins and winds().all_lit() and not guardian("stormzilla").is_empty(), "no second prize; the winds blow and the guardian is there")
	await every_rock()
	await out_of_the_air()
	await the_map(SHELF)
	await meet_the_guardian("stormzilla", 39)
	await lose_to_a_wild_one(SHELF)


## Every spot of every rock is walked to from where the wind (or the gate) sets the tamer down, and no rim lets go.
func every_rock() -> void:
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	winds().process_mode = Node.PROCESS_MODE_DISABLED
	gate().process_mode = Node.PROCESS_MODE_DISABLED
	story().process_mode = Node.PROCESS_MODE_DISABLED
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 180
	Engine.max_physics_steps_per_frame = 24
	var data: Dictionary = PlaceMaps.of(SHELF)
	var isles: Array = data["isles"]
	var landings: Array[Vector2] = [data["start"]]
	var spots: Array[Vector2] = []
	for i: int in 5:
		landings.append(ring(i, 1))
		spots.append(ring(i, 0))
		spots.append(ring(i, 1))
	spots.append_array(data["wild_path"])
	for g: Array in data["grass"]:
		spots.append(g[0])
	spots.append_array(data["homes"])
	for i: int in isles.size():
		var here: Array[Vector2] = spots.filter(func(at: Vector2) -> bool: return PlaceIsles.isle_at(data, at) == i)
		check(here.size() >= 3, "rock %d has its spots (%d)" % [i, here.size()])
		for spot: Vector2 in here:
			await stand(PlaceMaps.world(SHELF, landings[i]))
			await walk_to(PlaceMaps.world(SHELF, spot), "on rock %d to %s" % [i, spot])
		for k: int in 8:
			await stand(PlaceMaps.world(SHELF, isles[i]["at"]))
			_stick(Vector2.from_angle(TAU * k / 8.0))
			await steps(260)
			await _let_go()
			check(isle() == i and absf(feet().y) < 0.2, "rock %d's rim holds (%d: %s)" % [i, k, feet()])
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	Engine.max_physics_steps_per_frame = 8
	for part: Node in [life().wild, winds(), gate(), story()]:
		part.process_mode = Node.PROCESS_MODE_INHERIT


## Leaving Story Mode in mid air: the tamer comes back on a rock, never in the sky, and can walk.
func out_of_the_air() -> void:
	await stand(PlaceMaps.world(SHELF, Vector2(9.4, -15.4)))
	var flown: int = winds().flights
	await walk_to(PlaceMaps.world(SHELF, ring(1, 0)), "into a ring", func() -> bool: return winds().flights > flown)
	await until(func() -> bool: return winds().flights > flown, "the wind", 60)
	await steps(25)
	check(not winds().flight.is_empty() and feet().y > 0.8, "in the air (%s)" % feet())
	await open_again()
	check(travel().area == SHELF and isle() >= 0 and absf(feet().y) < 0.2, "back on a rock (%s %s)" % [travel().area, feet()])
	check(not screen().tamer().held and screen().tamer().carried_to == null, "free to go")
	travel().place.wild.process_mode = Node.PROCESS_MODE_INHERIT
