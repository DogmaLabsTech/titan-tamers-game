extends GameTest
## The fight's anime look (BattleScreen with FightHud, FightCamera, FightScreenFx, FightFx's moves
## and FightShows): each kind of entrance plays its own way and ends with VERSUS, the cries and the
## music, the buttons only after it; a tap or the accept button skips it; a power move's cutscene
## holds its hit until the move leaves, plays in full once and short after, and skips to the hit;
## a plain strike dashes; every move type has its own animation; a super hit freezes and slams; the
## foe winds up before the dodge ring; the leader's next titan is sent out; the win poses before the
## end card; the buttons and plates fit at 1366x1024 and 1920x1080. A made-up save of its own.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var file: String
var fight: BattleScreen


## Stands in for FightSound's static cry and music_kick, to hear what the fight
## asks for.
class SoundStub:
	static var cries: Array[String] = []
	static var kicks: int = 0

	static func cry(titan_id: String) -> void:
		cries.append(titan_id)

	static func music_kick() -> void:
		kicks += 1


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/anime-fight.json" % checkout
	await scripts_go_straight_in()
	# Frames are counted below: without a cap, headless ones take next to no time.
	Engine.max_fps = 60
	BattleScreen.shows_in_scripts = true
	await a_wild_entrance_plays_and_ends_with_versus()
	await each_kind_of_entrance_is_its_own()
	await wild_titans_burst_out_by_type_and_stage()
	await a_tap_or_accept_skips_the_entrance()
	await a_power_move_holds_its_hit()
	await a_skipped_power_move_still_hits()
	await a_plain_strike_dashes()
	await the_foe_winds_up_before_the_ring()
	await the_next_titan_is_sent_out()
	await the_win_poses_before_the_end_card()
	BattleScreen.shows_in_scripts = false
	every_move_type_has_its_own_look()
	await a_super_hit_freezes_and_slams()
	await the_health_chunk_drains_after_a_hit()
	for size: Vector2i in SIZES:
		root.size = size
		await buttons_and_plates_fit(size)
	root.size = BASE_SIZE
	if fight != null:
		fight.queue_free()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func fresh_party(ids: Array = ["cinderpup", "bubbo"], level: int = 6) -> Party:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out := FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": 0}\n')
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	for id: String in ids:
		p.fighters.append(Fighter.make(p.titans, id, level))
	p.balls = 3
	return p


func wild(id: String, level: int = 6) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


## What kicks_music said when FightSound joined the last fight opened (FightSound reads it then).
var kicks_at_attach: Array[bool] = []


func open_battle(battle: Battle, scale: float = 8.0) -> BattleScreen:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	fight = BattleScreen.new()
	root.add_child(fight)
	kicks_at_attach.clear()
	var screen: BattleScreen = fight
	fight.child_entered_tree.connect(func(child: Node) -> void:
		if child.name == "FightSound":
			kicks_at_attach.append(screen.kicks_music))
	fight.begin(battle, "Test fight")
	fight.time_scale = scale
	return fight


func open_wild(foe: String = "vinelet", mine: Array = ["cinderpup", "bubbo"], scale: float = 8.0) -> BattleScreen:
	return await open_battle(Battle.start(fresh_party(mine), wild(foe), false, 11), scale)


## Plays frames until `done` says so (or `most` frames).
func frames_until(done: Callable, most: int = 2000) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
	return done.call()


func show_kind() -> String:
	var show: FightShow = fight.show_playing()
	return show.kind if show != null else ""


func texts_now() -> Array[String]:
	var out: Array[String] = []
	for node: Node in fight.screen_fx.texts.find_children("*", "Label", true, false):
		out.append((node as Label).text)
	return out


func scripts_go_straight_in() -> void:
	await open_wild()
	check(fight.show_playing() == null and fight.buttons.visible, "under a script (no ask) the fight starts with the buttons, no scene")
	check(not fight.kicks_music and kicks_at_attach == [false], "and FightSound does not wait for a kick no entrance gives (%s)" % [kicks_at_attach])
	fight._on_move(0)
	check(fight.show_playing() == null, "and a power move plays no cutscene")


