extends ChapterKit
## A new player's opening (Opening): after the name comes the dream, then the hero wakes up at home and the player has
## them; Grandpa Rowan at the table gives the first balls. A short press moves on a line and never skips; only holding
## does, by keyboard, controller and finger. It plays once: not after it is over, not for a save with a story; a game
## closed in the middle starts it over. Made-up saves of its own, never the player's.
## Phases: 1 keyboard, 2 controller, 3 touch, 4 a beat's film and every pose, 5 old saves, then the whole opening
## as a film (OpeningFilm; the rest leave it out and see the game's own pictures).

const CLIP: String = "res://tests/story/opening_clip.ogv"


func run() -> void:
	router = GameRouter.of(root)
	router.fade_time = 0.0
	StoryLife.in_scripts = true
	Opening.in_scripts = true
	Opening.with_film = false
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/opening-%d.json" % [checkout, phase()]
	clear()
	match phase():
		1:
			words()
			await keyboard()
		2:
			await controller()
		3:
			await touch()
		4:
			await film()
			await poses()
		5:
			await old_saves()
			clear()
			Opening.with_film = true
			await whole_film()
	if phase() < 5:
		next_phase()
	await router.go("menu")
	clear()
	Opening.in_scripts = false
	Opening.with_film = true
	finish()


func words() -> void:
	var book: OpeningBook = OpeningBook.open()
	var wrong: Array[String] = book.validate(StoryBook.open())
	check(wrong.is_empty(), "the opening's file has no mistakes (%s)" % [wrong])
	var professor: String = str(book.professor["name"])
	var said: Array[String] = []
	for beat: Dictionary in book.dream:
		for line: Dictionary in OpeningBook.lines(beat["say"], professor, "Mio"):
			said.append(line["text"])
	for line: Dictionary in book.film:
		said.append(str(line["text"]))
	check(not "".join(said).contains(professor.get_slice(" ", 1)), "the professor's name is written in one place only")
	book.dream[0]["shot"] = "nowhere"
	check(book.validate(StoryBook.open()).size() == 1, "a shot that is not there is found")


## Story Mode opened on `file` by a player whose name is `hero` ("" for none yet).
func enter(hero: String = "Mio") -> void:
	if not hero.is_empty():
		write({"version": 1, "titans": [], HeroName.FIELD: hero})
	GameSave.of(root).use_file(file)
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	story().box.speed_override = 6.0


func opening() -> Opening:
	return story().opening


func part(what: String) -> bool:
	return await until(func() -> bool: return opening() != null and opening().part == what, "the opening's part '%s'" % what)


func line_up() -> bool:
	return await until(func() -> bool: return opening() != null and opening().box.is_open(), "a line of the opening")


func hold_key(key: Key, seconds: float) -> void:
	for down: bool in [true, false]:
		var e := InputEventKey.new()
		e.physical_keycode = key
		e.keycode = key
		e.pressed = down
		await send(e)
		if down:
			await create_timer(seconds).timeout


func hold_button(button: JoyButton, seconds: float) -> void:
	for down: bool in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = button
		e.pressed = down
		await send(e)
		if down:
			await create_timer(seconds).timeout


func hold_finger(control: Control, seconds: float) -> void:
	for down: bool in [true, false]:
		var e := InputEventScreenTouch.new()
		e.position = centre_of(control)
		e.pressed = down
		await send(e)
		if down:
			await create_timer(seconds).timeout


## The player has the tamer now: at home, on their feet, seen by the game's own camera.
func awake(how: String) -> void:
	await until(func() -> bool: return story().opening == null, "the opening to be over (%s)" % how)
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	check(doors.trip == BuildingDoors.Trip.INSIDE and doors.building == "home", "the hero is at home (%s)" % how)
	check(screen().camera().current and screen().tamer().look().visible, "the game's camera is back and the tamer is seen (%s)" % how)
	check((screen().get_node("World") as Node3D).visible, "the world is drawn again")
	check(saved_flags().has(Opening.FLAG), "waking up is saved (%s)" % [saved_flags()])
	var lamp: OmniLight3D = screen().get_node("World/Rooms/Home/Lamp") as OmniLight3D
	check(lamp.light_energy > 0.5, "the room's lamp is as bright as before (%.2f)" % lamp.light_energy)
	var tip: String = await talk_through("the first tip")
	check(tip.begins_with("Tip: Move"), "the first tip says how to move (%s)" % tip)
	await calm()
	check(not screen().tamer().held and story().holds() == 0, "the player has the tamer (%s)" % how)
	check(title() == "Talk to Grandpa Rowan", "the goal is Grandpa Rowan (%s)" % title())
	check((screen().get_node("PauseMenu") as PauseMenu).visible and (screen().get_node("Title") as Label).visible, "Pause and the goal line are back")


