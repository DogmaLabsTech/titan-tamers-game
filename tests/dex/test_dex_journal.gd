extends DexTest
## The player's own story with a kind. Real fights in Story Mode, then the book, on a file of its own.

var file: String
var save: GameSave


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/dex-journal.json" % checkout
	save = GameSave.of(root)
	router = GameRouter.of(root)
	titans = GameTitans.of(root)
	clear()
	save.use_file(file)
	await met_and_left()
	await the_book()
	old_fighters()
	growing_and_leaving()
	two_copies()
	a_pick_up_that_failed()
	odd_entries()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func note(id: String) -> Dictionary:
	return save.get_field("journal", {}).get(id, {})


func met_and_left() -> void:
	await router.go("story")
	await settle()
	var life: BattleLife = current_scene.get_node("BattleLife") as BattleLife
	var day: DayCycle = current_scene.get_node("World/DayCycle") as DayCycle
	check(save.get_field("journal") == null, "just starting has no journal")
	check(life.party.persist() == OK and save.get_field("journal") == null, "saving just the starter adds no journal")
	day.held = true
	day.time = 0.0
	Weather.force(Weather.RAIN)
	day.apply()
	life.wild.met.emit("vinelet", 3, false)
	var fight: BattleScreen = life.fight
	fight.time_scale = 6.0
	await wait_frames(3)
	await press_key(KEY_ESCAPE)
	check(await until(func() -> bool: return fight.popup.visible and fight._deaf <= 0.0), "Escape asks whether to leave")
	await click(fight.popup_buttons.get_node("Leave") as Button)
	check(await until(func() -> bool: return fight.popup_buttons.has_node("GoOn") and fight._deaf <= 0.0 and fight._settle <= 0.0), "the end card is ready")
	await tap(fight.popup_buttons.get_node("GoOn") as Button)
	await wait_frames(4)
	check(life.fight == null and not DexBook.caught_ids(save).has("vinelet"), "leaving does not unlock the kind")
	check(note("vinelet").get("area") == GamePlaces.HEARTHFIELD and note("vinelet").get("night") == true, "the place and night are kept")
	check(note("vinelet").get("weather") == Weather.RAIN and not note("vinelet").has("first"), "rain and no catch day")
	Weather.force("")
	day.time = 0.5
	day.apply()
	life.wild.met.emit("vinelet", 3, false)
	fight = life.fight
	await wait_frames(3)
	fight.battle.foe().take(fight.battle.foe().hp() - 1)
	fight.battle.rng.seed = 1
	fight.refresh()
	await tap(fight.ball_button)
	check(not note("vinelet").has("catches"), "a throw alone is not a catch")
	fight.end_catch(1.0)
	check(fight.battle.outcome == "caught", "the throw holds")
	check(note("vinelet").get("first") == Time.get_date_string_from_system(), "the day is kept with the catch")
	life.party.persist()
	check(note("vinelet").get("catches") == 1, "writing the end of the fight again counts once")
	fight._finish()
	await wait_frames(3)
	life.start_trainer("test", "Clover", [["mossling", 2], ["pebblump", 2], ["sparkit", 2]], 0)
	var battle: Battle = life.fight.battle
	battle.foe().take(battle.foe().max_hp())
	battle.play(0)
	battle.send_next()
	life.party.persist()
	check(note("mossling").has("area") and note("pebblump").has("area"), "both opponents that came out were met")
	check(note("sparkit").is_empty() and not note("pebblump").has("level"), "nothing for the one still waiting or for a trainer's level")
	life.fight._finish()
	await router.go(GameRouter.MENU)
	await settle()
	save.use_file(file)
	check(note("vinelet").get("weather") == Weather.RAIN and note("vinelet").get("night") == true, "the first meeting survived a second and a reload")


func the_book() -> void:
	save.add_titan("bubbo", "")
	var notes: Dictionary = save.get_field("journal")
	notes["driplet"] = {"area": "starfall-summit", "wild": true, "weather": "snow", "night": false}
	notes["blazehound"] = {"area": "lantern-hollow", "weather": "clear", "night": false, "first": "2026-12-28", "catches": 1234, "level": 50}
	save.add_titan("blazehound", "")
	notes["grovecolossus"] = {"level": 14}
	save.add_titan("grovecolossus", "")
	await router.go("dex")
	await settle()
	var dex: TitanDex = current_scene as TitanDex
	dex.show_book()
	await wait_frames(5)
	var page: DexDetail = dex.detail
	for size: Vector2i in SIZES:
		root.size = size
		await wait_frames(3)
		dex.open_titan("magmaw")
		check(not page.find_child("Journal", true, false), "no note for a kind never met")
		dex.open_titan("bubbo")
		await tap(page.tab_button("grows"))
		check(not page.find_child("Journal", true, false), "a card by itself is no meeting")
		dex.open_titan("driplet")
		await wait_frames(4)
		var clue: String = words(page)
		check(page.is_locked() and clue.contains("Summit Trail") and clue.contains("snowy day") and not clue.contains("Driplet"), "a meeting, still a mystery")
		dex.open_titan("vinelet")
		await click(page.tab_button("grows"))
		var full: String = words(page)
		check(full.contains("rainy night") and full.contains("First catch") and full.contains("Caught 1") and full.contains("Best level 3"), "the kind's own story (%s)" % full)
		await press_key(KEY_ESCAPE)
		await settle()
		check(not page.visible, "Escape goes back to the cards")
		dex.open_titan("blazehound")
		await wait_frames(3)
		for i: int in 4:
			await press_button(JOY_BUTTON_DPAD_RIGHT)
		await press_button(JOY_BUTTON_A)
		await wait_frames(3)
		check(page.tab == "grows" and words(page).contains("Dec 28, 2026"), "the controller finds the first day")
		await press_button(JOY_BUTTON_B)
		await settle()
		check(not page.visible, "the controller closes the page")
		dex.open_titan("grovecolossus")
		await tap(page.tab_button("grows"))
		for label: Label in visible_labels(page.find_child("Pages", true, false)):
			check(label.get_theme_font_size("font_size") >= 23, "even %s reads at 23 px or more" % label.text)
		page.close()
	await router.go(GameRouter.MENU)
	await settle()


