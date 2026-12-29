extends GameTest
## The anime fight's sounds (scripts/game/fight_sound.gd, audio.gd): every titan
## has its own cry and an evolution's lasts longer; FightSound.cry() plays it on the Sfx bus and is safe
## for any id; each named sting plays its sound; the fight's music waits silent until music_kick() (or
## starts by itself after KICK_LATEST); villain fights play the villain tune; a super hit adds its
## sting; the sound volume covers the cries. Headless with the dummy audio driver: these read the players'
## and buses' state. Its own settings file and made-up save, never the player's.

var audio: GameAudio
var settings_file: String
var save_file: String
var fight: BattleScreen
var heard: Array[String] = []


## The fight screen with its entrance on: it says it kicks the music in at its VERSUS slam.
class KickingScreen extends BattleScreen:
	func begin(fight_battle: Battle, opening: String) -> void:
		BattleScreen.shows_in_scripts = true
		super.begin(fight_battle, opening)
		BattleScreen.shows_in_scripts = false


func run() -> void:
	audio = GameAudio.of(root)
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	DirAccess.make_dir_recursive_absolute("user://tests/%s" % checkout)
	settings_file = "user://tests/%s/fight-sound-settings.json" % checkout
	save_file = "user://tests/%s/fight-sound.json" % checkout
	clear()
	audio.use_settings_file(settings_file)
	audio.crossfade_time = 0.0
	audio.sound_played.connect(func(sound: String) -> void: heard.append(sound))
	every_titan_has_a_cry()
	cry_is_safe_for_any_id()
	stings_play_their_sounds()
	the_right_tune_for_each_fight()
	await a_plain_screen_hears_music_at_once()
	await music_waits_for_the_kick()
	await music_kicks_in_by_itself()
	await a_villain_fight()
	await a_super_hit_adds_its_sting()
	the_lock_only_on_a_catch()
	volume_covers_the_cries()
	if fight != null:
		fight.queue_free()
	clear()


func clear() -> void:
	for f: String in [settings_file, settings_file + ".tmp", save_file, save_file + ".tmp", save_file + ".bak"]:
		if FileAccess.file_exists(f):
			DirAccess.remove_absolute(f)


func party() -> Party:
	var out: FileAccess = FileAccess.open(save_file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 20}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(save_file)
	var p: Party = Party.open(save, GameTitans.of(root))
	p.fighters.clear()
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 5))
	p.balls = 5
	return p


func open(battle_of: Callable, kicking: bool = true) -> BattleScreen:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	# Out of any fight the music is somewhere else (as Story Mode's place tune would be).
	audio.music("title")
	fight = KickingScreen.new() if kicking else BattleScreen.new()
	root.add_child(fight)
	var battle: Battle = battle_of.call(party())
	fight.begin(battle, "Test fight")
	fight.time_scale = 8.0
	await wait_frames(3)
	return fight


func every_titan_has_a_cry() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var length: Dictionary[String, float] = {}
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		var s: AudioStream = audio.stream(GameAudio.CRIES % t.id)
		check(s != null, "%s has a cry" % t.id)
		if s == null:
			continue
		check(not (s as AudioStreamOggVorbis).loop, "%s's cry plays once" % t.id)
		length[t.id] = s.get_length()
		check(length[t.id] > 0.3 and length[t.id] < 2.0, "%s's cry is short (%.2f s)" % [t.id, length[t.id]])
	for t: GameTitans.Titan in titans.all() + titans.fusions():
		var next: String = t.evolves_to
		if length.has(t.id) and length.has(next):
			check(length[next] > length[t.id], "%s's cry is bigger than %s's (%.2f > %.2f s)" % [next, t.id, length[next], length[t.id]])


func cry_is_safe_for_any_id() -> void:
	heard.clear()
	check(FightSound.cry("bubbo"), "a known titan cries")
	check(heard == ["cries/bubbo"], "its own cry plays (%s)" % [heard])
	heard.clear()
	for odd: String in ["zorblax", "", "../title", "cries/../hit", "Bubbo "]:
		check(not FightSound.cry(odd), "no cry and no error for '%s'" % odd)
	check(heard.is_empty(), "nothing played for unknown ids (%s)" % [heard])


