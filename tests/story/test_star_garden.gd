extends StarGateKit
## The Star Garden, the last place behind a star gate, played on a made-up finished save. Phase 1: with one guardian still
## asleep the gate on the summit is shut, its crests count the guardians, and it says so; with all four, Rowan's message
## and the goal lead there; it opens, leads to the garden and home again. No island can be left; the falling star flies to
## the next one when the tamer comes up to it, saved, and lays a road they can walk on, and not walk off; Twyla and Orin.
## Phase 2 (restarted on the third island): the roads lie where they lay; the last star lights the sky and brings the
## guardian, a big wild Crownadon, and Twyla's prize once. Phase 3: nothing replays; every spot of every island can be
## walked to over the roads, no rim lets go; the guardian can be met and caught; lost there, the tamer wakes on the summit.

const HOME: String = "starfall-summit"
const BEFORE: Array[String] = ["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met", "cove_dry",
	"cove_prize", "shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "deep_told", "deep_found", "garnet_met", "beat_comet", "beat_nova", "beat_vega",
	"tip_move", "tip_bike", "tip_grass", "tip_catch", "tip_heal", "tip_shop", "tip_bag", "tip_after_game"]


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/star-garden-save.json" % checkout
	match phase():
		1:
			await one_guardian_short()
			await through_the_last_gate()
			await the_first_stars()
			await the_people()
			await stand(PlaceMaps.world(GARDEN, Vector2(2.6, -21.6)))
			await router.go("menu")  # Leaving Story Mode saves the spot.
			next_phase()
		2:
			await open_again()
			await the_last_stars()
			next_phase()
		_:
			await open_again()
			await after_it()
			clear()
	finish()


func stars() -> StarTrail:
	return travel().place.stars


func feet() -> Vector3:
	return screen().tamer().global_position - PlaceMaps.origin(travel().area)


func star_at(index: int) -> Vector2:
	return PlaceMaps.of(GARDEN)["stars"][index]


func isle() -> int:
	return PlaceIsles.isle_at(PlaceMaps.of(GARDEN), Vector2(feet().x, feet().z))


func by_the_gate(more: Array) -> void:
	var data: Dictionary = finished_save(BEFORE + more)
	var by_it: Vector3 = StarGate.way_out(HOME) + Vector3(0.4, 0.0, 0.2)
	data["place"] = {"area": HOME, "room": "", "x": by_it.x, "y": 0.05, "z": by_it.z, "yaw": 0.0}
	await open_again(data)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED


func one_guardian_short() -> void:
	await by_the_gate([])
	await calm()
	await steps(20)
	check(travel().area == HOME and gate() != null and gate().to == GARDEN and gate().is_last(), "the last gate stands on the summit")
	check(gate().awake() == 4 and is_zero_approx(gate().opened), "three guardians and the ending: four crests, and shut (%d)" % gate().awake())
	check(not GamePlaces.is_open(GARDEN, party().badges, party().flags) and GamePlaces.why_closed(GARDEN, party().badges, party().flags) == GamePlaces.LAST_GATE_SHUT, "closed, in words")
	check(gate().prompt.visible, "Look shows by it")
	await press_key(KEY_ENTER)
	var said: String = await talk_through("looking at the last gate")
	check(said.contains("4 crests are awake") and said.contains("four guardians"), "it says what it waits for (%s)" % said)
	for crests: int in 6:
		for words: String in StarGate.last_shut_words(crests):
			check(words.length() <= StoryBook.MAX_LINE, "it fits the box: %s" % words)
	check(not travel().go_through(GARDEN), "no trip can be asked for")


