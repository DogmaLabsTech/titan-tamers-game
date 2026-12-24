extends GymPlayKit
## The gyms' rules (GameGyms.MEMBERS, GymLife), played in Hazel's gym: the first gate cannot be walked
## through or round, the leader does not fight before the members are beaten, the second member waits
## for the first, a lost fight and one run away from are tried again, a beaten member stays beaten and
## only chats (also after leaving, coming back and the restarts, phases 2 and 3), a tamer saved past a shut gate
## stands at the door, and every member's data is right (their gym's type, under the leader's level,
## names of their own). Phase 4: a spot saved in the middle of another town's gym comes back there.
## Phase 5: losing to the second member loses nothing won from the first.

const UP := Vector2(0.0, -1.0)


func run() -> void:
	place = GamePlaces.HEARTHFIELD
	gym_id = GameGyms.FIRST
	match phase():
		1:
			members_are_right()
			whose_turn()
			if await open_gym("rules", 1, []):
				await the_gate_and_the_leader_wait()
				await losing_and_trying_again()
		2:
			if await reopen():
				await come_in(PAD)
				check(gym().open_gates == 1, "after a restart Fern is still beaten")
				await running_away_and_talking()
				await beaten_stays_beaten()
		3:
			if await reopen():
				await after_a_restart()
		4:
			await saved_in_the_hall()
		5:
			if await open_gym("rules-second", 1, []):
				await losing_to_the_second()
	if phase() < 5:
		next_phase()
	finish()


## The save phase 1 made, opened again in this new process.
func reopen() -> bool:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/gym-rules.json" % checkout
	return await open_file()


func members_are_right() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var names: Array[String] = []
	var book: StoryBook = StoryBook.open()
	for id: String in book.people:
		names.append(book.name_of(id))
	check(GameGyms.MEMBERS.keys() == GameGyms.GYMS.keys(), "every gym has members")
	for gym_of: String in GameGyms.ORDER:
		var members: Array = GameGyms.members_of(gym_of)
		check(members.size() == 2, "%s has two members" % gym_of)
		var lowest: int = 99
		for entry: Array in GameGyms.of(gym_of)["team"]:
			lowest = mini(lowest, int(entry[1]))
		for member: Dictionary in members:
			check(not names.has(member["name"]) and member["name"] != GameGyms.of(gym_of)["leader"], "%s's name is their own" % member["name"])
			names.append(member["name"])
			check(book.trainers.has(member["id"]) and book.name_of(member["id"]) == member["name"], "%s is in the story's book" % member["name"])
			for entry: Array in member["team"]:
				var titan: GameTitans.Titan = titans.get_titan(entry[0])
				check(titan != null and titan.type == GameGyms.of(gym_of)["type"], "%s's %s is the gym's type" % [member["name"], entry[0]])
				check(int(entry[1]) <= lowest, "%s's %s (level %d) is not above the leader's titans (%d)" % [member["name"], entry[0], entry[1], lowest])


## GameGyms alone says whose turn it is: in order, and nobody's once the badge is won.
func whose_turn() -> void:
	var none: Array[String] = []
	var badge: Array[String] = ["first"]
	check(GameGyms.next_member("first", none, none) == "gym_fern", "Fern is first")
	check(GameGyms.next_member("first", none, ["beat_gym_moss"] as Array[String]) == "gym_fern", "Moss's flag alone does not skip Fern")
	check(GameGyms.next_member("first", none, ["beat_gym_fern"] as Array[String]) == "gym_moss", "then Moss")
	check(GameGyms.next_member("first", none, ["beat_gym_fern", "beat_gym_moss"] as Array[String]).is_empty(), "then the leader")
	check(GameGyms.next_member("first", badge, none).is_empty(), "with the badge, nobody stands before the leader")
	check(GameGyms.next_member("tide", badge, none) == "gym_finn", "the first badge does not open the next gym's gates")


## At the counter, however the tamer got there, the leader only says who comes first; from the door,
## the shut gate and its fence stop the tamer on every line.
func the_gate_and_the_leader_wait() -> void:
	doors().start_inside("gym", (screen().get_node("RoomLife") as RoomLife).counter_spot("gym"), 0.0)
	await steps(4)
	check(here().z > gym().gate_z(0) + 2.0, "a tamer put past the shut gates stands at the door (%s)" % here())
	await read(TOUCH, "the welcome")
	await calm()
	screen().tamer().place_at(gym().room.to_global(Vector3(0.0, 0.0, -4.2)), 0.0)
	await steps(4)
	check(life().at_counter_of() == "gym", "the tamer stands at the leader's counter")
	await press_button(JOY_BUTTON_A)
	var said: String = await read(PAD, "the leader's answer")
	check(said.contains("Hazel: First beat Fern and Moss."), "Hazel says who comes first (%s)" % said)
	await steps(10)
	check(not life().panel.visible and fight() == null, "and does not fight yet")
	await gate_stops(0, "gym_fern")
	party().set_flag("beat_gym_fern")
	gym().settle()
	await gate_stops(1, "gym_moss")
	party().flags.erase("beat_gym_fern")
	gym().settle()


