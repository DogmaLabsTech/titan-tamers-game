extends LandTest
## Glimmerland (TitanLand), where the player's titans live in the Titan-dex: who lives where, more of a type than a corner holds,
## a player with one titan, a corner nobody lives in, sixty titans, two of a kind; turning the place by controller, keyboard,
## button and swipe; the book beside it with cards that are only cards; B one step at a time; a save from before it.


func run() -> void:
	save_named("land-save")
	await everyone_lives_in_a_corner()
	await a_place_turns_every_way()
	await b_goes_one_step_back()
	await the_book_beside_it()
	await one_that_grew_up()
	await one_titan_alone()
	await sixty_of_them()
	await they_walk_about()
	await no_titans_no_land()
	await names_fit()
	await router.go(GameRouter.MENU)
	await settle()
	clear()


func everyone_lives_in_a_corner() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	check(d.in_land() and d.land.party.fighters.size() == 10, "the dex opens on Glimmerland with all ten")
	check(d.land.corner.type == "fire" and tag_of("f0") != null, "first where the titan in front lives (%s)" % d.land.corner.type)
	var met: Array[String] = []
	for i: int in d.land.places.size():
		d.land.go(i)
		await wait_frames(1)
		for tag: LandTag in d.land.tags:
			var f: Fighter = tag.titan.fighter
			check(f.species.type == d.land.corner.type, "%s lives with its own type" % f.title())
			check(tag._flag.visible == d.party.on_team(f.uid), "%s: a flag only over the team" % f.title())
			met.append(f.uid)
	met.sort()
	check(met.size() == 10 and met == written_sorted(), "each of them once (%s)" % [met])
	d.land.go_to("fire")
	await wait_frames(1)
	check(tag_of("f6") != null and tag_of("f7") != null, "two of a kind are two titans")
	d.land.go_to("nature")
	await wait_frames(1)
	check(tag_of("f8").titan.asleep, "a worn-out one sleeps")
	check(written().size() == 10, "looking round changes nothing in the save")


func written_sorted() -> Array[String]:
	var out: Array[String] = []
	out.assign(written().keys())
	out.sort()
	return out


func a_place_turns_every_way() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	var land: TitanLand = d.land
	await tap(land.tabs["water"])
	check(land.corner.type == "water", "a finger on a corner's button")
	await swipe(-300.0)
	check(land.corner.type == "fire" and d.own_page == null, "a swipe to the left goes on (%s)" % land.corner.type)
	await swipe(300.0)
	check(land.corner.type == "water" and d.own_page == null, "and to the right back (%s)" % land.corner.type)
	await swipe(-300.0, tag_of("f1"))
	check(land.corner.type == "fire" and d.own_page == null, "a swipe that starts on a titan does not open it")
	await tap(tag_of("f6"))
	await wait_frames(3)
	check(d.own_page != null, "a tap does")
	await press_button(JOY_BUTTON_B)
	await wait_frames(4)
	var other: Vector2 = centre_of(tag_of("f6"))
	other.x += 300.0 if other.x < 683.0 else -300.0
	var touch := InputEventScreenTouch.new()
	touch.position = other
	touch.pressed = true
	await send(touch)
	var drag := InputEventScreenDrag.new()
	drag.position = other + Vector2(3.0, 0.0)
	drag.relative = Vector2(3.0, 0.0)
	await send(drag)
	check(land.corner.type == "fire", "the next touch counts from where it began, not from that tap (%s)" % land.corner.type)
	touch = touch.duplicate()
	touch.pressed = false
	await send(touch)
	await press_key(KEY_E)
	check(land.corner.type == "storm", "E goes on")
	await press_key(KEY_Q)
	check(land.corner.type == "fire" and focused() is LandTag, "Q goes back, the highlight on a titan")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	check(land.corner.type == "storm", "RB goes on")
	await press_button(JOY_BUTTON_LEFT_SHOULDER)
	var row: Array[LandTag] = land._in_row()
	check(row.size() == 3 and focused() is LandTag, "LB goes back")
	check(await press_until(JOY_BUTTON_DPAD_RIGHT, func() -> bool: return focused() == row[2]), "the d-pad goes along the titans")
	await press_button(JOY_BUTTON_DPAD_RIGHT)
	await wait_frames(2)
	check(land.corner.type == "storm" and focused() == land._in_row()[0], "and past the last one to the next place")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await wait_frames(2)
	row = land._in_row()
	check(land.corner.type == "fire" and focused() == row[2], "and back again on its other side")
	await push_stick(JOY_AXIS_LEFT_X, -1.0)
	check(focused() == row[1], "the stick does it too")
	await press_button(JOY_BUTTON_DPAD_UP)
	check(focused() == land.tabs["fire"], "up are the corners")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == row[1], "down again the titan one was on")
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(land.slots.has(focused()), "and under it the team")


