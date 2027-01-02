class_name CatchGame
extends Control
## The catch mini game, "Heartbeat". The wild
## titan's heart is racing: it stands in a big heart-shaped frame, and with each beat another heart closes in on
## that frame (at half the fight tune's 144 beats a minute, one beat every 0.83 s: the same tempo, but not locked
## to the music's beat, so the closing hearts are the cue), and the player taps (finger, click) or presses
## A / Enter as the two hearts meet. Five beats. A beat on time calms it; a missed one only
## costs a little; mashing helps far less than tapping on the beat. How calm it got (0..1) goes to Battle.land_calm, where it
## sets the throw's grade (BattleRules.calm_chance).
## Made for a young child: it says what to do in big words, the heart is a big target, the timing
## is forgiving, and it shows TAP! as the hearts meet (a tap a little early counts too). About 6 seconds. The panel's line is the titan's own
## heartbeat: jagged where it still races, a soft wave where a tap calmed it.
## The fight screen drives it: advance(step) each frame (so its time_scale applies), and tap() for
## A / Enter; finger and mouse taps come in by _gui_input. Then show_result() shows GOTCHA! or IT
## BROKE FREE! while the 3D ball tells the same.

signal finished(calm: float)

## The fight tune's tempo (assets/audio/game/SOURCES.md: fight.ogg, 144 bpm); the heart beats at half.
const FIGHT_BPM: float = 144.0
const BEAT: float = 120.0 / FIGHT_BPM
const BEATS: int = 5
## Seconds of "get ready" before the first ring sets off, and the ring's travel time to the heart.
const LEAD_IN: float = 1.4
const RING_TRAVEL: float = 0.9
## How far from the beat a tap may be (s): within PERFECT it counts fully, within GOOD it counts
## GOOD_SCORE; further off (up to REACH) it is "off beat" and that beat may be tried again.
const PERFECT: float = 0.12
const GOOD: float = 0.26
const GOOD_SCORE: float = 0.6
const REACH: float = 0.4
## A second tap on a beat already scored (mashing) halves that beat's score.
const MASH_PENALTY: float = 0.5
## Seconds after the last beat before the game ends.
const END_HOLD: float = 0.5
## The heart-shaped frame round the wild titan and where a closing heart starts: its size to each side, in
## pixels of the screen. Hollow, so the titan shows in it.
const TARGET: float = 150.0
const RING_FROM: float = 380.0
## TAP! and the gold frame show from this long before the beat (s): the hearts all but touch then.
const CUE_EARLY: float = 0.17
## Half the square the hearts are drawn in, as frame sizes: its glow and a tap's wave fit in it. It grows with the
## closing heart, so that no more of the screen is painted than the hearts take.
const HEARTS_REACH: float = 2.05
## The panel with what to do and the heartbeat's line with the five beats on it: over the fight's message box at
## the bottom (shares of the screen's height), so the field stays clear for the hearts. The result
## word stands large in the middle under the titans, clear of both and of the throw's word over the wild one.
const PANEL_TOP: float = 0.77
const PANEL_BOTTOM: float = 0.975
const PANEL_SIDE: float = 20.0
const RESULT_AT: Vector2 = Vector2(0.5, 0.635)
const RESULT_SIZE: int = 150
const RESULT_WIDE: float = 0.60
## How long a word ("PERFECT!") floats, how long a tap's wave runs, and how long each letter of the result pops
## in and waits for the one before it.
const WORD_TIME: float = 0.55
const WAVE_TIME: float = 0.45
const RESULT_POP: float = 0.26
const LETTER_WAIT: float = 0.045
const WORD_FADE: float = 0.12
## Seconds the whole game takes to come in and to go.
const FADE: float = 0.22
const LEAN: float = 0.2
const INK: Color = Color(0.15, 0.05, 0.17)
const HEART_COLOUR: Color = Color(1.0, 0.36, 0.52)
const PERFECT_COLOUR: Color = Color(1.0, 0.83, 0.28)
const GOOD_COLOUR: Color = Color(0.52, 0.88, 1.0)
const MISS_COLOUR: Color = Color(1.0, 0.66, 0.62)
const EMPTY_COLOUR: Color = Color(0.24, 0.12, 0.27)
const SHADERS: String = "res://assets/battle/catch/%s.gdshader"