## On each line across the hall, pushed straight at gate `i` and its fence (its member `id` rests).
func gate_stops(i: int, id: String) -> void:
	for x: float in [-3.3, -2.2, -0.9, 0.9, 2.2, 3.3]:
		screen().tamer().place_at(gym().room.to_global(Vector3(x, 0.0, gym().gate_z(i) + 1.2)), 0.0)
		gym().rest(id)
		await push(PAD, UP)
		for step: int in 50:
			gym().rest(id)
			await physics_frame
		await let_go()
		check(here().z > gym().gate_z(i) + 0.1, "shut gate %d stops a tamer walking up at x %.1f (%s)" % [i + 1, x, here()])
	check(gym().open_gates == i, "no gate opened by itself (%d open)" % gym().open_gates)


## Fern wins once: the tamer wakes healed in the Medical Center, nothing is lost, and walking up to
## Fern again starts the fight again.
func losing_and_trying_again() -> void:
	await come_in(TOUCH)
	check(not story().box.is_open(), "no second welcome")
	if not await walk_until(TOUCH, UP, func() -> bool: return story().busy(), "Fern sees the tamer"):
		return
	await read(TOUCH, "Fern's lines")
	if not await until(func() -> bool: return fight() != null, "Fern's fight"):
		return
	var coins: int = party().coins
	await lose_it()
	var said: String = await read(TOUCH, "Fern after winning")
	check(said.contains("Good try!"), "Fern is kind about it (%s)" % said)
	await calm()
	check(doors().building == "medical", "the tamer wakes in the Medical Center")
	check(party().coins == coins and party().fighters.all(func(f: Fighter) -> bool: return f.hurt == 0), "healed, nothing lost")
	check(not party().has_flag("beat_gym_fern"), "Fern is not beaten")
	await come_in(TOUCH)
	check(gym().open_gates == 0 and shut(0), "the gate is still shut")
	await a_member(TOUCH, 0)


## Loses the fight on screen: their titan far too strong, the tamer's nearly worn out.
func lose_it() -> void:
	fight().time_scale = 6.0
	fight().battle.foe().level = 90
	for f: Fighter in party().team():
		f.hurt = f.max_hp() - 1
	await until(func() -> bool:
		if fight().battle.phase == Battle.Phase.CHOOSE and not fight().popup.visible:
			fight()._on_move(0)
		return fight().battle.phase == Battle.Phase.OVER, "the fight to be lost", 3000)
	check(fight().battle.outcome == "lost", "lost (got %s)" % fight().battle.outcome)
	await end_fight()


## Fern beaten, then a loss to Moss: Fern stays beaten, the first gate stays open, and Moss waits.
func losing_to_the_second() -> void:
	party().set_flag(GymLife.HELLO + gym_id)
	party().set_flag("beat_gym_fern")
	await come_in(PAD)
	check(gym().open_gates == 1 and not shut(0) and shut(1), "one gate is open")
	check(not gym()._resting.get("gym_moss", false), "Moss waits for the tamer to walk up")
	if not await walk_until(PAD, UP, func() -> bool: return story().busy(), "Moss sees the tamer"):
		return
	await read(PAD, "Moss's lines")
	if not await until(func() -> bool: return fight() != null, "Moss's fight"):
		return
	await lose_it()
	var said: String = await read(PAD, "Moss after winning")
	check(said.contains("Fern's gate stays open for you."), "Moss says what is kept (%s)" % said)
	await calm()
	check(party().has_flag("beat_gym_fern") and saved_flags().has("beat_gym_fern") and not party().has_flag("beat_gym_moss"), "Fern stays beaten, Moss is not")
	await come_in(PAD)
	check(gym().open_gates == 1 and not shut(0) and shut(1), "Fern's gate is still open")
	await a_member(PAD, 1)


## Moss: running away leaves them waiting (no fight again at once, Talk starts it), stepping back and
## walking up starts it too.
func running_away_and_talking() -> void:
	check(shut(1), "Moss's gate is shut")
	if not await walk_until(PAD, UP, func() -> bool: return story().busy(), "Moss sees the tamer"):
		return
	await read(PAD, "Moss's lines")
	if not await until(func() -> bool: return fight() != null and fight().battle.phase == Battle.Phase.CHOOSE, "Moss's fight"):
		return
	await leave_the_fight()
	check(fight() == null and not party().has_flag("beat_gym_moss"), "ran away: Moss is not beaten")
	await steps(60)
	check(not story().busy() and fight() == null, "Moss does not start again at once")
	check(story().near == "gym_moss" and story().talk_button.visible, "Talk offers another try (near '%s')" % story().near)
	await press_button(JOY_BUTTON_A)
	var said: String = await read(PAD, "Moss, talked to")
	check(said.contains("Moss: "), "Talk starts it over (%s)" % said)
	if not await until(func() -> bool: return fight() != null and fight().battle.phase == Battle.Phase.CHOOSE, "Moss's fight by Talk"):
		return
	await leave_the_fight()
	# Stepping back and coming again starts the fight again.
	if await walk_until(PAD, Vector2(0.0, 1.0), func() -> bool: return here().z > gym().figure_of(1).position.z + GymLife.SPOT + GymLife.SPOT_AGAIN + 0.1, "stepping back"):
		await a_member(PAD, 1)


