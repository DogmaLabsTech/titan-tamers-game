class_name MapLife
extends Control
## What lives on the painted map, drawn over the board and under its places: the marching way to a place, the names of
## the sights when the map is near, a sailing boat with its wake, birds, the mill's smoke, stars over the high mountain,
## clouds out at sea, a compass; and, over the places, where you are (the tamer's face on a pin) and where to go (a star).

const WAY_GAP: float = 19.0
const FACE: float = 58.0
## The names come when the map is this near (MapView.near).
const NAMES_FROM: float = 1.55
## The boat's round trip in the south bay and past the islets.
const SAIL: PackedVector2Array = [
	Vector2(0.505, 0.985), Vector2(0.56, 1.015), Vector2(0.66, 1.0), Vector2(0.75, 0.975), Vector2(0.84, 0.985), Vector2(0.90, 1.02),
	Vector2(0.84, 1.04), Vector2(0.72, 1.035), Vector2(0.60, 1.05), Vector2(0.50, 1.03), Vector2(0.42, 1.03), Vector2(0.45, 0.99),
]
const SAIL_TIME: float = 95.0
## Clouds: which picture, where it starts, how wide (shares of the map's height), how fast.
const CLOUDS: Array[Array] = [
	[1, Vector2(-0.02, -0.03), 0.20, 0.0035], [2, Vector2(0.46, 0.02), 0.15, 0.0030], [3, Vector2(0.93, 0.01), 0.17, 0.0040],
	[2, Vector2(0.10, 1.05), 0.17, 0.0032], [1, Vector2(0.98, 1.06), 0.20, 0.0038],
]
## The mouths of the mill's two chimneys.
const CHIMNEYS: PackedVector2Array = [Vector2(0.4775, 0.374), Vector2(0.5135, 0.372)]

var view: MapView
var over: Control
var here: String = GamePlaces.HEARTHFIELD
var in_wild: bool = false
## Where to go: a place, or "" when what to do next names none.
var goal: String = ""
var way: PackedVector2Array = []
var way_open: bool = true
var open: Dictionary[String, bool] = {}
## Where the board's words and buttons are: the markers keep off them.
var taken: Array[Rect2] = []
## Where the places' names are: the names of parks and sights give way to them. `edge`: the places whose town is off the board, their
## names wait at its edge. `stars`: where the goal's star sits on each name.
var tags: Array[Rect2] = []
var edge: Dictionary[String, bool] = {}
var stars: Dictionary[String, Vector2] = {}
var time: float = 0.0
## How strongly each park's and sight's name shows (0 to 1): they come and go softly, and new ones wait until the map stands still.
var _names: Dictionary[String, float] = {}
var _since: float = 0.0
var _boat: Texture2D
var _here: Texture2D
var _star: Texture2D
var _puff: Texture2D
var _dot: Texture2D
var _pale_dot: Texture2D
var _compass: Texture2D
var _clouds: Array[Texture2D] = []


static func make(of_view: MapView) -> MapLife:
	var life := MapLife.new()
	life.name = "Life"
	life.view = of_view
	life.mouse_filter = Control.MOUSE_FILTER_IGNORE
	life.set_anchors_preset(Control.PRESET_FULL_RECT)
	life._boat = MapLook.art("boat")
	life._here = MapLook.art("here")
	life._star = MapLook.art("star")
	life._puff = MapLook.art("puff")
	life._dot = MapLook.art("dot")
	life._pale_dot = MapLook.art("dot-pale")
	life._compass = MapLook.art("compass")
	for i: int in 3:
		life._clouds.append(MapLook.art("cloud-%d" % (i + 1)))
	life.over = Control.new()
	life.over.name = "Markers"
	life.over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	life.over.set_anchors_preset(Control.PRESET_FULL_RECT)
	life.over.z_index = 2
	life.over.draw.connect(life._draw_markers)
	return life


func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	time += delta
	_since = delta
	queue_redraw()
	over.queue_redraw()


func _draw() -> void:
	if not view.ready_to_show:
		return
	_draw_compass()
	_draw_boat()
	_draw_way()
	_draw_smoke()
	_draw_stars()
	_draw_names()
	_draw_birds()
	_draw_clouds()


func _draw_compass() -> void:
	var side: float = clampf(view.tall * 0.17, 84.0, 150.0)
	var at: Vector2 = view.to_board(Vector2(0.040, 0.985))
	# It fades before the frame would cut it.
	var spare: float = minf(minf(at.x, at.y), minf(view.size.x - at.x, view.size.y - at.y)) - side / 2.0
	draw_texture_rect(_compass, Rect2(at - Vector2.ONE * side / 2.0, Vector2.ONE * side), false, Color(1.0, 1.0, 1.0, smoothstep(-16.0, 4.0, spare)))