func through_the_last_gate() -> void:
	await by_the_gate(["deep_calm", "deep_prize"])
	var said: String = await talk_through("Rowan's message")
	check(said.contains("LAST star gate"), "Rowan tells of the last gate (%s)" % said)
	await rest_of_talk("a first tip")
	await calm()
	check(title().contains("last star gate"), "and so does the goal (%s)" % title())
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOME)) + PlaceKit.problems(PlaceMaps.of(GARDEN))
	check(problems.is_empty(), "both places' data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(GARDEN), "fights in the garden have their own look")
	await steps(20)
	check(gate().awake() == 5 and not gate().prompt.visible, "five crests awake")
	await until(func() -> bool: return gate().opened >= 1.0, "the door to sink", 300)
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == GARDEN and not travel().travelling(), "the trip through the gate")
	check(travel().area == GARDEN and PlaceMaps.contains(GARDEN, screen().tamer().global_position), "it leads to the Star Garden")
	said = await talk_through("the arrival")
	check(said.contains("Star Garden"), "which says its name (%s)" % said)
	await calm()
	check(title().contains("falling star"), "the next goal is the star (%s)" % title())
	await walk_to(gate().global_position + Vector3(0.0, 0.0, 0.2), "home through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == HOME and not travel().travelling(), "the trip home")
	check(screen().tamer().global_position.distance_to(StarGate.way_out(HOME)) < 0.4, "home on the last gate's floor (%s)" % feet())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await nothing_replays("the way home")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.8), "a step away")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "and in again", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == GARDEN and not travel().travelling(), "the second trip")
	await nothing_replays("the second arrival")


## Walks up to the star on isle `index`: it flies on, saved and counted, and its road lies open once it has landed.
func meet_star(index: int) -> void:
	check(stars().waits_on() == index, "the star waits on isle %d" % index)
	await walk_to(PlaceMaps.world(GARDEN, star_at(index)), "to star %d" % index, func() -> bool: return stars().count_lit() == index + 1)
	check(stars().count_lit() == index + 1 and saved_flags().has("star-garden_star_%d" % index), "coming up to it sends it on, saved")
	check((stars().things[index]["words"] as Label3D).text == "%d of 6" % (index + 1), "it counts")
	check(stars().is_flying(), "it flies")


func over_the_road(index: int) -> void:
	await until(func() -> bool: return not stars().is_flying(), "the star to land", 300)
	await steps(2)
	var ends: Array[Vector2] = PlaceIsles.road(PlaceMaps.of(GARDEN)["isles"], index)
	var on: Vector2 = (ends[1] - ends[0]).normalized()
	await walk_to(PlaceMaps.world(GARDEN, ends[0] - on * 1.2), "to road %d" % index)
	await walk_to(PlaceMaps.world(GARDEN, (ends[0] + ends[1]) / 2.0), "onto it")
	check(isle() == -1 and absf(feet().y) < 0.2 and PlaceMaps.contains(GARDEN, screen().tamer().global_position), "out between the isles, on starlight (%s)" % feet())
	# Its sides hold.
	for side: float in [-1.0, 1.0]:
		_stick(Vector2(-on.y, on.x) * side)
		await steps(60)
		await _let_go()
		check(PlaceIsles.on_road(PlaceMaps.of(GARDEN), Vector2(feet().x, feet().z)), "nobody walks off road %d (%s)" % [index, feet()])
	await walk_to(PlaceMaps.world(GARDEN, ends[1] + on * 1.2), "over it")
	check(isle() == index + 1, "on isle %d" % (index + 1))


func the_first_stars() -> void:
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	check(stars().things.size() == 6 and stars().count_lit() == 0 and stars().star.visible, "one falling star, six places it goes")
	check(is_zero_approx(travel().place.cosmos.awake), "the dragon in the sky is faint")
	var ends: Array[Vector2] = PlaceIsles.road(PlaceMaps.of(GARDEN)["isles"], 0)
	await stand(PlaceMaps.world(GARDEN, ends[0].lerp(PlaceMaps.of(GARDEN)["isles"][0]["at"], 0.35)))
	_stick((ends[1] - ends[0]).normalized())
	await steps(150)
	await _let_go()
	check(isle() == 0, "no road yet: the first isle's rim lets nobody off (%s)" % feet())
	await stand(PlaceMaps.start(GARDEN))
	for i: int in 2:
		await meet_star(i)
		await over_the_road(i)
	await calm()


func the_people() -> void:
	await stand(PlaceMaps.start(GARDEN))
	var said: String = await talk_to_person("twyla")
	check(said.contains("I'm Twyla"), "Twyla says who they are (%s)" % said)
	said = await talk_to_person("twyla")
	check(said.contains("road of light"), "then what to do (%s)" % said)
	await stand(PlaceMaps.world(GARDEN, Vector2(-9.4, -14.6)))
	said = await trainer_spots("orin", GARDEN, 1.0)
	check(said.contains("bright you shine") and said.contains("brighter than all"), "Orin has their own lines (%s)" % said)


