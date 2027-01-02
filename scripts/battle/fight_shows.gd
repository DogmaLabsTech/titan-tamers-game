class_name FightShows
extends RefCounted
## The fight's scenes, the anime way: each builds a FightShow for a BattleScreen to play.
## - The entrance: theirs (a wild titan bursts out its own way by type and grows bigger by stage, a
##   leader's name slams in, a trainer calls out, a villain glitches in and its titan drops from the
##   sky), then our tamer's call and our titan out of its ball, each titan's close-up with its cry,
##   the VERSUS slam, and the music kicks in.
## - A power move (a move with a type): the place drops away for the move's colour, the titan charges
##   in a low tilted close-up, the move's name slams in, a cut, and it flies. Full the first time each
##   move is used in a fight, short after. Tap to skip to the hit.
## - The foe's wind-up before the dodge ring, a titan sent out after another (the ring lights up for a
##   leader's strongest), the victory pose and the kid's cheer.

## The lines the scenes say.
const TAMER_CALL: String = "Go, %s!"
const LEADER_LINE: String = "I'm %s! Show me your best!"
const TRAINER_LINE: String = "%s wants to fight!"
const VILLAIN_LINE: String = "HA-HA-HA! Your titans are MINE!"
## Seconds: a power move's full and short cutscene, the foe's wind-up, a send-out.
const POWER_FULL: float = 2.45
const POWER_SHORT: float = 1.55
const WINDUP: float = 0.7
const SEND_OUT: float = 1.3
## Seconds the ring lights up for a leader's strongest before it comes.
const LAST_ONE: float = 1.4
## Seconds from our tamer's call to our titan stepping out of the ball it threw: at the start, for the next titan, and
## when one is called back first (the kid calls it for CALL_BACK of that).
const OURS_LANDS: float = 0.8
const NEXT_LANDS: float = 0.45
const SWAP_LANDS: float = 0.75
const CALL_BACK: float = 0.34
## Seconds into the win at which the camera turns to our tamer cheering: the word is gone by then, never over its face.
const KID_CHEERS: float = 0.8
## The grass's green round a hiding wild titan.
const GRASS: Color = Color(0.45, 0.8, 0.3)
## When a wild titan bursts out (s), and how far into the "entrance" sound its boom is (s of the sound).
const BURST: float = 0.8
const BOOM_AT: float = 0.5


## The whole opening.
static func entrance(screen: BattleScreen) -> FightShow:
	var show := FightShow.new("entrance")
	show.at(0.0, func() -> void: _hide_all(screen))
	var t: float = 0.0
	if screen.is_villain():
		t = _villain(screen, show)
	elif screen.battle.gym and not screen.battle.is_trainer():
		t = _leader(screen, show)
	elif screen.battle.is_trainer():
		t = _trainer(screen, show)
	else:
		t = _wild(screen, show)
	t = _ours(screen, show, t)
	_versus(screen, show, t)
	return show


## Figures, plates and buttons away for the opening; the camera at the establishing shot.
static func _hide_all(screen: BattleScreen) -> void:
	screen.fx.finish_all()
	for figure: TitanFigure in [screen.mine_figure, screen.foe_figure]:
		if figure != null:
			figure.visible = false
	screen.hud.visible = false
	if screen.tamer != null:
		screen.tamer.run_in()
	screen.camera.cut("establish")
	screen.camera.drift(0.3)


## A wild titan: the grass shakes, it bursts out its type's way, its close-up and cry, "A WILD ...!".
static func _wild(screen: BattleScreen, show: FightShow) -> float:
	var foe: Fighter = screen.battle.foe()
	var colour: Color = FightScreenFx.type_colour(foe.species.type)
	var stage: int = foe.species.stage
	var spot: Vector3 = screen.spot_of(1)
	show.at(0.05, func() -> void:
		screen.fx.rustle(spot + Vector3(0.0, 0.25, 0.0), GRASS, 3, 0.22)
		screen.camera.shake(0.5, 0.7)
		screen.sfx("dodge", 0.6))
	_boom_at(screen, show, BURST, 0.85 if stage >= 3 else 1.0)
	show.at(BURST, func() -> void: _burst_out(screen, foe.species.type, stage, spot, colour))
	show.at(BURST, func() -> void: screen.fx.pop_in(screen.foe_figure, 0.3 + 0.1 * stage), true)
	_close_up(screen, show, 1.2, 1)
	show.at(2.05, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.screen_fx.slam("A WILD %s!" % foe.title().to_upper(), colour, Vector2(s.x * 0.5, s.y * 0.22), 84, 0.7))
	return 2.9