func a_wild_entrance_plays_and_ends_with_versus() -> void:
	await open_wild("vinelet", ["cinderpup", "bubbo"], 1.0)
	SoundStub.cries.clear()
	SoundStub.kicks = 0
	fight.sound_script = SoundStub as GDScript
	check(kicks_at_attach == [true], "the fight tells FightSound it kicks the music in itself, before FightSound joins (%s)" % [kicks_at_attach])
	check(show_kind() == "entrance", "a fight opens with its entrance")
	check(not fight.hud.visible and not fight.foe_figure.visible and fight.camera.shot_name != "wide", "before its first frame: no plates, no titans, not the fight's view")
	await process_frame
	check(not fight.buttons.visible and not fight.hud.visible, "no buttons and plates while it plays")
	check(not fight.mine_figure.visible and not fight.foe_figure.visible, "the titans come in during it, not before")
	check(fight.camera.shot_name != "wide", "the camera is on a shot of its own")
	var said: Array[String] = []
	var versus: bool = false
	var both_seen_at: int = -1
	for i: int in 900:
		if fight.show_playing() == null:
			break
		said.append_array(texts_now())
		versus = versus or fight.screen_fx.texts.has_node("Versus")
		if both_seen_at < 0 and fight.mine_figure.visible and fight.foe_figure.visible:
			both_seen_at = i
		check(not fight.buttons.visible, "still no buttons at frame %d" % i)
		await process_frame
	check(fight.show_playing() == null, "the entrance ends")
	check(said.has("A WILD VINELET!"), "the wild titan's name slams in (%s)" % [said.slice(0, 8)])
	check(said.has("VINELEEET!!") and said.has("CINDERPUUUP!!"), "each titan shouts its cry")
	check(said.has(FightShows.TAMER_CALL % "Cinderpup"), "our tamer calls our titan out")
	check(versus, "VERSUS slams in")
	check(SoundStub.cries.has("vinelet") and SoundStub.cries.has("cinderpup"), "both titans' cries are asked of FightSound (%s)" % [SoundStub.cries])
	check(SoundStub.kicks == 1, "the music kicks in once (%d)" % SoundStub.kicks)
	check(both_seen_at > 0, "both titans are out before it ends")
	await process_frame
	check(fight.buttons.visible and fight.hud.visible and fight.camera.shot_name == "wide", "then the buttons, the plates and the fight's own view")
	check(fight.foe_figure.position.is_equal_approx(BattleScreen.FOE_AT + Vector3(0.0, BattleScreen.PAD_TOP, 0.0)), "the wild titan stands on its pad")


## The words each kind of fight's entrance slams in, and how its titan arrives.
func each_kind_of_entrance_is_its_own() -> void:
	var cases: Array = [
		["gym", Battle.start_gym(fresh_party(), GameGyms.FIRST, 3), "LEADER HAZEL"],
		["trainer", Battle.start_trainer(fresh_party(), wild("bubbo"), "Zorblax", 20, 3), "ZORBLAX"],
		["villain", Battle.start_trainer(fresh_party(), wild("hackerlord"), "Hackerlord", 50, 3), "HACKERLORD"],
	]
	for case: Array in cases:
		await open_battle(case[1], 2.0)
		var said: Array[String] = []
		var glitched: bool = false
		var highest: float = 0.0
		var arrivals: int = 0
		for i: int in 900:
			if fight.show_playing() == null:
				break
			said.append_array(texts_now())
			glitched = glitched or fight.screen_fx.glitch_rect.visible
			if fight.foe_figure.visible:
				highest = maxf(highest, fight.foe_figure.position.y)
			arrivals = maxi(arrivals, fight.fx.find_children("Arrival", "", false, false).size())
			await process_frame
		check(fight.show_playing() == null and fight.buttons.visible, "%s: the entrance ends with the buttons" % case[0])
		check(said.has(case[2]), "%s: %s slams in (%s)" % [case[0], case[2], said.slice(0, 10)])
		if case[0] == "villain":
			check(fight.is_villain() and glitched, "villain: the picture glitches")
			check(highest > 3.0, "villain: its titan drops from the sky (%.1f m up)" % highest)
		else:
			check(not glitched, "%s: no glitch" % case[0])
			check(highest < 1.0, "%s: its titan comes out of its ball on the pad" % case[0])
			check(arrivals > 0, "%s: in a column of light" % case[0])


