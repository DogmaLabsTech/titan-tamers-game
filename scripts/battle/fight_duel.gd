class_name FightDuel
extends RefCounted
## The foe's attack from the first look at it to the last counter, on a BattleScreen: both titans in one
## picture, ours on its toes while the ring closes (DuelRing), the attack timed to land as the ring ends, ours
## already moving at the press. A dodge gets it out of the way; a counter slows time, slips the attack and
## strikes back; the foe may answer that, and so on, closer each time, until one misses. Pressing far too early
## makes ours stumble, and again trips it. The numbers are BattleRules', what follows from them Battle's, and
## how the titans move TitanClips'. The screen calls begin(), advance() and press() while the phase is DODGE, and
## asks shows() about each line of the news.

## Seconds the foe's typed attack flies (FightFx) and how long before that its model starts its own attack.
const FLIES: float = FightFx.MOVE_TIME
const WINDS_UP: float = 0.40
## A counter: how long (real seconds) the last moment is drawn out, and how slow it gets at most.
const SLOW_TIME: float = 0.30
const SLOWEST: float = 0.10
## Our strike leaves this long after the attack has missed (s), and the ring of its answer starts this long after.
const STRIKE_AFTER: float = 0.05
const ANSWER_AFTER: float = 0.58
## The answering side starts to slip aside this long before the strike would land.
const ANSWER_EARLY: float = 0.16
## How near a strike gets to the other one's middle, a share of both their heights.
const NEAR: float = 0.27
## One that is hit away from its place, or lying down, is back there and upright this long after (s).
const BACK_HOME: float = 0.45
const UPRIGHT: float = 0.18
## The side each of them slips aside to (TitanClips' mirror): the camera's, where the other one never hides it.
const WAYS: Array[float] = [-1.0, 1.0]
## The picture: the lens, and how much closer each round of a chain gets (degrees).
const SHOT: String = "duel"
const LENS: float = 45.0
## On a screen narrower than this (an iPad's) the lens opens up, so both titans stay in it.
const WIDE_SCREEN: float = 1.7
const CLOSER: float = 1.5
const CLOSEST: float = 5.0
## The big words stay under the health plates (px from the top of a 1080 px screen).
const WORDS_FROM: float = 350.0

var fight: BattleScreen
## "" until pressed; then "counter", "dodge" or "close"; "stumble" while ours cannot be pressed, "trip" to the end.
var state: String = ""
var _since: float = 0.0
## Seconds before the ring starts (our strike, and the foe's answer, play first).
var _lead: float = 0.0
var _launched: bool = false
var _wound: bool = false
## The foe's attack is on its way or has just arrived: a hit on ours is that one, and needs no other.
var _arrives: bool = false
## Ours countered: the hit on the foe is that strike.
var _strikes: bool = false
var _slow: float = 1.0
var _slow_left: float = 0.0
## Seconds since the last press (a double tap is one).
var _pressed_ago: float = 9.0
## The counters told so far in this exchange.
var _told: int = 0
## Each side's running clip: its job in FightFx, so it can be cut short.
var _jobs: Array = [null, null]


func _init(of: BattleScreen) -> void:
	fight = of


# --- the ring -----------------------------------------------------------------------------------

## The foe's attack (or its answer to our counter) comes now.
func begin() -> void:
	var battle: Battle = fight.battle
	state = ""
	_since = 0.0
	_launched = false
	_wound = false
	_arrives = false
	_pressed_ago = 9.0
	_lead = ANSWER_AFTER if battle.chain > 0 else 0.0
	if battle.will_block():
		return  # no press needed: FightActs shows the shield
	if battle.chain == 0:
		_told = 0
		_frame(0)
		if BattleScreen.shows_on():
			fight.camera.cut(SHOT)
			fight.camera.drift(0.10)
		_stand_ready()