func words(page: DexDetail) -> String:
	var journal: Control = page.find_child("Journal", true, false) as Control
	check(journal != null and journal.is_visible_in_tree(), "%s: the journal shows" % page.titan_id)
	if journal == null:
		return ""
	var sheet: Rect2 = (page.find_child("Pages", true, false) as Control).get_global_rect()
	var lines: PackedStringArray = []
	for label: Label in visible_labels(journal):
		check(sheet.grow(1.0).encloses(label.get_global_rect()) and label.get_theme_font_size("font_size") >= 23, "%s: the line fits the paper" % label.text)
		lines.append(label.text)
	return " ".join(lines)


func old_fighters() -> void:
	clear()
	save.use_file(file)
	save.set_field("fighters", [{"id": "bubbo", "level": 8, "uid": "one"}])
	save.set_field("daycare", {"titans": [{"fighter": {"id": "bubbo", "level": 12, "uid": "two"}, "xp": 0}]})
	save.set_field("kinds_had", ["bubbo", "zaplet"])
	save.save_game()
	var party: Party = Party.open(save, titans)
	var text: String = " ".join(party.journal.lines("bubbo"))
	check(text.contains("before the journal") and text.contains("Best level 12") and not text.contains("met"), "only what the old team and daycare prove")
	check(not party.journal.lines("zaplet").is_empty(), "even a kind traded away is remembered")
	check(save.get_field("journal") == null, "reading leaves an old save alone")
	party.journal.caught("bubbo")
	party.persist()
	check(not note("bubbo").has("area") and not note("bubbo").has("first") and note("bubbo").get("catches") == 1, "an old kind counts only later catches")


func growing_and_leaving() -> void:
	clear()
	save.use_file(file)
	var party: Party = Party.open(save, titans)
	var f: Fighter = Fighter.make(titans, "driplet", 4)
	party.fighters.append(f)
	party.journal.caught(f.id)
	party.persist()
	f.gain_xp(titans, BattleRules.XP_PER_LEVEL * 7)
	party.persist()
	check(note("driplet").get("level") == 5 and note("splashfin").get("level") == 10, "each stage keeps the level it reached")
	check(not note("splashfin").has("catches"), "growing up is no catch")
	party.take_fighter(f.uid)
	party.persist()
	save.use_file(file)
	check(note("tsunamaw").get("level") == 11, "a fighter that left keeps its best level")


func two_copies() -> void:
	var day: String = note("driplet")["first"]
	var first: Party = Party.open(save, titans)
	var second := GameSave.new()
	second.use_file(file)
	var other: Party = Party.open(second, titans)
	first.journal.caught("driplet")
	other.journal.caught("driplet")
	check(first.persist() == OK and other.persist() == OK, "both copies wrote")
	save.use_file(file)
	check(note("driplet").get("catches") == 3, "their catches add up once")
	check(note("driplet").get("first") == day and note("driplet").get("level") == 5, "the first day and best level stay")
	second.free()


func a_pick_up_that_failed() -> void:
	clear()
	save.use_file(file)
	save.set_field("fighters", [{"id": "bubbo", "level": 8, "uid": "one"}])
	save.set_field("daycare", {"titans": [{"fighter": {"id": "driplet", "level": 4, "uid": "two"}, "xp": BattleRules.XP_PER_LEVEL}]})
	save.save_game()
	var party: Party = Party.open(save, titans)
	var real: Callable = save.copy_file
	save.copy_file = func(_from: String, _to: String) -> Error: return ERR_FILE_CANT_WRITE
	check(Daycare.pick_up(party, "two").problem == Daycare.NOT_SAVED, "the pick-up fell through")
	save.copy_file = real
	party.persist()
	check(note("splashfin").is_empty() and note("driplet").get("level") == 4, "the pick-up left no level behind")


func odd_entries() -> void:
	clear()
	save.use_file(file)
	save.set_field("journal", {"bubbo": {"area": "unknown", "first": 7, "level": "high", "catches": -2, "later": 5}, "moonpup": 4})
	var party: Party = Party.open(save, titans)
	check(party.journal.lines("bubbo").is_empty(), "a bad entry invents nothing")
	party.journal.caught("bubbo")
	party.persist()
	save.use_file(file)
	check(note("bubbo").get("later") == 5 and save.get_field("journal").get("moonpup") == 4, "other fields and kinds stay")