## The "entrance" sound (a rush, then a boom), started so that it booms at `t` however fast the scene plays
## (FightPace plays a foe met before quicker): how fast is known once it plays. A lower `pitch` for a big one.
static func _boom_at(screen: BattleScreen, show: FightShow, t: float, pitch: float = 1.0) -> void:
	show.at(0.05, func() -> void:
		var playing: FightShow = screen.show_playing()
		playing.at(maxf(playing.t, t - BOOM_AT / pitch * screen.time_scale), func() -> void: screen.sfx("entrance", pitch)))


## How a wild titan bursts out, by its type; a bigger stage shakes the ground harder.
static func _burst_out(screen: BattleScreen, kind: String, stage: int, spot: Vector3, colour: Color) -> void:
	var sky: Vector3 = spot + Vector3(-0.6, 5.0, 0.4)
	var chest: Vector3 = spot + Vector3(0.0, 0.7, 0.0)
	match kind:
		"fire":
			screen.fx.spray(chest, Color(1.0, 0.6, 0.2), 70, 6.0)
			screen.fx.shock_ring(spot + Vector3(0.0, FightFx.PAD_GROUND, 0.0), colour, 3.0)
		"water":
			screen.fx.spray(spot + Vector3(0.0, 0.3, 0.0), Color(0.6, 0.85, 1.0), 80, 7.0)
			screen.fx.shock_ring(spot + Vector3(0.0, FightFx.PAD_GROUND, 0.0), colour, 3.4)
		"storm":
			screen.fx.move("storm", sky, chest, 0.2)
		"cosmic":
			screen.fx.move("cosmic", sky, chest, 0.3)
			screen.fx.spray(chest, colour.lightened(0.4), 50, 5.0)
		_:
			screen.fx.spray(spot + Vector3(0.0, 0.4, 0.0), GRASS.lightened(0.1), 70, 6.0)
	screen.fx.spray(spot + Vector3(0.0, 0.3, 0.0), GRASS, 30, 4.0)
	if stage >= 3:
		screen.fx.shock_ring(spot + Vector3(0.0, FightFx.PAD_GROUND, 0.0), colour.lightened(0.3), 5.0, 0.6)
	screen.camera.shake(0.8 + 0.5 * stage, 0.35 + 0.1 * stage)
	screen.screen_fx.flash(colour.lightened(0.5) if kind != "" else Color.WHITE, 0.2, 0.5)


## A gym leader: the spotlights sweep the ring, the name slams in with their line, then their titan
## out of its ball.
static func _leader(screen: BattleScreen, show: FightShow) -> float:
	var leader: String = str(screen.battle.gym_data.get("leader", "Leader"))
	var colour: Color = FightScreenFx.type_colour(str(screen.battle.gym_data.get("type", "")))
	show.at(0.3, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.camera.cut("high")
		screen.camera.glide("establish", 1.2)
		screen.screen_fx.speed_burst(Color(1.0, 0.85, 0.4), Vector2(0.7, 0.35), 0.9)
		screen.screen_fx.shout(LEADER_LINE % leader, Vector2(s.x * 0.3, s.y * 0.3), Color(1.0, 0.6, 0.25), 1.5, 44)
		GameAudio.of(screen).voices.say(StoryVoice.key_of(leader, LEADER_LINE % leader))
		screen.screen_fx.slam("LEADER %s" % leader.to_upper(), colour.lerp(Color(1.0, 0.7, 0.3), 0.5), Vector2(s.x * 0.5, s.y * 0.72), 96, 1.0, -6.0)
		FightSound.shout()
		if screen.stage_set != null:
			screen.stage_set.sweep_spots(1.5))
	return _send_out_into(screen, show, 1.9, 1)


