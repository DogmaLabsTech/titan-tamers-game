extends LandTest
## The detail belongs to one titan. The same kind at home has no hearts on its page.


func run() -> void:
	save_named("dex-hearts")
	var d: TitanDex = await open_with(TEAM + HOME)
	d.party.fighters[0].befriend(1600)
	d.party.fighters[6].befriend(2100)
	await press_button(JOY_BUTTON_DPAD_UP)
	d.land.go_to_titan("f0")
	await wait_frames(3)
	await press_button(JOY_BUTTON_A)
	await wait_frames(3)
	var spot: DexTeamSpot = d.own_spot
	check(spot._hearts.visible and spot._hearts.count == 3, "this one's three hearts")
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(5)
		check(spot.get_global_rect().encloses(spot._hearts.get_global_rect()), "all five fit at %s" % size)
		check(not spot._hearts.get_global_rect().intersects(spot.button.get_global_rect()), "room for the swap button")
	await press_button(JOY_BUTTON_B)
	await wait_frames(5)
	d.open_own("f6")
	await wait_frames(3)
	check(not d.own_spot._hearts.visible, "at home")
	await tap(d.own_spot.button)
	await wait_frames(4)
	await tap(d.swap.cards[1])
	await wait_frames(6)
	check(d.own_spot._hearts.visible and d.own_spot._hearts.count == 4, "the hearts come with it when it joins")
	await press_key(KEY_ESCAPE)
	await wait_frames(5)
	d.show_book()
	d.open_titan("cinderpup")
	await wait_frames(3)
	check(d._book_spot._hearts.visible and d._book_spot._hearts.count == 4, "its page in the book")
	d.open_titan("bubbo")
	check(not d._book_spot._hearts.visible, "no hearts left behind on a different page")
	await router.go(GameRouter.MENU)
	await settle()
	clear()