func stings_play_their_sounds() -> void:
	var calls: Dictionary[String, Callable] = {
		"entrance": FightSound.entrance, "versus": FightSound.versus,
		"power_move": FightSound.power_move, "heartbeat": FightSound.heartbeat, "beat_good": FightSound.beat_good,
		"beat_miss": FightSound.beat_miss, "catch_lock": FightSound.catch_lock, "break_free": FightSound.break_free,
		"shout": FightSound.shout, "villain_laugh": FightSound.villain_laugh,
	}
	for sound: String in calls:
		heard.clear()
		calls[sound].call()
		check(heard == [sound], "%s plays %s (%s)" % [sound, sound, heard])
		var s: AudioStream = audio.stream(sound)
		check(s != null and s.get_length() < 2.0, "%s is a short sound" % sound)


func the_right_tune_for_each_fight() -> void:
	var p: Party = party()
	var foe: Array[Fighter] = [Fighter.make(p.titans, "bubbo", 3)]
	check(FightSound.piece_for(Battle.start(p, foe, false, 1)) == "fight", "a wild fight: the fight tune")
	check(FightSound.piece_for(Battle.start(p, foe, true, 1)) == "gym", "a gym fight: the gym tune")
	check(FightSound.piece_for(Battle.start_trainer(p, foe, "Juno", 10, 1)) == "gym", "a trainer: the gym tune")
	for villain: String in ["Hackeen", "Hacker Lord", "Hackerlord", "Darklord", "Dark Lord"]:
		check(FightSound.piece_for(Battle.start_trainer(p, foe, villain, 10, 1)) == "villain", "%s: the villain tune" % villain)
	var dark: Array[Fighter] = [Fighter.make(p.titans, "darklord", 9)]
	check(FightSound.piece_for(Battle.start_trainer(p, dark, "Boss", 10, 1)) == "villain", "a trainer with Darklord in the team: the villain tune")
	check(FightSound.piece_for(Battle.start(p, dark, false, 1)) == "fight", "a wild Darklord is no villain: the fight tune")


func a_plain_screen_hears_music_at_once() -> void:
	await open(func(p: Party) -> Battle: return Battle.start(p, [Fighter.make(p.titans, "bubbo", 3)] as Array[Fighter], false, 3), false)
	check(audio.current == "fight" and not audio.waiting and audio.music_player().playing, "a screen without kicks_music plays its tune at once")


func music_waits_for_the_kick() -> void:
	await open(func(p: Party) -> Battle: return Battle.start(p, [Fighter.make(p.titans, "bubbo", 3)] as Array[Fighter], false, 3))
	var sound: FightSound = fight.get_node("FightSound") as FightSound
	check(sound.has_method("cry") and sound.has_method("music_kick"), "the fight screen can ask for cry and music_kick")
	check(audio.current == "fight" and audio.waiting, "the fight tune waits (%s, %s)" % [audio.current, audio.waiting])
	check(not audio.music_player().playing, "and is silent until the VERSUS slam")
	FightSound.music_kick()
	check(audio.music_player().playing and not audio.waiting, "FightSound.music_kick() starts it")
	check(audio.music_player().get_playback_position() < 0.5, "from its first beat")
	await wait_frames(2)
	check(audio.music_player().volume_db > -1.0, "at full (%.1f dB)" % audio.music_player().volume_db)
	var player: AudioStreamPlayer = audio.music_player()
	sound.music_kick()
	check(audio.music_player() == player and player.playing and audio.current == "fight", "a second kick changes nothing")
	await same_tune_waits_again()


## A fight right after one with the same tune (the music was never put back): it still waits and
## starts from its first beat.
func same_tune_waits_again() -> void:
	await create_timer(0.6).timeout
	check(audio.music_player().get_playback_position() > 0.3, "the tune has been playing a while")
	fight.queue_free()
	fight = KickingScreen.new()
	root.add_child(fight)
	fight.begin(Battle.start(party(), [Fighter.make(GameTitans.of(root), "bubbo", 3)] as Array[Fighter], false, 4), "Again")
	await wait_frames(3)
	check(audio.current == "fight" and audio.waiting and not audio.music_player().playing, "the same tune waits again, silent")
	FightSound.music_kick()
	check(audio.music_player().playing and audio.music_player().get_playback_position() < 0.3, "and starts from its first beat")
	audio.music("title")
	audio.music("fight", true)
	audio.music("fight")
	check(not audio.waiting and audio.music_player().playing, "a waiting tune asked for plainly starts at once")