## A trainer: their call and name, then their titan out of its ball.
static func _trainer(screen: BattleScreen, show: FightShow) -> float:
	var who: String = screen.battle.trainer_name
	show.at(0.3, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.screen_fx.speed_burst(Color(0.6, 0.85, 1.0), Vector2(0.7, 0.35), 0.7)
		var line: String = screen.friendly.hello if screen.friendly != null else TRAINER_LINE % who
		screen.screen_fx.shout(line, Vector2(s.x * 0.32, s.y * 0.3), Color(0.55, 0.85, 1.0), 1.3, 46)
		screen.screen_fx.slam(who.to_upper(), Color(0.6, 0.85, 1.0), Vector2(s.x * 0.5, s.y * 0.72), 100, 0.9, -6.0)
		FightSound.shout())
	return _send_out_into(screen, show, 1.6, 1)


## A villain: the picture glitches, their titan drops from the sky and lands hard, a laugh, the name.
static func _villain(screen: BattleScreen, show: FightShow) -> float:
	var who: String = screen.battle.trainer_name
	var colour: Color = FightScreenFx.VILLAIN
	show.at(0.05, func() -> void:
		screen.screen_fx.glitch(0.7)
		screen.sfx("faint", 0.6))
	show.at(0.6, func() -> void:
		screen.camera.cut("sky")
		screen.camera.glide("foe_low", 0.5)
		screen.fx.drop_in(screen.foe_figure, 9.0, 0.45), true)
	_boom_at(screen, show, 1.05)
	show.at(1.05, func() -> void:
		var spot: Vector3 = screen.spot_of(1)
		screen.fx.impact(spot + Vector3(0.0, 0.2, 0.0), colour, true)
		screen.fx.shock_ring(spot + Vector3(0.0, FightFx.PAD_GROUND, 0.0), colour, 6.0, 0.6)
		screen.camera.shake(2.2, 0.6)
		screen.screen_fx.flash(colour, 0.35, 0.8))
	# It roars as it stands, before its tamer laughs: together neither would be heard.
	show.at(1.15, func() -> void: screen.cry(1))
	show.at(1.45, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.foe_figure.act("attack")
		screen.screen_fx.glitch(0.5)
		screen.screen_fx.speed_burst(colour, screen.share_on_screen(screen.chest_of(1)), 1.0)
		screen.screen_fx.shout(VILLAIN_LINE, Vector2(s.x * 0.3, s.y * 0.24), colour, 1.5, 42)
		GameAudio.of(screen).voices.say(StoryVoice.key_of(who, VILLAIN_LINE)))
	show.at(1.85, func() -> void: FightSound.villain_laugh())
	show.at(2.05, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.screen_fx.slam(who.to_upper(), colour, Vector2(s.x * 0.5, s.y * 0.76), 130, 0.9, -9.0))
	return 3.0


## A titan out of its ball at `side` from `t`, then its close-up (`after` seconds later; `near` false: it cries out seen
## from where the camera is). Returns when it is done.
static func _send_out_into(screen: BattleScreen, show: FightShow, t: float, side: int, after: float = 0.45, near: bool = true) -> float:
	show.at(t, func() -> void:
		var f: Fighter = screen.battle.mine() if side == 0 else screen.battle.foe()
		var colour: Color = FightScreenFx.type_colour(f.species.type)
		if side == 1:
			screen.camera.cut("over_mine")
		elif screen.camera.shot_name != "swap":  # which has room for our tamer beside the titan
			screen.camera.cut("side")
		screen.fx.arrival(screen.spot_of(side), colour)
		screen.screen_fx.flash(colour.lightened(0.5), 0.25, 0.7)
		screen.camera.shake(0.8, 0.25)
		screen.sfx("throw"))
	show.at(t, func() -> void:
		var figure: TitanFigure = screen.figure_of(side)
		if figure != null:
			screen.fx.pop_in(figure)
	, true)
	_close_up(screen, show, t + after, side, near)
	return t + 1.4


