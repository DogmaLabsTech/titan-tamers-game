class_name TeamCard
extends Button
## One titan in the Team page's list: its face, name, level, type and health on a paper card, and at its right edge a
## grip: a finger or the mouse drags the card by it onto another one, and the two trade places (dropped).

## Another card was let go over this one: the uid of the one that came.
signal dropped(uid: String)

const TALL: float = 100.0
const EDGE: float = 11.0
## The card that is moving hangs a little askew (radians).
const LIFT_TILT: float = -0.035
const LIFT: float = 1.06
## The one it would trade places with comes a little nearer.
const AIMED: float = 1.03
const DRAG_KIND: String = "team_card"

var uid: String = ""
var face: TeamFace
var name_label: Label
var meter: TeamMeter
var hp_label: Label
var level_label: Label
var lead_badge: Panel
var grip: Control
var _title: String = ""
var _name_size: int = 30
var _edge: Panel
var _snore: Label
var _marked: bool = false
var _moves: bool = false
var _swap: Panel
var _shake: Tween
var _no: bool = false


static func make(fighter: Fighter, index: int, with_hearts: bool = false) -> TeamCard:
	var card := TeamCard.new()
	card.name = "Row%d" % index
	card.uid = fighter.uid
	card._title = fighter.title()
	card._build(fighter, index, with_hearts)
	return card


func _build(f: Fighter, index: int, with_hearts: bool) -> void:
	custom_minimum_size = Vector2(0.0, TALL)
	# In a list a finger may start on a card and scroll.
	mouse_filter = Control.MOUSE_FILTER_PASS
	var margin := MarginContainer.new()
	margin.name = "Inside"
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "top", "right"]:
		margin.add_theme_constant_override("margin_" + side, roundi(EDGE))
	margin.add_theme_constant_override("margin_bottom", roundi(EDGE) + 7)
	add_child(margin)
	var row := HBoxContainer.new()
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 14)
	margin.add_child(row)
	face = TeamFace.make(f.species)
	face.custom_minimum_size = Vector2(104.0, 0.0)
	row.add_child(face)
	if with_hearts:
		var hearts := FriendshipHearts.make(20.0)
		hearts.show_for(f)
		face.add_child(hearts)
		hearts.set_anchors_preset(Control.PRESET_CENTER_BOTTOM)
		hearts.offset_left = -50.0
		hearts.offset_right = 50.0
		hearts.offset_top = -12.0
		hearts.offset_bottom = 8.0
	var words := VBoxContainer.new()
	words.name = "Words"
	words.mouse_filter = Control.MOUSE_FILTER_IGNORE
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	words.add_theme_constant_override("separation", 0)
	row.add_child(words)
	var first := HBoxContainer.new()
	first.mouse_filter = Control.MOUSE_FILTER_IGNORE
	first.add_theme_constant_override("separation", 8)
	words.add_child(first)
	name_label = TeamLook.plump(TeamLook.ink("Name", _title, _name_size))
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	name_label.clip_text = true
	if with_hearts:
		name_label.resized.connect(func() -> void: FriendshipHearts.fit_name(name_label, _name_size))
	else:
		name_label.resized.connect(func() -> void: TeamLook.fit(name_label, _name_size))
	first.add_child(name_label)
	var second := HBoxContainer.new()
	second.mouse_filter = Control.MOUSE_FILTER_IGNORE
	second.add_theme_constant_override("separation", 10)
	words.add_child(second)
	level_label = TeamLook.ink("Level", "Lv %d" % f.level, 26)
	# As wide for every level: all bars are as long, so they can be compared.
	level_label.custom_minimum_size = Vector2(74.0, 0.0)
	second.add_child(level_label)
	meter = TeamMeter.make("Health", 24.0, TeamLook.GOOD, true)
	meter.visible = f.is_up()
	second.add_child(meter)
	hp_label = TeamLook.ink("Hp", "Worn out", 26, TeamLook.BAD.darkened(0.15))
	hp_label.visible = not f.is_up()
	hp_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	second.add_child(hp_label)
	second.add_child(TeamLook.picture(TeamLook.type_icon(f.species.type), 32.0))
	_build_grip(row)
	_edge = Panel.new()
	_edge.name = "Edge"
	_edge.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_edge.visible = false
	add_child(_edge)
	# Under the words: its tint is on the paper only.
	move_child(_edge, 0)
	if index == 0:
		# A flag at the corner: this one goes first.
		lead_badge = Panel.new()
		lead_badge.name = "Lead"
		lead_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		lead_badge.add_theme_stylebox_override("panel", TeamLook.face(TeamLook.INK, 22, TeamLook.PAPER, 3))
		lead_badge.position = Vector2(-10.0, -10.0)
		lead_badge.size = Vector2(44.0, 44.0)
		var flag: TextureRect = TeamLook.picture("flag", 28.0)
		flag.position = Vector2(8.0, 8.0)
		flag.size = Vector2(28.0, 28.0)
		lead_badge.add_child(flag)
		add_child(lead_badge)
	_build_swap()
	face.sleep(not f.is_up())
	if not f.is_up():
		_snore = TeamLook.plump(TeamLook.light("Snore", "Zzz", 25, Color(0.86, 0.93, 1.0)), Color(0.20, 0.26, 0.52))
		_snore.position = Vector2(52.0, 0.0)
		_snore.rotation = -0.14
		face.add_child(_snore)
	focus_entered.connect(face.hop)
	# The highlight's own ring takes the edge's place.
	focus_entered.connect(_show_edge)
	focus_exited.connect(_show_edge)
	button_down.connect(func() -> void: TeamLook.swell(self, 0.98, 0.07))
	button_up.connect(func() -> void: TeamLook.swell(self, LIFT if _moves else (AIMED if _swap.visible else 1.0)))


