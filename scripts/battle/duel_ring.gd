class_name DuelRing
extends RefCounted
## The ring a dodge or a counter is timed by, painted over our titan (FightScreenFx): it closes on a
## gold band, where a press counters, with a blue one round it, where a press dodges. The bands are as wide
## as the time there is, so a child sees how tight it is, and sees the gold one narrow as a chain of
## counters goes on. A press too early dims it and takes the gold band away.

## The gold band's middle (px from the titan's), and how fast the ring closes (px a second).
const MIDDLE: float = 104.0
const CLOSES: float = 150.0
const GOLD: Color = Color(1.0, 0.82, 0.2)
const BLUE: Color = Color(0.36, 0.74, 1.0)
const CREAM: Color = Color(1.0, 0.98, 0.93)
const SPOILT: Color = Color(0.78, 0.74, 0.74)
const BAD: Color = Color(1.0, 0.36, 0.28)
const OUTLINE: Color = Color(0.13, 0.08, 0.2, 0.9)
const LINE: String = "Press once: blue dodges, gold counters!"
const CHAIN_LINE: String = "It counters back! Hit the gold!"
const DODGE_ONLY: String = "Now only blue: dodge!"

## What it shows, as FightDuel fills it in: at (on the screen), left and total (seconds), counter and dodge (their
## windows, seconds), state ("" closing, "counter", "dodge" or "close" once pressed well, "stumble", "trip"),
## since (seconds since that press), colour (the attack's), chain (counters so far).


static func paint(on: Control, ring: Dictionary, clock: float) -> void:
	var at: Vector2 = ring["at"]
	var state: String = ring["state"]
	var since: float = ring["since"]
	var gold: float = ring["counter"]
	var blue: float = ring["dodge"]
	# The gold band lies evenly round MIDDLE: the ring is in its heart half the window before the end.
	var end: float = MIDDLE - 0.5 * maxf(gold, 0.08) * CLOSES
	var fade: float = 1.0
	if state in ["counter", "dodge", "close"]:
		fade = 1.0 - smoothstep(0.10, 0.30, since)
	if fade <= 0.0:
		return
	# A press dodges now, also for one that still stumbles.
	var in_blue: bool = float(ring["left"]) <= blue
	var lit: float = 0.5 + 0.5 * sin(clock * 9.0)
	if state != "trip":
		_band(on, at, end + gold * CLOSES, end + blue * CLOSES, BLUE, (0.78 if state != "stumble" or in_blue else 0.30) * fade)
		if gold > 0.0:
			_band(on, at, end, end + gold * CLOSES, GOLD, (0.80 + 0.15 * lit) * fade)
			on.draw_arc(at, end, 0.0, TAU, 72, Color(CREAM, 0.9 * fade), 3.0, true)
	var left: float = ring["left"]
	var radius: float = end + left * CLOSES
	var colour: Color = CREAM.lerp(ring["colour"], 0.35)
	var wide: float = 13.0
	match state:
		"counter":
			colour = GOLD
			radius += 60.0 * smoothstep(0.0, 0.30, since)
			wide = 22.0 * fade + 4.0
		"dodge":
			colour = BLUE
			radius += 40.0 * smoothstep(0.0, 0.30, since)
			wide = 18.0 * fade + 4.0
		"close":
			colour = SPOILT
		"stumble", "trip":
			colour = BAD if state == "trip" else (BLUE.lerp(Color.WHITE, 0.55) if in_blue else SPOILT)
			at += Vector2(sin(since * 60.0), 0.0) * 12.0 * maxf(0.0, 1.0 - since / 0.3)
		_:
			if left <= gold:
				colour = GOLD.lerp(Color.WHITE, 0.55)
			elif left <= blue:
				colour = BLUE.lerp(Color.WHITE, 0.55)
	on.draw_arc(at, radius, 0.0, TAU, 72, Color(OUTLINE, 0.55 * fade), wide + 8.0, true)
	on.draw_arc(at, radius, 0.0, TAU, 72, Color(colour, fade), wide, true)
	if state.is_empty() or state == "stumble":
		# Four ticks turning on it, so it reads as moving even when it is near.
		for k: int in 4:
			var way := Vector2.from_angle(clock * 3.0 + TAU * k / 4.0)
			on.draw_line(at + way * (radius - 15.0), at + way * (radius + 15.0), colour, 7.0, true)
	_words(on, ring, at, fade)


static func _band(on: Control, at: Vector2, from: float, to: float, colour: Color, alpha: float) -> void:
	if to > from:
		on.draw_arc(at, (from + to) * 0.5, 0.0, TAU, 72, Color(colour, alpha), to - from, true)


static func _words(on: Control, ring: Dictionary, at: Vector2, fade: float) -> void:
	var state: String = ring["state"]
	var chain: int = ring["chain"]
	var word: String = "PRESS!"
	var line: String = LINE if chain == 0 else CHAIN_LINE
	var colour: Color = Color(1.0, 0.95, 0.4)
	match state:
		"stumble":
			line = DODGE_ONLY
			if float(ring["left"]) > float(ring["dodge"]):
				word = "TOO EARLY!"
				colour = BAD.lightened(0.25)
		"trip":
			word = "TRIPPED!"
			line = "One press is enough!"
			colour = BAD.lightened(0.25)
		"counter", "dodge", "close":
			return
		_:
			if float(ring["left"]) > float(ring["dodge"]):
				word = "WAIT..." if chain == 0 else "READY..."
				colour = CREAM
	var font: Font = GameTheme.font()
	var size: Vector2 = on.size
	var under: Vector2 = at + Vector2(-260.0, MIDDLE + 112.0)
	on.draw_string_outline(font, under, word, HORIZONTAL_ALIGNMENT_CENTER, 520.0, 60, 14, Color(OUTLINE, fade))
	on.draw_string(font, under, word, HORIZONTAL_ALIGNMENT_CENTER, 520.0, 60, Color(colour, fade))
	var low := Vector2(0.0, 232.0)
	on.draw_string_outline(font, low, line, HORIZONTAL_ALIGNMENT_CENTER, size.x, 40, 14, Color(OUTLINE, fade))
	on.draw_string(font, low, line, HORIZONTAL_ALIGNMENT_CENTER, size.x, 40, Color(CREAM, fade))