## The posing close-up: a low tilted shot, the attack pose, speed lines in its colour, its cry and a
## jagged shout bubble with the cry written out.
static func _close_up(screen: BattleScreen, show: FightShow, t: float, side: int, near: bool = true) -> void:
	show.at(t, func() -> void:
		var f: Fighter = screen.battle.mine() if side == 0 else screen.battle.foe()
		var figure: TitanFigure = screen.figure_of(side)
		if figure == null:
			return
		var colour: Color = FightScreenFx.type_colour(f.species.type)
		if near:
			screen.camera.cut("mine_low" if side == 0 else "foe_low")
		screen.camera.drift(0.1)
		screen.camera.punch(6.0, 0.4)
		figure.act("attack")
		screen.cry(side)
		screen.screen_fx.speed_burst(colour, screen.share_on_screen(screen.chest_of(side)), 1.0)
		var at: Vector2 = screen.on_screen(screen.chest_of(side) + Vector3(0.0, 0.9, 0.0))
		at.x += -280.0 if side == 1 else 280.0
		screen.screen_fx.shout(cry_word(f), at, colour, 0.9, 64))


## Our tamer's call and our titan out of its ball. Returns when it is done.
static func _ours(screen: BattleScreen, show: FightShow, t: float) -> float:
	show.at(t, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.camera.cut("tamer" if screen.tamer != null else "over_mine")
		screen.camera.drift(0.15)
		if screen.tamer != null:
			screen.tamer.settle()
			screen.tamer.send_out(screen.spot_of(0), OURS_LANDS)
		screen.screen_fx.shout(TAMER_CALL % screen.battle.mine().title(), Vector2(s.x * 0.3, s.y * 0.7), Color(0.4, 0.75, 1.0), 0.9, 56)
		FightSound.shout())
	return _send_out_into(screen, show, t + OURS_LANDS, 0)


## VERSUS (the ring flares), the music, the camera home and the buttons in.
static func _versus(screen: BattleScreen, show: FightShow, t: float) -> void:
	show.at(t, func() -> void:
		var mine: Fighter = screen.battle.mine()
		var foe: Fighter = screen.battle.foe()
		var right_colour: Color = FightScreenFx.VILLAIN if screen.is_villain() else FightScreenFx.type_colour(foe.species.type)
		screen.screen_fx.versus(mine.title().to_upper(), screen.foe_side_name(), FightScreenFx.type_colour(mine.species.type), right_colour, 1.2)
		screen.music_kick()
		if screen.stage_set != null:
			screen.stage_set.pulse_ring(1.5)
		FightSound.versus()
		screen.camera.cut("high")
		screen.camera.glide("wide", 1.1))
	show.at(t + 1.3, func() -> void:
		for figure: TitanFigure in [screen.mine_figure, screen.foe_figure]:
			if figure != null:
				figure.visible = true
				FightFx.grow(figure, Vector3.ONE)
		screen.camera.home()
		screen.hud.visible = true
	, true)


