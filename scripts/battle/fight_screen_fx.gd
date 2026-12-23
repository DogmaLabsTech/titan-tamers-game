class_name FightScreenFx
extends Control
## The fight's effects drawn on the screen over the 3D stage, the anime way: speed
## lines, colour flashes, slanted letterbox bars for a cutscene, big words that
## slam in (a move's name, SUPER!, a leader's name), jagged shout bubbles (a battle cry), impact
## bursts, the VERSUS slam, a glitch for a villain, and the dodge ring closing on our titan. All
## drawn in code (shaders and _draw), no pictures. It takes no input: taps go through to the fight.
## Every effect is a job on the fight's own clock (advance), so a faster test sees the same, and
## finish_all() ends them at once.

const TYPE_COLOURS: Dictionary[String, Color] = {
	"fire": Color(1.0, 0.42, 0.16),
	"water": Color(0.18, 0.58, 1.0),
	"nature": Color(0.3, 0.82, 0.3),
	"storm": Color(1.0, 0.82, 0.15),
	"cosmic": Color(0.66, 0.4, 1.0),
	"": Color(0.95, 0.95, 1.0),
}
## The villain's colour (glitch, the name slam).
const VILLAIN: Color = Color(0.65, 0.25, 1.0)
const OUTLINE: Color = Color(0.05, 0.03, 0.1)
## How long a slammed word takes to crash in and to slide away (s).
const SLAM_IN: float = 0.12
const SLAM_OUT: float = 0.18
## Half the width VS takes in the middle of the versus slam (px).
const VS_ROOM: float = 150.0
## What the dodge ring asks.
const DODGE_LINE: String = "DODGE! Tap or press when the rings meet"

const SPEED_SHADER: String = """
shader_type canvas_item;
uniform vec4 colour : source_color = vec4(1.0);
uniform float amount = 0.0;
uniform vec2 centre = vec2(0.5, 0.5);
uniform float aspect = 1.78;
uniform float sideways = 0.0;
uniform float clock = 0.0;
float hash(float n) { return fract(sin(n) * 43758.5453); }
void fragment() {
	vec2 p = UV - centre;
	p.x *= aspect;
	float lines;
	if (sideways > 0.5) {
		// Short brushed streaks, new ones all the time, thick in the middle and drawn out to nothing;
		// the picture's middle, where the figures and words are, stays clear.
		float lane = UV.y * 46.0 + sin(UV.x * 3.0) * 0.4;
		float id = floor(lane) + floor(clock * 9.0) * 61.0;
		float across = abs(fract(lane) - 0.5) * 2.0;
		float reach = 0.16 + 0.22 * hash(id + 3.0);
		float s = (UV.x + fract(clock * 9.0) * 0.12 - hash(id * 1.3)) / reach;
		float body = smoothstep(0.0, 0.6, s) * (1.0 - smoothstep(0.7, 1.0, s));
		float clear_middle = smoothstep(0.10, 0.34, abs(UV.y - 0.45));
		lines = step(0.55, hash(id * 1.7)) * (1.0 - smoothstep(body * 0.30 - 0.01, body * 0.8, across)) * step(0.01, body) * 0.75 * clear_middle;
	} else {
		// Thin brushed needles that start at the picture's edge and point at the middle, which stays clear.
		float lane = (atan(p.y, p.x) / 6.28318 + 0.5) * 120.0;
		float id = floor(lane);
		float across = abs(fract(lane) - 0.5) * 2.0;
		float r = length(p);
		float from = 0.42 + 0.30 * hash(id + 5.0) + 0.10 * sin(clock * 7.0 + id * 1.9);
		float wide = smoothstep(from, from + 0.75, r) * (0.35 + 0.65 * hash(id + 9.0));
		lines = step(0.52, hash(id * 2.3)) * (1.0 - smoothstep(wide * 0.55 - 0.01, wide, across)) * step(0.01, wide);
	}
	COLOR = vec4(colour.rgb, lines * amount * colour.a);
}
"""