## A storm titan strikes down in a bolt, a cosmic one falls in stars, a stage-3 one shakes the ground
## harder (a wide ring) than a stage-1.
func wild_titans_burst_out_by_type_and_stage() -> void:
	var seen: Dictionary = {}
	for id: String in ["sparkit", "obsidraan", "cinderpup", "stormzilla"]:
		await open_wild(id, ["bubbo"], 2.0)
		var names: Dictionary = {}
		var shake: float = 0.0
		for i: int in 400:
			if fight.show_playing() == null:
				break
			for node: Node in fight.fx.get_children():
				names[node.name.rstrip("0123456789")] = true
			shake = maxf(shake, fight.camera._shake if fight.camera._shake_left > 0.0 else 0.0)
			await process_frame
		seen[id] = {"names": names, "shake": shake}
		await skip_scene()
	check(seen["sparkit"]["names"].has("Bolt"), "a storm titan bursts out in a lightning bolt")
	check(seen["obsidraan"]["names"].has("Star"), "a cosmic one in falling stars")
	check(not seen["cinderpup"]["names"].has("Bolt") and not seen["cinderpup"]["names"].has("Star"), "a fire one in neither")
	check(seen["stormzilla"]["shake"] > seen["sparkit"]["shake"], "a stage-3 titan shakes the camera harder than a stage-1 (%.1f, %.1f)" % [seen["stormzilla"]["shake"], seen["sparkit"]["shake"]])


func a_tap_or_accept_skips_the_entrance() -> void:
	await open_wild("vinelet", ["cinderpup"], 1.0)
	SoundStub.kicks = 0
	fight.sound_script = SoundStub as GDScript
	await wait_frames(20)
	check(show_kind() == "entrance" and fight._skip_area.visible, "a tap area covers the screen while it plays")
	check(SoundStub.kicks == 0, "the music waits for VERSUS")
	await press_key(KEY_ESCAPE)
	await wait_frames(2)
	check(not fight.popup.visible and show_kind() == "entrance", "Escape (B) asks nothing while it plays")
	fight._ask_run()
	fight._on_swap()
	fight.open_bag()
	check(not fight.popup.visible, "nor do Run, Team and Bag")
	await tap(fight._skip_area)
	await wait_frames(2)
	check(fight.show_playing() == null, "a tap skips the entrance")
	check(SoundStub.kicks == 1, "and the music kicks in at once (%d)" % SoundStub.kicks)
	check(fight.buttons.visible and fight.hud.visible, "straight to the buttons")
	check(fight.mine_figure.visible and fight.foe_figure.visible, "with both titans out")
	var part: Node3D = fight.foe_figure.model if fight.foe_figure.model != null else fight.foe_figure.picture
	check(part != null and part.scale.x > 0.05, "at their own size (%.3f)" % (part.scale.x if part != null else -1.0))
	check(fight.camera.shot_name == "wide" and fight.battle.phase == Battle.Phase.CHOOSE, "seen from the fight's own view, the player's turn")
	check(not fight.fx.acting(), "nothing the entrance started still plays")
	await skip_at_versus()
	await skip_villain_mid_drop()
	await open_wild("vinelet", ["cinderpup"], 1.0)
	await wait_frames(2)
	await press_key(KEY_ENTER)
	check(show_kind() == "entrance", "a press in its first moment (the end of a double tap) does not")
	await frames_until(func() -> bool: return fight.show_playing().takes_a_skip(), 200)
	await press_key(KEY_ENTER)
	await wait_frames(2)
	check(fight.show_playing() == null and fight.buttons.visible, "the accept button skips it too")
	check(fight.battle.foe().hp() == fight.battle.foe().max_hp(), "and the press picks no move")