## Two arrows over the dots: the card another one would trade places with (aim()).
func _build_swap() -> void:
	_swap = Panel.new()
	_swap.name = "Swap"
	_swap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_swap.add_theme_stylebox_override("panel", TeamLook.face(TeamLook.SUN, 30, TeamLook.PAPER, 4))
	_swap.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	_swap.offset_left = -62.0
	_swap.offset_right = -4.0
	_swap.offset_top = -33.0
	_swap.offset_bottom = 25.0
	var arrows: TextureRect = TeamLook.picture("swap", 40.0)
	arrows.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT, Control.PRESET_MODE_MINSIZE, 9)
	_swap.add_child(arrows)
	_swap.visible = false
	add_child(_swap)


## Six dots to take hold of the card by.
func _build_grip(row: Control) -> void:
	grip = Control.new()
	grip.name = "Grip"
	grip.custom_minimum_size = Vector2(44.0, 0.0)
	grip.mouse_filter = Control.MOUSE_FILTER_STOP
	grip.mouse_default_cursor_shape = Control.CURSOR_DRAG
	grip.draw.connect(func() -> void:
		for x: int in 2:
			for y: int in 3:
				grip.draw_circle(Vector2(18.0 + x * 13.0, grip.size.y / 2.0 + (y - 1) * 13.0 + 4.0), 4.2, Color(TeamLook.SOFT, 0.62), true, -1.0, true))
	grip.set_drag_forwarding(_take, _can_drop_data, _drop_data)
	# A tap on the dots is a tap on the card.
	grip.gui_input.connect(func(event: InputEvent) -> void:
		var press := event as InputEventMouseButton
		if press != null and press.button_index == MOUSE_BUTTON_LEFT and not press.pressed and not grip.get_viewport().gui_is_dragging() \
				and Rect2(Vector2.ZERO, grip.size).has_point(press.position):
			pressed.emit())
	row.add_child(grip)