## A flash lights the picture from its edges in: the middle, where the hit is, stays seen. `heart` is
## how much of it the middle gets.
const FLASH_SHADER: String = """
shader_type canvas_item;
uniform float heart = 0.25;
void fragment() {
	float r = length((UV - 0.5) * vec2(1.25, 1.1)) * 1.6;
	COLOR.a *= mix(heart, 1.0, smoothstep(0.25, 1.05, r));
}
"""

## Splits the picture's colours and adds scanlines (a villain's arrival).
const GLITCH_SHADER: String = """
shader_type canvas_item;
uniform sampler2D screen : hint_screen_texture, filter_linear;
uniform float amount = 0.0;
uniform float clock = 0.0;
float hash(float n) { return fract(sin(n) * 43758.5453); }
void fragment() {
	float band = floor(SCREEN_UV.y * 40.0 + floor(clock * 20.0) * 3.0);
	float shift = (hash(band) - 0.5) * 0.04 * amount * step(0.6, hash(band + 1.0));
	vec2 uv = SCREEN_UV + vec2(shift, 0.0);
	float r = texture(screen, uv + vec2(0.006 * amount, 0.0)).r;
	float g = texture(screen, uv).g;
	float b = texture(screen, uv - vec2(0.006 * amount, 0.0)).b;
	float scan = 1.0 - 0.18 * amount * step(0.5, fract(SCREEN_UV.y * 270.0));
	COLOR = vec4(vec3(r, g, b) * scan + vec3(0.25, 0.0, 0.35) * amount * 0.4, 1.0);
}
"""

var speed_lines: ColorRect
var flash_rect: ColorRect
var glitch_rect: ColorRect
var painter: Control
var texts: Control
var bars: Array[Polygon2D] = []
## Drawn shapes alive now: {kind, at, colour, size, u (0..1)}; their jobs move u.
var shapes: Array[Dictionary] = []
## The dodge ring while it shows ({} when not): {at, left (0..1), ready, pressed, colour}.
var dodge: Dictionary = {}
var _speed: ShaderMaterial
var _glitch: ShaderMaterial
var _flash: ShaderMaterial
var _jobs: Array[Dictionary] = []
var _clock: float = 0.0
var _letterboxed: bool = false


static func type_colour(move_type: String) -> Color:
	return TYPE_COLOURS.get(move_type, TYPE_COLOURS[""])


func _init() -> void:
	name = "ScreenFx"
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func _ready() -> void:
	speed_lines = _full_rect("SpeedLines")
	_speed = ShaderMaterial.new()
	_speed.shader = Shader.new()
	_speed.shader.code = SPEED_SHADER
	speed_lines.material = _speed
	speed_lines.visible = false
	painter = Control.new()
	painter.name = "Painter"
	painter.set_anchors_preset(Control.PRESET_FULL_RECT)
	painter.mouse_filter = Control.MOUSE_FILTER_IGNORE
	painter.draw.connect(_paint)
	add_child(painter)
	# Under the bars: they stay black.
	flash_rect = _full_rect("Flash")
	flash_rect.color = Color(1.0, 1.0, 1.0, 0.0)
	flash_rect.visible = false
	_flash = ShaderMaterial.new()
	_flash.shader = Shader.new()
	_flash.shader.code = FLASH_SHADER
	flash_rect.material = _flash
	for side: int in 2:
		var bar := Polygon2D.new()
		bar.name = "Bar%d" % side
		bar.color = Color(0.02, 0.02, 0.05)
		bar.visible = false
		add_child(bar)
		bars.append(bar)
	texts = Control.new()
	texts.name = "Texts"
	texts.set_anchors_preset(Control.PRESET_FULL_RECT)
	texts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(texts)
	glitch_rect = _full_rect("Glitch")
	_glitch = ShaderMaterial.new()
	_glitch.shader = Shader.new()
	_glitch.shader.code = GLITCH_SHADER
	glitch_rect.material = _glitch
	glitch_rect.visible = false


func _full_rect(node_name: String) -> ColorRect:
	var rect := ColorRect.new()
	rect.name = node_name
	rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(rect)
	return rect


func screen_size() -> Vector2:
	return size if size.x > 0.0 else get_viewport_rect().size