## An entrance skipped while VERSUS slams in: VERSUS and every slam and shout go with it.
func skip_at_versus() -> void:
	await open_wild("vinelet", ["cinderpup"], 1.0)
	await frames_until(func() -> bool: return fight.screen_fx.texts.has_node("Versus"), 900)
	check(fight.screen_fx.texts.has_node("Versus"), "VERSUS is slamming in")
	await skip_scene()
	await wait_frames(2)
	check(not fight.screen_fx.texts.has_node("Versus") and texts_now().is_empty(), "skipped, no words stay over the buttons (%s)" % [texts_now()])
	check(not fight.screen_fx.busy() and fight.buttons.visible, "nothing on the screen still plays")


## A villain's entrance skipped while its titan drops: it is on its pad at once, at its size.
func skip_villain_mid_drop() -> void:
	await open_battle(Battle.start_trainer(fresh_party(), wild("hackerlord"), "Hackerlord", 50, 3), 1.0)
	await frames_until(func() -> bool: return fight.foe_figure.visible and fight.foe_figure.position.y > 1.0, 600)
	check(fight.foe_figure.position.y > 1.0, "the villain's titan is dropping (%.1f m up)" % fight.foe_figure.position.y)
	await skip_scene()
	await wait_frames(2)
	var pad: Vector3 = BattleScreen.FOE_AT + Vector3(0.0, BattleScreen.PAD_TOP, 0.0)
	check(fight.foe_figure.position.distance_to(pad) < 0.01, "skipped mid-drop, it stands on its pad at once")
	var sizes: Array[float] = []
	for figure: TitanFigure in [fight.mine_figure, fight.foe_figure]:
		var part: Node3D = figure.model if figure.model != null else figure.picture
		sizes.append(part.scale.x)
	await wait_frames(5)
	for i: int in 2:
		var figure: TitanFigure = [fight.mine_figure, fight.foe_figure][i]
		var part: Node3D = figure.model if figure.model != null else figure.picture
		check(is_equal_approx(part.scale.x, sizes[i]), "a titan keeps its size after the skip (%.3f, %.3f)" % [sizes[i], part.scale.x])
	check(not fight.fx.acting() and fight.buttons.visible, "the buttons come with nothing still moving")


## Skips the scene playing now, once it takes a tap (FightShow.SETTLE).
func skip_scene() -> void:
	await frames_until(func() -> bool: return fight.show_playing() == null or fight.show_playing().takes_a_skip(), 200)
	fight.skip_show()


## Opens a wild fight and skips its entrance.
func into_the_fight(foe: String = "vinelet", mine: Array = ["cinderpup", "bubbo"], scale: float = 2.0) -> void:
	await open_wild(foe, mine, scale)
	await process_frame
	await skip_scene()
	await wait_frames(2)


func a_power_move_holds_its_hit() -> void:
	await into_the_fight()
	var foe: Fighter = fight.battle.foe()
	var full: float = fight._bars[1].value
	var shown: Array[String] = []
	fight.line_shown.connect(func(text: String, _who: String) -> void: shown.append(text))
	fight._on_move(0)
	check(show_kind() == "power", "a type move plays its cutscene")
	var first_length: float = fight.show_playing().length
	check(foe.hp() < foe.max_hp() and not fight._held_news.is_empty(), "the hit is decided but held")
	check(not shown.any(func(t: String) -> bool: return t.begins_with("-")), "line_shown has not told of it yet (%s)" % [shown])
	var held_bar: bool = true
	var hit_heard_early: bool = false
	var backdrop: bool = false
	var letterbox: bool = false
	var named: bool = false
	while show_kind() == "power":
		if not fight._held_news.is_empty():
			held_bar = held_bar and is_equal_approx(fight._bars[1].value, full)
			hit_heard_early = hit_heard_early or shown.any(func(t: String) -> bool: return t.begins_with("-"))
		backdrop = backdrop or fight.fx.backdrop_shown()
		letterbox = letterbox or fight.screen_fx.letterboxed()
		named = named or texts_now().has("FLAME BREATH!")
		await process_frame
	check(held_bar, "its bar waits while the cutscene holds the hit")
	check(not hit_heard_early and shown.any(func(t: String) -> bool: return t.begins_with("-")), "line_shown tells of the hit when it is let through, not before (%s)" % [shown])
	check(backdrop and letterbox and named, "the place drops away, the bars slide in, the move's name slams in")
	check(fight._held_news.is_empty() and not fight.fx.backdrop_shown() and not fight.screen_fx.letterboxed(), "it lets the hit through and clears up")
	await frames_until(func() -> bool: return is_equal_approx(fight._bars[1].value, foe.hp()), 600)
	check(is_equal_approx(fight._bars[1].value, foe.hp()), "the bar runs down to the hit")
	await frames_until(func() -> bool: return fight.battle.phase == Battle.Phase.CHOOSE and fight.buttons.visible or fight.battle.phase == Battle.Phase.OVER, 3000)
	if fight.battle.phase != Battle.Phase.CHOOSE:
		check(false, "the fight comes back to the player (%s)" % Battle.Phase.keys()[fight.battle.phase])
		return
	fight._on_move(0)
	check(show_kind() == "power" and fight.show_playing().length < first_length, "the same move again plays the short cutscene (%.2f < %.2f)" % [fight.show_playing().length if fight.show_playing() != null else -1.0, first_length])


