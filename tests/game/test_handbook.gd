extends GameTest
## The handbook on an old save and a full one. Nothing read or played here changes the story.

const OLD: String = '{"version":1,"titans":[],"hero_name":"Mio","mystery":7,"flags":["road_shellport"]}'
var file: String
var menu: PauseMenu
var audio: GameAudio
var party: Party


func run() -> void:
	file = "user://tests/%s/handbook.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string(OLD)
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	audio = GameAudio.of(root)
	audio.use_settings_file(file + ".settings")
	audio.crossfade_time = 0.0
	await GameRouter.of(root).go("story")
	await settle()
	menu = current_scene.get_node("PauseMenu") as PauseMenu
	party = menu.party
	await early_pages()
	await meet_a_foe()
	if menu.life.fight != null:
		return
	await read_again()
	await films()
	await tunes()
	await full_pages()
	await GameRouter.of(root).go(GameRouter.MENU)
	await settle()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".settings"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func top() -> PauseHandbook:
	return menu.stack[-1] as PauseHandbook


func pick(id: String) -> Button:
	return top().get_node("Grid/" + id) as Button


func rest() -> void:
	await create_timer(MenuLook.ARRIVE_TIME + 0.08).timeout


func early_pages() -> void:
	check(party.save.get_field("handbook") == null and audio.current == "town", "the old game opens as usual")
	check(TamerHandbook.tips(party).is_empty() and TamerHandbook.types(party) == ["fire"], "only the starter's type")
	check(not TamerHandbook.tunes(party).has("river"), "an open road gives no tune")
	party.badges.append(GameGyms.FIRST)
	check(TamerHandbook.types(party).has("nature") and TamerHandbook.tunes(party).has("gym"), "an old badge remembers the leader's team and tune")
	party.badges.erase(GameGyms.FIRST)
	await press_button(JOY_BUTTON_START)
	menu.go_to_tab("Settings")
	await rest()
	for i: int in 5:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	for i: int in 3:
		await press_button(JOY_BUTTON_DPAD_RIGHT)
	check(root.gui_get_focus_owner() == (menu.stack[-1] as PauseSettings).handbook_button, "a controller reaches Handbook")
	await press_button(JOY_BUTTON_A)
	await rest()
	check(pick("Tips").has_focus() and paused, "Tips first, the world still")
	await press_key(KEY_ENTER)
	check(top().has_node("Note") and menu.back_button.has_focus(), "no tips yet, Back takes the highlight")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_RIGHT)
	await press_key(KEY_ENTER)
	check(top().has_node("fire") and not top().has_node("nature"), "no unseen match")
	await press_key(KEY_ESCAPE)
	await rest()
	await tap(pick("Films"))
	check(not top().has_node("Grid/Credits"), "no credits yet")
	await press_button(JOY_BUTTON_START)
	check(not paused and FileAccess.get_file_as_string(file) == OLD, "looking alone wrote nothing")


func meet_a_foe() -> void:
	var life: BattleLife = menu.life
	var team: Array[Fighter] = [Fighter.make(party.titans, "bubbo", 3), Fighter.make(party.titans, "zaplet", 3)]
	life.start_fight(team, false, "Hello!")
	life.fight.time_scale = 5.0
	await create_timer(0.6).timeout
	await press_key(KEY_ESCAPE)
	await create_timer(BattleScreen.DEAF + 0.1).timeout
	await choose("Leave")
	await choose("GoOn")
	await wait_frames(5)
	var save: GameSave = party.save
	check(save.load_game() == OK and save.get_field("mystery") == 7, "the old save keeps its own fields")
	var again: Party = Party.open(save, party.titans)
	check(TamerHandbook.types(again) == ["fire", "water"], "even after running away, only the foe met")
	check(TamerHandbook.tunes(again).has("fight") and TamerHandbook.tunes(again).has("town"), "both tunes are remembered")


func choose(id: String) -> void:
	for i: int in 500:
		var b := menu.life.fight.popup_buttons.get_node_or_null(id) as Button
		if b != null and b.is_visible_in_tree() and not b.disabled:
			await wait_frames(3)
			await click(b)
			return
		await process_frame
	check(false, "the fight offers " + id)


func open_book() -> void:
	await press_key(KEY_ESCAPE)
	menu.go_to_tab("Settings")
	await rest()
	await click((menu.stack[-1] as PauseSettings).handbook_button)
	await rest()


func read_again() -> void:
	party.set_flag("tip_move")
	party.set_flag("tip_bike")
	await open_book()
	await tap(pick("Tips"))
	await rest()
	check(top().get_node("Grid").get_child_count() == 2, "two triggers for moving give one tip, no unseen tips")
	var card := top().get_node("Grid/tip_bike") as Control
	var words := card.find_child("Words", true, false) as Label
	check(words.text.contains(PadLayout.name_of("y")) and words.text.begins_with("Press the bike"), "the bike button in use")
	var picture := card.find_child("Icon", true, false) as TextureRect
	check(picture.texture == TalkFace.of(TalkFace.TIP).emblem, "the story's own tip picture")
	await tap(menu.back_button)
	await rest()
	await click(pick("Types"))
	await rest()
	check(top().get_node("water").find_child("fire", true, false) != null, "a Water move is strong against Fire")
	check(top().get_node("fire").find_child("nature", true, false) == null, "the other side is hidden too")
	await click(menu.back_button)
	await rest()


