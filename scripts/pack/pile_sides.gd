class_name PileSides
extends Control
## "Check the sides": the cards still to uncover, seen edge-on, the top one first. A Shiny, Full Art,
## Rainbow or Gold card gives itself away by its edge's colour; Normal and Sparkle edges are plain.
## The screen opens it and closes it (a tap, a button or Back).

signal dismissed

## The edge colours of the versions that show on the side.
const EDGES: Dictionary[String, PackedColorArray] = {
	"shiny": [Color("6fd8ff"), Color("e6fbff"), Color("3fa8ff")],
	"fullart": [Color("8f5cff"), Color("e3d0ff"), Color("7a3fe0")],
	"rainbow": [Color("ff8fa3"), Color("ffd98a"), Color("b6ffb0"), Color("8fe3ff"), Color("c3a6ff")],
	"gold": [Color("e09a1c"), Color("ffe68c"), Color("d98f12")],
}

const EDGE_SHADER: Shader = preload("res://assets/pack/card_edge.gdshader")
## A card's piece in the drawing's units, room for its glow included, and how far apart the cards lie (card_edge.gdshader).
const PIECE: Vector2 = Vector2(660.0, 104.0)
const APART: float = 48.0
const DARK: Color = Color(0.085, 0.045, 0.125)

## The versions of the cards still in the pile, top first.
var versions: PackedStringArray = []
## The small line under the words ("... Tap to go back.").
var note: String = "":
	set(value):
		note = value
		queue_redraw()
## Kept here: a picture made only for one draw call is gone before it is drawn.
var _lamp: Texture2D = ShopRoom.soft_spot()
var _age: float = 0.0
var _pressed: bool = false


func open(pile: PackedStringArray) -> void:
	versions = pile
	_age = 0.0
	_pressed = false
	visible = true
	_lay_out()
	queue_redraw()


## One piece per card, the lowest first, so that each card's shadow falls on the one below it.
func _lay_out() -> void:
	for child: Node in get_children():
		remove_child(child)
		child.queue_free()
	for i: int in range(versions.size() - 1, -1, -1):
		var edge := ColorRect.new()
		edge.name = "Edge%d" % (i + 1)
		edge.size = PIECE
		edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var look := ShaderMaterial.new()
		look.shader = EDGE_SHADER
		look.set_shader_parameter(&"piece", PIECE)
		look.set_shader_parameter(&"crest", load(CardView.BACK_PATH))
		look.set_shader_parameter(&"shift", float(i) * 1.9)
		if EDGES.has(versions[i]):
			# get(), not [ ]: with a key from a variable, [ ] hands over a list whose colours read as black (Godot 4.7).
			var colors: PackedColorArray = EDGES.get(versions[i], PackedColorArray())
			look.set_shader_parameter(&"look", 2 if versions[i] == "rainbow" else 1)
			look.set_shader_parameter(&"tint_a", colors[0])
			look.set_shader_parameter(&"tint_b", colors[colors.size() / 2])
			look.set_shader_parameter(&"tint_c", colors[colors.size() - 1])
		edge.material = look
		add_child(edge)
	_place()


## Puts the pieces where they are now: they drop in one after another.
func _place() -> void:
	var unit: float = _unit()
	for i: int in versions.size():
		var edge: ColorRect = get_node("Edge%d" % (i + 1)) as ColorRect
		var share: float = clampf((_age - 0.07 * i) / 0.45, 0.0, 1.0)
		var drop: float = -46.0 * pow(1.0 - share, 3.0)
		edge.scale = Vector2.ONE * unit
		edge.position = Vector2((size.x - PIECE.x * unit) / 2.0, _top() + (APART * i + drop - 24.0) * unit)
		edge.modulate.a = share


func _unit() -> float:
	return minf(1000.0, size.x * 0.96) / PIECE.x


func _top() -> float:
	return maxf((size.y - versions.size() * APART * _unit() - 170.0) / 2.0, 170.0)


## What the sides tell: which special edges are in the pile.
func words() -> String:
	var names: PackedStringArray = []
	for version: String in PackPrints.VERSIONS:
		if EDGES.has(version) and versions.has(version):
			names.append(PackPrints.NAMES[version])
	if names.is_empty():
		return "Only plain edges here."
	var last: String = names[names.size() - 1]
	if names.size() == 1:
		return "%s edge is in here!" % last
	names.remove_at(names.size() - 1)
	return "%s and %s edges are in here!" % [", ".join(names), last]


func _process(delta: float) -> void:
	if visible and _age < 1.2:
		_age += delta
		_place()


func _gui_input(event: InputEvent) -> void:
	if event.is_action("ui_accept"):
		if event.is_pressed() and not event.is_echo():
			dismissed.emit()
		accept_event()
		return
	# A tap or click: press and let go on the sides (a touch made from the mouse, or the reverse, is a copy).
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	var click: bool = event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT
	if not click and not event is InputEventScreenTouch:
		return
	accept_event()
	if event.is_pressed():
		_pressed = true
	elif _pressed:
		_pressed = false
		dismissed.emit()


func _notification(what: int) -> void:
	if what == NOTIFICATION_RESIZED and get_child_count() > 0:
		_place()


func _draw() -> void:
	draw_rect(Rect2(Vector2.ZERO, size), DARK)
	# A lamp over the cards.
	var tall: float = versions.size() * APART * _unit()
	var glow := Vector2(size.x * 1.1, tall + 620.0)
	draw_texture_rect(_lamp, Rect2(Vector2(size.x / 2.0, _top() + tall / 2.0) - glow / 2.0, glow), false, Color(0.85, 0.52, 0.55, 0.42))
	var font: Font = MenuLook.round_font()
	var at := Vector2(40.0, _top() + tall + 76.0)
	draw_multiline_string_outline(font, at, words(), HORIZONTAL_ALIGNMENT_CENTER, size.x - 80.0, 46, -1, 14, MenuLook.INK)
	draw_multiline_string(font, at, words(), HORIZONTAL_ALIGNMENT_CENTER, size.x - 80.0, 46, -1, MenuLook.PAPER_BRIGHT)
	var below: float = font.get_multiline_string_size(words(), HORIZONTAL_ALIGNMENT_CENTER, size.x - 80.0, 46).y
	draw_string(font, at + Vector2(0.0, below + 16.0), note, HORIZONTAL_ALIGNMENT_CENTER, size.x - 80.0, 30, MenuLook.SUN)