func a_skipped_power_move_still_hits() -> void:
	await into_the_fight()
	var foe: Fighter = fight.battle.foe()
	fight._on_move(0)
	await wait_frames(3)
	check(show_kind() == "power", "the cutscene plays")
	await tap(fight._skip_area)
	check(show_kind() == "power", "and the second tap of a double tap does not end it")
	await frames_until(func() -> bool: return fight.show_playing().takes_a_skip(), 200)
	await tap(fight._skip_area)
	await wait_frames(2)
	check(fight.show_playing() == null and fight._held_news.is_empty(), "a tap skips it, the hit let through")
	check(not fight.screen_fx.letterboxed() and not fight.fx.backdrop_shown() and fight.hud.visible, "the cutscene's look is gone")
	await frames_until(func() -> bool: return is_equal_approx(fight._bars[1].value, foe.hp()), 600)
	check(is_equal_approx(fight._bars[1].value, foe.hp()), "the hit still shows on the bar")


func a_plain_strike_dashes() -> void:
	await into_the_fight("vinelet", ["cinderpup"], 1.0)
	var home: Vector3 = fight.mine_figure.position
	var smash: int = -1
	var list: Array[GameTitans.Move] = fight.battle.moves()
	for i: int in list.size():
		if list[i].kind == "attack" and list[i].type.is_empty():
			smash = i
	check(smash >= 0, "cinderpup has a plain strike")
	fight._on_move(smash)
	check(fight.show_playing() == null, "a plain strike plays no cutscene")
	var reach: float = 0.0
	for i: int in 60:
		reach = maxf(reach, fight.mine_figure.position.distance_to(home))
		await process_frame
	check(reach > 1.0, "it dashes at the foe (%.2f m)" % reach)
	await frames_until(func() -> bool: return not fight.fx.acting(), 120)
	check(fight.mine_figure.position.distance_to(home) < 0.01, "and springs back home")


func the_foe_winds_up_before_the_ring() -> void:
	await into_the_fight("vinelet", ["cinderpup"], 2.0)
	fight._on_move(1)
	await frames_until(func() -> bool: return fight.battle.phase == Battle.Phase.DODGE, 600)
	check(show_kind() == "windup", "the foe winds up before the ring")
	check(fight.dodge_time == 0.0 and fight.screen_fx.dodge.is_empty(), "the ring waits for it")
	await frames_until(func() -> bool: return fight.show_playing() == null, 300)
	await wait_frames(2)
	check(fight.battle.phase == Battle.Phase.DODGE and fight.dodge_time > 0.0, "then the ring closes")
	check(not fight.screen_fx.dodge.is_empty(), "drawn on the screen")
	var at: Vector2 = fight.screen_fx.dodge["at"]
	var mine: Vector2 = fight.camera.unproject_position(fight.chest_of(0))
	check(at.distance_to(mine) < 2.0, "round our titan as the camera sees it")
	await frames_until(func() -> bool: return fight.battle.phase != Battle.Phase.DODGE, 600)
	check(fight.screen_fx.dodge.is_empty(), "and gone after")
	var away_shown: bool = false
	for i: int in 300:
		away_shown = away_shown or (fight.buttons.visible and fight.camera.shot_name != "wide")
		if fight.buttons.visible and fight.camera.shot_name == "wide" and not fight.camera.moving():
			break
		await process_frame
	check(not away_shown, "the buttons wait for the camera to come home")
	check(fight.buttons.visible or fight.battle.phase != Battle.Phase.CHOOSE, "then they come")