func _draw_boat() -> void:
	var share: float = fposmod(time / SAIL_TIME, 1.0)
	var at: Vector2 = _along(SAIL, share, true)
	var ahead: Vector2 = _along(SAIL, fposmod(share + 0.004, 1.0), true)
	var here_at: Vector2 = view.to_board(at)
	var turn: Vector2 = view.to_board(ahead) - here_at
	var side: float = view.tall * 0.075
	# Its wake: two thinning strokes behind it.
	for k: int in 5:
		var back: Vector2 = view.to_board(_along(SAIL, fposmod(share - 0.0035 * (k + 1), 1.0), true))
		var spread: Vector2 = Vector2(0.0, 1.0) * side * (0.03 + 0.022 * k)
		var foam := Color(1.0, 1.0, 0.96, 0.42 * (1.0 - k / 5.0))
		for bow: float in [-1.0, 1.0]:
			var drop := Vector2.ONE * side * (0.10 + 0.01 * k)
			draw_texture_rect(_puff, Rect2(back + spread * bow + Vector2(0.0, side * 0.26) - drop / 2.0, drop), false, foam)
	draw_set_transform(here_at + Vector2(0.0, sin(time * 1.7) * side * 0.02), sin(time * 1.3) * 0.05, Vector2(-1.0 if turn.x < 0.0 else 1.0, 1.0))
	draw_texture_rect(_boat, Rect2(-side / 2.0, -side * 0.62, side, side), false)
	draw_set_transform(Vector2.ZERO)


## The spot this share of the way along a line (round and round when it is closed).
static func _along(line: PackedVector2Array, share: float, closed: bool = false) -> Vector2:
	var count: int = line.size() if closed else line.size() - 1
	var at: float = clampf(share, 0.0, 0.99999) * count
	var i: int = int(at)
	var n: int = line.size()
	return line[i].cubic_interpolate(line[(i + 1) % n], line[posmod(i - 1, n) if closed else maxi(i - 1, 0)],
			line[(i + 2) % n if closed else mini(i + 2, n - 1)], at - i)


## Dots that march along the painted road to the place: gold when it is open, pale when it is not yet.
func _draw_way() -> void:
	if way.size() < 2:
		return
	var points: PackedVector2Array = []
	for spot: Vector2 in way:
		points.append(view.to_board(spot))
	var left: float = fposmod(time * 26.0, WAY_GAP) if way_open else 0.0
	var size_of: float = clampf(view.tall / 150.0, 4.2, 7.0)
	# One small picture per dot: the graphics card takes them all in one go.
	var dot: Texture2D = _dot if way_open else _pale_dot
	var side := Vector2.ONE * size_of * 2.9
	var sight := Rect2(-side, view.size + side * 2.0)
	var next: float = left
	var gone: float = 0.0
	for i: int in points.size() - 1:
		var long: float = points[i].distance_to(points[i + 1])
		while next <= gone + long:
			var at: Vector2 = points[i].lerp(points[i + 1], (next - gone) / maxf(long, 0.01))
			if sight.has_point(at):
				draw_texture_rect(dot, Rect2(at - side / 2.0, side), false)
			next += WAY_GAP
		gone += long


func _draw_smoke() -> void:
	if not open.get("cinder-hollow", false):
		return
	var unit: float = view.tall * 0.01
	for c: int in CHIMNEYS.size():
		var mouth: Vector2 = view.to_board(CHIMNEYS[c])
		for k: int in 9:
			var age: float = fposmod(time * 0.10 + k / 9.0 + c * 0.05, 1.0)
			var at: Vector2 = mouth + Vector2(age * age * 6.5 + sin(age * 4.0 + c) * 0.25, -age * 6.5 - 0.3) * unit
			var side: float = unit * (1.7 + age * 5.0)
			draw_set_transform(at, k * 1.3 + age * 0.7)
			draw_texture_rect(_puff, Rect2(-side / 2.0, -side / 2.0, side, side), false, Color(1.0, 1.0, 1.0, 0.78 * smoothstep(0.0, 0.08, age) * smoothstep(1.0, 0.25, age)))
	draw_set_transform(Vector2.ZERO)


