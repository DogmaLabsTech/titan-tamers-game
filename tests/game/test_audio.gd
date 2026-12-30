extends GameTest
## The Audio autoload (scripts/game/audio.gd) and the settings file (scripts/game/game_settings.gd):
## every music, jingle and sound file loads (loops loop, 45 to 90 s), the Music and Sfx buses; the
## settings file's defaults, a broken or odd file giving the defaults, values kept on write, unknown
## fields kept; volume 0 mutes its bus; music crossfades and the same piece carries on; a jingle
## ducks the music, jingles queue, and the music comes back; other sound players move onto Sfx;
## buttons click (not the menu's cards); the menu and the other sections play the title piece.
## check.sh runs headless with Godot's dummy audio driver, so these read the players' and buses'
## state, never speakers. Its own settings file, never the player's.

var audio: GameAudio
var file: String
var heard: Array[String] = []


func run() -> void:
	audio = GameAudio.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute("user://tests/%s" % checkout)
	file = "user://tests/%s/audio-settings.json" % checkout
	clear()
	audio.use_settings_file(file)
	audio.sound_played.connect(func(sound: String) -> void: heard.append(sound))
	every_file_loads()
	buses_exist()
	settings_defaults_and_broken_files()
	settings_keep_values_and_unknown_fields()
	volume_zero_is_silent()
	await music_crossfades()
	await jingles_duck_and_queue()
	await other_sounds_move_to_sfx()
	await buttons_click()
	await sections_play_the_title()
	clear()