func the_next_titan_is_sent_out() -> void:
	var battle: Battle = Battle.start_gym(fresh_party(["blazehound"], 30), GameGyms.FIRST, 3)
	await open_battle(battle, 4.0)
	await process_frame
	await skip_scene()
	await wait_frames(2)
	var first: Fighter = battle.foe()
	first.take(first.hp())
	battle._foe_down()
	fight._after_action()
	var sent: bool = await frames_until(func() -> bool: return show_kind() == "send_out", 2000)
	check(sent, "the leader's next titan is sent out with its own scene")
	check(battle.foe() != first, "it is the next one")
	await frames_until(func() -> bool: return fight.show_playing() == null, 600)
	check(fight.foe_figure.visible and fight.camera.shot_name == "wide", "it stands there, seen from the fight's own view")


func the_win_poses_before_the_end_card() -> void:
	await into_the_fight("vinelet", ["cinderpup"], 4.0)
	var foe: Fighter = fight.battle.foe()
	foe.take(foe.hp())
	fight.battle._foe_down()
	if fight.battle.phase == Battle.Phase.DIZZY:
		fight._let_go()
	var posed: bool = await frames_until(func() -> bool: return show_kind() == "victory", 3000)
	check(posed and not fight.popup.visible, "the win poses first")
	check(texts_now().has("VICTORY!") or await frames_until(func() -> bool: return texts_now().has("VICTORY!"), 30), "VICTORY! slams in")
	await frames_until(func() -> bool: return fight.popup.visible, 600)
	check(fight.popup.visible and fight.popup_buttons.has_node("GoOn"), "then the end card")


func every_move_type_has_its_own_look() -> void:
	var looks: Dictionary = {"fire": "Stream", "water": "Beam", "nature": "Vine", "storm": "Bolt", "cosmic": "Star", "": "Shot"}
	for type: String in looks:
		var fx := FightFx.new()
		root.add_child(fx)
		var landed: Array[bool] = [false]
		fx.move(type, Vector3(-2.0, 1.0, 1.0), Vector3(2.0, 1.0, -1.0), FightFx.MOVE_TIME, func() -> void: landed[0] = true)
		fx.advance(0.05)
		var names: Array = fx.get_children().map(func(n: Node) -> String: return str(n.name).rstrip("0123456789"))
		check(names.has(looks[type]), "a %s move has its %s (%s)" % [type if not type.is_empty() else "plain", looks[type], names])
		check(fx.shot_flying() and not landed[0], "%s: it is on its way" % type)
		fx.advance(FightFx.MOVE_TIME)
		check(landed[0] and not fx.shot_flying(), "%s: it lands" % type)
		fx.finish_all()
		fx.free()


## True once our move's hit is over and the foe's turn has come (its attack waits for the dodge
## ring, so it has not landed yet), or the fight left the turn some other way.
func our_hit_done() -> bool:
	return fight.battle.phase in [Battle.Phase.DODGE, Battle.Phase.CHOOSE, Battle.Phase.DIZZY, Battle.Phase.OVER]


func a_super_hit_freezes_and_slams() -> void:
	await open_wild("vinelet", ["cinderpup"], 1.0)
	fight._on_move(0)
	var froze: bool = false
	var slammed: bool = false
	var shook: bool = false
	# Watched over our hit only, in fight time (frames counted would let the foe's own hit in on a
	# slow machine, or end before ours on a fast one).
	for i: int in 600:
		froze = froze or fight._freeze > 0.0
		slammed = slammed or texts_now().has("SUPER!")
		shook = shook or fight.camera._shake_left > 0.0
		if our_hit_done():
			break
		await process_frame
	check(froze, "a super hit freezes a beat")
	check(slammed and shook, "SUPER! slams in and the camera shakes")
	var rises: Array[String] = []
	for node: Node in fight.fx.find_children("Rise", "", false, false):
		rises.append((node as Label3D).text)
	check(not rises.has("SUPER!") and not rises.any(func(r: String) -> bool: return r.contains("Super")), "the number rises without the word the slam says (%s)" % [rises])
	await open_wild("bubbo", ["cinderpup"], 1.0)
	fight._on_move(0)
	var weak_slam: bool = false
	var weak_froze: bool = false
	var landed: bool = false
	for i: int in 600:
		weak_slam = weak_slam or texts_now().has("SUPER!")
		weak_froze = weak_froze or fight._freeze > 0.0
		landed = landed or fight._bar_shown[1] < fight.battle.foe().max_hp()
		if our_hit_done():
			break
		await process_frame
	check(landed and our_hit_done(), "the weak hit lands before the foe's turn")
	check(not weak_slam and not weak_froze, "a weak hit neither freezes nor slams")


