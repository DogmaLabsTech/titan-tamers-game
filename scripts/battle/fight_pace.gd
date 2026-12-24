class_name FightPace
extends Node
## The fight's rhythm, by the speed of its own clock (BattleScreen.time_scale), so everything on it
## stays together: the waits between turns pass quickly once nothing moves, a titan going down (or
## ours hanging on) plays in slow motion for a beat, and the entrance of a foe already met is shorter.
## The dodge ring and the catch game always run at the fight's plain speed.
## BattleLife adds it to a fight; a fight without it (a test, a tool) plays at its plain speed. A
## time_scale someone else sets stays the ground this works on.

## A wait between turns with nothing moving runs this much faster.
const WAIT_SPEED: float = 2.4
## The entrance of a foe met before.
const AGAIN_SPEED: float = 1.6
## The slow beat: how slow, how long it holds and how long it takes back to speed (real seconds); a
## titan that is not the last holds SHORT of it.
const SLOW: float = 0.25
const SLOW_HOLD: float = 0.4
const SLOW_OUT: float = 0.3
const SHORT: float = 0.4
## The slow beat waits this long at most for the hit to land (the fight's seconds).
const LAND_LATEST: float = 0.8

var fight: BattleScreen
var cues: FightCues
## The foe was met before: its entrance is shorter.
var met_before: bool = false
var _plain: float = 1.0
var _set: float = 1.0
## Seconds of the fight's clock since a hit that brings the slow beat was shown (-1: none), and how
## much of the full beat it gets.
var _landing: float = -1.0
var _share: float = 1.0
## Real seconds into the slow beat (-1: none).
var _slow_t: float = -1.0


static func attach(to: BattleScreen, seen: bool = false) -> FightPace:
	var pace := FightPace.new()
	pace.name = "FightPace"
	pace.fight = to
	pace.met_before = seen
	pace._plain = to.time_scale
	pace._set = to.time_scale
	pace.cues = FightCues.attach(to)
	to.line_shown.connect(pace._on_line)
	to.add_child(pace)
	return pace


func _on_line(text: String, who: String) -> void:
	var battle: Battle = fight.battle
	if text.begins_with("-") and who == "foe" and not battle.foe().is_up():
		_beat(1.0 if battle.phase != Battle.Phase.NEXT else SHORT)
	elif text.begins_with("-") and who == "me" and (not battle.mine().is_up() or battle.outcome == "lost"):
		_beat(1.0 if battle.outcome == "lost" else SHORT)
	elif text.ends_with(" hangs on!"):
		_beat(SHORT)


func _beat(share: float) -> void:
	_landing = 0.0
	_share = share


## The slow beat plays now.
func slow() -> bool:
	return _slow_t >= 0.0


func _process(delta: float) -> void:
	if not is_equal_approx(fight.time_scale, _set):
		_plain = fight.time_scale
	_watch_the_hit(fight.step_of(delta))
	_set = _plain * _speed(delta)
	fight.time_scale = _set


## Starts the slow beat as the hit lands (after a super hit's own freeze).
func _watch_the_hit(step: float) -> void:
	if _landing < 0.0:
		return
	_landing += step
	if (fight.fx.shot_flying() or fight._freeze > 0.0) and _landing < LAND_LATEST:
		return
	_landing = -1.0
	if not fight.popup.visible:  # no beat behind the last throw's question
		_slow_t = 0.0


func _speed(delta: float) -> float:
	if _slow_t >= 0.0:
		_slow_t += delta
		var hold: float = SLOW_HOLD * _share
		if _slow_t < hold:
			return SLOW
		var out: float = (_slow_t - hold) / SLOW_OUT
		if out < 1.0:
			return lerpf(SLOW, 1.0, out * out)
		_slow_t = -1.0
	var show: FightShow = fight.show_playing()
	if show != null:
		return AGAIN_SPEED if met_before and show.kind == "entrance" else 1.0
	return WAIT_SPEED if _only_waiting() else 1.0


## Between turns, with everything the last one started over and its lines told in the box and read.
func _only_waiting() -> bool:
	var phase: Battle.Phase = fight.battle.phase
	return (phase == Battle.Phase.ENEMY or phase == Battle.Phase.NEXT) and _landing < 0.0 \
			and not fight.popup.visible and not fight._growth_pending() and not fight._ball_busy() \
			and not fight.fx.acting() and not cues.busy() and fight._bars_still() \
			and (fight.foe_may_go() if phase == Battle.Phase.ENEMY else fight.lines_read())