## The picture for round `round_no`: from beside ours, a little behind, so the attack is seen coming.
func _frame(round_no: int) -> void:
	var mine: Vector3 = fight.spot_of(0)
	var foe: Vector3 = fight.spot_of(1)
	var tall: float = maxf(_tall(0), _tall(1)) / 1.75
	var ahead: Vector3 = (foe - mine).normalized()
	var beside: Vector3 = ahead.cross(Vector3.UP).normalized()
	var look: Vector3 = mine.lerp(foe, 0.44) + Vector3(0.0, 0.62 * tall, 0.0)
	var from: Vector3 = (beside * 0.88 - ahead * 0.47).normalized()
	var eye: Vector3 = look + from * lerpf(5.4, 5.9 * tall, 0.6) + Vector3(0.0, 0.75 * tall, 0.0)
	var screen: Vector2 = fight.screen_fx.screen_size()
	var lens: float = LENS - minf(CLOSEST, CLOSER * round_no)
	lens = rad_to_deg(2.0 * atan(tan(deg_to_rad(lens) * 0.5) * maxf(1.0, WIDE_SCREEN * screen.y / maxf(screen.x, 1.0))))
	fight.camera.shots[SHOT] = FightCamera.Shot.new(eye, look, lens, 2.0 if round_no % 2 == 0 else -2.5)


func _tall(side: int) -> float:
	var figure: TitanFigure = fight.figure_of(side)
	return figure.height if figure != null else 1.75


## A step of the fight's clock while the phase is DODGE.
func advance(step: float) -> void:
	var battle: Battle = fight.battle
	_since += step
	_pressed_ago += step
	if _lead > 0.0:
		_lead -= step
		if _lead > 0.0:
			return
		_stand_ready()
	fight.dodge_time += step
	var total: float = battle.ring_time()
	var left: float = total - fight.dodge_time
	if not battle.will_block():
		if state == "stumble" and _since >= BattleRules.STUMBLE:
			state = ""
			_stand_ready()
		_send_attack(left)
		_draw(left, total)
	if left <= 0.0:
		fight.overlay.visible = false
		fight.screen_fx.hide_dodge()
		_slow_left = 0.0
		battle.dodge(total - fight.dodge_pressed if fight.dodge_pressed >= 0.0 else -1.0)
		fight._after_action()


func _draw(left: float, total: float) -> void:
	var battle: Battle = fight.battle
	var move: GameTitans.Move = battle.incoming
	fight.screen_fx.show_dodge({
		"at": fight.on_screen(fight.chest_of(0)), "left": left, "total": total, "state": state, "since": _since,
		"counter": battle.counter_window(), "dodge": battle.dodge_window(), "chain": battle.chain,
		"colour": FightScreenFx.type_colour(move.type if move != null else ""),
	})


## The accept button or a tap while the ring closes.
func press() -> void:
	var battle: Battle = fight.battle
	if _lead > 0.0 or fight.dodge_pressed >= 0.0 or battle.tripped() or battle.will_block():
		return
	if fight.dodge_time < BattleRules.DODGE_DEAF or _pressed_ago < BattleRules.DOUBLE_TAP:
		return
	_pressed_ago = 0.0
	var left: float = battle.ring_time() - fight.dodge_time
	# One that still stumbles can do no more than dodge: the blue is all it is asked for (DuelRing).
	if left > (battle.dodge_window() if state == "stumble" else battle.early_window()):
		_too_early()
		return
	fight.dodge_pressed = fight.dodge_time
	_since = 0.0
	state = "counter" if left <= battle.counter_window() else ("dodge" if left <= battle.dodge_window() else "close")
	if state == "counter":
		Rumble.thump(fight)
		_draw_out(left)
	elif state == "dodge":
		fight.screen_fx.speed_burst(FightFx.DODGE, fight.share_on_screen(fight.chest_of(0)), 0.35, true)
	fight.sfx("dodge", 1.0 + 0.06 * battle.chain)
	_evade(0, minf(TitanClips.CLEAR, maxf(left, 0.01)))


func _too_early() -> void:
	var battle: Battle = fight.battle
	var ours: String = battle.mine().title()
	var trips: bool = battle.stumble()
	state = "trip" if trips else "stumble"
	_since = 0.0
	if trips:
		fight._say_line("Too many presses! %s trips." % ours, battle.mine())
		var moves: TitanMoves = TitanMoves.of(fight.mine_figure)
		_play(0, moves.trip if moves != null else "trip", 1.0, 1.4, func(t: float) -> float: return minf(t, TitanClips.TRIP_HOLD))
		if fight.mine_figure != null:
			fight.fx.dizzy(fight.mine_figure, true)
			fight.fx._kick_dust(fight.spot_of(0), Vector3.ZERO, 12, 0.18)
		fight.camera.shake(0.5, 0.25)
		fight.sfx("weak_hit", 0.7)
	else:
		fight._say_line("Too early! %s stumbles." % ours, battle.mine())
		_play(0, "stumble", WAYS[0])
		fight.sfx("weak_hit", 1.2)