func clear() -> void:
	for suffix: String in ["", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func every_file_loads() -> void:
	for piece: String in GameAudio.LOOPS:
		var s: AudioStreamOggVorbis = audio.stream(piece) as AudioStreamOggVorbis
		check(s != null, "music %s loads" % piece)
		if s != null:
			check(s.loop, "music %s loops" % piece)
			check(s.get_length() >= 45.0 and s.get_length() <= 90.0, "music %s is 45 to 90 s (%.1f)" % [piece, s.get_length()])
	for name: String in GameAudio.JINGLES + GameAudio.SOUNDS:
		var s: AudioStreamOggVorbis = audio.stream(name) as AudioStreamOggVorbis
		check(s != null and not s.loop, "%s loads and plays once" % name)
		if s != null:
			check(s.get_length() > 0.02 and s.get_length() < 12.0, "%s is short (%.2f s)" % [name, s.get_length()])


func buses_exist() -> void:
	for bus: StringName in [GameAudio.MUSIC_BUS, GameAudio.SFX_BUS, GameAudio.VOICE_BUS]:
		var index: int = AudioServer.get_bus_index(bus)
		check(index > 0 and AudioServer.get_bus_send(index) == &"Master", "the %s bus feeds Master" % bus)
	check(audio.music_player() == null or audio.music_player().bus == GameAudio.MUSIC_BUS, "music plays on Music")


func write_text(text: String) -> void:
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(text)
	f.close()


func is_default(s: GameSettings) -> bool:
	return s.music_volume == GameSettings.MUSIC_DEFAULT and s.sound_volume == GameSettings.SOUND_DEFAULT and s.voice_volume == GameSettings.VOICE_DEFAULT \
			and s.text_speed == GameSettings.TEXT_SPEED_DEFAULT and s.view_speed == GameSettings.VIEW_SPEED_DEFAULT and not s.view_flipped


func settings_defaults_and_broken_files() -> void:
	clear()
	check(is_default(GameSettings.read_from(file)), "no settings file: the defaults")
	for broken: String in ["{ not json", "", "[1, 2]", "\"music\"", "{\"music_volume\": \"loud\", \"sound_volume\": null, \"voice_volume\": [1], \"text_speed\": [3], \"view_speed\": \"fast\", \"view_flipped\": 3}"]:
		write_text(broken)
		check(is_default(GameSettings.read_from(file)), "a broken settings file gives the defaults: %s" % broken)
	write_text("{ not json")
	audio.use_settings_file(file)
	var music_bus: int = AudioServer.get_bus_index(GameAudio.MUSIC_BUS)
	check(is_equal_approx(AudioServer.get_bus_volume_db(music_bus), linear_to_db(GameSettings.MUSIC_DEFAULT)) \
			and not AudioServer.is_bus_mute(music_bus), "and the game plays at the default volume")
	write_text("{\"music_volume\": 7, \"sound_volume\": -2, \"text_speed\": 100}")
	var odd: GameSettings = GameSettings.read_from(file)
	check(odd.music_volume == 1.0 and odd.sound_volume == 0.0 and odd.text_speed == GameSettings.TEXT_SPEED_RANGE.y, "values out of range are brought in")


func settings_keep_values_and_unknown_fields() -> void:
	write_text("{\"music_volume\": 0.3, \"zorblax_mode\": true}")
	var s: GameSettings = GameSettings.read_from(file)
	check(is_equal_approx(s.music_volume, 0.3) and s.sound_volume == GameSettings.SOUND_DEFAULT, "a value is read, the missing one is the default")
	s.text_speed = 2.0
	s.view_speed = 1.6
	s.view_flipped = true
	check(s.write() == OK, "the settings are written")
	var again: GameSettings = GameSettings.read_from(file)
	check(is_equal_approx(again.music_volume, 0.3) and again.text_speed == 2.0, "and read back")
	check(is_equal_approx(again.view_speed, 1.6) and again.view_flipped, "and how the view turns")
	check(again.to_dict().get("zorblax_mode") == true, "a field this version does not know is kept")
	check(not FileAccess.file_exists(file + ".tmp"), "no temp file left")


func volume_zero_is_silent() -> void:
	audio.use_settings_file(file)
	var music_bus: int = AudioServer.get_bus_index(GameAudio.MUSIC_BUS)
	var sfx_bus: int = AudioServer.get_bus_index(GameAudio.SFX_BUS)
	check(audio.set_music_volume(0.0) == OK, "music volume 0 is kept")
	check(AudioServer.is_bus_mute(music_bus), "music volume 0 is silent")
	check(not AudioServer.is_bus_mute(sfx_bus), "and the sounds still play")
	audio.set_sound_volume(0.0)
	check(AudioServer.is_bus_mute(sfx_bus), "sound volume 0 is silent")
	check(GameSettings.read_from(file).music_volume == 0.0 and GameSettings.read_from(file).sound_volume == 0.0, "both kept in the settings file")
	audio.set_music_volume(0.5)
	check(not AudioServer.is_bus_mute(music_bus) and is_equal_approx(AudioServer.get_bus_volume_db(music_bus), linear_to_db(0.5)), "half volume is half")
	audio.set_music_volume(GameSettings.MUSIC_DEFAULT)
	audio.set_sound_volume(GameSettings.SOUND_DEFAULT)


func music_crossfades() -> void:
	audio.crossfade_time = 0.3
	audio.music("town")
	var town: AudioStreamPlayer = audio.music_player()
	await create_timer(0.5).timeout
	audio.music("wild")
	var wild: AudioStreamPlayer = audio.music_player()
	check(audio.current == "wild" and wild != town and wild.stream.resource_path.ends_with("/wild.ogg"), "the wild piece starts")
	await wait_frames(2)
	check(town.playing and wild.playing, "both play while they cross")
	check(wild.volume_db < -0.5, "the new piece fades in (%.1f dB)" % wild.volume_db)
	await create_timer(0.6).timeout
	check(not town.playing and wild.playing and absf(wild.volume_db) < 0.1, "then only the new one plays, at full")
	var at: float = wild.get_playback_position()
	audio.music("wild")
	check(audio.music_player() == wild and wild.playing and wild.get_playback_position() >= at, "the same piece again carries on")
	audio.music("town")
	await wait_frames(2)
	at = wild.get_playback_position()
	audio.music("wild")
	check(audio.music_player() == wild and wild.playing and wild.get_playback_position() >= at, "a piece asked for again while it fades out comes back where it is")
	await create_timer(0.6).timeout
	check(absf(wild.volume_db) < 0.1 and not town.playing, "and fades back up, the other one gone")
	# Three changes inside one crossfade: the pieces left behind fade out, none is cut off.
	audio.music("town")
	var town_again: AudioStreamPlayer = audio.music_player()
	await create_timer(0.1).timeout
	audio.music("title")
	var title: AudioStreamPlayer = audio.music_player()
	check(title != wild and title != town_again and wild.playing and town_again.playing, "a third piece starts on a free player, the other two still fading")
	await create_timer(0.6).timeout
	check(not wild.playing and not town_again.playing and title.playing, "then only the newest plays")
	audio.crossfade_time = 0.0
	audio.music("")
	await wait_frames(2)
	check(audio.current == "" and audio.music_player() == null and not wild.playing, "no music fades it out")


func jingles_duck_and_queue() -> void:
	audio.music("town")
	await wait_frames(2)
	var full: float = audio.music_player().volume_db
	var started: Array[String] = []
	var on_start: Callable = func(tune: String) -> void: started.append(tune)
	audio.jingle_started.connect(on_start)
	audio.jingle("caught")
	audio.jingle("level_up")
	await wait_frames(2)
	check(started == ["caught"] and audio.jingle_queue == ["level_up"], "the second jingle waits its turn (%s)" % [started])
	check(audio.music_player().volume_db < full - 10.0, "the music ducks under the jingle (%.1f dB)" % audio.music_player().volume_db)
	audio._on_jingle_finished()
	check(started == ["caught", "level_up"], "the next jingle follows")
	audio.stop_jingles()
	await create_timer(GameAudio.DUCK_RETURN + 0.3).timeout
	check(absf(audio.music_player().volume_db - full) < 0.1 and audio.jingle_playing.is_empty(), "the music comes back after")
	# A jingle whose file would not load is skipped, so it cannot hold the music down for good.
	audio._streams["win"] = null
	started.clear()
	audio.jingle("win")
	audio.jingle("badge")
	check(started == ["badge"] and audio.jingle_playing == "badge", "a jingle that will not load is skipped (%s)" % [started])
	audio._streams.erase("win")
	audio.stop_jingles()
	audio.jingle_started.disconnect(on_start)


func other_sounds_move_to_sfx() -> void:
	var flat := AudioStreamPlayer.new()
	var placed := AudioStreamPlayer3D.new()
	var kept := AudioStreamPlayer.new()
	kept.bus = GameAudio.MUSIC_BUS
	for player: Node in [flat, placed, kept]:
		root.add_child(player)
	check(flat.bus == GameAudio.SFX_BUS and placed.bus == GameAudio.SFX_BUS, "a sound player on Master moves to Sfx")
	check(kept.bus == GameAudio.MUSIC_BUS, "one set to another bus stays there")
	for player: Node in [flat, placed, kept]:
		player.queue_free()
	await wait_frames(1)


func buttons_click() -> void:
	var b := Button.new()
	root.add_child(b)
	await wait_frames(2)
	heard.clear()
	b.pressed.emit()
	check(heard == ["button"], "a pressed button clicks (heard %s)" % [heard])
	root.remove_child(b)
	root.add_child(b)
	await wait_frames(2)
	heard.clear()
	b.pressed.emit()
	check(heard == ["button"], "once, even after it left the tree and came back (heard %s)" % [heard])
	b.queue_free()


func sections_play_the_title() -> void:
	var router: GameRouter = GameRouter.of(root)
	await router.go(GameRouter.MENU)
	await settle()
	check(router.current == "menu" and audio.current == "title", "the menu plays the title piece (%s)" % audio.current)
	var card: Button = (current_scene as Node).call(&"front_card") as Button
	await wait_frames(2)
	check(not card.has_meta(&"audio_click"), "the menu's cards keep their own sound, no click")
	audio.jingle("win")
	await router.go("dex")
	await settle()
	check(audio.current == "title", "the Titan-dex keeps the title piece")
	check(audio.jingle_playing.is_empty() and audio.jingle_queue.is_empty(), "a jingle stops when the screen changes")
	audio.music("wild")
	await router.go("menu")
	await settle()
	check(audio.current == "title", "back on the menu, the title piece again")