## Taken by the grip: a small copy of the card hangs at the finger.
func _take(_at: Vector2) -> Variant:
	var ghost := PanelContainer.new()
	var paper: StyleBoxFlat = TeamLook.face(TeamLook.PAPER, 22, TeamLook.SUN, 5)
	paper.set_content_margin_all(12.0)
	paper.shadow_color = Color(TeamLook.NIGHT, 0.4)
	paper.shadow_size = 14
	ghost.add_theme_stylebox_override("panel", paper)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 14)
	ghost.add_child(row)
	var small: TeamFace = TeamFace.make(face.species)
	small.custom_minimum_size = Vector2(96.0, 74.0)
	small.sleep(face.asleep)
	row.add_child(small)
	row.add_child(TeamLook.plump(TeamLook.ink("Name", _title, 30)))
	ghost.rotation = -0.05
	var held := Control.new()
	held.z_index = 20
	held.add_child(ghost)
	ghost.position = Vector2(-150.0, -56.0)
	grip.set_drag_preview(held)
	TeamLook.sound(self, "lift")
	return {"kind": DRAG_KIND, "uid": uid}


func _can_drop_data(_at: Vector2, data: Variant) -> bool:
	return data is Dictionary and (data as Dictionary).get("kind") == DRAG_KIND


func _drop_data(_at: Vector2, data: Variant) -> void:
	dropped.emit(str((data as Dictionary)["uid"]))


## Shows (or takes away) that this card is the one to trade places with.
func aim(on: bool) -> void:
	if _swap.visible == on:
		return
	_swap.visible = on
	if on:
		TeamLook.swell(_swap, 1.0)
	TeamLook.swell(self, AIMED if on else 1.0)


## How it stands in the list: the one the page shows, the one that is moving (lifted off the list), or neither.
func mark(shown: bool, moving: bool) -> void:
	_marked = shown or moving
	if _moves != moving:
		_moves = moving
		TeamLook.swell(self, LIFT if moving else 1.0)
		rotation = LIFT_TILT if moving else 0.0
	_show_edge()
	z_index = 1 if shown or moving else 0


## Its list was laid out again, which puts size and tilt back: a lifted card stays lifted.
func keep_lifted() -> void:
	if _moves:
		pivot_offset = size / 2.0
		scale = Vector2.ONE * LIFT
		rotation = LIFT_TILT


## The first one's flag is on its card, or not yet.
func lead(on: bool) -> void:
	if lead_badge == null or lead_badge.visible == on:
		return
	lead_badge.visible = on
	if on:
		lead_badge.scale = Vector2.ONE * 0.4
		TeamLook.swell(lead_badge, 1.0, 0.24)


func _show_edge() -> void:
	_edge.visible = _no or _moves or (_marked and not has_focus())
	_edge.add_theme_stylebox_override("panel", _ring("no" if _no else ("lifted" if _moves else "shown")))


## The edges a card can have, made once.
static var _rings: Dictionary[String, StyleBoxFlat] = {}


static func _ring(which: String) -> StyleBoxFlat:
	if not _rings.has(which):
		var ring: StyleBoxFlat = TeamLook.face(Color(1.0, 0.95, 0.80) if which == "lifted" else Color.TRANSPARENT, 22, TeamLook.BAD if which == "no" else TeamLook.SUN, 6)
		if which == "lifted":
			ring.shadow_color = Color(TeamLook.NIGHT, 0.45)
			ring.shadow_size = 16
			ring.shadow_offset = Vector2(4.0, 12.0)
		_rings[which] = ring
	return _rings[which]


## "No, not this one": a red edge, and it shakes its head.
func refuse() -> void:
	_no = true
	_show_edge()
	if not is_inside_tree():
		return
	# Laid out first: it swings about its middle.
	await get_tree().process_frame
	if not is_inside_tree():
		return
	if _shake != null:
		_shake.kill()
	pivot_offset = size / 2.0
	_shake = create_tween()
	for way: float in [1.0, -1.0, 0.8, -0.8, 0.5, 0.0]:
		_shake.tween_property(self, "rotation", way * 0.035, 0.08).set_trans(Tween.TRANS_SINE)


## That is over.
func allow() -> void:
	if _no:
		_no = false
		_show_edge()


func slide_meter(share: float) -> void:
	meter.slide_to(share, 0.5)