## Whether the painter drew something last frame (so it is cleared once when nothing is left).
var _painted: bool = false


## True while any effect still plays.
func busy() -> bool:
	return not _jobs.is_empty()


func advance(step: float) -> void:
	_clock += step
	var i: int = 0
	while i < _jobs.size():
		var job: Dictionary = _jobs[i]
		job["t"] += step
		var t: float = job["t"] - job["wait"]
		if t < 0.0:
			i += 1
			continue
		var u: float = clampf(t / maxf(job["length"], 0.0001), 0.0, 1.0)
		(job["step"] as Callable).call(u)
		if u >= 1.0:
			_jobs.remove_at(i)
			if (job["done"] as Callable).is_valid():
				(job["done"] as Callable).call()
			continue
		i += 1
	_speed.set_shader_parameter(&"clock", _clock)
	_glitch.set_shader_parameter(&"clock", _clock)
	# Painted only while it has something to show (and once more, to clear the last).
	var painting: bool = not shapes.is_empty() or not dodge.is_empty()
	if painting or _painted:
		painter.queue_redraw()
	_painted = painting


## Ends every effect at its last frame now.
func finish_all() -> void:
	while not _jobs.is_empty():
		var job: Dictionary = _jobs.pop_front()
		(job["step"] as Callable).call(1.0)
		if (job["done"] as Callable).is_valid():
			(job["done"] as Callable).call()
	painter.queue_redraw()


## A job: `step` gets 0..1 over `length` s after `wait`, then `done` runs.
func _job(length: float, step: Callable, wait: float = 0.0, done: Callable = Callable()) -> void:
	_jobs.append({"t": 0.0, "wait": wait, "length": length, "step": step, "done": done})


## Speed lines in `colour` rushing out from `centre` (0..1 of the screen), or sideways, fading out
## over `time`.
func speed_burst(colour: Color, centre: Vector2, time: float = 0.5, sideways: bool = false) -> void:
	_speed.set_shader_parameter(&"colour", colour)
	_speed.set_shader_parameter(&"centre", centre)
	_speed.set_shader_parameter(&"sideways", 1.0 if sideways else 0.0)
	_speed.set_shader_parameter(&"aspect", screen_size().x / maxf(1.0, screen_size().y))
	speed_lines.visible = true
	_job(time, func(u: float) -> void:
		_speed.set_shader_parameter(&"amount", 1.0 - u)
		speed_lines.visible = u < 1.0)


## The screen flashes `colour` from its edges and fades over `time`; only a full one (0.9: an evolution)
## fills the middle too.
func flash(colour: Color, time: float = 0.25, strength: float = 0.85) -> void:
	flash_rect.visible = true
	var full: bool = strength >= 0.9
	_flash.set_shader_parameter(&"heart", 0.45 if full else 0.0)
	if full:
		# An evolution's: a warm light that swells and goes, never a white slap (hard on the eyes at night).
		colour = colour.lerp(Color(1.0, 0.86, 0.55), 0.6)
		_job(maxf(time, 0.7), func(u: float) -> void:
			flash_rect.color = Color(colour, 0.20 * smoothstep(0.0, 0.32, u) * (1.0 - smoothstep(0.40, 1.0, u)))
			flash_rect.visible = u < 1.0)
		return
	# Its colour frames the hit, never covers it.
	_job(time, func(u: float) -> void:
		flash_rect.color = Color(colour, strength * 0.45 * pow(1.0 - u, 2.0))
		flash_rect.visible = u < 1.0)


func glitch(time: float) -> void:
	glitch_rect.visible = true
	_job(time, func(u: float) -> void:
		_glitch.set_shader_parameter(&"amount", 1.0 - u)
		glitch_rect.visible = u < 1.0)


## Slanted black bars slide in from top and bottom (a cutscene) or out.
func letterbox(on: bool, time: float = 0.2) -> void:
	_letterboxed = on
	_lay_bars()
	var s: Vector2 = screen_size()
	for i: int in bars.size():
		var bar: Polygon2D = bars[i]
		var off: float = s.y * 0.2 * (-1.0 if i == 0 else 1.0)
		var from: float = bar.position.y if bar.visible else off
		bar.visible = true
		_job(time, func(u: float) -> void:
			var k: float = 1.0 - pow(1.0 - u, 3.0)
			bar.position.y = lerpf(from, 0.0 if on else off, k)
			if u >= 1.0 and not on:
				bar.visible = false)


