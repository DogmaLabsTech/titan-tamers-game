extends StarGateKit
## Moonwater Cove, the place behind the river gorge's star gate, played on a made-up finished save with Lantern Hollow
## done. Phase 1: Rowan's message and the goal lead to the gorge; the gate opens, leads to the cave and home again onto its
## own floor. In the cave the sea stops the tamer; stepping on a shell sends it back to the next one, saved; Ebb and Flo.
## Phase 2 (restarted on the sand the sea has left): the sea stands where it stood; the last shell lays the cave dry and
## brings up the guardian, a big wild Tsunamaw, and Ebb's prize once. Phase 3: nothing replays; every spot can be walked
## to; the guardian can be met and caught; lost there, the tamer wakes in Shellport.

const HOME: String = "shellport"


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/moonwater-cove-save.json" % checkout
	match phase():
		1:
			await through_the_gorge()
			await the_first_shells()
			await the_people()
			await stand(PlaceMaps.world(COVE, Vector2(-4.6, -14.6)))
			await router.go("menu")  # Leaving Story Mode saves the spot.
			next_phase()
		2:
			await open_again()
			await the_last_shells()
			next_phase()
		_:
			await open_again()
			await after_it()
			clear()
	finish()


func shells() -> TideShells:
	return travel().place.shells


func feet() -> Vector3:
	return screen().tamer().global_position - PlaceMaps.origin(travel().area)


func through_the_gorge() -> void:
	var data: Dictionary = finished_save(["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "beat_reed", "beat_coral",
			"tip_move", "tip_bike", "tip_grass", "tip_catch", "tip_heal", "tip_shop", "tip_bag", "tip_after_game"])
	var by_it: Vector3 = StarGate.way_out(HOME) + Vector3(-1.4, 0.0, 6.6)
	data["place"] = {"area": HOME, "room": "", "x": by_it.x, "y": 0.05, "z": by_it.z, "yaw": 0.0}
	await open_again(data)
	check(travel().area == HOME, "in the river gorge (%s)" % travel().area)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var said: String = await talk_through("Rowan's message")
	check(said.contains("waterfall"), "Rowan tells of the second gate (%s)" % said)
	await rest_of_talk("a first tip")
	await calm()
	check(title().contains("waterfall"), "and so does the goal (%s)" % title())
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOME)) + PlaceKit.problems(PlaceMaps.of(COVE))
	check(problems.is_empty(), "both places' data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(COVE), "fights in the cave have its own look")
	check(gate().awake() == 5 and not gate().prompt.visible, "five crests awake")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == COVE and not travel().travelling(), "the trip through the gate")
	check(travel().area == COVE and PlaceMaps.contains(COVE, screen().tamer().global_position), "it leads to Moonwater Cove")
	said = await talk_through("the arrival")
	check(said.contains("Moonwater Cove"), "which says its name (%s)" % said)
	await calm()
	check(title().contains("five shells"), "the next goal is the shells (%s)" % title())
	await walk_to(PlaceMaps.start(COVE) + Vector3(0.0, 0.0, -2.0), "a step in")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, 0.2), "home through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == HOME and not travel().travelling(), "the trip home")
	check(screen().tamer().global_position.distance_to(StarGate.way_out(HOME)) < 0.4, "home on the gorge gate's floor (%s)" % feet())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await nothing_replays("the way home")
	check(travel().area == HOME and gate().opened > 0.9, "not straight back in; the gate stands open behind them")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.8), "a step away")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "and in again", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == COVE and not travel().travelling(), "the second trip")
	await nothing_replays("the second arrival")


## Runs north from (`x`, `from`) and gives how far the tamer got (z from the place's middle).
func wade(x: float, from: float) -> float:
	await stand(PlaceMaps.world(COVE, Vector2(x, from)))
	_stick(Vector2.UP)
	await steps(150)
	await _let_go()
	return feet().z