## Draws the last moment before a counter out: `left` seconds of the fight take SLOW_TIME.
func _draw_out(left: float) -> void:
	_slow = clampf(left / SLOW_TIME, SLOWEST, 1.0)
	_slow_left = left
	fight.screen_fx.flash(FightFx.SUPER, 0.2, 0.35)
	fight.screen_fx.speed_burst(FightFx.SUPER, fight.share_on_screen(fight.chest_of(0)), 0.25)
	fight.camera.punch(7.0, 0.35)


## The fight's step, slower while the last moment before a counter is drawn out (the titans' own models too).
func slowed(step: float) -> float:
	var by: float = 1.0
	if _slow_left > 0.0:
		by = _slow
		step *= by
		_slow_left -= step
	elif _slow >= 1.0:
		return step
	else:
		_slow = 1.0
	for side: int in 2:
		var figure: TitanFigure = fight.figure_of(side)
		var player: AnimationPlayer = figure.model.animation_player() if figure != null and figure.model != null else null
		if player != null:
			player.speed_scale = by
	return step


# --- the attack on its way ------------------------------------------------------------------------

## The foe's attack leaves so that it lands as the ring ends: a typed one flies, a plain one it brings itself,
## and so it does its answer to a counter.
func _send_attack(left: float) -> void:
	var battle: Battle = fight.battle
	var foe: TitanFigure = fight.foe_figure
	var mine: TitanFigure = fight.mine_figure
	if foe == null or mine == null or battle.incoming == null:
		return
	var type: String = battle.incoming.type
	var flies: bool = battle.chain == 0 and not type.is_empty()
	# Gathered power has its own pose (FightActs), which a clip would fight with: that one makes a plain dash.
	var dashes: bool = battle.incoming_big and not flies
	var takes: float = FLIES if flies else (FightFx.DASH_TIME if dashes else TitanClips.HIT)
	if not _wound and (flies or dashes) and left <= takes + WINDS_UP:
		_wound = true
		if foe.model != null:
			foe.model.play_once("attack")
	if _launched or left > takes:
		return
	_launched = true
	_arrives = true
	fight.sfx("throw", 0.9)
	var at: Vector3 = _home(mine)
	var away: Vector3 = (at - _home(foe)).normalized()
	var chest: Vector3 = at + Vector3(0.0, mine.height * 0.5, 0.0)
	if flies:
		# Past it when it is out of the way already.
		fight.fx.move(type, FightFx.chest(foe), chest + (away * 1.5 if state == "dodge" else Vector3.ZERO), takes, _passes.bind(at))
	elif dashes:
		fight.fx.dash(foe, at, _passes.bind(at))
	else:
		_strike(1, 0, _passes.bind(at), at)


## It has arrived where ours stood: when ours is gone, it tears up the ground there.
func _passes(at: Vector3) -> void:
	if state != "counter" and state != "dodge":
		return
	fight.fx._ring(Vector3(at.x, FightFx.PAD_GROUND, at.z), "dust", 1.3, 0.35)
	fight.fx._kick_dust(at, Vector3.ZERO, 12)
	# A nudge, not a shake: the buttons need not wait for it.
	fight.camera.lean(at, 3.0, 0.45, 0.05)


# --- what the news says -----------------------------------------------------------------------------

## Whether a line about `side` is the duel's to show (BattleScreen._show_news leaves it then): `lands` runs as
## a hit lands.
func shows(text: String, side: int, lands: Callable) -> bool:
	if text == "Dodged!":
		_slam("DODGE!", FightFx.DODGE, side)
		_arrives = false
		return true
	if text == "COUNTER!":
		_told += 1
		if side == 0:
			_arrives = false
			_strikes = true
			_slam(_counter_word(), FightFx.SUPER, 0)
		else:
			_strikes = false
			_answered()
		return true
	if not text.begins_with("-"):
		return false
	if side == 0 and _arrives:
		_arrives = false
		var was: Transform3D = _let_go(0)
		fight._bar_wait[0] = 0.0
		var type: String = fight.battle.incoming.type if fight.battle.last_chain == 0 else ""
		fight.fx._lands(type, FightFx.chest(fight.foe_figure), lands)
		_bring_home(0, was)
		return true
	if side == 1 and _strikes:
		_strikes = false
		var chain: int = fight.battle.last_chain
		fight._bar_wait[1] = STRIKE_AFTER + TitanClips.HIT
		_strike(0, STRIKE_AFTER, func() -> void:
			var was: Transform3D = _let_go(1)
			lands.call()
			_bring_home(1, was)
			_cuts(1, chain)
		, _meets(1, STRIKE_AFTER + TitanClips.HIT))
		return true
	return false


