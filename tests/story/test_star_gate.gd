extends StarGateKit
## The star gate in the home meadow (StarGate), played on made-up saves. Phase 1: a player partway through the story
## sees it with a crest awake for each badge, shut; Look (keyboard, controller, touch, mouse) says why; the door does
## not let them in, by feet or by the travel code. Phase 2: a player who finished on an older version gets Rowan's
## message once, the goal names the gate, the door opens as they come near and walking through leads to Lantern Hollow;
## the gate there leads home, onto the gate's floor, and does not lead straight back in; the signposts never list it.


func run() -> void:
	if phase() == 1:
		await still_shut()
		next_phase()
	else:
		await open_for_a_champion()
		clear()
	finish()


func still_shut() -> void:
	if not await open_story("star-gate-save", 3, team(3, 20)):
		return
	await calm()
	check(not small_parts_shown(), "from the town its crests are not drawn")
	check(not GamePlaces.is_open(HOLLOW, party().badges, party().flags) and GamePlaces.why_closed(HOLLOW, party().badges, party().flags) == GamePlaces.GATE_SHUT,
			"the place beyond is closed, in words")
	check(not GamePlaces.opened(party().badges, party().flags).has(HOLLOW) and not GamePlaces.reachable(party().badges, party().flags).has(HOLLOW), "and no list has it")
	var floor_middle: Vector3 = StarGate.way_out(GamePlaces.HEARTHFIELD)
	await stand(floor_middle)
	screen().camera().snap()
	await rest_of_talk("a first tip")
	await calm()
	await steps(20)
	check(small_parts_shown(), "near it they are")
	check(home_gate().awake() == 2, "a crest is awake for each badge (%d)" % home_gate().awake())
	check(is_zero_approx(home_gate().opened) and home_gate().openings == 0, "the door stays shut")
	check(home_gate().prompt.visible and home_gate().prompt.text == "Look", "Look shows by the gate")
	check(Rect2(Vector2.ZERO, screen().size).encloses(home_gate().prompt.get_global_rect()), "on the screen (%s)" % home_gate().prompt.get_global_rect())
	var ways: Array[Callable] = [func() -> void: await press_key(KEY_ENTER), func() -> void: await press_button(JOY_BUTTON_A),
		func() -> void: await tap(home_gate().prompt), func() -> void: await click(home_gate().prompt)]
	for way: int in ways.size():
		check(home_gate().prompt.visible, "Look is there again (way %d)" % way)
		await ways[way].call()
		var said: String = await talk_through("looking at the gate")
		check(said.contains("shut tight") and said.contains("2 crests are awake") and said.contains("Finish your adventure first"), "it says why it is shut (way %d: %s)" % [way, said])
		await calm()
		await steps(4)
	for crests: int in 6:
		for words: String in StarGate.shut_words(crests):
			check(words.length() <= StoryBook.MAX_LINE, "it fits the box: %s" % words)
	_stick(Vector2(0.0, -1.0))
	await steps(90)
	await _let_go()
	check(travel().area == GamePlaces.HEARTHFIELD and not travel().travelling(), "walking at the door leads nowhere")
	check(screen().tamer().global_position.z > home_gate().global_position.z, "the door blocks the way (%s)" % screen().tamer().global_position)
	check(not travel().go_through(HOLLOW), "and no trip can be asked for")
	await shut_in_the_gorge()


## The second gate, in the river gorge, is as shut, and says so in the same way.
func shut_in_the_gorge() -> void:
	await be_in("shellport")
	await stand(StarGate.way_out("shellport"))
	screen().camera().snap()
	await rest_of_talk("a first tip")
	await calm()
	await steps(20)
	check(gate() != null and gate().to == COVE and gate().awake() == 2 and is_zero_approx(gate().opened), "a second gate stands in the gorge, shut")
	check(gate().prompt.visible, "with Look by it")
	await press_key(KEY_ENTER)
	var said: String = await talk_through("looking at the second gate")
	check(said.contains("2 crests are awake"), "which says why (%s)" % said)
	await calm()
	await be_in("galecrest")
	await stand(StarGate.way_out("galecrest"))
	await steps(20)
	check(gate() != null and gate().to == SHELF and is_zero_approx(gate().opened), "a third stands on Windy Pass, as shut")
	await be_in("cinder-hollow")
	await stand(StarGate.way_out("cinder-hollow"))
	await steps(20)
	check(gate() != null and gate().to == DEEP and is_zero_approx(gate().opened), "and a fourth on the mountain's crest")
	await be_in("starfall-summit")
	await stand(StarGate.way_out("starfall-summit"))
	await steps(20)
	check(gate() != null and gate().to == GARDEN and gate().awake() == 0 and is_zero_approx(gate().opened), "the last one, on the summit, wakes for guardians, not for badges")


