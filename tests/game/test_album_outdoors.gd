extends ChapterKit
## A walk together and one alone, a rematch, and the shower when the wild titan came out.


func run() -> void:
	GameAudio.of(root).settings = GameSettings.new()
	if not await open_story("album-outdoors", 2, team(2, 12)):
		return
	await steps(8)
	await walks()
	GameInput.of(root).last_kind = GameInput.TOUCH
	await wild(Weather.RAIN, "vinelet*", false)
	check(party().album.stickers.has("night") and not party().album.stickers.has("night_catch"), "met without catching")
	check(not party().album.stickers.has("rain"), "no sticker for running away in the rain")
	await wild(Weather.CLEAR, "vinelet", true)
	check(not party().album.stickers.has("rain") and not party().album.stickers.has("night_catch"), "a plain catch in dry weather")
	await wild(Weather.RAIN, "vinelet*", true)
	await wild(Weather.SNOW, "vinelet", true)
	await rematches()
	for id: String in ["night", "night_catch", "rain", "snow", "rematch1", "rematch10", "buddy"]:
		check(saved()["album"]["stickers"].get(id) == Time.get_date_string_from_system(), "earned and kept " + id)
	Weather.force("")
	finish()
	clear()


func walks() -> void:
	var settings: GameSettings = GameAudio.of(root).settings
	var book: TamerAlbum = party().album
	settings.walk_with_titan = false
	await steps(4)
	await walk()
	check(book.counts["steps"] > 0 and book.counts["buddy_steps"] == 0, "a walk alone")
	settings.walk_with_titan = true
	await steps(8)
	book.counts["buddy_steps"] = 499
	await walk()
	check(party().persist() == OK and book.stickers.has("buddy"), "a walk together")


func walk() -> void:
	var key := InputEventKey.new()
	key.physical_keycode = KEY_W
	key.pressed = true
	await send(key)
	await steps(45)
	key = key.duplicate() as InputEventKey
	key.pressed = false
	await send(key)
	await steps(10)


func wild(kind: String, id: String, catch_it: bool) -> void:
	var day := screen().get_node("World/DayCycle") as DayCycle
	Weather.force(kind)
	day.apply()
	life().start_fight([Fighter.make(party().titans, id, 2)], false, "A wild titan!")
	var b: Battle = fight().battle
	Weather.force(Weather.CLEAR)
	day.apply()
	if catch_it:
		b.foe().take(b.foe().max_hp() - 1)
		check(b.throw_ball(), "the ball flies")
		b.rng.seed = 1
		check(b.land_calm(1.0), "caught in " + kind)
	else:
		b.run_away()
	life()._keep()
	life()._on_finished(b.outcome)
	await steps(3)


func rematches() -> void:
	var book: TamerAlbum = party().album
	for i: int in 2:
		check(life().start_trainer("clover", "Clover", [["vinelet", 1]], 0), "fight Clover")
		var b: Battle = fight().battle
		b.foe().take(b.foe().max_hp() - 1)
		b.play(0)
		check(b.outcome == "won", "win against Clover")
		life()._keep()
		life()._keep()
		life()._on_finished(b.outcome)
		await steps(3)
		check(book.counts["rematches"] == i, "the first fight is no rematch and two writes count once")
	book.counts["rematches"] = 9
	var gym: Battle = Battle.start(party(), [Fighter.make(party().titans, "vinelet", 1)], true)
	gym.foe().take(gym.foe().max_hp() - 1)
	gym.play(0)
	check(gym.had_badge and party().persist() == OK, "a tenth win, at a gym")