func keyboard() -> void:
	HeroNameScreen.in_scripts = true
	await enter("")
	check(opening() != null and opening().veil(&"lids") == 1.0, "the screen is dark behind the name")
	check(story().name_screen != null and opening().part.is_empty(), "the name comes before the dream")
	story().name_screen.field.text = "Mio"
	await press_key(KEY_ENTER)
	HeroNameScreen.in_scripts = false
	await part("dream")
	check(not (screen().get_node("World") as Node3D).visible, "the town is not drawn behind the dream")
	await line_up()
	check(opening().hold.label.text == "Hold Esc to skip", "Skip names the key (%s)" % opening().hold.label.text)
	# A short press only moves on, whatever it is.
	await press_key(KEY_ESCAPE)
	check(opening().part == "dream" and not opening().box.typing(), "a short Escape shows the whole line and skips nothing")
	await press_key(KEY_ENTER)
	await line_up()
	check(opening().beat == 0 and opening().box.who_label.text == str(opening().book.professor["name"]), "Enter goes on to the professor's words")
	await hold_key(KEY_ESCAPE, 0.5)
	check(opening().part == "dream", "half a second is not enough to skip")
	await press_key(KEY_P)
	check(not (screen().get_node("PauseMenu") as PauseMenu).is_open(), "nothing else hears a key")
	# Read to the end.
	var beats: int = opening().book.dream.size()
	while opening().part == "dream" and opening().beat < beats:
		if opening().box.is_open():
			await press_key(KEY_ENTER)
		else:
			await process_frame
	await part("asleep")
	check(opening().stage == null, "the dream's stage is gone")
	check(opening().wake != null and opening().wake.camera.current and opening().wake.pose != null, "the hero lies in bed before the camera")
	check(not screen().tamer().look().visible, "and is not standing in the room as well")
	await line_up()
	check(opening().box.text_label.text == "Mio! Wake up, sleepyhead!" and opening().box.who_label.text == "Grandpa Rowan", "Grandpa Rowan calls them by name (%s)" % opening().box.text_label.text)
	while opening().box.is_open():
		await press_key(KEY_SPACE)
	await part("waking")
	await awake("read to the end")
	await rowan_gives()
	await enter_again("after it is over")


## Grandpa Rowan at the table: the first balls and potions, once.
func rowan_gives() -> void:
	var balls: int = party().balls
	await stand((screen().get_node("RoomLife") as RoomLife).counter_spot("home"))
	check(story().near == "rowan", "Grandpa Rowan is there to talk to")
	await press_key(KEY_ENTER)
	var said: String = await talk_through("Rowan's welcome")
	check(said.contains("Mio, you are a titan tamer now!"), "he says it by name (%s)" % said)
	await calm()
	check(party().balls == balls + 5 and party().item_count("potion") == 2 and party().has_flag("met_rowan"), "he gives 5 balls and 2 potions (%d, %d)" % [party().balls - balls, party().item_count("potion")])
	check(title() == "Go through the north gate and catch a titan", "the goal goes on (%s)" % title())
	await out_of_room()
	await walk_off()
	await nothing_replays("nobody welcomes them twice")


## A few steps from the home's door into the town (north would be back in).
func walk_off() -> void:
	var at: Vector3 = screen().tamer().global_position
	for i: int in 6:
		at.z += 0.5
		screen().tamer().place_at(at, PI)
		await physics_frame


func enter_again(when: String) -> void:
	GameSave.of(root).use_file(file)
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	check(story().opening == null, "no opening " + when)
	await nothing_replays(when)


