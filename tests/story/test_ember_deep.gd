extends StarGateKit
## Ember Deep, the place behind the star gate on the mountain trail, played on a made-up finished save with the first three
## places done. Phase 1: Rowan's message and the goal lead to the crest; the gate opens, leads to the cave and home again
## onto its own floor. Lava stops the tamer; a great crystal goes only forward along its groove, and in its seat it cools
## its river to stone they can walk on, saved; Garnet and Smudge. Phase 2 (restarted past the first river, the second crystal
## left halfway): it stands at its start again; pushed round its corner and home, and the third; the last brings the
## guardian, a big wild Emberclaw, and Garnet's prize once. Phase 3: nothing replays; every spot can be walked to; the
## guardian can be met and caught; lost there, the tamer wakes in Cinder Hollow.

const HOME: String = "cinder-hollow"


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/ember-deep-save.json" % checkout
	match phase():
		1:
			await through_the_crest()
			await the_first_crystal()
			await the_people()
			await half_way()
			await stand(PlaceMaps.world(DEEP, Vector2(-2.0, -17.4)))
			await router.go("menu")  # Leaving Story Mode saves the spot.
			next_phase()
		2:
			await open_again()
			await the_last_crystals()
			next_phase()
		_:
			await open_again()
			await after_it()
			clear()
	finish()


func crystals() -> PushCrystals:
	return travel().place.crystals


func feet() -> Vector3:
	return screen().tamer().global_position - PlaceMaps.origin(travel().area)


func way(index: int) -> Array:
	return PlaceMaps.of(DEEP)["crystals"][index]


func gone(index: int) -> float:
	return float(crystals().things[index]["gone"])


func through_the_crest() -> void:
	var data: Dictionary = finished_save(["gate_told", "hollow_found", "wick_met", "hollow_lit", "hollow_prize", "cove_told", "cove_found", "ebb_met",
			"cove_dry", "cove_prize", "shelf_told", "shelf_found", "nim_met", "shelf_awake", "shelf_prize", "beat_flint", "beat_pip", "beat_cole",
			"tip_move", "tip_bike", "tip_grass", "tip_catch", "tip_heal", "tip_shop", "tip_bag", "tip_after_game"])
	var by_it: Vector3 = StarGate.way_out(HOME) + Vector3(-1.0, 0.0, 5.4)
	data["place"] = {"area": HOME, "room": "", "x": by_it.x, "y": 0.05, "z": by_it.z, "yaw": 0.0}
	await open_again(data)
	check(travel().area == HOME, "on the mountain trail (%s)" % travel().area)
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var said: String = await talk_through("Rowan's message")
	check(said.contains("mountain trail"), "Rowan tells of the fourth gate (%s)" % said)
	await rest_of_talk("a first tip")
	await calm()
	check(title().contains("mountain trail"), "and so does the goal (%s)" % title())
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOME)) + PlaceKit.problems(PlaceMaps.of(DEEP))
	check(problems.is_empty(), "both places' data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(DEEP), "fights in the cave have their own look")
	check(gate().awake() == 5 and not gate().prompt.visible, "five crests awake")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.0), "to the gate")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == DEEP and not travel().travelling(), "the trip through the gate")
	check(travel().area == DEEP and PlaceMaps.contains(DEEP, screen().tamer().global_position), "it leads to Ember Deep")
	said = await talk_through("the arrival")
	check(said.contains("Ember Deep"), "which says its name (%s)" % said)
	await calm()
	check(title().contains("three great crystals"), "the next goal is the crystals (%s)" % title())
	await walk_to(PlaceMaps.start(DEEP) + Vector3(0.0, 0.0, -2.0), "a step in")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, 0.2), "home through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == HOME and not travel().travelling(), "the trip home")
	check(screen().tamer().global_position.distance_to(StarGate.way_out(HOME)) < 0.4, "home on the crest gate's floor (%s)" % feet())
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await nothing_replays("the way home")
	check(travel().area == HOME and gate().opened > 0.9, "not straight back in; the gate stands open behind them")
	await walk_to(StarGate.way_out(HOME) + Vector3(0.0, 0.0, 1.8), "a step away")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, -0.2), "and in again", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == DEEP and not travel().travelling(), "the second trip")
	await nothing_replays("the second arrival")


