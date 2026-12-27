extends LandTest
## Titans trading places from the Titan-dex (TeamSwap): by controller, by keyboard, by finger and by mouse, onto the team and off
## it; everything about them goes along and is on the disk at once; the team stays six; a worn-out one cannot go first; a save
## that cannot be written changes nothing; what else changed in the save meanwhile stays.


func run() -> void:
	save_named("land-swap")
	await onto_the_team_by_controller()
	await off_the_team_by_keyboard()
	await by_finger_and_by_mouse()
	await a_worn_out_one_cannot_go_first()
	await not_saved_not_swapped()
	await a_whole_afternoon_of_it()
	await the_question_fits()
	await from_story_mode_and_back()
	await router.go(GameRouter.MENU)
	await settle()
	clear()


func open_page(uid: String) -> TitanDex:
	dex().land.go_to_titan(uid)
	await wait_frames(2)
	dex().open_own(uid)
	await wait_frames(3)
	return dex()


func onto_the_team_by_controller() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	var before: Dictionary = written()
	await press_button(JOY_BUTTON_DPAD_UP)
	d.land.go_to_titan("f6")
	await wait_frames(2)
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(d.own_spot.button.text == DexTeamSpot.JOIN and d.own_spot._words.text == "Lives in Glimmerland", "its page says where it lives (%s)" % d.own_spot._words.text)
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(d.swap != null and d.swap.cards.size() == 6 and focused() == d.swap.cards[0], "the six of the team to pick from")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(focused() == d.swap.cards[1], "the d-pad goes round them (%s)" % focused())
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(d.own_page.fighter.uid == "f6" and d.swap != null, "RB does not turn the page underneath")
	await press_button(JOY_BUTTON_A)
	await wait_frames(4)
	check(d.swap == null and d.party.on_team("f6") and not d.party.on_team("f1") and d.party.index_of("f6") == 1, "Pip took Bubbo's place")
	check(d.own_spot._words.text == "On your team" and d.own_spot.button.text == DexTeamSpot.LEAVE and focused() == d.own_spot.button, "and its page says so at once")
	check(written_team() == ["f0", "f6", "f2", "f3", "f4", "f5"] and written().size() == 10, "it is on the disk (%s)" % [written_team()])
	same_titans(before, "level, name, XP and health went along")
	await press_button(JOY_BUTTON_B)
	await wait_frames(3)
	check(tag_of("f6")._flag.visible, "the flag flies over it in Glimmerland")
	d = await open_again()
	check(d.party.index_of("f6") == 1 and d.party.fighters[1].title() == "Pip" and d.party.fighters[1].level == 5 and d.party.fighters[1].hurt == 7, "and it is so after a restart")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data["badges"] == ["ember"] and int(data["coins"]) == 5 and int(data["bag"]["potion"]) == 2, "nothing else in the save changed")


## Everything written of each titan is as it was.
func same_titans(before: Dictionary, what: String) -> void:
	var now: Dictionary = written()
	check(now.size() == before.size(), "%s: as many as before" % what)
	for uid: String in before:
		for part: String in before[uid]:
			check(now.has(uid) and now[uid].get(part) == before[uid][part], "%s (%s %s)" % [what, uid, part])


func off_the_team_by_keyboard() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	var before: Dictionary = written()
	await press_key(KEY_DOWN)
	d.land.go_to_titan("f3")
	await wait_frames(2)
	await press_key(KEY_ENTER)
	await wait_frames(3)
	check(d.own_page.fighter.uid == "f3" and d.own_spot.button.text == DexTeamSpot.LEAVE, "Quix is on the team")
	await press_key(KEY_ENTER)
	await wait_frames(3)
	check(d.swap.cards.size() == 4, "the four at home to pick from")
	await press_key(KEY_DOWN)
	await press_key(KEY_RIGHT)
	check(focused() == d.swap.cards[3], "the arrow keys go round them (%s)" % focused())
	await press_key(KEY_ENTER)
	await wait_frames(4)
	check(d.party.index_of("f9") == 3 and not d.party.on_team("f3") and d.party.team().size() == 6, "Drageen took Quix's place, six as before")
	same_titans(before, "all the same titans")
	await press_key(KEY_ENTER)
	await wait_frames(3)
	check(d.swap != null and d.swap.cards.size() == 6, "and Quix can come straight back")
	await press_key(KEY_ESCAPE)
	await wait_frames(3)
	check(d.swap == null and d.own_page != null and router.current == "dex", "Escape changes nothing and leaves nothing")


func by_finger_and_by_mouse() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	d.land.go_to("cosmic")
	await wait_frames(2)
	await tap(tag_of("f9"))
	await wait_frames(3)
	await tap(d.own_spot.button)
	await wait_frames(3)
	await tap(d.swap.cards[5])
	await wait_frames(4)
	check(d.party.index_of("f9") == 5 and written_team()[5] == "f9", "three taps put Drageen on the team")
	await tap(d.own_page.first_button())
	await wait_frames(3)
	# The team's own strip opens a page too.
	await click(d.land.slots[1])
	await wait_frames(3)
	check(d.own_page != null and d.own_page.fighter.uid == "f1", "a click on the team opens its page")
	await click(d.own_spot.button)
	await wait_frames(3)
	await click(d.swap.not_now)
	await wait_frames(3)
	check(d.swap == null and d.party.index_of("f1") == 1, "Not now changes nothing")
	await click(d.own_spot.button)
	await wait_frames(3)
	await click(d.swap.cards[0])
	await wait_frames(4)
	check(d.party.index_of("f1") >= 6 and d.party.index_of("f6") == 1, "and three clicks send it to Glimmerland")