## Out of the fight on screen by its own question, and past what is said after (a tip may come up).
func leave_the_fight() -> void:
	fight().time_scale = 6.0
	fight()._ask_run()
	await wait_frames(4)
	check(fight().popup.visible and fight().popup_buttons.has_node("Leave"), "the fight asks before it is left")
	# A moment later, as a person would: at once it is the second half of a double tap.
	await until(func() -> bool: return fight()._deaf <= 0.0, "the card to listen")
	if fight().popup_buttons.has_node("Leave"):
		await tap(fight().popup_buttons.get_node("Leave") as Button)
	await end_fight()
	await calm_after_talk()


func beaten_stays_beaten() -> void:
	check(gym().open_gates == 2, "both gates are open")
	await until(func() -> bool: return gym().figure_of(1).collision_layer != 0, "Moss to step off the carpet")
	var off: Vector3 = gym().figure_of(1).global_position - gym()._spot("Aside", 1)
	check(Vector2(off.x, off.z).length() < 0.05, "and stand beside it (%s off; Moss hops for joy there)" % off)
	# Off the carpet to Moss: only a friendly word.
	screen().tamer().place_at(gym().figure_of(1).global_position + Vector3(-1.2, 0.0, 0.0), 0.0)
	await steps(4)
	check(story().near == "gym_moss", "Talk by a beaten member")
	await press_button(JOY_BUTTON_A)
	var said: String = await read(PAD, "Moss chats")
	check(said.contains("Hazel is waiting"), "Moss cheers (%s)" % said)
	await calm()
	check(fight() == null, "a beaten member does not fight again")
	await come_in(PAD)
	check(gym().open_gates == 2 and not shut(0) and not shut(1), "coming in again, both gates are open")
	await steps(30)
	check(not story().box.is_open(), "and nobody stops the tamer")


func after_a_restart() -> void:
	await come_in(PAD)
	check(gym().open_gates == 2 and gym().next_member().is_empty(), "after a restart both members are still beaten")
	await the_leader(PAD, "Hazel")


## Marlo's gym, Finn beaten: saved between the gates or in the open gate, the tamer stands there again,
## in that town; saved behind Pearl's shut gate, or where the leader's counter was in the hall as it was
## before the gates (that gate's fence is there now), or right where Pearl stands, at the door.
func saved_in_the_hall() -> void:
	StoryPlace.force_on = true
	StoryLife.in_scripts = true
	place = GamePlaces.place_of_gym("tide")
	gym_id = "tide"
	router = GameRouter.of(root)
	router.fade_time = 0.0
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/gym-saved-spot.json" % checkout
	var door: Vector3 = BuildingDoors.room_arrival("gym") - BuildingList.room_origin("gym")
	for spots: Array in [[Vector3(0.0, 0.0, 0.5), Vector3(0.0, 0.0, 0.5)], [Vector3(0.0, 0.0, 1.6), Vector3(0.0, 0.0, 1.6)],
			[Vector3(0.0, 0.0, 2.6), Vector3(0.0, 0.0, 2.6)], [Vector3(0.0, 0.0, -3.6), door], [Vector3(0.0, 0.0, -2.05), door],
			[Vector3(0.0, 0.0, -0.75), door]]:
		var at: Vector3 = BuildingList.room_origin("gym") + (spots[0] as Vector3)
		clear()
		write({"version": 1, "titans": [], "coins": 500, "balls": 10, "badges": ["first"], "fighters": team(3, 20),
				"flags": (DONE_FLAGS[1] as Array) + ["ch2_arrived", GymLife.HELLO + "tide", "beat_gym_finn"],
				"place": {"area": place, "room": "gym", "x": at.x, "y": at.y, "z": at.z, "yaw": 0.0}})
		GameSave.of(root).use_file(file)
		await router.go("story")
		await settle()
		await steps(6)
		check(travel().area == place and doors().building == "gym", "saved at %s: back in Marlo's gym (%s, %s)" % [spots[0], travel().area, doors().building])
		check(here().distance_to(spots[1]) < 0.3, "standing at %s (%s)" % [spots[1], here()])
		check(party().has_flag("beat_gym_finn") and gym().open_gates == 1, "Finn still beaten, one gate open")
		story().box.speed_override = 6.0
		await calm_after_talk()
		await steps(60)
		check(fight() == null and not story().box.is_open(), "and nobody starts a fight with a tamer who just woke up there")
		await router.go("menu")
		await settle()
	StoryPlace.force_on = false
