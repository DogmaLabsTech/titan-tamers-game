extends ChapterKit
## By a signpost with someone near (Kip, Tuck, Old Orbit): only one button shows, Talk or Travel, never one over the
## other, and a tap and the A button both do what it says; a step away the signpost still travels. Made-up save of its
## own, never the player's.


func run() -> void:
	if not await open_story("talk-or-travel", 5, team(2, 20)):
		return
	party().flags.append_array(["ch5_arrived", "tip_bike"])
	var met: Array[String] = []
	for place: String in GamePlaces.ORDER:
		await be_in(place)
		await calm()
		for id: String in story().figures:
			var figure: StoryFigure = story().figures[id]
			if StoryLife.area_of(story().book.who(id)) != place or not story().book.who(id).has("at"):
				continue
			var gap: Vector3 = travel().sign_spot() - figure.global_position
			if Vector2(gap.x, gap.z).length() < StoryLife.TALK_REACH + PlaceMaps.SIGN_REACH:
				met.append(id)
				await between(id, figure)
	check(met.size() >= 3, "people stand near the signposts (%s)" % [met])
	clear()
	finish()


func between(id: String, figure: StoryFigure) -> void:
	# In reach of both: a bit nearer to the person.
	var spot: Vector3 = travel().sign_spot().lerp(figure.global_position, 0.54)
	spot.y = figure.global_position.y
	await stand(spot)
	await one_button(id)
	await press_button(JOY_BUTTON_A)
	await until(func() -> bool: return story().box.is_open() or travel().panel.visible, "A to do something by " + id)
	check(story().box.is_open() and not travel().panel.visible, "%s: A talks, as the button says" % id)
	await talk_through("talking to " + id)
	await calm()
	await stand(spot)
	await one_button(id)
	await tap(story().talk_button)
	await until(func() -> bool: return story().box.is_open() or travel().panel.visible, "a tap to do something by " + id)
	check(story().box.is_open() and not travel().panel.visible, "%s: a tap talks, as the button says" % id)
	travel().close_panel()
	if story().box.is_open():
		await talk_through("talking to " + id)
	await calm()
	# The signpost's other side is out of the person's reach.
	var away: Vector3 = travel().sign_spot() + (travel().sign_spot() - spot).normalized() * 1.0
	await stand(Vector3(away.x, spot.y, away.z))
	check(travel().prompt.visible and not story().talk_button.visible, "%s: on the signpost's other side Travel shows" % id)
	await press_button(JOY_BUTTON_A)
	await steps(2)
	check(travel().panel.visible and not story().box.is_open(), "%s: and A travels there" % id)
	travel().close_panel()
	await steps(2)


func one_button(id: String) -> void:
	await steps(3)
	check(story().near == id and story().talk_button.visible, "%s: Talk shows by the signpost" % id)
	check(not travel().prompt.visible, "%s: Travel does not lie over Talk" % id)