func letterboxed() -> bool:
	return _letterboxed


func _lay_bars() -> void:
	var s: Vector2 = screen_size()
	var h: float = s.y * 0.13
	bars[0].polygon = PackedVector2Array([Vector2(0, 0), Vector2(s.x, 0), Vector2(s.x, h * 0.55), Vector2(0, h * 1.25)])
	bars[1].polygon = PackedVector2Array([Vector2(0, s.y - h * 0.55), Vector2(s.x, s.y - h * 1.25), Vector2(s.x, s.y), Vector2(0, s.y)])


## A big word that slams in (from huge, tilted), holds `hold` s and slides away. Returns its label.
func slam(text: String, colour: Color, at: Vector2, font_size: int = 120, hold: float = 0.9, tilt: float = -7.0) -> Label:
	var label := _text(text, colour, font_size)
	label.name = "Slam"
	label.position = _inside(at - label.size / 2.0, label.size)
	label.pivot_offset = label.size / 2.0
	label.rotation_degrees = tilt
	label.modulate.a = 0.0
	var home: Vector2 = label.position
	var length: float = SLAM_IN + hold + SLAM_OUT
	_job(length, func(u: float) -> void:
		if not is_instance_valid(label):
			return
		var t: float = u * length
		if t < SLAM_IN:
			var k: float = 1.0 - pow(1.0 - t / SLAM_IN, 3.0)
			label.scale = Vector2.ONE * lerpf(1.7, 1.0, k)
			label.modulate.a = minf(1.0, 0.55 + t / (SLAM_IN * 0.5))
		elif t < SLAM_IN + hold:
			label.scale = Vector2.ONE * lerpf(1.0, 1.06, (t - SLAM_IN) / maxf(hold, 0.001))
			label.modulate.a = 1.0
		else:
			var k: float = (t - SLAM_IN - hold) / SLAM_OUT
			label.position.x = home.x + 160.0 * k * k
			label.modulate.a = 1.0 - k
	, 0.0, func() -> void:
		if is_instance_valid(label):
			label.queue_free())
	if not shapes.any(func(shape: Dictionary) -> bool: return shape["kind"] == "burst"):  # a hit has its own
		burst(at, colour, font_size * 2.2, 0.35)
	return label


## `spot`, or the nearest place to its side where a text of `size_of` is not cut off by the screen's left or
## right edge (the camera may lean in on a hit).
func _inside(spot: Vector2, size_of: Vector2) -> Vector2:
	if screen_size().x <= size_of.x + 48.0:
		return spot
	return Vector2(clampf(spot.x, 24.0, screen_size().x - size_of.x - 24.0), spot.y)


## A label in the game font with a thick dark outline, sized to its text, in the texts layer.
func _text(text: String, colour: Color, font_size: int) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_override("font", GameTheme.font())
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", colour.lightened(0.15))
	label.add_theme_color_override("font_outline_color", OUTLINE)
	label.add_theme_constant_override("outline_size", maxi(8, font_size / 5))
	label.add_theme_color_override("font_shadow_color", Color(colour.darkened(0.6), 0.9))
	label.add_theme_constant_override("shadow_offset_x", font_size / 14)
	label.add_theme_constant_override("shadow_offset_y", font_size / 14)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	texts.add_child(label)
	label.size = label.get_minimum_size()
	return label


## A burst of brush dashes, flying out and fading over `life` s.
func burst(at: Vector2, colour: Color, radius: float = 160.0, life: float = 0.3) -> void:
	_shape("burst", at, colour, radius, life)


## A ring that widens out from `at` (a shockwave on the screen).
func ring(at: Vector2, colour: Color, radius: float = 220.0, life: float = 0.4) -> void:
	_shape("ring", at, colour, radius, life)


