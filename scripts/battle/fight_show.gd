class_name FightShow
extends RefCounted
## A short scene the fight plays and waits for (an entrance, a power move's cutscene, a send-out):
## cues at set times on the fight's own clock. A tap or the accept button skips it: the cues still to
## come that the fight needs (`must`: titans shown, the hit let through, the camera home) run at
## once, in order, and the others are left out. A tap in its first moment (SETTLE) does nothing: it is
## the second half of the double tap that started it, and a child would never see the scene.

## Seconds before a tap may end it.
const SETTLE: float = 0.25

## What it is, for tests and pictures ("entrance", "power", "windup", "gather", "send_out", "victory").
var kind: String = ""
var skippable: bool = true
## The box of lines stands under it (one with words of its own shows none, but for the foe that powers up).
var tells: bool = false
## Seconds in.
var t: float = 0.0
var length: float = 0.0
var skipped: bool = false
## [at, Callable, must] in time order.
var _cues: Array = []
var _next: int = 0


func _init(of_kind: String) -> void:
	kind = of_kind


## Adds `call` at `at` seconds; `must` cues also run when the show is skipped. The show lasts at least
## until its last cue. Returns the show, so cues chain.
func at(time: float, call: Callable, must: bool = false) -> FightShow:
	var i: int = _cues.size()
	while i > 0 and float(_cues[i - 1][0]) > time:
		i -= 1
	_cues.insert(i, [time, call, must])
	length = maxf(length, time)
	return self


## Makes it last at least `time` seconds.
func lasts(time: float) -> FightShow:
	length = maxf(length, time)
	return self


## Plays on by `step` seconds; true once it is over.
func advance(step: float) -> bool:
	t += step
	while _next < _cues.size() and float(_cues[_next][0]) <= t:
		var cue: Array = _cues[_next]
		_next += 1
		(cue[1] as Callable).call()
	return t >= length and _next >= _cues.size()


## Whether a tap may end it now.
func takes_a_skip() -> bool:
	return skippable and t >= SETTLE


## Ends it now: only the cues still to come that must run do.
func skip() -> void:
	if not takes_a_skip():
		return
	skipped = true
	while _next < _cues.size():
		var cue: Array = _cues[_next]
		_next += 1
		if cue[2]:
			(cue[1] as Callable).call()
	t = length


func over() -> bool:
	return t >= length and _next >= _cues.size()