## Where the heart is on screen (the wild titan's middle); the screen keeps it up to date.
var target_at: Vector2 = Vector2.ZERO
## Easy timing widens the taps without moving the beats.
var timing_scale: float = 1.0
## Seconds since start, and each beat's score (-1: not yet judged).
var clock: float = 0.0
var scores: Array[float] = []
var running: bool = false
## Words floating up from the heart: {"text", "age", "score"}.
var words: Array[Dictionary] = []
## "" while playing; "GOTCHA!" or "IT BROKE FREE!" once the ball has told.
var result: String = ""
var result_age: float = 0.0
## Seconds since the last tap that counted (its wave), and how clear the game is drawn (it fades in and out).
var _wave: float = INF
var _shown: float = 0.0
var _veil: ColorRect
var _hearts: ColorRect
var _panel: ColorRect
var _front: Control
var _word_layer: Control
static var _type: FontVariation
## The shaders, kept for the run: every throw makes a new game, and none should wait for them again.
static var _kept: Dictionary[String, Shader] = {}


## How calm the titan is (0..1) from the beats' scores.
static func calm_of(beat_scores: Array[float]) -> float:
	var total: float = 0.0
	for s: float in beat_scores:
		total += maxf(0.0, s)
	return clampf(total / BEATS, 0.0, 1.0)


## A tap `off` seconds from its beat: its score.
static func score_of(off: float, by: float = 1.0) -> float:
	var a: float = absf(off)
	if a <= PERFECT * by:
		return 1.0
	if a <= GOOD * by:
		return GOOD_SCORE
	return 0.0


## A real tap: a left click or a finger going down. Not the copy Godot makes of it (a click also comes
## as a touch, a touch as a click), not a right click or the wheel.
static func is_tap(event: InputEvent) -> bool:
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return false
	if event is InputEventMouseButton:
		var click := event as InputEventMouseButton
		return click.pressed and click.button_index == MOUSE_BUTTON_LEFT
	return event is InputEventScreenTouch and (event as InputEventScreenTouch).pressed


## When beat `i` falls (s from start).
static func beat_time(i: int) -> float:
	return LEAD_IN + RING_TRAVEL + i * BEAT


## The whole game's length (s): from start() to finished.
static func length() -> float:
	return beat_time(BEATS - 1) + END_HOLD


func _init() -> void:
	name = "CatchGame"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	# The hush, the hearts and the panel are one shader each; the words are drawn over them.
	_veil = _layer("Veil", "veil")
	_hearts = _layer("Hearts", "hearts")
	_panel = _layer("Panel", "panel")
	_front = Control.new()
	_front.name = "Front"
	_front.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_front.draw.connect(_draw_front)
	add_child(_front)
	_word_layer = Control.new()
	_word_layer.name = "Word"
	_word_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_word_layer.material = _shader("word")
	_word_layer.draw.connect(_draw_result)
	add_child(_word_layer)
	_place()


func _layer(piece: String, shader: String) -> ColorRect:
	var made := ColorRect.new()
	made.name = piece
	made.mouse_filter = Control.MOUSE_FILTER_IGNORE
	made.material = _shader(shader)
	add_child(made)
	return made


static func _shader(id: String) -> ShaderMaterial:
	var made := ShaderMaterial.new()
	if not _kept.has(id):
		_kept[id] = load(SHADERS % id) as Shader
	made.shader = _kept[id]
	return made


func start(at: Vector2) -> void:
	target_at = at
	clock = 0.0
	scores.clear()
	for i: int in BEATS:
		scores.append(-1.0)
	words.clear()
	result = ""
	result_age = 0.0
	running = true
	_wave = INF
	mouse_filter = Control.MOUSE_FILTER_STOP
	_place()


## The beat nearest to now, and how far off it is (s).
func nearest_beat() -> int:
	var nearest: int = 0
	for i: int in BEATS:
		if absf(clock - beat_time(i)) < absf(clock - beat_time(nearest)):
			nearest = i
	return nearest


## True while a tap now would count in full for a beat not yet scored.
func on_beat() -> bool:
	var i: int = nearest_beat()
	return running and scores[i] <= 0.0 and absf(clock - beat_time(i)) <= PERFECT * timing_scale * 0.5


func _gui_input(event: InputEvent) -> void:
	if is_tap(event):
		tap()
		accept_event()


