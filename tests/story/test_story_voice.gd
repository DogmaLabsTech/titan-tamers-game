extends GameTest
## The voices of the story's people (StoryVoice, GameVoices): every line they say in the game has a recording, and no recording is
## left that nobody says; the talking box says each line aloud, stops when the player goes on or closes it, and never waits
## for the disk; the narrator, the tips and the professor stay silent; the volume has its own bus and setting.
## Who speaks in Story Mode itself, and their mouths: test_story_voice_talk.gd.

var voices: GameVoices
var box: TalkBox


func run() -> void:
	voices = GameAudio.of(root).voices
	await wait_frames(3)  # The first screen comes up, and whoever spoke on the one before falls silent.
	every_line_is_spoken()
	who_stays_silent()
	mouths()
	box = TalkBox.new()
	root.add_child(box)
	await the_box_speaks()
	await nothing_waits_for_the_disk()
	await the_music_goes_down()
	await their_own_volume()
	box.queue_free()


func every_line_is_spoken() -> void:
	var lines: Array[Array] = StoryLines.all()
	check(lines.size() > 400, "the story has its lines (%d)" % lines.size())
	var used: Dictionary[String, bool] = {}
	var may_wait: Array[String] = StoryLines.of_quests()
	for line: Array in lines:
		var key: String = StoryVoice.key_of(line[0], line[1])
		if key.is_empty() and may_wait.has("%s: %s" % line):
			continue  # A quest's words without a recording are only read.
		if key.is_empty() or not ResourceLoader.exists(StoryVoice.path_of(key)):
			check(false, "not spoken as it is written now (run make_voices.py): %s: %s" % line)
			continue
		used[key] = true
		var sound := load(StoryVoice.path_of(key)) as AudioStreamOggVorbis
		var seconds: float = float(StoryVoice.line(key)["seconds"])
		check(sound != null and not sound.loop and absf(sound.get_length() - seconds) < 0.1, "%s is as long as its list says" % key)
		check(seconds > 0.25 and seconds < 9.0, "%s is a line's length (%.1f s)" % [key, seconds])
		check(not str(StoryVoice.line(key)["as"]).contains("{"), "%s: nobody says a bracket" % key)
	for key: String in StoryVoice.keys():
		check(used.has(key), "a recording nobody says: %s" % key)
	for gym: String in GameGyms.ORDER:
		var leader: String = str(GameGyms.of(gym)["leader"])
		check(not StoryVoice.key_of(leader, FightShows.LEADER_LINE % leader).is_empty(), "%s has a voice in the ring" % leader)


func who_stays_silent() -> void:
	check(StoryVoice.key_of("", "Ding! A message from Grandpa Rowan.").is_empty(), "the narrator is only read")
	check(StoryVoice.key_of("Tip", str(StoryBook.shared().tips[0]["text"])).is_empty(), "a tip is only read")
	var opening: OpeningBook = OpeningBook.open()
	for beat: Dictionary in opening.dream:
		for line: Dictionary in OpeningBook.lines(beat["say"], str(opening.professor["name"]), "Mio"):
			check(StoryVoice.key_of(line["who"], line["text"]).is_empty(), "the professor is only read: %s" % line["text"])
	check(StoryVoice.key_of("Hazel", "Words nobody recorded.").is_empty(), "new words are only read until they are spoken")


func mouths() -> void:
	var key: String = StoryVoice.key_of("Hazel", "Welcome to my gym!")
	var seconds: float = float(StoryVoice.line(key)["seconds"])
	var most: float = 0.0
	for i: int in 60:
		var open: float = StoryVoice.mouth_at(key, seconds * i / 60.0)
		check(open >= 0.0 and open <= 1.0, "a mouth is between shut and open (%s)" % open)
		most = maxf(most, open)
	check(most > 0.7, "it opens wide at the loud parts (%.2f)" % most)
	check(StoryVoice.mouth_at(key, seconds + 1.0) == 0.0 and StoryVoice.mouth_at(key, -1.0) == 0.0, "and is shut before and after")


func line(who: String, text: String) -> Dictionary:
	return {"who": who, "text": text, "voice": StoryVoice.key_of(who, text)}


## Waits until `done`, at most two seconds.
func soon(done: Callable) -> bool:
	for i: int in 200:
		if done.call():
			return true
		await create_timer(0.01).timeout
	return false