## A power move by `side`: full the first time in the fight, short after. Its hit is let through
## (BattleScreen.release_news) as the move leaves.
static func power_move(screen: BattleScreen, side: int, move: GameTitans.Move, full: bool) -> FightShow:
	var show := FightShow.new("power")
	var colour: Color = FightScreenFx.type_colour(move.type)
	var fly_at: float = 1.3 if full else 0.45
	show.at(0.0, func() -> void:
		var figure: TitanFigure = screen.figure_of(side)
		screen.hud.visible = false
		screen.screen_fx.letterbox(true)
		screen.camera.cut(("mine_low" if side == 0 else "foe_low") if full else ("mine_close" if side == 0 else "foe_close"))
		screen.camera.drift(0.6 if full else 0.3)
		if full:
			screen.fx.show_backdrop(screen.camera.position, screen.chest_of(side), colour, screen.camera.fov, 0.62 if FightPlaces.is_night(str(screen.where.get("setting", ""))) else 1.0)
		screen.screen_fx.flash(colour.lightened(0.6), 0.25, 0.6)
		screen.fx.charge(screen.chest_of(side), colour, fly_at, (screen.battle.mine() if side == 0 else screen.battle.foe()).species)
		if figure != null:
			figure.act("attack")
		screen.cry(side)
		# It rises for 1.2 s and bursts as the move leaves; twice as fast in the short one.
		screen.sfx("power_move", 1.0 if full else 2.0))
	if full:
		show.at(0.45, func() -> void:
			var s: Vector2 = screen.screen_fx.screen_size()
			screen.screen_fx.slam(move.name.to_upper() + "!", colour, Vector2(s.x * 0.5, s.y * 0.7), 132, 0.6, -8.0)
			screen.screen_fx.speed_burst(colour, screen.share_on_screen(screen.chest_of(side)), 0.8)
			screen.fx.kick_backdrop(1.0)
			screen.camera.punch(14.0, 0.35)
			screen.camera.shake(0.6, 0.3))
		show.at(0.75, func() -> void: screen.fx.kick_backdrop(0.3))
	else:
		show.at(0.05, func() -> void:
			var s: Vector2 = screen.screen_fx.screen_size()
			screen.screen_fx.slam(move.name.to_upper() + "!", colour, Vector2(s.x * 0.5, s.y * 0.7), 96, 0.3, -8.0))
	show.at(fly_at, func() -> void:
		screen.fx.hide_backdrop()
		screen.camera.cut("over_mine" if side == 0 else "over_foe")
		screen.release_news()
	, true)
	show.at(fly_at, func() -> void:
		screen.screen_fx.speed_burst(colour, screen.share_on_screen(screen.chest_of(1 - side)), 0.5)
		screen.sfx("throw", 0.8))
	# The camera runs after the move, cuts to the target just before it lands, and swings slowly
	# round while it burns off.
	show.at(fly_at + 0.02, func() -> void: screen.camera.glide("mine_chase" if side == 0 else "foe_chase", FightFx.MOVE_TIME))
	show.at(fly_at + FightFx.MOVE_TIME * 0.5, func() -> void:
		screen.camera.cut("foe_hit" if side == 0 else "mine_hit")
		screen.camera.orbit(9.0 if side == 0 else -9.0))
	# The plates are back as the bar starts to run.
	show.at(fly_at + FightFx.MOVE_TIME + 0.1, func() -> void: screen.hud.visible = true, true)
	show.at(fly_at + FightFx.MOVE_TIME + 0.5, func() -> void:
		screen.screen_fx.letterbox(false, 0.25)
		screen.hud.visible = true
		# What the hit did is read while its flames burn off, not after.
		screen.tell_under_show()
	, true)
	show.lasts(POWER_FULL if full else POWER_SHORT)
	show.at(show.length, func() -> void: screen.camera.glide("wide", 0.45))
	show.lasts(show.length + 0.45)
	show.at(show.length, func() -> void:
		screen.fx.hide_backdrop()
		screen.camera.home()
		screen.hud.visible = true
		if screen.screen_fx.letterboxed():
			screen.screen_fx.letterbox(false, 0.15)
	, true)
	return show


## The foe winds up its attack before the dodge ring: a close-up, its charge, the move's name.
static func windup(screen: BattleScreen, move: GameTitans.Move) -> FightShow:
	var show := FightShow.new("windup")
	show.tells = true
	var colour: Color = FightScreenFx.type_colour(move.type if move != null else "")
	show.at(0.0, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		screen.camera.cut("foe_close")
		screen.camera.drift(0.2)
		if screen.foe_figure != null:
			screen.foe_figure.act("attack")
		screen.fx.charge(screen.chest_of(1), colour, WINDUP, screen.battle.foe().species)
		if move != null:
			screen.screen_fx.slam(move.name.to_upper(), colour, Vector2(s.x * 0.32, s.y * 0.22), 80, 0.45, 6.0))
	show.at(WINDUP, func() -> void: screen.camera.cut("mine_hit"), true)
	return show