## The player tapped now: judged against the nearest beat.
func tap() -> void:
	if not running or clock < LEAD_IN:
		return
	var i: int = nearest_beat()
	var off: float = clock - beat_time(i)
	if absf(off) > REACH:
		return
	# A second tap on a beat that already scored halves it (mashing helps far less than tapping on time); an off-beat tap
	# leaves the beat open for a better one.
	if scores[i] > 0.0:
		scores[i] *= MASH_PENALTY
		return
	scores[i] = score_of(off, timing_scale)
	if scores[i] > 0.0:
		FightSound.beat_good()
		_wave = 0.0
	_word("PERFECT!" if scores[i] >= 1.0 else ("GOOD!" if scores[i] > 0.0 else "Wait for it..."), scores[i])


func _word(text: String, score: float) -> void:
	words.append({"text": text, "age": 0.0, "score": score})


## Moves the game on `step` seconds: beats nobody tapped become misses; the end sends `finished`.
func advance(step: float) -> void:
	for w: Dictionary in words:
		w["age"] = float(w["age"]) + step
	words = words.filter(func(w: Dictionary) -> bool: return float(w["age"]) < WORD_TIME)
	if not result.is_empty():
		result_age += step
	_wave += step
	_place()
	if not running:
		return
	clock += step
	for i: int in BEATS:
		if clock - step < beat_time(i) and clock >= beat_time(i):
			FightSound.heartbeat()
	for i: int in BEATS:
		if scores[i] < 0.0 and clock > beat_time(i) + REACH:
			scores[i] = 0.0
			_word("Missed", 0.0)
			FightSound.beat_miss()
	if clock >= length():
		stop()


## Ends the game now and, when `report`, sends how calm the titan got (beats still to come count as
## missed).
func stop(report: bool = true) -> void:
	if not running:
		return
	running = false
	# Taps go through to the fight again; only the result word is drawn from now on.
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	if report:
		finished.emit(calm_of(scores))


## The ball has told: show the big word. A ball that does not hold first strains (BallThrow.STRAIN): the word
## waits for it to burst.
func show_result(caught: bool) -> void:
	result = "GOTCHA!" if caught else "IT BROKE FREE!"
	if caught:
		FightSound.catch_lock()  # the ball clicks shut: only on a catch, not when the beats end
	result_age = 0.0 if caught else -BallThrow.OUTCOME_TIME * BallThrow.STRAIN
	_place()


## The game fades in and out on its own clock: the fight does not advance it while the ball flies.
func _process(delta: float) -> void:
	var to: float = 1.0 if running else 0.0
	if _shown != to:
		_shown = move_toward(_shown, to, delta / FADE)
		_place()


## Puts every layer where and how it is now.
func _place() -> void:
	var on: bool = _shown > 0.0
	for layer: Control in [_veil, _hearts, _panel, _front]:
		layer.visible = on
	_word_layer.visible = not result.is_empty() and result_age >= 0.0
	# It fades just before the fight takes the game away.
	var left: float = BallThrow.OUTCOME_TIME - result_age - (0.0 if result == "GOTCHA!" else BallThrow.OUTCOME_TIME * BallThrow.STRAIN)
	_word_layer.modulate.a = clampf(left / WORD_FADE, 0.0, 1.0)
	_word_layer.queue_redraw()
	if not on:
		return
	var thump: float = _thump()
	_veil.size = size
	_set_look(_veil, {"box": size, "at": target_at, "beat": thump, "shown": _shown})
	# It comes in from big and goes by closing on the titan.
	var come: float = 1.0 + (0.5 if running else -0.35) * (1.0 - _shown) * (1.0 - _shown)
	var rings: Vector4 = _closing()
	var reach: float = maxf(TARGET * come * HEARTS_REACH, maxf(rings.x, rings.z) + 24.0)
	_hearts.position = target_at - Vector2.ONE * reach
	_hearts.size = Vector2.ONE * reach * 2.0
	_set_look(_hearts, {"reach": reach, "frame": TARGET * come, "rings": rings, "now": 1.0 if cue() else 0.0, "beat": thump,
		"good": clampf(1.0 - _wave / WAVE_TIME, 0.0, 1.0), "calmed": calm_of(scores), "shown": _shown})
	var box: Rect2 = panel_box()
	var room: float = 30.0
	_panel.position = box.position - Vector2.ONE * room
	_panel.size = box.size + Vector2.ONE * room * 2.0
	_set_look(_panel, {"box": box.size, "room": room, "lean": LEAN, "beat": thump, "shown": _shown})
	_front.modulate.a = _shown
	_front.queue_redraw()