func films() -> void:
	party.set_flag(StoryLife.GAME_COMPLETE)
	var at: Vector3 = menu.screen.tamer().global_position
	var before: Array = party.flags.duplicate()
	await tap(pick("Films"))
	await rest()
	var page: PauseHandbook = top()
	if page.has_node("Grid/Opening"):
		await tap(pick("Opening"))
		var film := page.show.get_node("OpeningFilm") as OpeningFilm
		check(film.player.is_playing() and str(film.lines).contains("Mio"), "the opening plays with the player's name")
		await press_button(JOY_BUTTON_START)
		await press_key(KEY_E)
		await press_key(KEY_ESCAPE)
		check(page.show != null and paused and top() == page, "short presses never reach the menu")
		var key := InputEventKey.new()
		key.keycode = KEY_ESCAPE
		key.physical_keycode = KEY_ESCAPE
		key.pressed = true
		await send(key)
		await create_timer(HoldToSkip.HOLD + 0.15).timeout
		key.pressed = false
		await send(key)
		check(page.show == null and top() == page and paused, "holding Skip returns to Films")
	await click(pick("Credits"))
	var credits := page.show as CreditsRoll
	check(credits.hero == "Mio" and page.player.stream == audio.stream(CreditsRoll.TUNE), "the credits and their tune")
	await press_button(JOY_BUTTON_B)
	check(page.show != null, "the first second cannot be skipped")
	await create_timer(CreditsRoll.SKIP_AFTER).timeout
	await tap(credits.catcher)
	check(page.show == null and top() == page and not audio.music_player().stream_paused, "a tap ends the roll and brings the music back")
	check(menu.screen.tamer().global_position == at and party.flags == before and paused, "the tamer and the story stayed put")
	await press_key(KEY_ESCAPE)
	await rest()


func tunes() -> void:
	await click(pick("Tunes"))
	await rest()
	audio.crossfade_time = 2.0
	audio.music("wild")
	var story: AudioStreamPlayer = audio.music_player()
	check(top().player == null and not story.stream_paused, "nothing starts just by looking")
	await tap(pick("fight"))
	var at: float = story.get_playback_position()
	var level: float = story.volume_db
	check(top().player.playing and top().player.stream == audio.stream("fight") and story.stream_paused, "only the picked tune plays")
	await click(pick("town"))
	check(top().player.stream == audio.stream("town") and pick("town").button_pressed, "a click changes the tune")
	await tap(top().find_child("Stop", true, false) as Button)
	check(not top().player.playing and story.stream_paused and top().buttons.get_pressed_button() == null, "Stop leaves silence")
	await create_timer(0.25).timeout
	check(absf(story.get_playback_position() - at) < 0.1, "the old player kept its place")
	check(story.volume_db == level, "the fade waits too")
	await press_key(KEY_ESCAPE)
	check(audio.music_player() == story and not story.stream_paused and story.playing, "Back resumes it")
	await rest()
	check(story.volume_db > level, "the fade carries on")
	audio.crossfade_time = 0.0
	audio.music("")
	await tap(pick("Tunes"))
	await rest()
	await tap(pick("fight"))
	await press_button(JOY_BUTTON_Y)
	check(menu.stack[-1] is PauseControls and audio.music_player() == null, "the shortcut to Controls brings back silence")
	await press_button(JOY_BUTTON_B)
	await rest()
	audio.music("town")
	story = audio.music_player()
	await tap(pick("fight"))
	await press_key(KEY_Q)
	check(menu.current == "Album" and not story.stream_paused, "turning the page restores it too")
	await press_button(JOY_BUTTON_START)


func full_pages() -> void:
	for tip: Dictionary in StoryBook.shared().tips:
		party.set_flag(StoryBook.tip_flag(tip))
	for piece: String in GameAudio.LOOPS:
		party.handbook["tune:" + piece] = true
	for type: String in GameTheme.TYPE_COLORS:
		party.handbook["type:" + type] = true
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(4)
		await open_book()
		for page: String in ["Tips", "Types", "Films", "Tunes"]:
			await tap(pick(page))
			await rest()
			for c: Control in top().find_children("*", "Control", true, false):
				check(menu.holder.get_global_rect().grow(1.0).encloses(c.get_global_rect()), "%s %s fits at %s" % [page, c.name, size])
			if page == "Types":
				for type: String in BattleRules.BEATS:
					check(top().get_node(type).find_child(BattleRules.BEATS[type], true, false) != null, "the battle rule for " + type)
			if page == "Tunes":
				check(top().get_node("Grid").get_child_count() == GameAudio.LOOPS.size(), "each tune once")
				check(pick("river_wild").text == GamePlaces.wild_name("shellport"), "the map's name for the wild")
				await tap(pick("river_wild"))
				await press_button(JOY_BUTTON_START)
				check(not paused and not audio.music_player().stream_paused, "Start closes the book and resumes the story")
			else:
				await tap(menu.back_button)
				await rest()