func the_health_chunk_drains_after_a_hit() -> void:
	var bar := FightHud.HealthBar.new()
	root.add_child(bar)
	bar.max_value = 40.0
	bar.value = 40.0
	bar.reset_trail()
	bar.value = 20.0
	bar.advance(FightHud.HealthBar.HOLD * 0.5)
	check(is_equal_approx(bar.trail, 40.0), "the white chunk waits a moment after a hit")
	for i: int in 100:
		bar.advance(0.05)
	check(is_equal_approx(bar.trail, 20.0), "then drains to the health (%.1f)" % bar.trail)
	bar.value = 30.0
	bar.advance(0.01)
	check(is_equal_approx(bar.trail, 30.0), "a heal takes it up at once")
	bar.free()


func on_screen(c: Control) -> bool:
	return Rect2(Vector2.ZERO, fight.root.size).grow(0.5).encloses(c.get_global_rect())


func buttons_and_plates_fit(size: Vector2i) -> void:
	await open_battle(Battle.start(fresh_party(["cinderpup", "bubbo"]), wild("vinelet"), false, 3), 8.0)
	await wait_frames(3)
	var all: Array[Button] = fight.move_buttons.duplicate()
	all.append_array([fight.bag_button, fight.swap_button, fight.run_button, fight.ball_button])
	for i: int in all.size():
		var b: Button = all[i]
		check(b.visible and on_screen(b), "%s: %s is on the screen (%s)" % [size, b.name, b.get_global_rect()])
		check(b.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: %s is big enough to tap" % [size, b.name])
		for j: int in range(i + 1, all.size()):
			check(not b.get_global_rect().intersects(all[j].get_global_rect()), "%s: %s is clear of %s" % [size, b.name, all[j].name])
	for plate: FightHud.Plate in fight.hud.plates:
		check(on_screen(plate), "%s: the %s plate is on the screen" % [size, plate.name])
		for b: Button in all:
			check(not plate.get_global_rect().intersects(b.get_global_rect()), "%s: the %s plate is clear of %s" % [size, plate.name, b.name])
	check(not fight.hud.plates[0].get_global_rect().intersects(fight.hud.plates[1].get_global_rect()), "%s: the plates are clear of each other" % size)
	check(fight.swap_button.text == "Team" and fight.ball_button.text.begins_with("Throw!"), "%s: Bag, Team, Run and Throw!" % size)
	check(fight.move_buttons[0].focus_neighbor_left == fight.ball_button.get_path(), "%s: left from a move goes to Throw!" % size)
	check(fight.run_button.focus_neighbor_right == fight.ball_button.get_path(), "%s: right from Run goes to Throw!" % size)
	for b: Button in all:
		var tile: HudTile = b as HudTile
		for label: Label in [tile.title, tile.note]:
			if label.visible:
				check(HudArt.width_of(label) <= label.size.x + 0.5, "%s: %s's words fit (%s: %.0f of %.0f px)" % [size, b.name, label.text, HudArt.width_of(label), label.size.x])
				check(Rect2(Vector2.ZERO, b.size).grow(1.0).encloses(label.get_rect()), "%s: %s's words are on it (%s)" % [size, b.name, label.text])
	for plate: FightHud.Plate in fight.hud.plates:
		check(plate.title.position.x + HudArt.width_of(plate.title) < plate.level.position.x, "%s: a plate's name is clear of its level (%s)" % [size, plate.says()])