## The words for the counters so far: how long the chain is.
func _counter_word() -> String:
	return "COUNTER!" if _told <= 1 else "COUNTER x%d!" % _told


func _slam(words: String, colour: Color, side: int, after: float = 0.0) -> void:
	var at: Vector2 = fight.on_screen(fight.chest_of(side) + Vector3(0.0, _tall(side) * 0.75, 0.0))
	at.y = maxf(at.y, WORDS_FROM * fight.screen_fx.screen_size().y / 1080.0)
	var grows: int = mini(30, 5 * _told)
	var lean: float = -8.0 if side == 0 else 7.0
	if after <= 0.0:
		_say_big(words, colour, at, 100 + grows, 0.45, lean)
	else:
		fight.fx._job(0.01, func(_u: float) -> void: pass, after, func() -> void: _say_big(words, colour, at, 100 + grows, 0.45, lean))


## One big word at a time: the last one makes room.
func _say_big(words: String, colour: Color, at: Vector2, font_size: int, hold: float, lean: float) -> void:
	for word: Node in fight.screen_fx.texts.find_children("Slam*", "Label", true, false):
		(word as Label).visible = false
	fight.screen_fx.slam(words, colour, at, font_size, hold, lean)


## The foe slips our strike and comes back at us: both in one breath, a little closer each round.
func _answered() -> void:
	var battle: Battle = fight.battle
	var lands: float = STRIKE_AFTER + TitanClips.HIT
	var at: Vector3 = fight.spot_of(1)
	_strike(0, STRIKE_AFTER, func() -> void:
		fight.fx._ring(Vector3(at.x, FightFx.PAD_GROUND, at.z), "dust", 1.2, 0.3)
		fight.fx._kick_dust(at, Vector3.ZERO, 10)
		fight.sfx("dodge", 1.0 + 0.06 * battle.chain)
	, _meets(1, lands))
	_evade(1, TitanClips.CLEAR, lands - ANSWER_EARLY)
	_slam(_counter_word(), FightCues.DANGER.lightened(0.15), 1, lands - 0.06)
	_frame(battle.chain_round())
	if BattleScreen.shows_on():
		fight.camera.glide(SHOT, 0.5)


## A counter that lands leaves a cut in the air, brighter the longer the chain was.
func _cuts(side: int, chain: int) -> void:
	var at: Vector3 = fight.chest_of(side)
	var type: String = fight.battle.mine().species.type
	fight.fx._cut(at + Vector3(0.0, 0.1, 0.25), type, 1.9 + 0.2 * mini(chain, 5), 0.5, 0.0)
	fight.camera.shake(1.0 + 0.25 * mini(chain, 5), 0.35)
	fight.camera.punch(8.0, 0.3)
	if chain >= 3:
		var s: Vector2 = fight.screen_fx.screen_size()
		_say_big("%dx CHAIN!" % chain, FightFx.SUPER, Vector2(s.x * 0.5, s.y * (0.13 if s.x > s.y * WIDE_SCREEN else 0.26)), 104, 0.9, -4.0)
		fight.screen_fx.flash(FightFx.SUPER, 0.3, 0.6)
		fight.sfx("super_sting")


# --- the titans' own moves ----------------------------------------------------------------------------

func _home(figure: TitanFigure) -> Vector3:
	return FightFx.rest_of(figure)


## Where the strike on side `side` meets it `after` seconds from now: it may still be on its way home.
func _meets(side: int, after: float) -> Vector3:
	var home: Vector3 = fight.spot_of(side)
	var job: Variant = _jobs[side]
	if job == null or not fight.fx._jobs.has(job) or not str(job["clip"]) in TitanClips.STRIKES:
		return home
	var t: float = float(job["t"]) - float(job["wait"]) + after
	var pose: PackedFloat32Array = TitanClips.pose(job["clip"], t)
	var moves: TitanMoves = TitanMoves.of(fight.figure_of(side))
	return home + moves.ahead * moves.reach * maxf(0.0, pose[TitanClips.index("fwd")])