func a_worn_out_one_cannot_go_first() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	await open_page("f8")
	d.ask_swap("f8")
	await wait_frames(3)
	await tap(d.swap.cards[0])
	await wait_frames(3)
	check(d.swap != null and d.swap.note.text.contains("worn out") and d.party.index_of("f8") == 8, "it says why not (%s)" % d.swap.note.text)
	await tap(d.swap.cards[3])
	await wait_frames(4)
	check(d.swap == null and d.party.index_of("f8") == 3, "further back it may")


func not_saved_not_swapped() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	await open_page("f6")
	d.ask_swap("f6")
	await wait_frames(2)
	# A folder in the way of the file: nothing can be written.
	GameSave.of(root).use_file("user://tests")
	await tap(d.swap.cards[2])
	await wait_frames(3)
	check(d.swap != null and not d.swap.note.text.is_empty() and d.party.index_of("f6") == 6 and d.party.index_of("f2") == 2, "nobody moved (%s)" % d.swap.note.text)
	# Story Mode opens its own party from what the save holds now, and tries the write again later.
	var next: Party = Party.open(GameSave.of(root), GameTitans.of(root))
	check(next.index_of("f6") == 6 and next.index_of("f2") == 2, "nor does anybody later, with the next write (f6 at %d)" % next.index_of("f6"))
	GameSave.of(root).use_file(file)
	d.swap.close()
	await wait_frames(2)


func a_whole_afternoon_of_it() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	var before: Dictionary = written()
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i: int in 40:
		var who: Fighter = d.party.fighters[rng.randi_range(0, d.party.fighters.size() - 1)]
		var ask: TeamSwap = TeamSwap.make(d.party, who.uid)
		root.add_child(ask)
		ask._on_pick(ask.cards[rng.randi_range(0, ask.cards.size() - 1)].uid)
		ask.queue_free()
		check(d.party.team().size() == 6 and d.party.fighters.size() == 10 and d.party.fighters[0].is_up(), "always six on the team, a healthy one first")
	same_titans(before, "after forty swaps")


func the_question_fits() -> void:
	var long: Array = TEAM.duplicate(true)
	long[1][2] = "WWMMWWMMWWMM"
	for wanted: Vector2i in SIZES + IPAD_SIZES:
		root.size = wanted
		var d: TitanDex = await open_with(long + HOME)
		for uid: String in ["f1", "f6"]:
			await open_page(uid)
			var stage: Rect2 = (d.own_page.get_node("Panel/Stage") as Control).get_global_rect()
			check(stage.encloses(d.own_spot.get_global_rect()) and stage.encloses(d.own_spot.button.get_global_rect()), "%s: the spot is on the stage" % wanted)
			d.ask_swap(uid)
			await wait_frames(4)
			var whole := Rect2(Vector2.ZERO, d.size)
			check(whole.encloses(d.swap.not_now.get_global_rect()) and whole.encloses((d.swap._title as Control).get_global_rect()), "%s: the question is on the screen" % wanted)
			for label: Label in [d.swap._title] + d.swap.cards.map(func(c: TeamCard) -> Label: return c.find_child("Name", true, false) as Label):
				check(label == null or text_fits(label), "%s: '%s' fits" % [wanted, label.text if label != null else ""])
			d.swap.close()
			await wait_frames(2)
			d.own_page.close()
			await wait_frames(3)
	root.size = BASE_SIZE


## Story Mode's pause menu leads here; what was swapped is the team there when one comes back.
func from_story_mode_and_back() -> void:
	StoryPlace.force_on = true
	await open_with(TEAM + HOME)
	await router.go(GameRouter.MENU)
	await settle()
	await router.go("story")
	await settle()
	await wait_frames(5)
	var menu := current_scene.get_node("PauseMenu") as PauseMenu
	menu.open()
	await wait_frames(3)
	menu.leave_for("dex")
	await settle()
	var d: TitanDex = dex()
	check(d != null and d.in_land(), "the pause menu's Dex opens on Glimmerland")
	d.open_own("f7")
	await wait_frames(3)
	await tap(d.own_spot.button)
	await wait_frames(3)
	await tap(d.swap.cards[0])
	await wait_frames(4)
	await tap(d.own_page.first_button())
	await wait_frames(3)
	await tap(d.land.back)
	await settle()
	await wait_frames(5)
	check(router.current == "story", "Back goes back to Story Mode (%s)" % router.current)
	menu = current_scene.get_node("PauseMenu") as PauseMenu
	check(menu != null and menu.party.fighters[0].uid == "f7" and menu.party.team().size() == 6 and menu.party.fighters.size() == 10, "with the swapped team")
	paused = false
	StoryPlace.force_on = false
