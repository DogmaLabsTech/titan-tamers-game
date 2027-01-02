extends ChapterKit
## Shellport's fishing post on a version 1 save. Walk away, stop the cast, miss a bite, try again and meet a wild titan.

const BANK: Vector2 = Vector2(-5.35, -47.85)


func run() -> void:
	var settings := GameSettings.new()
	GameAudio.of(root).settings = settings
	if not await open_story("fishing", 3, team(1, 12)):
		return
	check(not settings.easy_timing and party().coins == 500, "ordinary timing and the old save")
	check(not Fishing.by_post(story()), "no fishing at home")
	travel().go_now("shellport")
	await steps(5)
	check(not Fishing.by_post(story()) and game() == null, "no fishing at the bridge")
	var wild: WildLife = travel().place.wild
	the_places_pool(wild)
	await stand(travel().place.at(BANK))
	await rest_of_talk("a tip on reaching the wild")
	await calm()
	await steps(3)
	check(story().talk_button.visible and story().talk_button.name == "Fish", "the Talk button offers to fish")
	var pool: Array[String] = wild.pool
	wild.pool = ["vinelet"]
	await steps(3)
	check(story().talk_button.text == StoryLife.TALK_PROMPT, "no fishing without Water titans")
	wild.pool = pool
	await stand(travel().place.at(Vector2(-3.9, -48.85)))
	check(Fishing.by_post(story()), "room for the bike at the edge of the spot")
	await press_key(KEY_B)
	await steps(ceili(Tamer.MOUNT_TIME * 60.0) + 2)
	check(story().tamer.is_riding() and not Fishing.by_post(story()), "step off the bike to fish")
	await press_key(KEY_B)
	await until(func() -> bool: return not story().tamer.is_riding(), "off the bike")
	await stand(travel().place.at(Vector2(-3.25, -48.85)))
	check(story().talk_button.text == StoryLife.TALK_PROMPT and not story().tamer.held, "walking away gives Talk back")
	await stand(travel().place.at(BANK))
	var before: Dictionary = saved()
	await press_key(KEY_ENTER)
	check(game() != null and story().tamer.held and not wild.is_physics_processing(), "a cast holds the walk")
	if game() != null:
		await press_button(JOY_BUTTON_B)
		await free_to_walk()
		await miss_and_retry()
		check(saved() == before and fight() == null, "no cost for a miss or stopping")
		settings.easy_timing = true
		await a_bite(wild)
	clear()
	finish()


func game() -> Fishing:
	return story().get_node_or_null("Fishing") as Fishing


func the_places_pool(wild: WildLife) -> void:
	var water: Array[String] = Fishing.water_titans(wild)
	var expected: Array[String] = []
	for id: String in PlaceMaps.of("shellport")["pool"]:
		if GameTitans.of(root).get_titan(id).type == "water":
			expected.append(id)
	check(water == expected and not water.is_empty(), "only Water titans, with every chance in the pool")
	var original: Array[String] = wild.pool
	wild.pool = ["vinelet", "bubbo", "driplet", "bubbo"]
	check(Fishing.water_titans(wild) == ["bubbo", "driplet", "bubbo"], "two entries still get two chances")
	wild.pool = original
	check(PlaceTerrain.is_water(travel().place.data, Fishing.WATER), "the float lands in the river")


func free_to_walk() -> void:
	await until(func() -> bool: return game() == null, "the view to come back")
	await steps(3)
	check(not story().tamer.held and story().holds() == 0 and travel().place.wild.is_physics_processing(), "walking again")
	check(story().quests.shot == null and not travel().place.has_node("FishingLine"), "the view and the rod go back")


func miss_and_retry() -> void:
	await click(story().talk_button)
	if game() == null:
		check(false, "a click casts")
		return
	check(game().window == Fishing.BITE, "the usual time to pull")
	await press_key(KEY_SPACE)
	check(game().step == Fishing.Step.WAIT, "an early press lets the float go on bobbing")
	await until(func() -> bool: return game().step == Fishing.Step.DIP, "a dip")
	check(game().line.visible and game().pull.caption == "Pull!", "the float dips and asks for a press")
	await until(func() -> bool: return game().step == Fishing.Step.MISSED, "a missed bite")
	check(game().hint.accessibility_name == "It got away. Try again?" and not game().line.visible, "a miss offers another cast")
	await tap(game().pull)
	check(game().step == Fishing.Step.WAIT, "a finger casts again")
	check(not screen().stick().visible and not screen().get_node("RideButton").visible, "touch keeps the walk out of the way")
	await tap(game().stop)
	await free_to_walk()
	check(screen().stick().visible and screen().get_node("RideButton").visible, "the walk comes back for touch")


func a_bite(wild: WildLife) -> void:
	await tap(story().talk_button)
	if game() == null:
		check(false, "a tap casts")
		return
	check(game().window == Fishing.BITE * BattleRules.EASY_TIMING, "Easy timing gives the same extra share as a catch")
	await until(func() -> bool: return game().time >= game().dip_at + Fishing.BITE + 0.1, "the extra time")
	await press_button(JOY_BUTTON_A)
	if not await until(func() -> bool: return fight() != null, "a fight"):
		return
	var battle: Battle = fight().battle
	var foe: Fighter = battle.foe()
	check(not battle.gym and not battle.is_trainer() and Fishing.water_titans(wild).has(foe.species.id), "one of the river's own")
	check(foe.level >= wild.levels.x and foe.level <= wild.levels.y, "the place's usual levels")
	fight().time_scale = 6.0
	await until(func() -> bool:
		return battle.phase == Battle.Phase.CHOOSE and not fight().run_button.disabled and fight()._deaf <= 0.0, "a move")
	foe.take(foe.hp() - 1)
	check(battle.can_throw(), "a tired one can be caught")
	await tap(fight().run_button)
	if not await until(func() -> bool: return fight().popup_buttons.has_node("Leave") and fight()._deaf <= 0.0, "a way out"):
		return
	await tap(fight().popup_buttons.get_node("Leave"))
	await end_fight()
	await rest_of_talk("the healing tip after a first fight")
	await calm()
	await free_to_walk()
	check(saved().has("unknown_field"), "the old save keeps what the game did not know")