func _shape(kind: String, at: Vector2, colour: Color, radius: float, life: float) -> Dictionary:
	var shape: Dictionary = {"kind": kind, "at": at, "colour": colour, "size": radius, "u": 0.0}
	shapes.append(shape)
	# Removed by identity: two shapes alike (a burst twice at one spot) are still two.
	_job(life, func(u: float) -> void: shape["u"] = u, 0.0, func() -> void:
		for i: int in shapes.size():
			if is_same(shapes[i], shape):
				shapes.remove_at(i)
				return)
	return shape


## A jagged shout bubble with `text` (a battle cry) popping in at `at` (kept on the screen).
func shout(text: String, at: Vector2, colour: Color, life: float = 1.3, font_size: int = 64) -> Label:
	var label := _text(text, Color(0.08, 0.05, 0.12), font_size)
	label.name = "Shout"
	label.add_theme_color_override("font_outline_color", Color.WHITE)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_shadow_color", Color.TRANSPARENT)
	var s: Vector2 = screen_size()
	# The bubble's spikes reach 1.25 times its oval (_paint): all of it on the screen.
	var half: Vector2 = (label.size / 2.0 + Vector2(70.0, 56.0)) * 1.25
	at = Vector2(clampf(at.x, half.x, maxf(half.x, s.x - half.x)), clampf(at.y, half.y, maxf(half.y, s.y - half.y)))
	label.position = at - label.size / 2.0
	label.pivot_offset = label.size / 2.0
	label.rotation_degrees = -5.0
	label.scale = Vector2.ZERO
	var bubble: Dictionary = _shape("shout", at, colour, 1.0, life)
	bubble["life"] = life
	# An oval round the words, a little bigger than them.
	bubble["reach"] = Vector2(label.size.x * 0.5 + 70.0, label.size.y * 0.5 + 56.0)
	_job(life, func(u: float) -> void:
		if not is_instance_valid(label):
			return
		var t: float = u * life
		label.scale = Vector2.ONE * (_back_out(minf(t / 0.16, 1.0)))
		label.modulate.a = 1.0 if t < life - 0.14 else (life - t) / 0.14
	, 0.0, func() -> void:
		if is_instance_valid(label):
			label.queue_free())
	return label


## A number or word that pops up at `at` and floats away.
func number(text: String, at: Vector2, colour: Color, font_size: int = 84) -> Label:
	var label := _text(text, colour, font_size)
	label.name = "Number"
	label.position = _inside(at - label.size / 2.0, label.size)
	label.pivot_offset = label.size / 2.0
	var home: Vector2 = label.position
	_job(1.0, func(u: float) -> void:
		if not is_instance_valid(label):
			return
		label.scale = Vector2.ONE * (_back_out(minf(u / 0.12, 1.0)) * 1.2 if u < 0.12 else lerpf(1.2, 1.0, minf((u - 0.12) / 0.1, 1.0)))
		label.position.y = home.y - 90.0 * smoothstep(0.2, 1.0, u)
		label.modulate.a = 1.0 - smoothstep(0.5, 1.0, u)
	, 0.0, func() -> void:
		if is_instance_valid(label):
			label.queue_free())
	return label