func swipe(by: float, on: Control = null) -> void:
	var from: Vector2 = centre_of(on) if on != null else Vector2(683.0, 230.0)
	var touch := InputEventScreenTouch.new()
	touch.position = from
	touch.pressed = true
	await send(touch)
	for i: int in 4:
		var drag := InputEventScreenDrag.new()
		drag.position = from + Vector2(by * (i + 1) / 4.0, 0.0)
		drag.relative = Vector2(by / 4.0, 0.0)
		await send(drag)
	var up := InputEventScreenTouch.new()
	up.position = from + Vector2(by, 0.0)
	await send(up)


func b_goes_one_step_back() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	d.land.go_to("fire")
	await wait_frames(2)
	tag_of("f6").grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(d.own_page != null and d.own_page.fighter.uid == "f6" and d.own_page.model_view().shown_id() == "cinderpup", "A opens its page, with the hologram")
	check(focused() == d.own_spot.button, "the highlight on the button for the team (%s)" % focused())
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(d.swap != null, "A asks who makes room")
	await press_button(JOY_BUTTON_B)
	await wait_frames(3)
	check(d.swap == null and d.own_page != null and focused() == d.own_spot.button, "B closes only the question")
	await press_button(JOY_BUTTON_RIGHT_SHOULDER)
	await wait_frames(2)
	check(d.own_page.fighter.uid == "f7" and d.own_spot.uid == "f7", "RB: the page of the next one")
	await press_button(JOY_BUTTON_B)
	await wait_frames(4)
	check(d.own_page == null and d.in_land() and router.current == "dex", "B closes only the page")
	check(focused() == tag_of("f7"), "back at the titan shown last (%s)" % focused())
	await press_button(JOY_BUTTON_B)
	await settle()
	check(router.current == GameRouter.MENU, "and only then B leaves (%s)" % router.current)


func the_book_beside_it() -> void:
	var d: TitanDex = await open_with(TEAM + HOME, ["gnashor"])
	check(d.land.book.text == "All titans  10 / %d" % titans.count(), "the count takes in the card (%s)" % d.land.book.text)
	await tap(d.land.book)
	check(not d.in_land(), "All titans turns to the book")
	d.open_titan("gnashor")
	await wait_frames(2)
	check(d._book_spot.visible and d._book_spot._words.text == DexTeamSpot.ONLY_CARD and not d._book_spot.button.visible, "a card is only a card (%s)" % d._book_spot._words.text)
	d.open_titan("abyssa")
	await wait_frames(2)
	check(not d.detail.team_slot.visible, "one not caught has nothing there")
	d.open_titan("cinderpup")
	await wait_frames(2)
	check(d._book_spot._words.text == "You have 2" and d._book_spot.button.text == DexTeamSpot.FIND, "two cinderpups (%s)" % d._book_spot._words.text)
	await tap(d._book_spot.button)
	await wait_frames(3)
	check(d.in_land() and not d.detail.visible and tag_of("f6") != null, "Go to it: the stronger one's corner")
	await press_button(JOY_BUTTON_DPAD_UP)
	d.land.book.grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(not d.in_land() and d.grid.is_ancestor_of(focused()), "by controller the highlight is in the book (%s)" % focused())
	d._to_land.grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	check(d.in_land() and d.land.is_ancestor_of(focused()), "and back in Glimmerland (%s)" % focused())


## A kind they had and have no more (it grew up) is in the book, not in Glimmerland, and its page does not call it a card.
func one_that_grew_up() -> void:
	var d: TitanDex = await open_with([["blazehound", 14, "", 0], ["bubbo", 9, "", 0]])
	check(d.land.book.text == "All titans  3 / %d" % titans.count() and d.land.all_in_order().size() == 2, "three in the book, two in Glimmerland (%s)" % d.land.book.text)
	d.show_book()
	d.open_titan("cinderpup")
	await wait_frames(2)
	check(d._book_spot.is_visible_in_tree() and d._book_spot._words.text == DexTeamSpot.HAD_ONE and not d._book_spot.button.visible, "it says they had one (%s)" % d._book_spot._words.text)
	d.open_titan("blazehound")
	await wait_frames(2)
	check(d._book_spot._words.text == "You have one", "and of what it grew into they have one")
	d.detail.close()


