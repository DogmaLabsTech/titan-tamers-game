class_name MapCard
extends PanelContainer
## The sheet of paper beside the map that tells about the chosen place: its postcard (a pencil drawing while the place is
## closed), how far it is, its gym and badge, the wild area with the titans that live there (in colour the ones you have,
## a dark shape for the others), and the button that takes you there, or why it cannot.
##   card.show_place(id, facts)   facts: see PauseMap._facts()

const WIDE: float = 440.0
const NARROW: float = 392.0
## The titans stand in one row of up to this many, else in rows of ROW.
const ONE_ROW: int = 7
const ROW: int = 6
const SHAPE: Color = Color(0.20, 0.20, 0.32, 0.55)

var place: String = ""
var picture: TextureRect
var picture_look: ShaderMaterial
var title: Label
var status: Label
var status_pill: PanelContainer
var gym_badge: TextureRect
var gym_name: Label
var gym_words: Label
var wild_name: Label
var wild_words: Label
var titans: HFlowContainer
var note: Label
var travel: Button
var _turn: Tween
var _wash: Tween
var _shape: ShaderMaterial


static func make() -> MapCard:
	var card := MapCard.new()
	card.name = "Card"
	card.add_theme_stylebox_override("panel", MapLook.paper("sheet", 18.0))
	card._build()
	return card


func _build() -> void:
	custom_minimum_size = Vector2(NARROW, 0.0)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.add_theme_constant_override("separation", 8)
	add_child(column)
	picture = TextureRect.new()
	picture.name = "Postcard"
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.custom_minimum_size = Vector2(0.0, 170.0)
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture_look = ShaderMaterial.new()
	picture_look.shader = load("res://assets/game/map/card.gdshader")
	picture_look.set_shader_parameter("sea", MapLook.art("sea"))
	picture.material = picture_look
	picture.resized.connect(func() -> void: picture_look.set_shader_parameter("box", picture.size))
	column.add_child(picture)
	title = MapLook.ink("PlaceName", 38)
	title.clip_text = true
	column.add_child(title)
	status_pill = PanelContainer.new()
	status_pill.name = "Status"
	status_pill.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	status_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	status = MapLook.ink("Words", 24, Color.WHITE)
	status_pill.add_child(status)
	column.add_child(status_pill)
	column.add_child(_rule())
	var gym := HBoxContainer.new()
	gym.name = "Gym"
	gym.add_theme_constant_override("separation", 12)
	column.add_child(gym)
	gym_badge = TextureRect.new()
	gym_badge.name = "Badge"
	gym_badge.custom_minimum_size = Vector2(72.0, 72.0)
	gym_badge.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	gym_badge.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	gym_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	gym.add_child(gym_badge)
	var gym_text := VBoxContainer.new()
	gym_text.alignment = BoxContainer.ALIGNMENT_CENTER
	gym_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	gym_text.add_theme_constant_override("separation", 0)
	gym.add_child(gym_text)
	gym_name = MapLook.ink("GymName", 27)
	gym_text.add_child(gym_name)
	gym_words = MapLook.ink("GymWords", 24, MapLook.INK_SOFT)
	gym_text.add_child(gym_words)
	column.add_child(_rule())
	var wild := VBoxContainer.new()
	wild.name = "Wild"
	wild.add_theme_constant_override("separation", 0)
	column.add_child(wild)
	wild_name = MapLook.ink("WildName", 27)
	wild_name.clip_text = true
	wild.add_child(wild_name)
	wild_words = MapLook.ink("WildWords", 24, MapLook.INK_SOFT)
	wild.add_child(wild_words)
	titans = HFlowContainer.new()
	titans.name = "Titans"
	titans.add_theme_constant_override("h_separation", 2)
	titans.add_theme_constant_override("v_separation", 2)
	wild.add_child(titans)
	note = MapLook.ink("Note", 25, MapLook.INK)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(0.0, 60.0)
	column.add_child(note)
	travel = MapLook.button("TravelHere", "Travel here", "sun", 32)
	travel.custom_minimum_size = Vector2(0.0, 88.0)
	column.add_child(travel)


## A dashed line, as if stitched, between two parts of the card.
func _rule() -> Control:
	var line := Control.new()
	line.custom_minimum_size = Vector2(0.0, 6.0)
	line.mouse_filter = Control.MOUSE_FILTER_IGNORE
	line.draw.connect(func() -> void:
		line.draw_dashed_line(Vector2(2.0, 3.0), Vector2(line.size.x - 2.0, 3.0), Color(0.76, 0.62, 0.40, 0.9), 3.0, 9.0))
	return line