func controller() -> void:
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await enter()
	await part("dream")
	await line_up()
	check(opening().hold.label.text == "Hold B to skip", "Skip names the button (%s)" % opening().hold.label.text)
	await press_button(JOY_BUTTON_START)
	check(not (screen().get_node("PauseMenu") as PauseMenu).is_open(), "Start opens nothing")
	await press_button(JOY_BUTTON_B)
	check(opening().part == "dream" and current_scene is StoryScreen, "a short B skips nothing and leaves nothing")
	await press_button(JOY_BUTTON_A)
	# Closed in the middle: it starts over the next time.
	check(not saved_flags().has(Opening.FLAG), "nothing is saved before the end")
	await router.go("menu")
	await settle()
	await router.go("story")
	await settle()
	check(opening() != null, "left in the middle, it plays again")
	await part("dream")
	await line_up()
	await hold_button(JOY_BUTTON_B, 1.15)
	await part("asleep")
	await hold_button(JOY_BUTTON_B, 1.15)
	await awake("B held twice")
	# Out of the door without a word to him: he comes after them.
	await out_of_room()
	await walk_off()
	var said: String = await talk_through("Rowan comes after them")
	check(said.contains("Wait for me! Mio, you are a titan tamer now!"), "Grandpa Rowan comes out (%s)" % said)
	await calm()
	check(party().has_flag("met_rowan") and party().item_count("potion") == 2, "and gives them the same")


func touch() -> void:
	await enter()
	await part("dream")
	await line_up()
	await tap(opening().box.catcher)
	check(opening().hold.label.text == "Hold to skip", "Skip is for a finger (%s)" % opening().hold.label.text)
	await tap(opening().hold.button)
	check(opening().part == "dream", "a tap on Skip is not enough")
	var words_now: String = opening().box.text_label.text
	await tap(opening().box.catcher)
	await tap(opening().box.catcher)
	check(opening().box.text_label.text != words_now, "taps on the picture move on")
	var skip: Rect2 = opening().hold.button.get_global_rect()
	check(Rect2(Vector2.ZERO, root.get_visible_rect().size).encloses(skip) and minf(skip.size.x, skip.size.y) >= 80.0, "Skip is on the screen and big enough for a finger (%s)" % skip)
	await hold_finger(opening().hold.button, 1.15)
	await part("asleep")
	await hold_finger(opening().hold.button, 1.15)
	await awake("a finger held twice")


## A film in the place of a beat's picture, and none where its file is missing.
func film() -> void:
	check(OpeningBook.clip_of({"clip": "not-there"}).is_empty() and OpeningBook.clip_of({}).is_empty(), "a film that is not there is left out")
	await enter()
	await part("dream")
	opening().book.dream[1]["clip"] = CLIP
	while opening().beat == 0:
		if opening().box.is_open():
			await press_key(KEY_ENTER)
		else:
			await process_frame
	await line_up()
	check(opening().film.visible and opening().film.is_playing(), "the second beat plays its film")
	await wait_frames(6)
	var film_at := Rect2(opening().film.position, opening().film.size)
	var room := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	check(film_at.grow(1.0).encloses(room), "it fills a 4:3 screen (%s in %s)" % [film_at, room])
	check(absf(film_at.size.aspect() - 320.0 / 180.0) < 0.02, "and is not squeezed (%.2f)" % film_at.size.aspect())
	while opening().beat == 1:
		if opening().box.is_open():
			await press_key(KEY_ENTER)
		else:
			await process_frame
	check(not opening().film.visible, "the next beat has the game's own picture again")
	opening().skip()
	await part("asleep")


## The hero's moves: asleep with eyes shut, up with them open, fists at the eyes, never a hand in the wrong place.
func poses() -> void:
	var wake: WakeScene = opening().wake
	var pose: SleepyPose = wake.pose
	var bones: Skeleton3D = pose.skeleton
	wake.pose_at(-1.0, 0.0)
	var head: Vector3 = _at(bones, "head")
	check(WakeScene.lids_at(-1.0) == 1.0 and WakeScene.lids_at(WakeScene.DONE) == 0.0, "asleep with the eyes shut, awake with them open")
	check(head.z < _at(bones, "hips").z - 0.4 and absf(head.y - _at(bones, "hips").y) < 0.35, "asleep they lie on their back, head to the wall")
	wake.pose_at(WakeScene.RUBS, 0.0)
	check(_at(bones, "head").y > _at(bones, "hips").y + 0.45, "then they sit up")
	for t: float in [WakeScene.RUBS + 0.9, WakeScene.RUBS + 1.6, WakeScene.RUB_ENDS - 0.1]:
		wake.pose_at(t, 0.0)
		check(WakeScene.lids_at(t) == 1.0, "the eyes are shut while they are rubbed")
		for side: int in 2:
			var tag: String = "L" if side == 0 else "R"
			var skull: int = bones.find_bone("head")
			var eye: Vector3 = bones.global_transform * bones.get_bone_global_pose(skull) * (bones.get_bone_global_rest(skull).basis.inverse() * pose.eyes[side])
			var gap: float = _at(bones, "fingers." + tag).distance_to(eye)
			check(gap < 0.075, "the %s fist is at its eye (%.3f m)" % [tag, gap])
	wake.pose_at(WakeScene.DONE, 0.0)
	for tag: String in ["L", "R"]:
		check(_at(bones, "hand." + tag).y < _at(bones, "chest").y, "the hands are down again")