func _draw_stars() -> void:
	if not open.get("starfall-summit", false):
		return
	for k: int in 9:
		var spot := Vector2(0.62 + 0.24 * fposmod(k * 0.618, 1.0), 0.02 + 0.13 * fposmod(k * 0.377, 1.0))
		var glow: float = pow(maxf(sin(time * 1.1 + k * 2.1), 0.0), 3.0)
		if glow > 0.02:
			var at: Vector2 = view.to_board(spot)
			var r: float = clampf(view.tall * 0.012, 6.0, 13.0) * glow
			draw_colored_polygon(PackedVector2Array([at + Vector2(0.0, -r), at + Vector2(r * 0.22, -r * 0.22), at + Vector2(r, 0.0),
					at + Vector2(r * 0.22, r * 0.22), at + Vector2(0.0, r), at + Vector2(-r * 0.22, r * 0.22), at + Vector2(-r, 0.0),
					at + Vector2(-r * 0.22, -r * 0.22)]), Color(1.0, 0.97, 0.78, 0.95))


## The wild areas and the sights, by name, once the map is near enough to have room for them.
func _draw_names() -> void:
	var show_up: float = smoothstep(NAMES_FROM - 0.2, NAMES_FROM + 0.1, view.near())
	if show_up <= 0.01:
		_names.clear()
		return
	var font: Font = get_theme_default_font()
	for id: String in GamePlaces.ORDER:
		if not open.get(id, false):
			continue
		_name_at(font, str(GamePlaces.PLACES[id]["wild"]), PlaceMaps.MAP_WILDS[id], 27, Color(1.0, 0.98, 0.86), show_up)
		for sight: Array in PlaceMaps.MAP_SIGHTS.get(id, []):
			_name_at(font, str(sight[0]), sight[1], 23, Color(1.0, 0.93, 0.74), show_up * smoothstep(1.7, 1.95, view.near()))


func _name_at(font: Font, words: String, spot: Vector2, text_size: int, colour: Color, strong: float) -> void:
	var wide: float = font.get_string_size(words, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size).x
	var at: Vector2 = view.to_board(spot) + Vector2(-wide / 2.0, text_size * 0.35)
	# A name that would run into the frame fades out rather than being cut.
	var spare: float = minf(minf(at.x, view.size.x - at.x - wide), minf(at.y - text_size, view.size.y - at.y))
	strong *= smoothstep(14.0, 44.0, spare)
	var own := Rect2(at - Vector2(0.0, text_size), Vector2(wide, text_size * 1.25))
	var foot: Vector2 = here_foot()
	for other: Rect2 in tags + [Rect2(foot - Vector2(FACE * 0.5, FACE * 1.4), Vector2(FACE, FACE * 1.4))] + taken:
		if other.intersects(own):
			strong = 0.0
	var now: float = _names.get(words, 0.0)
	if strong > now and absf(view.tall - view.goal_tall) > view.tall * 0.01:
		strong = now
	strong = move_toward(now, strong, _since * 5.0)
	_names[words] = strong
	if strong <= 0.01:
		return
	draw_string_outline(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, 11, Color(MapLook.LINE, 0.88 * strong))
	draw_string(font, at, words, HORIZONTAL_ALIGNMENT_LEFT, -1, text_size, Color(colour, strong))


func _draw_birds() -> void:
	var share: float = fposmod(time / 46.0, 1.0)
	var lead := Vector2(-0.12 + 1.30 * share, 0.60 - 0.30 * share + 0.03 * sin(share * 14.0))
	for k: int in 5:
		var off := Vector2(-0.017 * absf(k - 2), 0.017 * (k - 2))
		var at: Vector2 = view.to_board(lead + off)
		var wing: float = clampf(view.tall * 0.0135, 8.0, 20.0)
		var flap: float = sin(time * 7.0 + k * 1.3) * 0.45
		# A gull: two bent wings with grey tips and a plump body.
		var bend: float = -(0.34 + flap * 0.4)
		for half: float in [-1.0, 1.0]:
			var wings: PackedVector2Array = [at + Vector2(0.0, -0.14) * wing, at + Vector2(0.48 * half, bend) * wing, at + Vector2(half, -flap) * wing,
					at + Vector2(0.52 * half, bend + 0.30) * wing, at + Vector2(0.10 * half, 0.18) * wing]
			draw_colored_polygon(Transform2D(0.0, Vector2(0.0, view.tall * 0.035)) * wings, Color(MapLook.NIGHT, 0.18))
			draw_polyline(wings, MapLook.LINE, maxf(wing * 0.16, 2.0), true)
			draw_colored_polygon(wings, Color(1.0, 0.99, 0.95) if half < 0.0 else Color(0.88, 0.88, 0.93))
			draw_colored_polygon(PackedVector2Array([wings[1].lerp(wings[2], 0.55), wings[2], wings[3].lerp(wings[2], 0.55)]), Color(0.45, 0.44, 0.55))
		draw_circle(at + Vector2(0.0, 0.05) * wing, wing * 0.20, MapLook.LINE, true, -1.0, true)
		draw_circle(at + Vector2(0.0, 0.03) * wing, wing * 0.15, Color(1.0, 0.99, 0.95), true, -1.0, true)


