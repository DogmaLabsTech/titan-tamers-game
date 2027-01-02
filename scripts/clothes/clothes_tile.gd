class_name ClothesTile
extends Button
## One card on the shop's shelf: the thing's picture, its name, and what it costs, or that it is the player's already or on him
## right now. `id` is "" for his own (the shelf's first card).

const TALL: float = 224.0
const PICTURES: String = "res://assets/clothes/pictures/%s.webp"

var id: String = ""
var slot: String = ""
var picture: TextureRect
var name_label: Label
var pill: PanelContainer
var coin: ItemPicture
## The one he is trying on.
var chosen: bool = false:
	set(value):
		chosen = value
		_dress()


static func make(of_slot: String, of_id: String) -> ClothesTile:
	var tile := ClothesTile.new()
	tile.slot = of_slot
	tile.id = of_id
	tile.name = "Ware_" + (of_id if not of_id.is_empty() else "own")
	tile._build()
	return tile


## The picture of `id` in this very colour ("": his own `of_slot`).
static func picture_of(of_slot: String, of_id: String) -> Texture2D:
	return load(PICTURES % (of_id if not of_id.is_empty() else "own-" + of_slot)) as Texture2D


func _build() -> void:
	custom_minimum_size = Vector2(0.0, TALL)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	material = MenuLook.painted(TALL)
	mouse_filter = Control.MOUSE_FILTER_PASS  # a finger may start on it and drag the shelf
	var margin := MarginContainer.new()
	margin.name = "Inside"
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side: String in ["left", "right"]:
		margin.add_theme_constant_override("margin_" + side, 6)
	margin.add_theme_constant_override("margin_top", 10)
	margin.add_theme_constant_override("margin_bottom", 10 + MenuLook.LIP)
	add_child(margin)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 2)
	margin.add_child(column)
	picture = TextureRect.new()
	picture.name = "Picture"
	picture.mouse_filter = Control.MOUSE_FILTER_IGNORE
	picture.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	picture.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	picture.size_flags_vertical = Control.SIZE_EXPAND_FILL
	picture.texture = picture_of(slot, id)
	column.add_child(picture)
	name_label = MenuLook.ink("Name", ClothesList.title(id) if not id.is_empty() else ClothesList.OWN[slot], 25)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.clip_text = true
	name_label.resized.connect(func() -> void: MenuLook.fit(name_label, 25))
	column.add_child(name_label)
	pill = MenuLook.pill("State", "", MenuLook.INK, MenuLook.PAPER_BRIGHT, 24)
	pill.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	column.add_child(pill)
	focus_entered.connect(_dress)
	focus_exited.connect(_dress)
	mouse_entered.connect(_dress, CONNECT_DEFERRED)
	mouse_exited.connect(_dress)


## `theirs`: the player has it; `on`: he wears it (not only tries it on); `able`: there are coins enough.
func show_state(theirs: bool, on: bool, able: bool) -> void:
	if on:
		MenuLook.say(pill, "Wearing")
		MenuLook.dye(pill, MenuLook.GOOD)
	elif theirs:
		MenuLook.say(pill, "Yours")
		MenuLook.dye(pill, MenuLook.INK_SOFT)
	else:
		MenuLook.say(pill, "%d coins" % ClothesList.price(id))
		MenuLook.dye(pill, MenuLook.INK if able else Color(MenuLook.INK_SOFT, 0.75))
	picture.modulate = Color.WHITE


func show_colour(of_id: String) -> void:
	picture.texture = picture_of(slot, of_id)


func _dress() -> void:
	if chosen:
		add_theme_stylebox_override("normal", MenuLook.paper("chosen"))
		add_theme_stylebox_override("hover", MenuLook.paper("chosen"))
	else:
		remove_theme_stylebox_override("normal")
		remove_theme_stylebox_override("hover")
	if is_visible_in_tree():
		MenuLook.swell(self, 1.03 if chosen or has_focus() else 1.0)