static func _set_look(layer: Control, values: Dictionary) -> void:
	var look := layer.material as ShaderMaterial
	for key: String in values:
		look.set_shader_parameter(key, values[key])


## Where the panel is: along the bottom, over the fight's box of lines. It slides up as the game comes in.
func panel_box() -> Rect2:
	var wide: float = size.x - 2.0 * PANEL_SIDE
	return Rect2(PANEL_SIDE, size.y * PANEL_TOP + 40.0 * (1.0 - _shown), wide, size.y * (PANEL_BOTTOM - PANEL_TOP))


## The heart's thump now: 1 on a beat, gone 0.3 s later.
func _thump() -> float:
	var most: float = 0.0
	for i: int in BEATS:
		var since: float = clock - beat_time(i)
		if since >= -0.05:
			most = maxf(most, clampf(1.0 - since / 0.3, 0.0, 1.0))
	return most


## True while a tap would count for a beat not yet scored.
func tap_counts() -> bool:
	if not running or clock < LEAD_IN or scores.is_empty():
		return false
	var i: int = nearest_beat()
	return scores[i] <= 0.0 and score_of(clock - beat_time(i), timing_scale) > 0.0


## True while the frame is gold and says TAP!: the hearts meet, and a tap counts.
func cue() -> bool:
	return tap_counts() and clock >= beat_time(nearest_beat()) - CUE_EARLY * timing_scale


## The hearts closing in now, one for each beat still to come (never more than two at once): size and how clear.
func _closing() -> Vector4:
	var out: Array[Vector2] = []
	for i: int in BEATS:
		var left: float = beat_time(i) - clock
		if running and left >= -0.05 and left <= RING_TRAVEL and out.size() < 2:
			var t: float = clampf(1.0 - left / RING_TRAVEL, 0.0, 1.0)
			# Quick from far out, then slower, so the meeting is easy to see coming; it fades in once the last
			# beat's word has had its say.
			out.append(Vector2(TARGET + (RING_FROM - TARGET) * pow(1.0 - t, 1.5), smoothstep(0.12, 0.5, t)))
	while out.size() < 2:
		out.append(Vector2.ZERO)
	return Vector4(out[0].x, out[0].y, out[1].x, out[1].y)


## The words and the panel's line.
func _draw_front() -> void:
	var box: Rect2 = panel_box()
	var title: String = "Calm it down! Get ready..." if clock < LEAD_IN else "Tap when the hearts meet!"
	_text(_front, title, Vector2(box.get_center().x, box.position.y + box.size.y * 0.27), 54, Color.WHITE)
	_draw_pulse(Rect2(box.position + Vector2(90.0, box.size.y * 0.47), Vector2(box.size.x - 180.0, box.size.y * 0.42)))
	if cue():
		var hop: float = absf(sin(clock * 12.0))
		_text(_front, "TAP!", target_at + Vector2(0.0, TARGET + 78.0 - hop * 8.0), 78, PERFECT_COLOUR)
	for w: Dictionary in words:
		var age: float = float(w["age"]) / WORD_TIME
		var score: float = float(w["score"])
		var c: Color = PERFECT_COLOUR if score >= 1.0 else (GOOD_COLOUR if score > 0.0 else MISS_COLOUR)
		var pop: float = _back_out(clampf(age / 0.22, 0.0, 1.0))
		var at: Vector2 = target_at + Vector2(0.0, -TARGET - 66.0 - 26.0 * age)
		if score > 0.0:
			_little_hearts(at, age, c)
		_text(_front, str(w["text"]), at, 66 if score >= 1.0 else 54, Color(c, 1.0 - smoothstep(0.7, 1.0, age)), pop)