func _draw_clouds() -> void:
	for how: Array in CLOUDS:
		var picture: Texture2D = _clouds[int(how[0]) - 1]
		var spot: Vector2 = how[1]
		spot.x = fposmod(spot.x + 0.3 + time * float(how[3]), 1.6) - 0.3
		var wide: float = float(how[2]) * view.tall
		var side := Vector2(wide, wide * picture.get_height() / picture.get_width())
		var at: Vector2 = view.to_board(spot)
		draw_texture_rect(picture, Rect2(at - side / 2.0 + Vector2(wide * 0.10, wide * 0.22), side), false, Color(0.05, 0.12, 0.25, 0.20))
		draw_texture_rect(picture, Rect2(at - side / 2.0, side), false, Color(1.0, 1.0, 1.0, 0.96))


## Where the tamer's pin stands on the map: over the town, or in the wild area behind it.
func here_spot() -> Vector2:
	return PlaceMaps.MAP_WILDS.get(here, GamePlaces.map_spot(here)) if in_wild else GamePlaces.map_spot(here)


func _draw_markers() -> void:
	if not view.ready_to_show:
		return
	if not goal.is_empty():
		# Over the town; on its name's corner where the tamer already stands there or the town is not in sight.
		var town: Vector2 = view.to_board(GamePlaces.map_spot(goal)) + Vector2(0.0, -view.tall * 0.075)
		if stars.has(goal) and (goal == here or edge.has(goal) or _on_board(town).distance_to(town) > 4.0):
			_draw_goal(stars[goal], 46.0)
		else:
			_draw_goal(town - Vector2(0.0, 20.0), 66.0)
	if not edge.has(here):
		_draw_here(here_foot())


## The foot of the tamer's mark, in the board's pixels: beside the middle of the town, so its landmark shows (off the board, its town's name at the edge shows the face).
func here_foot() -> Vector2:
	return _on_board(view.to_board(here_spot()) + Vector2(-view.tall * 0.045, -view.tall * 0.004))


## Held inside the board, clear of the words and the buttons, so it always shows the way. `at` is a marker's foot.
func _on_board(at: Vector2) -> Vector2:
	var out: Vector2 = at.clamp(Vector2(FACE * 0.7 + 12.0, FACE * 1.6 + 12.0), view.size - Vector2(FACE * 0.7 + 12.0, 26.0))
	for other: Rect2 in taken:
		if other.intersects(Rect2(out - Vector2(FACE * 0.55, FACE * 1.5), Vector2(FACE * 1.1, FACE * 1.5))):
			out.y = other.end.y + FACE * 1.55 if other.get_center().y < view.size.y / 2.0 else other.position.y - 6.0
	return out


func _draw_here(tip: Vector2) -> void:
	var hop: float = absf(sin(time * 2.2)) * 9.0
	# Its shadow on the ground, and a ring that spreads from it.
	var spread: float = fposmod(time * 0.55, 1.0)
	over.draw_set_transform(tip, 0.0, Vector2(1.0, 0.5))
	over.draw_arc(Vector2.ZERO, 10.0 + 34.0 * spread, 0.0, TAU, 36, Color(1.0, 1.0, 1.0, 0.8 * (1.0 - spread)), 5.0, true)
	over.draw_circle(Vector2.ZERO, 13.0 - hop * 0.4, Color(MapLook.NIGHT, 0.40), true, -1.0, true)
	over.draw_set_transform(Vector2.ZERO)
	var side: float = FACE * 1.72
	over.draw_texture_rect(_here, Rect2(tip - Vector2(side / 2.0, side * 0.97 + hop), Vector2.ONE * side), false)


func _draw_goal(at: Vector2, side: float) -> void:
	var beat: float = side * (1.0 + 0.07 * sin(time * 3.4))
	over.draw_set_transform(at + Vector2(0.0, 3.0 * sin(time * 2.2 + 1.0)), 0.10 * sin(time * 1.6))
	over.draw_texture_rect(_star, Rect2(-beat / 2.0, -beat / 2.0, beat, beat), false)
	over.draw_set_transform(Vector2.ZERO)