## A titan sent out after another (the leader's next one, ours after a swap or a knock-out). Ours comes out of the ball the
## kid throws, called back first (`called`) when it is a swap. However it starts, it takes as long.
static func send_out(screen: BattleScreen, side: int, called: bool = false) -> FightShow:
	var show := FightShow.new("send_out")
	show.tells = true
	var kid: FightTamer = screen.tamer if side == 0 else null
	var lands: float = 0.0 if kid == null else (SWAP_LANDS if called else NEXT_LANDS)
	if kid != null:
		var throws: float = CALL_BACK if called else 0.0
		show.at(0.0, func() -> void:
			screen.camera.cut("swap")
			if called:
				kid.call_back())
		show.at(throws, func() -> void: kid.send_out(screen.spot_of(0), lands - throws))
	var wait: float = _last_one(screen, show, 0.0) if side == 1 and screen.battle.foe_is_ace() else 0.0
	var t: float = _send_out_into(screen, show, wait + lands, side, 0.45 if kid == null else 0.3, not called) - lands
	show.at(t - 0.3, func() -> void: screen.camera.glide("wide", 0.3))
	show.at(t, func() -> void: screen.camera.home(), true)
	return show


## A leader's or trainer's strongest comes last: the lights sweep the ring and the ring flares before it
## comes, while the box still says whose strongest it is. Returns when it comes.
static func _last_one(screen: BattleScreen, show: FightShow, t: float) -> float:
	show.at(t, func() -> void:
		var colour: Color = FightScreenFx.VILLAIN if screen.is_villain() else FightScreenFx.type_colour(screen.battle.foe().species.type)
		screen.camera.cut("high")
		screen.camera.glide("establish", LAST_ONE)
		screen.screen_fx.speed_burst(colour, Vector2(0.62, 0.45), LAST_ONE)
		screen.sfx("super_hit", 0.6)
		if screen.stage_set != null:
			screen.stage_set.sweep_spots(LAST_ONE)
			screen.stage_set.pulse_ring(LAST_ONE))
	return t + LAST_ONE


## The win: our titan's victory pose and the word, before the end card.
static func victory(screen: BattleScreen, word: String) -> FightShow:
	var show := FightShow.new("victory")
	show.at(0.0, func() -> void:
		var s: Vector2 = screen.screen_fx.screen_size()
		var mine: Fighter = screen.battle.mine()
		screen.camera.cut("mine_low")
		screen.camera.drift(0.15)
		screen.camera.orbit(-7.0)
		if screen.mine_figure != null and screen.mine_figure.visible:
			screen.mine_figure.act("attack")
		screen.cry(0)
		screen.screen_fx.speed_burst(Color(1.0, 0.85, 0.3), screen.share_on_screen(screen.chest_of(0)), 1.2)
		screen.screen_fx.slam(word, Color(1.0, 0.85, 0.25), Vector2(s.x * 0.5, s.y * 0.28), 140, 1.0 if screen.tamer == null else KID_CHEERS - FightScreenFx.SLAM_IN - FightScreenFx.SLAM_OUT, -8.0)
		screen.fx.spray(screen.chest_of(0), FightScreenFx.type_colour(mine.species.type), 60, 5.0))
	if screen.tamer != null:
		show.at(0.0, func() -> void:
			screen.tamer.turn_to_player(true)
			screen.tamer.play(FightTamer.CHEER))
		show.at(KID_CHEERS, func() -> void:
			screen.camera.cut("tamer_end")
			screen.camera.drift(0.2))
	show.at(1.5, func() -> void: screen.camera.home(), true)
	return show


## The written cry: the titan's name, its last vowel stretched, shouted.
static func cry_word(f: Fighter) -> String:
	var n: String = f.species.name.trim_prefix(NightDust.NAME % "").to_upper()
	var vowel: int = -1
	for i: int in n.length():
		if "AEIOU".contains(n[i]):
			vowel = i
	if vowel > 0:
		n = n.substr(0, vowel + 1) + n[vowel].repeat(2) + n.substr(vowel + 1)
	return n + "!!"