func music_kicks_in_by_itself() -> void:
	await open(func(p: Party) -> Battle: return Battle.start(p, [Fighter.make(p.titans, "bubbo", 3)] as Array[Fighter], true, 3))
	check(audio.current == "gym" and audio.waiting, "the gym tune waits")
	# Waited for in frames, as the fight counts its time (BattleScreen.step_of: a slow frame moves the
	# fight's clock less than its real length, so a timer of KICK_LATEST / time_scale would not do).
	# The fight time it took, as FightSound counts it (open() already waited 3 frames: two steps' slack each way).
	var fight_time: float = 3.0 * fight.step_of(root.get_process_delta_time())
	for i: int in 2000:
		if not audio.waiting:
			break
		await process_frame
		fight_time += fight.step_of(root.get_process_delta_time())
	check(fight_time <= FightSound.KICK_LATEST + 6.0 * BattleScreen.MAX_STEP * fight.time_scale, "by KICK_LATEST of fight time, not much later (%.1f s)" % fight_time)
	check(not audio.waiting and audio.music_player().playing, "with no kick it starts by itself")


func a_villain_fight() -> void:
	await open(func(p: Party) -> Battle: return Battle.start_trainer(p, [Fighter.make(p.titans, "hackerlord", 4)] as Array[Fighter], "Hackerlord", 30, 3))
	check(audio.current == "villain", "Hackerlord's fight plays the villain tune (%s)" % audio.current)
	FightSound.music_kick()
	check(audio.music_player().playing and audio.music_player().stream.resource_path.ends_with("/villain.ogg"), "the villain tune plays")


func a_super_hit_adds_its_sting() -> void:
	await open(func(p: Party) -> Battle: return Battle.start(p, [Fighter.make(p.titans, "mossling", 3)] as Array[Fighter], false, 3))
	heard.clear()
	fight.line_shown.emit("-4 Super!", "foe")
	await wait_frames(2)  # no shot flies here: it has landed by the next frame
	check(heard.has("super_hit") and heard.has("super_sting"), "a super hit plays its hit and its sting (%s)" % [heard])
	heard.clear()
	fight.line_shown.emit("-2", "foe")
	await wait_frames(2)
	check(heard.has("hit") and not heard.has("super_sting"), "an ordinary hit has no sting (%s)" % [heard])
	# The last hit of a lost fight: decided with our titan worn out, shown once Battle has healed the team.
	var ours: Fighter = fight.battle.mine()
	ours.hurt = ours.max_hp()
	fight.battle.said.emit("-3", "me")
	ours.hurt = 0
	heard.clear()
	fight.line_shown.emit("-3", "me")
	for i: int in 60:
		if heard.has("faint"):
			break
		await process_frame
	check(heard.has("faint"), "the knock-out that lost the fight still sounds its faint (%s)" % [heard])


## The catch game's beats ending is not a catch: the ball's click (catch_lock) waits for GOTCHA!.
func the_lock_only_on_a_catch() -> void:
	var game := CatchGame.new()
	root.add_child(game)
	game.start(Vector2(600.0, 400.0))
	heard.clear()
	game.advance(CatchGame.length() + 0.1)
	check(not game.running and not heard.has("catch_lock"), "the beats end without the lock (%s)" % [heard])
	game.show_result(false)
	check(not heard.has("catch_lock"), "it broke free: no lock")
	game.show_result(true)
	check(heard.has("catch_lock"), "GOTCHA!: the ball clicks shut")
	game.free()


func volume_covers_the_cries() -> void:
	heard.clear()
	FightSound.cry("sparkit")
	var player: AudioStreamPlayer = null
	for voice: Node in audio.get_children():
		var p: AudioStreamPlayer = voice as AudioStreamPlayer
		if p != null and p.stream != null and p.stream.resource_path.ends_with("/cries/sparkit.ogg"):
			player = p
	check(player != null and player.bus == GameAudio.SFX_BUS and player.name.begins_with("Cry"), "a cry plays on the Sfx bus, on a cry player")
	for i: int in GameAudio.VOICES + 2:
		audio.sfx("text_blip")
	check(player != null and player.playing, "a burst of other sounds does not cut the cry off")
	audio.set_sound_volume(0.0)
	check(AudioServer.is_bus_mute(AudioServer.get_bus_index(GameAudio.SFX_BUS)), "sound volume 0 mutes the cries")
	audio.set_sound_volume(0.5)
	check(not AudioServer.is_bus_mute(AudioServer.get_bus_index(GameAudio.SFX_BUS)), "and back up, they play")
