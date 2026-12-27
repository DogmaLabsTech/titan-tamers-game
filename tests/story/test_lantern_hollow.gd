extends StarGateKit
## Lantern Hollow, the place behind the home meadow's star gate, played on a made-up finished save. Run 1: its data
## has no problems; every lantern flower, tall grass, trainer and titan's home can be walked to and its edge holds;
## walking up to a dark flower lights it, saved; its trainer fights once. Run 2 (restarted inside it): the tamer is
## where the save left them, the flowers lit before still shine; the last one wakes the guardian, a big wild
## Grovecolossus, and Wick's prize comes once. Run 3: nothing replays, the guardian is still there and can be caught.


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/lantern-hollow-save.json" % checkout
	if phase() == 1:
		var data: Dictionary = finished_save(["gate_told", "hollow_found"])
		data["place"] = {"area": HOLLOW, "room": "", "x": PlaceMaps.start(HOLLOW).x, "y": 0.05, "z": PlaceMaps.start(HOLLOW).z, "yaw": 0.0}
		await open_again(data)
	else:
		await open_again()
	check(travel().area == HOLLOW, "the save puts the tamer back in Lantern Hollow (%s)" % travel().area)
	if travel().area == HOLLOW:
		match phase():
			1:
				await the_data()
				await every_corner()
				await first_lanterns()
				await tansy_fights()
				next_phase()
			2:
				await the_last_lantern()
				next_phase()
			_:
				await after_it()
				clear()
	finish()


func lanterns() -> HollowLanterns:
	return travel().place.lanterns


func the_data() -> void:
	var problems: PackedStringArray = PlaceKit.problems(PlaceMaps.of(HOLLOW))
	check(problems.is_empty(), "its data has no problems (%s)" % ", ".join(problems))
	check(FightPlaces.LOOKS.has(HOLLOW), "fights there have its own look")


## Every spot a player would want, from the path; then running at the edge on all four sides.
func every_corner() -> void:
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	lanterns().process_mode = Node.PROCESS_MODE_DISABLED
	story().process_mode = Node.PROCESS_MODE_DISABLED
	var data: Dictionary = PlaceMaps.of(HOLLOW)
	var spots: Array[Vector2] = []
	spots.append_array(data["wild_path"])
	for f: Array in data["lanterns"]:
		spots.append(f[0] + Vector2(0.0, 1.2))
	for g: Array in data["grass"]:
		spots.append(g[0])
	spots.append_array(data["homes"])
	Engine.time_scale = 3.0
	Engine.physics_ticks_per_second = 180
	Engine.max_physics_steps_per_frame = 24
	var reached: int = 0
	for spot: Vector2 in spots:
		await stand(PlaceMaps.start(HOLLOW))
		var ok: bool = true
		for corner: Vector2 in data["wild_path"]:
			if ok and corner.y > spot.y - 1.0:
				ok = await walk_to(PlaceMaps.world(HOLLOW, corner), "the path to %s" % spot)
		reached += 1 if ok and await walk_to(PlaceMaps.world(HOLLOW, spot), "to %s" % spot) else 0
	check(reached == spots.size(), "every spot can be walked to from the path (%d of %d)" % [reached, spots.size()])
	for push: Vector2 in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
		await stand(PlaceMaps.world(HOLLOW, Vector2(-8.0 if push.x < 0.0 else 8.0, -10.0 if push.y >= 0.0 else -24.0)))
		_stick(push)
		await steps(400)
		await _let_go()
		check(PlaceMaps.contains(HOLLOW, screen().tamer().global_position) and screen().tamer().global_position.y > -0.5,
				"its edge holds (%s: %s)" % [push, screen().tamer().global_position - PlaceMaps.origin(HOLLOW)])
	Engine.time_scale = 1.0
	Engine.physics_ticks_per_second = 60
	Engine.max_physics_steps_per_frame = 8
	await stand(PlaceMaps.start(HOLLOW))
	for part: Node in [life().wild, travel().place.wild, lanterns(), story()]:
		part.process_mode = Node.PROCESS_MODE_INHERIT


func by_lantern(index: int) -> void:
	travel().place.wild.process_mode = Node.PROCESS_MODE_DISABLED
	await stand((lanterns().flowers[index]["node"] as Node3D).global_position + Vector3(0.0, 0.0, 1.4))


func first_lanterns() -> void:
	check(lanterns().flowers.size() == 5 and lanterns().count_lit() == 0, "five flowers, all dark")
	for i: int in 3:
		await by_lantern(i)
		check(lanterns().count_lit() == i + 1 and saved_flags().has("lantern-hollow_lantern_%d" % i), "walking up to flower %d lights it, saved" % i)
	await steps(80)
	check(float(lanterns().flowers[2]["lit"]) >= 1.0, "it opens all the way")
	await calm()
	check(title().contains("five lanterns"), "the goal stays (%s)" % title())


func tansy_fights() -> void:
	await stand(PlaceMaps.start(HOLLOW))
	var said: String = await trainer_spots("tansy", HOLLOW)
	check(said.contains("strong and shy") and said.contains("Island Champion"), "Tansy has her own lines (%s)" % said)
	said = await talk_to_person("wick")
	check(said.contains("I'm Wick"), "Wick says who he is (%s)" % said)
	said = await talk_to_person("wick")
	check(said.contains("There are five"), "then what to do (%s)" % said)