func _at(bones: Skeleton3D, bone: String) -> Vector3:
	return (bones.global_transform * bones.get_bone_global_pose(bones.find_bone(bone))).origin


func old_saves() -> void:
	var saves: Dictionary[String, Dictionary] = {
		"a story begun": {"flags": ["met_rowan"]},
		"a badge": {"badges": ["first"], "flags": []},
		"a team": {"fighters": team(2, 5)},
		"a place in town": {"place": {"area": "hearthfield", "room": "", "x": 1.0, "y": 0.0, "z": 4.0, "yaw": 0.0}},
	}
	for what: String in saves:
		clear()
		write({"version": 1, "titans": [], HeroName.FIELD: "Mio"}.merged(saves[what]))
		GameSave.of(root).use_file(file)
		await router.go("menu")
		await settle()
		await router.go("story")
		await settle()
		check(story().opening == null, "a save with %s sees no opening" % what)


## The film from the name to the player's hands: it covers any screen, says the hero's name, only a long press leaves
## it, and at its own end the hero stands in the home.
func whole_film() -> void:
	if OpeningBook.clip_of({"clip": OpeningBook.FILM}).is_empty():
		print("assets/story/opening/opening.ogv is not there: its checks are skipped")
		return
	await enter()
	await part("film")
	var film: OpeningFilm = opening().whole
	check(film != null and film.player.is_playing(), "the film plays")
	check(opening().stage == null, "the game's own dream is not built beside it")
	check(not (screen().get_node("World") as Node3D).visible, "the town is not drawn behind it")
	check(GameAudio.of(root).current.is_empty(), "the game's music is silent under it (%s)" % GameAudio.of(root).current)
	await wait_frames(6)
	var room := Rect2(Vector2.ZERO, root.get_visible_rect().size)
	var film_at := Rect2(film.player.position, film.player.size)
	check(film_at.grow(1.0).encloses(room) and absf(film_at.size.aspect() - 16.0 / 9.0) < 0.02, "it fills the screen and is not squeezed (%s in %s)" % [film_at, room])
	var last: Dictionary = film.lines.back()
	check(film.player.get_stream_length() >= float(last["to"]), "it lasts longer than its words (%.1f s, %.1f s)" % [film.player.get_stream_length(), last["to"]])
	var said: String = ""
	for line: Dictionary in film.lines:
		var middle: float = (float(line["from"]) + float(line["to"])) / 2.0
		check(film.line_at(middle) == {"text": line["text"], "share": 1.0}, "'%s' can be read" % line["text"])
		said += str(line["text"]) + "\n"
	check(said.contains("Mio! Wake up, sleepyhead!") and not said.contains(HeroName.HERO), "the hero is called by name")
	check(said.contains(str(opening().book.professor["name"])) and not said.contains(OpeningBook.PROFESSOR), "and the professor says theirs")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ENTER)
	await press_button(JOY_BUTTON_START)
	check(opening().part == "film" and not (screen().get_node("PauseMenu") as PauseMenu).is_open(), "short presses leave it alone")
	await until(func() -> bool: return opening().hold.button.modulate.a == 0.0, "Skip to go out of sight")
	await press_key(KEY_SPACE)
	await wait_frames(2)
	check(opening().hold.button.modulate.a == 1.0, "and any key brings it back")
	for line: Dictionary in film.lines:
		var wide: float = film.words.get_theme_font("font").get_string_size(str(line["text"]).replace("Mio", "M".repeat(HeroName.LONGEST)), HORIZONTAL_ALIGNMENT_LEFT, -1, film.words.get_theme_font_size("font_size")).x
		check(wide < film.words.size.x, "'%s' fits on one line with the longest name" % line["text"])
	await hold_key(KEY_ESCAPE, 1.15)
	await awake("the film was left")
	# To its own end.
	clear()
	await enter()
	await part("film")
	opening().whole.over.emit()
	await awake("the film ended")
	check(GameAudio.of(root).current == story_music(), "the home's music plays again (%s)" % GameAudio.of(root).current)


func story_music() -> String:
	return StoryMusic.piece_for(GamePlaces.HEARTHFIELD, "room")