func _stand_ready() -> void:
	_play(0, "ready", 1.0, fight.battle.ring_time() + 0.2, func(t: float) -> float: return fmod(t, TitanClips.READY_LOOP))
	if not fight.battle.incoming_big and fight.battle.chain == 0:
		_play(1, "ready", -1.0, fight.battle.ring_time() + 0.2, func(t: float) -> float: return fmod(t + 0.3, TitanClips.READY_LOOP))


## Side `side` gets out of the way, clear within `rush` seconds.
func _evade(side: int, rush: float, wait: float = 0.0) -> void:
	var way: float = WAYS[side]
	var figure: TitanFigure = fight.figure_of(side)
	if figure == null:
		return
	var moves: TitanMoves = TitanMoves.of(figure)
	var ahead: Vector3 = (fight.spot_of(1 - side) - fight.spot_of(side)).normalized()
	var aside: Vector3 = Vector3.UP.cross(ahead) * way
	if moves == null:
		fight.fx.hop(figure, aside)  # a flat stand-in has no bones to move
		return
	_play(side, moves.evade, way, TitanClips.length(moves.evade) - TitanClips.CLEAR + rush, func(t: float) -> float:
		return TitanClips.CLEAR * t / rush if t < rush else TitanClips.CLEAR + t - rush, wait)
	_swoosh(moves, way, ahead, wait)


## A painted breath of wind along the way it went, dust or spray where it left and where it lands.
func _swoosh(moves: TitanMoves, way: float, ahead: Vector3, wait: float) -> void:
	var figure: TitanFigure = moves.figure
	var home: Vector3 = _home(figure)
	var size: float = clampf(figure.height / 1.75, 0.75, 1.15)
	var aside: Vector3 = Vector3.UP.cross(ahead) * way
	var points := PackedVector3Array()
	var radii := PackedFloat32Array()
	for i: int in 17:
		var v: float = i / 16.0
		var pose: PackedFloat32Array = TitanClips.pose(moves.evade, 0.05 + 0.37 * v)
		points.append(home + (aside * pose[0] + Vector3.UP * pose[1] + ahead * pose[2]) * size + Vector3(0.0, figure.height * 0.42, 0.0))
		radii.append(0.15 * size * sin(PI * clampf(v * 0.92 + 0.04, 0.0, 1.0)) + 0.005)
	var breath: MeshInstance3D = fight.fx._tube("Swoosh", points, radii, "guard", {"additive": 0.55, "gain": 1.1, "soft": 0.35, "body": 0.7})
	fight.fx._job(0.42, func(u: float) -> void:
		FightFx._tune(breath, &"head", minf(u * 1.8, 1.05))
		FightFx._tune(breath, &"tail", clampf(u * 1.6 - 0.6, 0.0, 1.0))
	, wait, func() -> void: breath.queue_free())
	fight.fx._shine(figure, FightFx.DODGE, 0.5, func(m: ShaderMaterial, u: float) -> void: m.set_shader_parameter(&"rim", 1.0 - u), wait)
	_kick_up(moves.surf, home, -aside, 10, wait)
	_kick_up(moves.surf, home + aside * 1.4 * size, aside, 8, wait + 0.36)


## Spray takes the place of dust on Tsunamaw's way out and back. The drops stay
## where they broke off the wave as the fighter moves on.
func _kick_up(surf: TitanSurf, at: Vector3, way: Vector3, amount: int, wait: float) -> void:
	if surf == null:
		fight.fx._kick_dust(at, way, amount, wait)
		return
	fight.fx._puff("water", at + Vector3.UP * 0.44, {"name": "Spray", "shape": "droplet", "amount": amount,
		"ring": 0.95, "life": 0.56, "size": 0.18, "along": true, "dir": Vector3.UP + way * 0.7,
		"spread": 48.0, "speed": [2.3, 4.1], "gravity": -10.0, "sizes": "hold"}, wait)