func one_titan_alone() -> void:
	var d: TitanDex = await open_with([["cinderpup", 5, "", 0]])
	check(d.land.tags.size() == 1 and d.land.slots.size() == 1, "one titan, one on the team")
	await tap(tag_of("f0"))
	await wait_frames(3)
	check(d.own_page != null and d.own_spot._words.text == "On your team" and not d.own_spot.button.visible, "nobody to trade places with: no button")
	d.ask_swap("f0")
	check(d.swap == null, "and no question")
	await press_key(KEY_ESCAPE)
	await wait_frames(3)
	await tap(d.land.tabs["storm"])
	check(d.land.tags.is_empty() and d.land._empty.visible, "a corner nobody lives in says so")
	await press_button(JOY_BUTTON_DPAD_LEFT)
	await wait_frames(2)
	check(focused() == d.land.tabs["storm"], "the highlight has a place there too (%s)" % focused())
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(focused() == d.land.slots[0], "and gets to the team")


func sixty_of_them() -> void:
	var many: Array = TEAM.duplicate()
	for t: GameTitans.Titan in titans.all():
		many.append([t.id, 5, "", 0])
	var crowd: int = many.size() + 20  # twenty more of the fire titans, so that one corner is full
	for i: int in crowd - many.size():
		many.append(["cinderpup", 20 + i, "", 0])
	var d: TitanDex = await open_with(many)
	var met: Dictionary = {}
	for i: int in d.land.places.size():
		d.land.go(i)
		check(d.land.tags.size() <= LandCorner.MOST, "at most %d at a time (%d)" % [LandCorner.MOST, d.land.tags.size()])
		for tag: LandTag in d.land.tags:
			met[tag.titan.fighter.uid] = true
	check(met.size() == crowd, "all %d live somewhere (%d)" % [crowd, met.size()])
	d.land.go_to("fire")
	check(d.land._sign.text.ends_with(" 1 of 3") or d.land._sign.text.ends_with(" 1 of 4"), "the corner says there is more (%s)" % d.land._sign.text)
	d.land.go_to_titan("f59")
	check(tag_of("f59") != null, "and each can be gone to")
	check(d.land.all_in_order().size() == crowd and written().size() == crowd, "none lost")


## Everybody who is well strolls round its own spot, on the ground, and nobody walks into another.
func they_walk_about() -> void:
	var d: TitanDex = await open_with(TEAM + HOME)
	d.land.go_to("fire")
	await wait_frames(2)
	var from: Dictionary = {}
	var gone: Dictionary = {}
	for one: LandTitan in d.land.corner.titans:
		from[one] = one.at()
		gone[one] = 0.0
	var nearest: float = 9.0
	for i: int in 600:
		for one: LandTitan in d.land.corner.titans:
			one._process(1.0 / 30.0)
			gone[one] = maxf(gone[one], one.at().distance_to(from[one]))
			check(one.at().distance_to(one.home) <= LandTitan.ROAM[0] + 0.1, "round its own spot")
			for other: LandTitan in d.land.corner.titans:
				if other != one:
					nearest = minf(nearest, one.at().distance_to(other.at()))
	for one: LandTitan in gone:
		check(gone[one] > 0.4, "%s went for a walk (%.2f m)" % [one.fighter.title(), gone[one]])
	check(nearest > 0.7, "nobody walked into another (%.2f m)" % nearest)


func no_titans_no_land() -> void:
	var d: TitanDex = await open_with([], ["cinderpup"])
	check(d.land == null and not d.in_land() and d._to_land == null, "a game that never began opens on the book")
	d.open_titan("cinderpup")
	await wait_frames(2)
	check(d.detail.visible, "as before")
	d.detail.close()


func names_fit() -> void:
	var long: Array = TEAM.duplicate(true)
	long[0][2] = "WWMMWWMMWWMM"
	for wanted: Vector2i in SIZES + IPAD_SIZES:
		root.size = wanted
		var d: TitanDex = await open_with(long + HOME)
		await wait_frames(3)
		var whole := Rect2(Vector2.ZERO, d.size)
		for label: Label in visible_labels(d.land):
			check(text_fits(label) or label.text.contains("\n") or label.text_overrun_behavior == TextServer.OVERRUN_TRIM_ELLIPSIS, "%s: '%s' fits" % [wanted, label.text])
		for one: Control in [d.land.back, d.land.book, d.land._strip] + d.land.tabs.values() + d.land.slots:
			check(whole.encloses(one.get_global_rect()), "%s: %s is on the screen (%s)" % [wanted, one.name, one.get_global_rect()])
		check(absf(d.land._strip.get_global_rect().get_center().x - whole.get_center().x) < 2.0, "%s: the team is in the middle" % wanted)
	root.size = BASE_SIZE