## Holds the stick `push`'s way (y is south) for `count` steps, from `from`.
func lean(from: Vector2, push: Vector2, count: int) -> void:
	await stand(PlaceMaps.world(DEEP, from))
	_stick(push)
	await steps(count)
	await _let_go()


## Pushes crystal `index` along its groove as a player would: round behind it at each corner, then straight on.
func push_home(index: int) -> void:
	var corners: Array = way(index)
	var here: Array[Vector2] = PushCrystals.along(corners, gone(index))
	for k: int in corners.size() - 1:
		var ahead: Vector2 = (corners[k + 1] - corners[k] as Vector2).normalized()
		if here[1].dot(ahead) < 0.99:
			continue
		var at: Vector2 = here[0]
		var side: Vector2 = Vector2(-ahead.y, ahead.x)
		var off: Vector2 = Vector2(feet().x, feet().z) - at
		side = side if off.dot(side) >= 0.0 else -side
		if off.dot(ahead) > -0.9:
			await walk_to(PlaceMaps.world(DEEP, at + side * 1.7 - ahead * 0.4), "beside crystal %d" % index)
		await walk_to(PlaceMaps.world(DEEP, at - ahead * 1.8), "behind crystal %d" % index)
		for step: int in 700:
			if bool(crystals().things[index]["on"]) or PushCrystals.along(corners, gone(index))[1].dot(ahead) < 0.99:
				break
			_stick(ahead)  # The view turns as they go: a player keeps the stick on the groove.
			await physics_frame
		check(bool(crystals().things[index]["on"]) or PushCrystals.along(corners, gone(index))[1].dot(ahead) < 0.99, "crystal %d goes on (%.1f m)" % [index, gone(index)])
		await _let_go()
		here = PushCrystals.along(corners, gone(index))


func the_first_crystal() -> void:
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	check(crystals().things.size() == 3 and crystals().count_lit() == 0, "three great crystals, all warm")
	check((PlaceMaps.of(DEEP)["lava"] as Array).size() == 3, "a river for each")
	for i: int in 3:
		var river: Array = PlaceMaps.of(DEEP)["lava"][i]
		var seat: Vector2 = way(i)[-1]
		check(seat.y > float(river[0]) + float(river[1]) and seat.y < float(river[0]) + float(river[1]) + 2.2, "crystal %d's seat is at its river (%s)" % [i, seat])
	await lean(Vector2(1.4, -8.6), Vector2.UP, 150)
	check(feet().z > -11.2, "the lava stops the tamer (%s)" % feet())
	# From every side but behind, the crystal stands like a rock.
	for side: Vector2 in [Vector2.RIGHT, Vector2.LEFT, Vector2.DOWN]:
		await lean((way(0)[0] as Vector2) - side * 1.9, side, 90)
		check(is_zero_approx(gone(0)), "pushed %s it does not go" % side)
	await stand(PlaceMaps.world(DEEP, Vector2(-3.4, -4.6)))
	await push_home(0)
	check(crystals().count_lit() == 1 and saved_flags().has("ember-deep_crystal_0"), "pushed from behind it goes to its seat, saved")
	check((crystals().things[0]["words"] as Label3D).text == "1 of 3", "it counts")
	check((crystals().things[0]["node"] as Node3D).global_position.distance_to(PlaceMaps.world(DEEP, way(0)[-1])) < 0.05, "it stands in its seat")
	await until(func() -> bool: return crystals().is_cold(0), "the river to cool", 300)
	await calm()
	await lean(Vector2(1.4, -9.4), Vector2.UP, 150)
	check(feet().z < -14.4, "and the tamer walks over it (%s)" % feet())
	await lean(Vector2(-7.6, -9.7), Vector2.RIGHT, 90)
	check(is_equal_approx(gone(0), float(crystals().things[0]["long"])), "home, it stays")