## The versus slam: the screen splits on a slant into the two sides' colours, their names fly in
## from the edges and "VS" crashes down the middle; `time` seconds in all.
func versus(left: String, right: String, left_colour: Color, right_colour: Color, time: float = 1.2) -> void:
	var s: Vector2 = screen_size()
	var panel := Control.new()
	panel.name = "Versus"
	panel.set_anchors_preset(Control.PRESET_FULL_RECT)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	texts.add_child(panel)
	var halves: Array[Polygon2D] = []
	for side: int in 2:
		var half := Polygon2D.new()
		var colour: Color = left_colour if side == 0 else right_colour
		half.color = Color(colour.darkened(0.35), 0.92)
		if side == 0:
			half.polygon = PackedVector2Array([Vector2(0, s.y * 0.32), Vector2(s.x * 0.58, s.y * 0.32), Vector2(s.x * 0.46, s.y * 0.68), Vector2(0, s.y * 0.68)])
		else:
			half.polygon = PackedVector2Array([Vector2(s.x * 0.6, s.y * 0.32), Vector2(s.x, s.y * 0.32), Vector2(s.x, s.y * 0.68), Vector2(s.x * 0.48, s.y * 0.68)])
		panel.add_child(half)
		halves.append(half)
	var names: Array[Label] = []
	var homes: Array[float] = []
	for side: int in 2:
		var label := _text(left if side == 0 else right, Color.WHITE, 72 if s.x < 1500.0 else 84)
		label.reparent(panel)
		# Each name has its half less the middle, where VS crashes down; a long one is shrunk to fit.
		var room: float = s.x * 0.5 - VS_ROOM - 40.0
		if label.size.x > room:
			label.pivot_offset = label.size / 2.0
			label.scale = Vector2.ONE * room / label.size.x
		label.position.y = s.y * 0.5 - label.size.y / 2.0
		var centre: float = (20.0 + s.x * 0.5 - VS_ROOM) / 2.0
		homes.append(centre - label.size.x / 2.0 if side == 0 else s.x - centre - label.size.x / 2.0)
		names.append(label)
	_job(time + 0.2, func(u: float) -> void:
		var t: float = u * (time + 0.2)
		for side: int in 2:
			var dir: float = -1.0 if side == 0 else 1.0
			halves[side].position.x = dir * s.x * pow(1.0 - minf(t / 0.18, 1.0), 3.0)
			var k: float = clampf((t - 0.08) / 0.22, 0.0, 1.0)
			var label: Label = names[side]
			label.position.x = homes[side] + dir * (s.x * 0.7 * pow(1.0 - k, 3.0)) - dir * 20.0 * clampf((t - 0.3) / maxf(time - 0.3, 0.01), 0.0, 1.0)
		panel.modulate.a = 1.0 if t < time else 1.0 - (t - time) / 0.2
	, 0.0, func() -> void: panel.queue_free())
	_job(0.0, func(_u: float) -> void:
		slam("VS", Color(1.0, 0.9, 0.3), s / 2.0, 170, maxf(0.2, time - 0.45), -10.0)
		flash(Color.WHITE, 0.2, 0.6), 0.22)


## Shows the dodge ring at `at`: `left` is the share of the time still to go (it closes as it falls),
## `ready` once a press counts, `pressed` once it was pressed.
func show_dodge(at: Vector2, left: float, ready: bool, pressed: bool, colour: Color) -> void:
	dodge = {"at": at, "left": clampf(left, 0.0, 1.0), "ready": ready, "pressed": pressed, "colour": colour}
	painter.queue_redraw()


func hide_dodge() -> void:
	dodge = {}
	painter.queue_redraw()


func _paint() -> void:
	for shape: Dictionary in shapes:
		var t: float = shape["u"]
		var at: Vector2 = shape["at"]
		var colour: Color = shape["colour"]
		var r: float = shape["size"]
		match str(shape["kind"]):
			"burst":
				_dashes(at, r, t, colour)
			"ring":
				painter.draw_arc(at, r * (0.2 + t), 0.0, TAU, 64, Color(colour, 1.0 - t), 18.0 * (1.0 - t) + 2.0)
			"shout":
				var life: float = shape.get("life", 1.0)
				var a: float = 1.0 if t < 0.85 else (1.0 - t) / 0.15
				var reach: Vector2 = shape["reach"] * minf(1.0, t * life / 0.12)
				_star(at, 1.25, 0.95, 18, Color(colour.darkened(0.5), a), 0.2, reach)
				_star(at, 1.15, 0.88, 18, Color(Color.WHITE, a), 0.2, reach)
				_star(at, 1.05, 0.8, 18, Color(colour.lightened(0.55), a), 0.2, reach)
	if not dodge.is_empty():
		_paint_dodge()