func the_box_speaks() -> void:
	var first: Dictionary = line("Hazel", "I'm Hazel, the gym leader.")
	var second: Dictionary = line("Hazel", "Catching a titan in the meadow first helps.")
	box.say([first, second, {"who": "", "text": "Only read."}] as Array[Dictionary])
	check(await soon(func() -> bool: return voices.player.playing), "the first line is said aloud")
	check(voices.current == first["voice"] and box.voice() == first["voice"], "it is the line on the screen")
	check(box.typing() or box.text_label.visible_characters == -1, "and its words are there to read")
	if box.typing():
		box.advance()
	check(voices.current == first["voice"], "showing the whole line lets them speak on")
	box.advance()
	check(voices.current == second["voice"], "going on stops it and says the next")
	check(await soon(func() -> bool: return voices.player.playing), "which sounds")
	box.advance()
	box.advance()
	check(not voices.is_talking() and not voices.player.playing, "a line that is only read is silent")
	box.advance()
	box.advance()
	check(not box.is_open(), "the talk is over")
	box.say([first] as Array[Dictionary])
	box.advance()
	box.advance()
	check(not voices.is_talking() and not voices.player.playing, "closing the box ends the voice")
	# Its own end.
	var last: Dictionary = line("Bram", "I'm Bram! Show me your best!")
	box.say([last] as Array[Dictionary])
	await soon(func() -> bool: return voices.player.playing)
	voices.player.seek(float(StoryVoice.line(last["voice"])["seconds"]) - 0.2)
	check(await soon(func() -> bool: return not voices.is_talking()), "a voice that is done is done")
	check(box.is_open(), "and the box waits for the player")
	box.advance()
	box.advance()


## A talk's recordings come from the disk beside the game: asking for one gives back at once.
func nothing_waits_for_the_disk() -> void:
	var keys: Array[String] = []
	for key: String in StoryVoice.keys().slice(-6):
		keys.append(key)
	var before: int = Time.get_ticks_usec()
	voices.ahead(keys)
	voices.say(keys[0])
	var took: float = (Time.get_ticks_usec() - before) / 1000.0
	check(took < 8.0, "asking for a talk's voices takes no time (%.2f ms)" % took)
	check(await soon(func() -> bool: return voices._held.size() == 6 and voices._coming.is_empty()), "they are all there soon after")
	voices.ahead([] as Array[String])
	check(voices._held.is_empty(), "and let go after the talk")
	voices.hush()


func the_music_goes_down() -> void:
	var audio: GameAudio = GameAudio.of(root)
	voices.say(StoryVoice.key_of("Sol", "Win, and all five crests can shine together!"))
	check(await soon(func() -> bool: return audio.duck <= GameVoices.MUSIC + 0.1), "the music goes down under a voice (%.2f)" % audio.duck)
	voices.hush()
	check(await soon(func() -> bool: return audio.duck >= 0.99), "and comes back (%.2f)" % audio.duck)


func their_own_volume() -> void:
	var audio: GameAudio = GameAudio.of(root)
	var file: String = "user://tests/%s/voice-settings.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f := FileAccess.open(file, FileAccess.WRITE)
	f.store_string("{\"sound_volume\": 0.5}")
	f.close()
	audio.use_settings_file(file)
	var bus: int = AudioServer.get_bus_index(GameAudio.VOICE_BUS)
	check(voices.player.bus == GameAudio.VOICE_BUS and bus > 0, "voices have a bus of their own")
	check(audio.settings.voice_volume == GameSettings.VOICE_DEFAULT, "settings from before voices play them at full")
	audio.set_voice_volume(0.0)
	check(AudioServer.is_bus_mute(bus) and not AudioServer.is_bus_mute(AudioServer.get_bus_index(GameAudio.SFX_BUS)), "voice volume 0 is silent, the sounds play on")
	check(GameSettings.read_from(file).voice_volume == 0.0, "and it is kept")
	audio.set_voice_volume(0.5)
	check(not AudioServer.is_bus_mute(bus) and is_equal_approx(AudioServer.get_bus_volume_db(bus), linear_to_db(0.5)), "half is half")
	DirAccess.remove_absolute(file)
	audio.use_settings_file(GameSettings.DEFAULT_PATH)
	await wait_frames(1)