## facts: title, status, colour (of the status), open, won, gym (its id), wild, levels (Vector2i), pool (the titans),
## caught (a set of titan ids), note, can_go.
func show_place(id: String, facts: Dictionary) -> void:
	var fresh: bool = id != place
	place = id
	var open: bool = facts["open"]
	title.text = str(facts["title"])
	status.text = str(facts["status"])
	var pill := StyleBoxFlat.new()
	pill.bg_color = facts["colour"]
	pill.set_corner_radius_all(18)
	pill.content_margin_left = 16.0
	pill.content_margin_right = 16.0
	pill.content_margin_top = 2.0
	pill.content_margin_bottom = 4.0
	status_pill.add_theme_stylebox_override("panel", pill)
	picture.texture = MapLook.art("card-" + id)
	if _wash != null:
		_wash.kill()
	picture_look.set_shader_parameter("opened", 1.0 if open else 0.0)
	var gym: Dictionary = GameGyms.of(str(facts["gym"]))
	var won: bool = facts["won"]
	gym_badge.texture = MapLook.badge(str(facts["gym"]), won)
	gym_name.text = "%s's gym" % gym["leader"]
	gym_words.text = ("%s won!" if won else "%s") % gym["badge_name"]
	gym_words.add_theme_color_override("font_color", MapLook.GOOD if won else MapLook.INK_SOFT)
	wild_name.text = str(facts["wild"])
	var levels: Vector2i = facts["levels"]
	wild_words.text = "" if not open else ("Levels %d to %d" % [levels.x, levels.y] if levels != Vector2i.ZERO else "Wild titans live here")
	wild_words.visible = open
	_show_titans(facts["pool"], facts["caught"], open)
	note.text = str(facts["note"])
	note.visible = not note.text.is_empty()
	travel.visible = facts["can_go"]
	if fresh and is_inside_tree():
		_turn_over()


func _show_titans(pool: Array, caught: Dictionary, open: bool) -> void:
	for child: Node in titans.get_children():
		titans.remove_child(child)
		child.queue_free()
	titans.visible = open
	if not open:
		return
	var side: float = floorf((custom_minimum_size.x - 36.0 + 2.0) / (ONE_ROW if pool.size() <= ONE_ROW and pool.size() > ROW else ROW)) - 2.0
	for id: String in pool:
		if not MapLook.has_titan(id):
			continue
		var face := TextureRect.new()
		face.name = id
		face.texture = MapLook.titan(id)
		face.custom_minimum_size = Vector2.ONE * minf(side, 60.0)
		face.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		face.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		face.mouse_filter = Control.MOUSE_FILTER_IGNORE
		if not caught.has(id):
			face.modulate = SHAPE
			face.material = _shape_look()
		titans.add_child(face)


## A titan not met yet: only its shape.
func _shape_look() -> ShaderMaterial:
	if _shape == null:
		_shape = ShaderMaterial.new()
		_shape.shader = Shader.new()
		_shape.shader.code = "shader_type canvas_item;\nvarying vec4 tint;\nvoid vertex() { tint = COLOR; }\nvoid fragment() { COLOR = vec4(tint.rgb, texture(TEXTURE, UV).a * tint.a); }\n"
	return _shape


## The paint washes over the postcard of a place that has just opened.
func wash_in(seconds: float, wait: float = 0.0) -> void:
	picture_look.set_shader_parameter("opened", 0.0)
	_wash = create_tween()
	_wash.tween_interval(maxf(wait, 0.01))
	_wash.tween_method(func(share: float) -> void: picture_look.set_shader_parameter("opened", share), 0.0, 1.0, seconds)


## Another place: the card gives a small nod, and its picture and badge come in with a little spring.
func _turn_over() -> void:
	if _turn != null:
		_turn.kill()
	picture.pivot_offset = picture.size / 2.0
	gym_badge.pivot_offset = gym_badge.custom_minimum_size / 2.0
	picture.scale = Vector2(0.94, 0.94)
	gym_badge.scale = Vector2(0.6, 0.6)
	_turn = create_tween().set_parallel(true)
	_turn.tween_property(picture, "scale", Vector2.ONE, 0.32).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_turn.tween_property(gym_badge, "scale", Vector2.ONE, 0.45).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