func the_first_shells() -> void:
	check(ShoulderRig.is_small(shells()._sea), "the camera looks over the sea: it does not jam against the unseen wall that stops the tamer")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	check(shells().things.size() == 5 and shells().count_lit() == 0 and shells().is_still(), "five shells, none pressed")
	var tides: Array = PlaceMaps.of(COVE)["tides"]
	var spots: Array = PlaceMaps.of(COVE)["shells"]
	check(tides.size() == spots.size() + 1, "a line for the sea before the first shell and after each")
	for i: int in 2:
		var stops: float = await wade(0.4, float(tides[i]) + 2.4)
		check(stops < float(tides[i]) and stops > float(tides[i]) - 1.4, "the sea stops the tamer a step in (%.1f, its line %.1f)" % [stops, tides[i]])
		check(stops > (spots[i + 1] as Vector2).y + 1.4, "short of the next shell")
		await walk_to(PlaceMaps.world(COVE, spots[i]), "onto shell %d" % i)
		check(shells().count_lit() == i + 1 and saved_flags().has("moonwater-cove_shell_%d" % i), "stepping on shell %d presses it, saved" % i)
		check((shells().things[i]["words"] as Label3D).text == "%d of 5" % (i + 1), "it counts")
		await until(func() -> bool: return shells().is_still(), "the sea to go back", 400)
		check(is_equal_approx(shells().line, float(tides[i + 1])), "the sea goes back to its next line (%.1f)" % shells().line)
	await calm()


func the_people() -> void:
	await stand(PlaceMaps.start(COVE))
	var said: String = await trainer_spots("flo", COVE)
	check(said.contains("bring the waves") and said.contains("strong as the tide"), "Flo has her own lines (%s)" % said)
	said = await talk_to_person("ebb")
	check(said.contains("I'm Ebb"), "Ebb says who they are (%s)" % said)
	said = await talk_to_person("ebb")
	check(said.contains("There are five"), "then what to do (%s)" % said)


func the_last_shells() -> void:
	check(travel().area == COVE and feet().distance_to(Vector3(-4.6, 0.0, -14.6)) < 0.5, "a restart puts the tamer back on the sand the sea has left (%s, %s)" % [travel().area, feet()])
	await nothing_replays("a restart in the cave")
	check(shells().count_lit() == 2 and is_equal_approx(shells().line, -19.8), "the sea stands where it stood (%d, %.1f)" % [shells().count_lit(), shells().line])
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var coins: int = party().coins
	var charms: int = party().item_count(GameItems.LUCKY_CHARM)
	var way: Array[Array] = [[Vector2(0.6, -14.8), Vector2(6.4, -16.2)], [Vector2(1.6, -17.6), Vector2(-1.4, -21.8), Vector2(-6.6, -21.4)], [Vector2(-1.6, -22.6), Vector2(1.6, -25.6)]]
	for i: int in 3:
		check(guardian("tsunamaw").is_empty(), "no guardian yet")
		for corner: Vector2 in way[i]:
			await walk_to(PlaceMaps.world(COVE, corner), "on the way to shell %d" % (i + 2))
		await walk_to(PlaceMaps.world(COVE, PlaceMaps.of(COVE)["shells"][i + 2]), "onto shell %d" % (i + 2), func() -> bool: return shells().count_lit() == i + 3)
		check(shells().count_lit() == i + 3, "shell %d is pressed" % (i + 2))
		if i < 2:
			await until(func() -> bool: return shells().is_still(), "the sea to go back", 400)
	var said: String = await talk_through("the guardian comes up")
	await calm()
	check(said.contains("Something BIG") and said.contains("Tsunamaw"), "the last one brings the guardian (%s)" % said)
	check(not guardian("tsunamaw").is_empty(), "it is there")
	check(party().coins == coins + 500 and party().item_count(GameItems.LUCKY_CHARM) == charms + 1 and saved_flags().has("cove_prize"), "the prize comes, saved")
	check(title().contains("third star gate") or title().contains("Windy Pass"), "then the goal is the next star gate (%s)" % title())
	await until(func() -> bool: return shells().is_still(), "the sea to go out", 400)
	check(not (shells().get_node("Tide") as Node3D).visible, "the cave is dry")


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:cove_dry")
	await nothing_replays("its hook again")
	check(party().coins == coins and shells().all_lit() and not guardian("tsunamaw").is_empty(), "no second prize; the cave is dry and the guardian is there")
	var spots: Array[Vector2] = []
	spots.assign(PlaceMaps.of(COVE)["shells"])
	await every_corner(COVE, spots, shells())
	await the_map(COVE)
	await meet_the_guardian("tsunamaw", 38)
	await lose_to_a_wild_one(COVE)
