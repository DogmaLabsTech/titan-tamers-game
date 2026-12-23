extends GameTest
## The talking box (scripts/story/talk_box.gd): words type out at the player's text speed
## (GameSettings through the Audio autoload, a settings file of the test's own), a press shows the
## whole line, the next goes on, and after the last it closes and says so. While open it keeps
## every key and button from the rest of the game.


func run() -> void:
	var audio: GameAudio = GameAudio.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var settings_file: String = "user://tests/%s/talk-settings.json" % checkout
	DirAccess.make_dir_recursive_absolute(settings_file.get_base_dir())
	var box := TalkBox.new()
	root.add_child(box)
	var line: String = "Hello there, this is a fairly long line for typing out."
	var ends: Array[int] = []
	box.finished.connect(func() -> void: ends.append(1))
	var letters: Array[int] = []
	for speed: float in [1.0, 2.0]:
		var f := FileAccess.open(settings_file, FileAccess.WRITE)
		f.store_string(JSON.stringify({"text_speed": speed}))
		f.close()
		audio.use_settings_file(settings_file)
		check(is_equal_approx(box.text_speed(), speed), "the box reads the text speed setting (%s)" % speed)
		box.say([{"who": "Juno", "text": line}] as Array[Dictionary])
		box._process(0.25)
		letters.append(box.text_label.visible_characters)
		box.advance()
		box.advance()
	check(letters[0] == int(0.25 * TalkBox.LETTERS_PER_SECOND), "at speed 1 it types %d letters a second (%d)" % [TalkBox.LETTERS_PER_SECOND, letters[0]])
	check(letters[1] == 2 * letters[0], "twice as fast at speed 2 (%s)" % [letters])
	check(ends.size() == 2, "each talk says when it ends")
	box.say([{"who": "Bramble", "text": "One."}, {"who": "", "text": "Two."}] as Array[Dictionary])
	check(box.is_open() and box.typing() and box.who_label.text == "Bramble", "it opens on the first line, typing")
	box.advance()
	check(not box.typing() and box.text_label.visible_characters == -1 and box.hint.visible, "a press shows the whole line")
	box.advance()
	check(box.text_label.text == "Two." and not box.who_label.visible, "the next press goes on; a line with no speaker hides the name")
	await press_key(KEY_B)
	check(box.text_label.text == "Two.", "other keys do nothing")
	await press_key(KEY_ESCAPE)
	await press_key(KEY_ESCAPE)
	check(not box.is_open() and ends.size() == 3, "cancel moves on too, and closes it after the last line")
	box.say([] as Array[Dictionary])
	check(not box.is_open() and ends.size() == 4, "nothing to say ends at once")
	DirAccess.remove_absolute(settings_file)
	audio.use_settings_file(GameSettings.DEFAULT_PATH)
	box.queue_free()