## The titan's heartbeat across the panel, a heart on it for each beat: jagged and rosy where it still races or was
## missed, a soft wave in the tap's colour where it was calmed. The part to come is faint.
func _draw_pulse(box: Rect2) -> void:
	var middle: float = box.get_center().y
	var part: float = box.size.x / BEATS
	for i: int in BEATS:
		var s: float = scores[i] if i < scores.size() else -1.0
		var colour: Color = _score_colour(s)
		var line := PackedVector2Array()
		for k: int in 41:
			var u: float = k / 40.0
			line.append(Vector2(box.position.x + (i + u) * part, middle - _pulse(u, clampf(s, 0.0, 1.0)) * box.size.y * 0.5))
		var clear: float = 1.0 if s >= 0.0 else 0.45
		_front.draw_polyline(line, Color(INK, 0.55 * clear), 11.0, true)
		_front.draw_polyline(line, Color(colour if s > 0.0 else HEART_COLOUR.lerp(Color.WHITE, 0.25), clear), 5.0, true)
	for i: int in BEATS:
		var s: float = scores[i] if i < scores.size() else -1.0
		var at := Vector2(box.position.x + (i + 0.5) * part, middle)
		var next: bool = running and s < 0.0 and i == nearest_beat() and clock >= LEAD_IN
		_heart(_front, at, 36.0 if s > 0.0 or next else 31.0, _score_colour(s), next)
	# A spark runs along it with the time.
	var along: float = spark_share()
	var spark := Vector2(box.position.x + along * box.size.x, middle)
	if along >= 0.0 and along <= 1.0:
		_front.draw_circle(spark, 13.0, Color(1.0, 0.95, 0.85, 0.35), true, -1.0, true)
		_front.draw_circle(spark, 6.5, Color(1.0, 0.98, 0.92), true, -1.0, true)


static func _score_colour(s: float) -> Color:
	if s >= 1.0:
		return PERFECT_COLOUR
	if s > 0.0:
		return GOOD_COLOUR
	return EMPTY_COLOUR if s < 0.0 else Color(0.56, 0.30, 0.42)


## Where the spark is along the panel's line now (0 to 1): on each heart as its beat comes.
func spark_share() -> float:
	return ((clock - beat_time(0)) / BEAT + 0.5) / BEATS


## One beat of the line (`u` 0 to 1, up 1 to -1), from a racing heart's spikes (calm 0) to a soft swell (1).
static func _pulse(u: float, calm: float) -> float:
	var wild: float = 0.0
	for spike: Array in [[0.14, 0.30, 0.045], [0.24, -0.45, 0.035], [0.32, 1.0, 0.04], [0.68, -0.8, 0.04], [0.76, 0.65, 0.04], [0.86, -0.25, 0.04]]:
		wild += float(spike[1]) * maxf(0.0, 1.0 - absf(u - float(spike[0])) / float(spike[2]))
	return lerpf(wild, sin(u * TAU) * 0.42, calm)


## Small hearts flying off a good tap's word.
func _little_hearts(at: Vector2, age: float, colour: Color) -> void:
	for k: int in 6:
		var way := Vector2.from_angle(-PI * (0.08 + 0.168 * k))
		var out: float = 1.0 - (1.0 - age) * (1.0 - age)
		var here: Vector2 = at + way * Vector2(190.0, 86.0) * (0.55 + 0.6 * out) + Vector2(0.0, 46.0 * age * age)
		_heart(_front, here, 13.0 * (1.0 - age) * (1.0 + 0.4 * (k % 2)), colour.lerp(HEART_COLOUR, 0.5 * (k % 2)), false)