func the_last_stars() -> void:
	check(travel().area == GARDEN and feet().distance_to(Vector3(2.6, 0.0, -21.6)) < 0.5, "a restart puts the tamer back on the third isle (%s, %s)" % [travel().area, feet()])
	await nothing_replays("a restart in the garden")
	check(stars().count_lit() == 2 and stars().waits_on() == 2 and not stars().is_flying(), "the star waits where it waited (%d)" % stars().count_lit())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var coins: int = party().coins
	var potions: int = party().item_count(GameItems.BIG_POTION)
	for i: int in [2, 3, 4]:
		check(guardian("crownadon").is_empty(), "no guardian yet")
		await meet_star(i)
		await over_the_road(i)
	await walk_to(PlaceMaps.world(GARDEN, star_at(5)), "to the last star", func() -> bool: return stars().all_lit())
	check(saved_flags().has("garden_lit"), "the last one goes home, saved")
	var said: String = await talk_through("the guardian comes")
	await calm()
	check(said.contains("something BIG") and said.contains("Crownadon"), "and brings the guardian (%s)" % said)
	check(not guardian("crownadon").is_empty(), "it is there")
	check(party().coins == coins + 1000 and party().item_count(GameItems.BIG_POTION) == potions + 5 and saved_flags().has("garden_prize"), "the prize comes, saved")
	check(title() == "Finish your Titan-dex!", "then the goal is the Titan-dex again (%s)" % title())
	await until(func() -> bool: return travel().place.cosmos.awake >= 1.0, "the dragon in the sky", 400)
	check(not stars().star.visible, "the star is up there now")


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:garden_lit")
	await nothing_replays("its hook again")
	check(party().coins == coins and stars().all_lit() and not guardian("crownadon").is_empty(), "no second prize; the roads lie and the guardian is there")
	check(is_equal_approx(travel().place.cosmos.awake, 1.0), "the dragon shines from the start")
	await every_isle()
	await the_map(GARDEN)
	await meet_the_guardian("crownadon", 45)
	await lose_to_a_wild_one(GARDEN)


## From the gate over all five roads, every spot of each isle on the way; then its rim on eight sides, away from the roads.
func every_isle() -> void:
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	story().process_mode = Node.PROCESS_MODE_DISABLED
	gate().process_mode = Node.PROCESS_MODE_DISABLED
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 180
	Engine.max_physics_steps_per_frame = 24
	var data: Dictionary = PlaceMaps.of(GARDEN)
	var isles: Array = data["isles"]
	var spots: Array[Vector2] = []
	spots.assign(data["stars"])
	spots.append_array(data["wild_path"].slice(1))
	for g: Array in data["grass"]:
		spots.append(g[0])
	spots.append_array(data["homes"])
	await stand(PlaceMaps.start(GARDEN))
	for i: int in isles.size():
		if i > 0:
			var ends: Array[Vector2] = PlaceIsles.road(isles, i - 1)
			var on: Vector2 = (ends[1] - ends[0]).normalized()
			await stand(PlaceMaps.world(GARDEN, ends[0] - on * 1.2))
			await walk_to(PlaceMaps.world(GARDEN, ends[1] + on * 1.0), "over road %d" % (i - 1))
		var from: Vector3 = screen().tamer().global_position
		for spot: Vector2 in spots.filter(func(at: Vector2) -> bool: return PlaceIsles.isle_at(data, at) == i):
			await stand(from)
			await walk_to(PlaceMaps.world(GARDEN, spot), "on isle %d to %s" % [i, spot])
		for k: int in 8:
			await stand(PlaceMaps.world(GARDEN, isles[i]["at"]) if i > 0 else PlaceMaps.start(GARDEN))
			_stick(Vector2.from_angle(TAU * k / 8.0))
			await steps(260)
			await _let_go()
			if travel().area != GARDEN:
				check(false, "out of the garden from isle %d (%d)" % [i, k])
				return
			check(absf(feet().y) < 0.2 and PlaceMaps.contains(GARDEN, screen().tamer().global_position), "isle %d holds (%d: %s)" % [i, k, feet()])
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	Engine.max_physics_steps_per_frame = 8
	for part: Node in [life().wild, travel().place.wild, gate(), story()]:
		part.process_mode = Node.PROCESS_MODE_INHERIT