## The dodge ring: a gold target round our titan and a ring closing on it; green once a press
## counts, blue once pressed.
func _paint_dodge() -> void:
	var at: Vector2 = dodge["at"]
	var left: float = dodge["left"]
	var colour: Color = dodge["colour"]
	if dodge["pressed"]:
		colour = Color(0.6, 0.9, 1.0)
	elif dodge["ready"]:
		colour = Color(0.4, 1.0, 0.45)
	var target: float = 90.0
	var radius: float = target + left * 170.0
	painter.draw_arc(at, target, 0.0, TAU, 64, Color(1.0, 0.9, 0.3, 0.95), 8.0, true)
	painter.draw_arc(at, target - 10.0, 0.0, TAU, 64, Color(1.0, 1.0, 1.0, 0.35), 3.0, true)
	painter.draw_arc(at, radius + 10.0, 0.0, TAU, 64, Color(1.0, 1.0, 1.0, 0.5), 3.0, true)
	painter.draw_arc(at, radius, 0.0, TAU, 64, colour, 14.0, true)
	var font: Font = GameTheme.font()
	var tap: Vector2 = at + Vector2(-150.0, target + 70.0)
	painter.draw_string_outline(font, tap, "TAP!", HORIZONTAL_ALIGNMENT_CENTER, 300.0, 64, 14, OUTLINE)
	painter.draw_string(font, tap, "TAP!", HORIZONTAL_ALIGNMENT_CENTER, 300.0, 64, Color(1.0, 0.95, 0.4))
	var line: Vector2 = Vector2(0.0, screen_size().y - 300.0)
	painter.draw_string_outline(font, line, DODGE_LINE, HORIZONTAL_ALIGNMENT_CENTER, screen_size().x, 40, 14, OUTLINE)
	painter.draw_string(font, line, DODGE_LINE, HORIZONTAL_ALIGNMENT_CENTER, screen_size().x, 40, Color(1.0, 0.98, 0.93))
	# Four ticks on the closing ring, turning, so it reads as moving even when it is near.
	for k: int in 4:
		var a: float = _clock * 3.0 + TAU * k / 4.0
		painter.draw_line(at + Vector2(cos(a), sin(a)) * (radius - 18.0), at + Vector2(cos(a), sin(a)) * (radius + 18.0), colour, 6.0, true)


## Brush dashes flying out round `at` (their middle left clear: the hit itself is there), `t` of the
## way through: they shoot out, stretch and thin away.
func _dashes(at: Vector2, r: float, t: float, colour: Color) -> void:
	var go: float = 1.0 - pow(1.0 - t, 3.0)
	for i: int in 9:
		var a: float = TAU * i / 9.0 + 0.30 * sin(i * 12.9898 + at.x)
		var far: float = 0.80 + 0.20 * sin(i * 7.7)
		var way := Vector2(cos(a), sin(a))
		var from: Vector2 = at + way * r * lerpf(0.85, 1.55, go) * far
		var to: Vector2 = at + way * r * lerpf(1.15, 2.35, sqrt(go)) * far
		var side: Vector2 = way.orthogonal() * r * 0.022 * (1.0 - t)
		if side.length() < 0.4:
			continue
		var belly: Vector2 = from.lerp(to, 0.7)
		painter.draw_colored_polygon(PackedVector2Array([from, belly + side, to, belly - side]), Color(colour.lerp(Color.WHITE, 0.6), 0.55 * (1.0 - t * t)))


## A spiky star: `points` spikes between radius `outer` and `inner`, turned by `turn`, stretched by
## `squash` each way (an oval for a shout).
func _star(at: Vector2, outer: float, inner: float, points: int, colour: Color, turn: float, squash: Vector2 = Vector2.ONE) -> void:
	if outer * minf(squash.x, squash.y) < 1.0:
		return
	var poly := PackedVector2Array()
	for i: int in points * 2:
		var a: float = turn + TAU * i / (points * 2)
		var rad: float = outer if i % 2 == 0 else inner
		# Uneven spikes look hand drawn.
		if i % 2 == 0:
			rad *= 0.82 + 0.18 * absf(sin(i * 12.9898))
		poly.append(at + Vector2(cos(a) * squash.x, sin(a) * squash.y) * rad)
	painter.draw_colored_polygon(poly, colour)


## An ease that overshoots a little and settles (0..1 to 0..1).
static func _back_out(x: float) -> float:
	var c: float = 1.70158
	return 1.0 + (c + 1.0) * pow(x - 1.0, 3.0) + c * pow(x - 1.0, 2.0)