func open_for_a_champion() -> void:
	await open_story("star-gate-save", 3, [])
	await open_again(finished_save(["beat_clover"]))
	var said: String = await talk_through("Rowan's message")
	check(said.contains("star gate") and said.contains("Whisper Meadow"), "an older finished save gets Rowan's message (%s)" % said)
	await calm()
	check(saved_flags().has("gate_told") and saved().get("unknown_field") is Dictionary, "it is saved, and so is what this version does not know")
	check(title().contains("star gate"), "the goal line names the gate (%s)" % title())
	await stand(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	await press_key(KEY_ENTER)
	await steps(2)
	check(travel().panel.visible and travel().choices.get_node_or_null("LanternHollow") == null, "no signpost lists the place beyond")
	await press_key(KEY_ESCAPE)
	await steps(2)

	life().wild.process_mode = Node.PROCESS_MODE_DISABLED  # No wild titan on the way.
	await stand(StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(0.6, 0.0, 8.0))
	screen().camera().snap()
	await rest_of_talk("a first tip")
	await calm()
	check(home_gate().awake() == 5 and is_zero_approx(home_gate().opened), "five crests awake, the door shut from afar")
	await walk_to(home_gate().global_position + Vector3(0.0, 0.0, -0.2), "through the gate", func() -> bool: return travel().travelling())
	check(home_gate().openings == 1 and not home_gate().prompt.visible, "the door sank as the tamer came near")
	await until(func() -> bool: return travel().area == HOLLOW and not travel().travelling(), "the trip through the gate")
	check(travel().area == HOLLOW and travel().place != null and travel().place.gate != null, "it leads to Lantern Hollow")
	check(PlaceMaps.contains(HOLLOW, screen().tamer().global_position), "inside it (%s)" % screen().tamer().global_position)
	said = await talk_through("the arrival")
	check(said.contains("Lantern Hollow"), "which says its name (%s)" % said)
	await calm()
	check(saved_flags().has("hollow_found") and title().contains("lanterns"), "the next goal is the lanterns (%s)" % title())
	await steps(60)
	check(travel().area == HOLLOW, "and does not lead straight back")

	await walk_to(PlaceMaps.start(HOLLOW) + Vector3(0.0, 0.0, -2.0), "a step in")
	await walk_to(gate().global_position + Vector3(0.0, 0.0, 0.2), "home through the gate", func() -> bool: return travel().travelling())
	await until(func() -> bool: return travel().area == GamePlaces.HEARTHFIELD and not travel().travelling(), "the trip home")
	check(screen().tamer().global_position.distance_to(StarGate.way_out(GamePlaces.HEARTHFIELD)) < 0.4, "home on the gate's floor (%s)" % screen().tamer().global_position)
	life().wild.process_mode = Node.PROCESS_MODE_DISABLED
	await nothing_replays("the way home")
	check(travel().area == GamePlaces.HEARTHFIELD, "and not straight back in")
	await walk_to(StarGate.way_out(GamePlaces.HEARTHFIELD) + Vector3(0.0, 0.0, 6.4), "away from the gate")
	await until(func() -> bool: return is_zero_approx(home_gate().opened), "the door to rise again")
	await open_again()
	await nothing_replays("Rowan's message")


func small_parts_shown() -> bool:
	return home_gate()._small.size() == 12 and home_gate()._small.all(func(part: MeshInstance3D) -> bool: return part.visible)