func the_last_lantern() -> void:
	await nothing_replays("a restart in the hollow")
	check(lanterns().count_lit() == 3 and float(lanterns().flowers[0]["lit"]) >= 1.0, "the flowers lit before still shine (%d)" % lanterns().count_lit())
	var coins: int = party().coins
	var potions: int = party().item_count(GameItems.BIG_POTION)
	await by_lantern(3)
	check(not guardian_there(), "no guardian yet")
	await by_lantern(4)
	var said: String = await talk_through("the guardian wakes")
	await calm()
	check(said.contains("Something BIG") and said.contains("Grovecolossus"), "the last one wakes the guardian (%s)" % said)
	check(guardian_there(), "it stands by the old tree")
	check(party().coins == coins + 500 and party().item_count(GameItems.BIG_POTION) == potions + 3 and saved_flags().has("hollow_prize"), "the prize comes, saved")
	check(title() == "Finish your Titan-dex!", "then the goal is the Titan-dex again (%s)" % title())


func guardian() -> Dictionary:
	for w: Dictionary in travel().place.wild.wanderers:
		if str(w["species"]) == "grovecolossus":
			return w
	return {}


func guardian_there() -> bool:
	return not guardian().is_empty()


func after_it() -> void:
	var coins: int = party().coins
	await nothing_replays("the guardian's scene")
	story().hook("flag:hollow_lit")
	await nothing_replays("its hook again")
	check(party().coins == coins and lanterns().all_lit() and guardian_there(), "no second prize; the lanterns shine and the guardian is there")
	the_dust_leaves_it_alone()
	await the_map()
	await meet_the_guardian()
	await lose_to_a_wild_one()


## Walking up to it starts a fight with it, and it can be caught as any wild titan.
func meet_the_guardian() -> void:
	var at: Vector3 = (guardian()["node"] as Node3D).global_position
	await stand(at + Vector3(0.0, 0.0, 4.5))
	WildLife.meet_in_scripts = true
	await walk_to(at, "to the guardian", func() -> bool: return life().meeting() or fight() != null)
	await until(func() -> bool: return fight() != null, "the guardian's fight")
	WildLife.meet_in_scripts = false
	if fight() == null:
		return
	check(fight().battle.foe().species.id == "grovecolossus" and fight().battle.foe().level == 38, "it is the guardian, level 38")
	check(not fight().battle.is_trainer() and fight().ball_button.visible, "and it can be caught")
	await until(func() -> bool: return fight().battle.phase == Battle.Phase.CHOOSE and not fight().run_button.disabled, "the player's turn")
	await tap(fight().run_button)
	await steps(40)  # A new card takes no tap at once.
	await tap(fight().popup_buttons.get_node("Leave") as Button)
	await end_fight()
	await calm()
	check(travel().area == HOLLOW and not screen().tamer().held, "and after it the tamer is back in the hollow")


## The pause menu's map: it says where the tamer is, shows them in the park the gate stands in, and offers no trip.
func the_map() -> void:
	await press_key(KEY_ESCAPE)
	await steps(2)
	var menu: PauseMenu = screen().get_node("PauseMenu") as PauseMenu
	await tap(menu.main_button("Map"))
	await steps(2)
	var map: PauseMap = menu.stack[-1] as PauseMap if not menu.stack.is_empty() else null
	check(map != null and map.where_label.text == "You are here: Lantern Hollow", "the map says where you are (%s)" % (map.where_label.text if map != null else ""))
	check(map != null and map.here_area == GamePlaces.HEARTHFIELD, "and shows it at the gate's place")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	await steps(3)
	check(not menu.is_open(), "the pause menu closes")


## It is always night in the hollow: the dark dust (NightDust) falls on one of the titans living here, never on the guardian.
func the_dust_leaves_it_alone() -> void:
	var wild: WildLife = travel().place.wild
	check(wild.is_dark_out() and not wild.dark_kinds().is_empty(), "the dust falls here")
	var all: Array[Dictionary] = wild.wanderers.duplicate()
	wild.wanderers.assign(all.filter(func(w: Dictionary) -> bool: return str(w["species"]) == "grovecolossus"))
	check(wild.wanderers.size() == 1, "one guardian")
	wild._dust_wait = 0.0
	wild._dust(1.0)
	wild.wanderers.assign(all)
	check(guardian_there(), "the guardian stays what it is")


## Worn out in the hollow, the tamer wakes in the Medical Center of the town the gate stands in, as the end card says.
func lose_to_a_wild_one() -> void:
	await stand(PlaceMaps.start(HOLLOW))
	life().start_fight([Fighter.make(GameTitans.of(root), "vinelet", 9)] as Array[Fighter], false, "Lost here")
	await until(func() -> bool: return fight() != null, "a wild one's fight")
	if fight() == null:
		return
	await steps(2)
	fight().time_scale = 6.0
	for f: Fighter in party().team():
		f.hurt = f.max_hp()
	fight().battle._mine_down()
	check(fight().battle.outcome == "lost", "lost (%s)" % fight().battle.outcome)
	fight()._after_action()
	await end_fight()
	await calm()
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(travel().area == GamePlaces.HEARTHFIELD and doors.building == "medical", "it wakes in the Medical Center (%s, %s)" % [travel().area, doors.building])
	check(party().fighters.all(func(f: Fighter) -> bool: return f.hurt == 0) and not screen().tamer().held, "healed and free to go")