## Side `side` goes for the other one, `then` runs as it gets there (`at`: where that is).
func _strike(side: int, wait: float, then: Callable, at: Vector3) -> void:
	var figure: TitanFigure = fight.figure_of(side)
	var other: TitanFigure = fight.figure_of(1 - side)
	if figure == null or other == null:
		then.call()
		return
	var moves: TitanMoves = TitanMoves.of(figure)
	if moves == null:
		fight.fx.dash(figure, at, then)
		return
	var from: Vector3 = _home(figure)
	var far: Vector3 = Vector3(at.x - from.x, 0.0, at.z - from.z)
	var near: float = (figure.height + other.height) * NEAR
	_play(side, moves.strike, 1.0, TitanClips.length(moves.strike), Callable(), wait, maxf(0.4, far.length() - near))
	# A shot on its way, as the fight sees it: what waits for the hit waits for this.
	fight.fx._flying += 1
	fight.fx._act(TitanClips.HIT, func(_u: float) -> void: pass, wait, func() -> void:
		fight.fx._flying -= 1
		fight.fx._lands("", FightFx.chest(figure) if is_instance_valid(figure) else from, then))
	var way: Vector3 = far.normalized()
	_kick_up(moves.surf, from, -way, 10, wait + 0.09)
	fight.fx._puff("", from + Vector3(0.0, figure.height * 0.5, 0.0), {"name": "Streak", "cell": "streak", "amount": 14, "life": 0.26, "size": 0.14, "long": 6.0,
		"along": true, "dir": way, "spread": 5.0, "speed": [5.0, 9.0], "reach": figure.height * 0.34, "sizes": "shrink", "look": {"additive": 0.5}}, wait + 0.12)
	_kick_up(moves.surf, from, way, 6, wait + 0.80)


## Runs `clip` on side `side`'s titan, in place of what it was doing. `at` turns the seconds since into the
## clip's own (none: as they are).
func _play(side: int, clip: String, way: float, length: float = -1.0, at: Callable = Callable(), wait: float = 0.0, reach: float = 1.0) -> void:
	var figure: TitanFigure = fight.figure_of(side)
	var moves: TitanMoves = TitanMoves.of(figure)
	if moves == null:
		return
	var takes: float = length if length > 0.0 else TitanClips.length(clip)
	var to: Vector3 = fight.spot_of(1 - side) - fight.spot_of(side)
	var strikes: bool = clip in TitanClips.STRIKES
	var turn: Array[int] = [-1]
	var cut: Array[bool] = [false]
	# Let go of once it has ended: a job that kept the one before it would keep them all.
	var before: Array = [_jobs[side]]
	if wait <= 0.0:
		_end_job(before.pop_back())
	fight.fx._act_away(figure, takes, func(f: TitanFigure, u: float) -> void:
		if cut[0]:
			return
		if turn[0] < 0:
			if not before.is_empty():
				_end_job(before.pop_back())
			turn[0] = moves.take(FightFx.rest_of(f), to, reach)
		var t: float = u * takes
		moves.step(turn[0], clip, at.call(t) if at.is_valid() else t, t, way, strikes)
		if u >= 1.0:
			moves.finish(turn[0])
	, wait)
	_jobs[side] = fight.fx._jobs.back()
	_jobs[side]["clip"] = clip
	_jobs[side]["cut"] = cut


## Cuts a clip's job short: it moves the titan no more, ends at the next step and no longer holds the fight up.
## (Static, and so must whatever a job's step calls be: a step that held the duel, which holds the job, would keep
## both for good.)
static func _end_job(job: Variant) -> void:
	if job != null:
		job["cut"][0] = true
		job["length"] = 0.0
		job["wait"] = 0.0


## Side `side` is hit: whatever it was doing stops. Returns where that left it (TitanMoves.let_go).
func _let_go(side: int) -> Transform3D:
	var figure: TitanFigure = fight.figure_of(side)
	_end_job(_jobs[side])
	_jobs[side] = null
	if figure == null:
		return Transform3D.IDENTITY
	if side == 0:
		fight.fx.dizzy(figure, false)
	var moves: TitanMoves = TitanMoves.of(figure)
	return moves.let_go() if moves != null else Transform3D.IDENTITY


## The hit throws it from where it `was`, not from its place: its way home is laid over the flinch (this job is
## the later one).
func _bring_home(side: int, was: Transform3D) -> void:
	var figure: TitanFigure = fight.figure_of(side)
	if figure == null or figure.model == null or was.is_equal_approx(Transform3D.IDENTITY):
		return
	var turned: Quaternion = was.basis.get_rotation_quaternion()
	# Now too: the flinch and this only start with the next step.
	figure.position += was.origin
	figure.model.quaternion = turned
	fight.fx._act_on(figure, BACK_HOME, func(f: TitanFigure, u: float) -> void:
		f.position += was.origin * (1.0 - smoothstep(0.0, 1.0, u))
		var over: float = 1.0 - smoothstep(0.0, 1.0, u * BACK_HOME / UPRIGHT)
		f.model.quaternion = Quaternion.IDENTITY.slerp(turned, over))