## GOTCHA! hops in letter by letter in gold; IT BROKE FREE! tips in softly.
func _draw_result() -> void:
	if result.is_empty() or result_age < 0.0:
		return
	var caught: bool = result == "GOTCHA!"
	var font: Font = type()
	var look := _word_layer.material as ShaderMaterial
	look.set_shader_parameter(&"high", Color(1.0, 0.98, 0.74) if caught else Color(1.0, 0.95, 0.90))
	look.set_shader_parameter(&"deep", Color(1.0, 0.60, 0.08) if caught else Color(0.98, 0.52, 0.48))
	look.set_shader_parameter(&"tall", RESULT_SIZE * 0.78)
	# Never wider than its share of the screen, on a 4:3 one too.
	var fit: float = minf(1.0, size.x * RESULT_WIDE / maxf(1.0, font.get_string_size(result, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE).x))
	var middle: Vector2 = size * RESULT_AT
	var foot := Vector2(0.0, RESULT_SIZE * 0.36)
	# A longer word's letters come faster, so there is time to read it.
	var wait: float = LETTER_WAIT * minf(1.0, 5.0 / result.length())
	# The edges of all the letters first, so none lies on its neighbour's face.
	for edge: bool in [true, false]:
		var x: float = -font.get_string_size(result, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE).x * fit / 2.0
		for i: int in result.length():
			var letter: String = result[i]
			var wide: float = font.get_string_size(letter, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE).x
			var since: float = result_age - i * wait
			var pop: float = clampf(since / RESULT_POP, 0.0, 1.0)
			if pop > 0.0 and letter != " ":
				var grow: float = fit * (0.3 + 0.7 * _back_out(pop))
				var hop: float = -34.0 * sin(pop * PI) - (7.0 * sin(maxf(since - RESULT_POP, 0.0) * 6.0 - i * 0.7) if caught else 0.0)
				var tip: float = (0.10 * (1.0 - pop) * (1.0 if i % 2 == 0 else -1.0)) if caught else (0.03 * (1.0 if i % 2 == 0 else -1.0))
				_word_layer.draw_set_transform(middle + Vector2(x + wide * fit / 2.0, hop), tip, Vector2(grow, grow))
				var from := foot - Vector2(wide / 2.0, 0.0)
				if edge:
					_word_layer.draw_string_outline(font, from + Vector2(0.0, 7.0), letter, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE, 34, Color(INK, 0.45))
					_word_layer.draw_string_outline(font, from, letter, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE, 26, INK)
				else:
					_word_layer.draw_string(font, from, letter, HORIZONTAL_ALIGNMENT_LEFT, -1, RESULT_SIZE, Color.WHITE)
			x += wide * fit
	_word_layer.draw_set_transform(Vector2.ZERO)


## The game's heavy type, leaning forward like the fight's own words.
static func type() -> Font:
	if _type == null:
		_type = GameTheme.font().duplicate() as FontVariation
		_type.variation_transform = Transform2D(Vector2(1.0, LEAN), Vector2(0.0, 1.0), Vector2.ZERO)
	return _type


## `text` round `at` (its middle), with a dark edge; `grow` its size (a pop).
static func _text(on: Control, text: String, at: Vector2, font_size: int, c: Color, grow: float = 1.0) -> void:
	var font: Font = type()
	var w: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	var from := Vector2(-w / 2.0, font_size * 0.36)
	on.draw_set_transform(at, 0.0, Vector2.ONE * maxf(grow, 0.01))
	on.draw_string_outline(font, from + Vector2(0.0, 4.0), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 14, Color(INK, 0.4 * c.a))
	on.draw_string_outline(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, 13, Color(INK, c.a))
	on.draw_string(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, c)
	on.draw_set_transform(Vector2.ZERO)


## A glossy little heart: dark edge, a cream rim, a face lighter at the top, a highlight. `lit`: it is this one's turn.
static func _heart(on: Control, at: Vector2, r: float, fill: Color, lit: bool) -> void:
	if r < 1.0:
		return
	var ring := PackedVector2Array()
	var colours := PackedColorArray()
	for i: int in 36:
		var t: float = TAU * i / 36.0
		# The usual heart curve, its lobes fuller and its tip rounder.
		var p := Vector2(16.0 * pow(sin(t), 3.0), -(13.0 * cos(t) - 5.0 * cos(2.0 * t) - 2.0 * cos(3.0 * t) - cos(4.0 * t)) - 1.5) / 17.0
		ring.append(p)
		colours.append(fill.lightened(0.28).lerp(fill.darkened(0.18), clampf(p.y * 0.6 + 0.5, 0.0, 1.0)))
	var heart := func(grow: float, paint: PackedColorArray) -> void:
		var here := PackedVector2Array()
		for p: Vector2 in ring:
			here.append(at + p * (r + grow))
		on.draw_polygon(here, paint)
		here.append(here[0])
		on.draw_polyline(here, paint[0], 1.5, true)
	heart.call(r * 0.26 + 1.0, PackedColorArray([Color(INK, fill.a)]))
	heart.call(r * 0.13, PackedColorArray([Color(PERFECT_COLOUR if lit else Color(1.0, 0.94, 0.84), fill.a)]))
	heart.call(0.0, colours)
	on.draw_circle(at + Vector2(-0.42, -0.42) * r, r * 0.17, Color(1.0, 1.0, 1.0, 0.8 * fill.a), true, -1.0, true)


static func _back_out(u: float) -> float:
	var k: float = u - 1.0
	return 1.0 + 2.7 * k * k * k + 1.7 * k * k