func the_people() -> void:
	await stand(PlaceMaps.start(DEEP))
	var said: String = await talk_to_person("garnet")
	check(said.contains("I'm Garnet"), "Garnet says who they are (%s)" % said)
	said = await talk_to_person("garnet")
	check(said.contains("Follow the arrows"), "then what to do (%s)" % said)
	await stand(PlaceMaps.world(DEEP, Vector2(0.4, -15.4)))
	said = await trainer_spots("smudge", DEEP, 4.0)
	check(said.contains("roll in the ashes") and said.contains("too good"), "Smudge has their own lines (%s)" % said)


## The second crystal, pushed off its start and left there: first from right behind it, where the crystal stands again when
## the cave is opened next.
func half_way() -> void:
	await lean((way(1)[0] as Vector2) + Vector2(1.8, 0.0), Vector2.LEFT, 60)
	check(gone(1) > 0.4 and gone(1) < 2.0, "the second crystal has begun to go (%.1f m)" % gone(1))
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	check(travel().area == DEEP and Vector2(feet().x, feet().z).distance_to(PlaceMaps.of(DEEP)["start"]) < 1.0 and is_zero_approx(gone(1)), "whoever stood where it stands again starts where the cave begins, not at home (%s, %s)" % [travel().area, feet()])
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await calm()
	await lean((way(1)[0] as Vector2) + Vector2(1.8, 0.3), Vector2.LEFT, 150)
	check(gone(1) > 1.0 and gone(1) < 5.0 and crystals().count_lit() == 1, "the second crystal is on its way (%.1f m)" % gone(1))


func the_last_crystals() -> void:
	check(travel().area == DEEP and feet().distance_to(Vector3(-2.0, 0.0, -17.4)) < 0.5, "a restart puts the tamer back past the first river (%s, %s)" % [travel().area, feet()])
	await nothing_replays("a restart in the cave")
	check(crystals().count_lit() == 1 and crystals().is_cold(0) and not crystals().is_cold(1), "the first river is stone, the others are not")
	check(is_zero_approx(gone(1)), "the crystal left halfway is back at its start")
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	var coins: int = party().coins
	var charms: int = party().item_count(GameItems.LUCKY_CHARM)
	for i: int in [1, 2]:
		check(guardian("emberclaw").is_empty(), "no guardian yet")
		await stand(PlaceMaps.world(DEEP, (way(i)[0] as Vector2) + (Vector2(1.6, 1.4) if i == 1 else Vector2(1.9, 0.6))))
		await push_home(i)
		check(crystals().count_lit() == i + 1, "crystal %d is home" % i)
		if i == 1:
			await until(func() -> bool: return crystals().is_cold(1), "the river to cool", 300)
			await calm()
	check(saved_flags().has("deep_calm"), "all three are home, saved")
	var said: String = await talk_through("the guardian comes")
	await calm()
	check(said.contains("something BIG") and said.contains("Emberclaw"), "the last one brings the guardian (%s)" % said)
	check(not guardian("emberclaw").is_empty(), "it is there")
	check(party().coins == coins + 700 and party().item_count(GameItems.LUCKY_CHARM) == charms + 1 and saved_flags().has("deep_prize"), "the prize comes, saved")
	check(title().contains("last star gate"), "then the goal is the last star gate (%s)" % title())


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:deep_calm")
	await nothing_replays("its hook again")
	check(party().coins == coins and crystals().all_lit() and not guardian("emberclaw").is_empty(), "no second prize; the rivers are stone and the guardian is there")
	check(crystals().is_cold(0) and crystals().is_cold(1) and crystals().is_cold(2), "all three rivers")
	var spots: Array[Vector2] = []
	for i: int in 3:
		spots.append((way(i)[-1] as Vector2) + Vector2(2.0, 0.0))
		spots.append(way(i)[0])
	await every_corner(DEEP, spots, crystals())
	await the_map(DEEP)
	await meet_the_guardian("emberclaw", 40)
	await lose_to_a_wild_one(DEEP)
