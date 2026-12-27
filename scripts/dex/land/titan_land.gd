class_name TitanLand
extends Control
## Glimmerland: the little world in Glim's light where all the player's titans live, the team too. A corner for each type
## (LandLook: a hollow, a brook, a camp, a hill, a step to the stars), one at a time (LandCorner), and up to
## LandCorner.MOST titans of it strolling about; with more, the same corner has a second page, and so on, so every single
## one can be found. Along the top the corners, along the foot the team. Any titan pressed is `picked`: the Titan-dex then
## shows its page, with its hologram and the button that puts it on the team.
## Touch and mouse: press a titan, swipe or press a corner. Controller and keyboard: the d-pad goes from titan to titan and
## past the last one to the next place; the shoulder buttons (Q and E) turn the place at once.

signal picked(uid: String)
## Back was pressed.
signal left
signal book_wanted

const EDGE: float = 40.0
const FOV: float = 38.0
## Where the camera looks and how steeply down (degrees), and half of what it must see across where the titans stand (m).
const LOOK_AT: Vector3 = Vector3(0.0, 0.9, -2.2)
const PITCH: float = 15.0
const HALF_WIDE: float = 7.6
const NEAREST: float = 14.0
## Seconds for the light to close over one place and open on the next.
const SHUT: float = 0.16
const OPEN: float = 0.26
## How far a finger goes sideways for a swipe (pixels).
const SWIPE: float = 130.0
const TAB: Vector2 = Vector2(84.0, 84.0)
const SLOT: Vector2 = Vector2(184.0, 116.0)
const STRIP_FOOT: float = 60.0

const RING_CODE: String = """
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
uniform vec4 colour : source_color = vec4(1.0, 0.8, 0.25, 1.0);
void fragment() {
	float r = length(UV * 2.0 - 1.0);
	float beat = 0.03 * sin(TIME * 5.0);
	float line = smoothstep(0.70 + beat, 0.78 + beat, r) * smoothstep(0.98 + beat * 0.3, 0.88 + beat, r);
	ALBEDO = colour.rgb * (line * 0.9 + 0.16 * smoothstep(0.95, 0.2, r));
}
"""

var party: Party
## The places one can turn to: [type, the uids living there], a type with many titans more than once.
var places: Array[Array] = []
var at: int = -1
var corner: LandCorner
var tags: Array[LandTag] = []
var slots: Array[Button] = []
var tabs: Dictionary[String, Button] = {}
var camera: Camera3D
var back: Button
var book: Button
var _count: String = ""
var _all: Control
var _view: SubViewportContainer
var _viewport: SubViewport
var _names: Control
var _sign: Label
var _empty: PanelContainer
var _strip: PanelContainer
var _slots: HBoxContainer
var _veil: ColorRect
var _ring: MeshInstance3D
var _corners: Dictionary[String, LandCorner] = {}
var _last: String = ""
var _turning: Tween
var _finger: int = -1
var _finger_from: Vector2
var _swiped: bool = false
## Does the light close and open (not in the tests)?
var fades: bool = DisplayServer.get_name() != "headless"


static func make(of_party: Party, caught: int, of_all: int) -> TitanLand:
	var land := TitanLand.new()
	land.name = "Land"
	land.party = of_party
	land._count = "%d / %d" % [caught, of_all]
	land._build()
	return land


func _build() -> void:
	PauseMenu.ensure_actions()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_all = Control.new()
	_all.name = "All"
	_all.set_anchors_preset(Control.PRESET_FULL_RECT)
	_all.mouse_filter = Control.MOUSE_FILTER_PASS
	add_child(_all)
	_view = SubViewportContainer.new()
	_view.name = "View"
	_view.stretch = true
	_view.set_anchors_preset(Control.PRESET_FULL_RECT)
	_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_all.add_child(_view)
	_viewport = SubViewport.new()
	_viewport.name = "Viewport"
	_viewport.own_world_3d = true
	_viewport.gui_disable_input = true
	_viewport.msaa_3d = Viewport.MSAA_2X
	_view.add_child(_viewport)
	camera = Camera3D.new()
	camera.name = "Camera"
	camera.fov = FOV
	_viewport.add_child(camera)
	_ring = MeshInstance3D.new()
	_ring.name = "Ring"
	var quad := QuadMesh.new()
	quad.orientation = PlaneMesh.FACE_Y
	_ring.mesh = quad
	var light := ShaderMaterial.new()
	light.shader = Shader.new()
	light.shader.code = RING_CODE
	_ring.material_override = light
	_ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_ring.visible = false
	_viewport.add_child(_ring)
	_names = _layer("Names")
	_veil = ColorRect.new()
	_veil.name = "Veil"
	_veil.set_anchors_preset(Control.PRESET_FULL_RECT)
	_veil.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_veil.color = Color(TeamLook.NIGHT, 0.0)
	_all.add_child(_veil)
	_build_top()
	_build_empty()
	_build_strip()


func _layer(node_name: String) -> Control:
	var layer := Control.new()
	layer.name = node_name
	layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.set_anchors_preset(Control.PRESET_FULL_RECT)
	_all.add_child(layer)
	return layer


## Back, the name of it all, the five corners and the way to the book.
func _build_top() -> void:
	back = ScreenKit.back_button()
	back.name = "LandBack"
	back.custom_minimum_size = Vector2(176.0, 84.0)
	back.offset_left = EDGE
	back.offset_top = 30.0
	back.offset_right = EDGE + 176.0
	back.offset_bottom = 114.0
	back.add_theme_font_size_override("font_size", 32)
	MenuLook.rounded_button(back)
	back.pressed.connect(func() -> void: left.emit())
	_all.add_child(back)
	# Its name, and under it the name of the place one is in.
	var head := VBoxContainer.new()
	head.name = "Head"
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.alignment = BoxContainer.ALIGNMENT_CENTER
	head.add_theme_constant_override("separation", -8)
	head.offset_left = EDGE + 198.0
	head.offset_top = 26.0
	head.offset_right = head.offset_left + 360.0
	head.offset_bottom = 118.0
	_all.add_child(head)
	var title: Label = ScreenKit.title(TeamSwap.LAND)
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	title.add_theme_font_size_override("font_size", 44)
	head.add_child(title)
	_sign = TeamLook.light("Sign", "", 29, TeamLook.SUN)
	head.add_child(_sign)
	book = Button.new()
	book.name = "Book"
	book.text = "All titans  %s" % _count
	book.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	book.offset_left = -EDGE - 290.0
	book.offset_right = -EDGE
	book.offset_top = 30.0
	book.offset_bottom = 114.0
	book.add_theme_font_size_override("font_size", 28)
	book.pressed.connect(func() -> void: book_wanted.emit())
	_all.add_child(book)
	var row := HBoxContainer.new()
	row.name = "Corners"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 6)
	row.alignment = BoxContainer.ALIGNMENT_END
	row.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	row.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	row.offset_right = -EDGE - 290.0 - 24.0
	row.offset_left = row.offset_right
	row.offset_top = 30.0
	row.offset_bottom = 114.0
	_all.add_child(row)
	for type: String in LandLook.ORDER:
		var tab := Button.new()
		tab.name = type.capitalize()
		tab.custom_minimum_size = TAB
		tab.tooltip_text = LandLook.title(type)
		var icon: TextureRect = TeamLook.picture(TeamLook.type_icon(type), 46.0)
		icon.set_anchors_preset(Control.PRESET_CENTER)
		icon.offset_left = -23.0
		icon.offset_right = 23.0
		icon.offset_top = -26.0
		icon.offset_bottom = 20.0
		tab.add_child(icon)
		var many := TeamLook.pill("Many", "0", TeamLook.INK, TeamLook.PAPER, 23)
		many.set_anchors_preset(Control.PRESET_TOP_RIGHT)
		many.grow_horizontal = Control.GROW_DIRECTION_BEGIN
		many.offset_right = 6.0
		many.offset_left = 6.0
		many.offset_top = -10.0
		tab.add_child(many)
		tab.pressed.connect(go_to.bind(type))
		row.add_child(tab)
		tabs[type] = tab


## What a place says when nobody lives in it.
func _build_empty() -> void:
	var middle := CenterContainer.new()
	middle.name = "Middle"
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	_all.add_child(middle)
	_empty = TeamLook.pill("Empty", "", Color(TeamLook.NIGHT, 0.82), TeamLook.PAPER, 32)
	_empty.visible = false
	middle.add_child(_empty)


func _build_strip() -> void:
	_strip = PanelContainer.new()
	_strip.name = "Team"
	_strip.mouse_filter = Control.MOUSE_FILTER_STOP
	var plate: StyleBoxFlat = TeamLook.face(Color(TeamLook.NIGHT, 0.78), 26)
	plate.set_content_margin_all(10.0)
	plate.content_margin_left = 22.0
	_strip.add_theme_stylebox_override("panel", plate)
	var foot := CenterContainer.new()
	foot.name = "Foot"
	foot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	foot.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	foot.offset_top = -STRIP_FOOT - SLOT.y - 20.0
	foot.offset_bottom = -STRIP_FOOT
	_all.add_child(foot)
	foot.add_child(_strip)
	_slots = HBoxContainer.new()
	_slots.name = "Slots"
	_slots.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_slots.add_theme_constant_override("separation", 10)
	_strip.add_child(_slots)


func _ready() -> void:
	resized.connect(_aim)
	_aim()


## The corners out of the tree are nobody's children.
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		for type: String in _corners:
			if is_instance_valid(_corners[type]) and not _corners[type].is_inside_tree():
				_corners[type].free()


# ---- who lives where ----

## The places, worked out afresh from the party: in a type's corner the strongest first, MOST to a page.
func _sort_out() -> void:
	places.clear()
	for type: String in LandLook.ORDER:
		var here: Array[Fighter] = party.fighters.filter(func(f: Fighter) -> bool: return _corner_of(f) == type)
		here.sort_custom(func(a: Fighter, b: Fighter) -> bool: return a.level > b.level if a.level != b.level else a.uid < b.uid)
		for from: int in range(0, maxi(here.size(), 1), LandCorner.MOST):
			places.append([type, here.slice(from, from + LandCorner.MOST).map(func(f: Fighter) -> String: return f.uid)])
		var many := tabs[type].get_node("Many") as PanelContainer
		TeamLook.say(many, str(here.size()))
		many.visible = not here.is_empty()


static func _corner_of(f: Fighter) -> String:
	return f.species.type if LandLook.ORDER.has(f.species.type) else LandLook.ORDER[0]


func _place_of(uid: String) -> int:
	for i: int in places.size():
		if (places[i][1] as Array).has(uid):
			return i
	return -1


## Shown (again): the first time where the titan in front of the team lives.
func come_back() -> void:
	refresh()
	if at < 0 and not party.fighters.is_empty():
		_last = party.fighters[0].uid
		_show(maxi(_place_of(_last), 0))
	if GameInput.of(self).wants_highlight():
		take_highlight()


## The team changed: the flags over their heads and the strip follow.
func refresh() -> void:
	_sort_out()
	_fill_strip()
	for tag: LandTag in tags:
		tag.show_team(party.on_team(tag.titan.fighter.uid))
	_link()


## All the player's titans, as they stand in the corners one after another.
func all_in_order() -> Array[Fighter]:
	var out: Array[Fighter] = []
	for place: Array in places:
		for uid: String in place[1]:
			out.append(party.fighters[party.index_of(uid)])
	return out


## Turns to where this one lives, the highlight on it.
func go_to_titan(uid: String) -> void:
	_last = uid
	var there: int = _place_of(uid)
	if there >= 0 and there != at:
		if _turning != null:
			_turning.kill()
			_turning = null
			_veil.color.a = 0.0
		_show(there)
	if GameInput.of(self).wants_highlight():
		take_highlight()


## Still and hidden while a titan's page lies over it. (Its children only: it is the page's parent's child.)
func rest(on: bool) -> void:
	# The finger that opened the page goes up unseen: the next touch starts afresh.
	_finger = -1
	_swiped = false
	_all.visible = not on
	_all.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT


func take_highlight() -> void:
	ScreenKit.focus_soon(first_focus())


func first_focus() -> Control:
	for tag: LandTag in tags:
		if tag.titan.fighter.uid == _last:
			return tag
	return tags[0] if not tags.is_empty() else tabs[str(places[at][0])]


# ---- going from place to place ----

func go_to(type: String) -> void:
	for i: int in places.size():
		if places[i][0] == type:
			go(i)
			return


## Turns to the next place (1) or the one before (-1), round from the last to the first. `from_edge`: the highlight walked
## out of the picture, and comes in on the other side of the next place somebody lives in.
func turn(way: int, from_edge: bool = false) -> void:
	var to: int = posmod(at + way, places.size())
	while from_edge and to != at and (places[to][1] as Array).is_empty():
		to = posmod(to + way, places.size())
	go(to, way if from_edge else 0)


func go(to: int, side: int = 0) -> void:
	if to == at or _turning != null:
		return
	MenuLook.sound(self, "page")
	if not fades or not is_inside_tree():
		_show(to)
		_highlight_after(side)
		return
	_veil.color = Color(DexLook.colour_of(str(places[to][0])).darkened(0.25), 0.0)
	_turning = create_tween()
	_turning.tween_property(_veil, "color:a", 1.0, SHUT)
	_turning.tween_callback(func() -> void:
		_show(to)
		_highlight_after(side))
	# (A frame for the new place to be drawn under the light.)
	_turning.tween_interval(0.06)
	_turning.tween_property(_veil, "color:a", 0.0, OPEN)
	_turning.tween_callback(func() -> void: _turning = null)


func _highlight_after(side: int) -> void:
	if not GameInput.of(self).wants_highlight():
		return
	if side != 0 and not tags.is_empty():
		var row: Array[LandTag] = _in_row()
		ScreenKit.focus_soon(row[0] if side > 0 else row[row.size() - 1])
	else:
		take_highlight()


func _show(to: int) -> void:
	at = to
	var type: String = places[at][0]
	for tag: LandTag in tags:
		_names.remove_child(tag)
		tag.queue_free()
	tags.clear()
	_ring.visible = false
	if corner != null:
		corner.clear()
		_viewport.remove_child(corner)
	var first: bool = not _corners.has(type)
	if first:
		_corners[type] = LandCorner.new()
	corner = _corners[type]
	_viewport.add_child(corner)
	if first:
		corner.build(type, camera.transform, FOV * 1.15)
	var here: Array[Fighter] = []
	for uid: String in places[at][1]:
		var index: int = party.index_of(uid)
		if index >= 0:
			here.append(party.fighters[index])
	corner.fill(here)
	# The ones at the back first, so that the ones in front of them are pressed first.
	var order: Array[LandTitan] = corner.titans.duplicate()
	order.sort_custom(func(a: LandTitan, b: LandTitan) -> bool: return a.home.y < b.home.y)
	for one: LandTitan in order:
		var tag: LandTag = LandTag.make(one, party.on_team(one.fighter.uid))
		tag.pressed.connect(_on_tag.bind(tag))
		tag.focus_entered.connect(_pick.bind(tag, true))
		tag.focus_exited.connect(_pick.bind(tag, false))
		tag.mouse_entered.connect(_pick.bind(tag, true))
		tag.mouse_exited.connect(func() -> void: _pick(tag, tag.has_focus()))
		tag.gui_input.connect(_on_tag_input.bind(tag))
		_names.add_child(tag)
		tags.append(tag)
	_say_where()
	_link()
	_follow()


func _say_where() -> void:
	var type: String = places[at][0]
	var pages: Array = places.filter(func(p: Array) -> bool: return p[0] == type)
	var words: String = LandLook.title(type)
	if pages.size() > 1:
		words += "  %d of %d" % [pages.find(places[at]) + 1, pages.size()]
	_sign.text = words
	_empty.visible = tags.is_empty()
	TeamLook.say(_empty, "Nobody lives here yet. Catch a %s titan and it moves in!" % type)
	for one: String in tabs:
		tabs[one].theme_type_variation = &"SunButton" if one == type else &""
		tabs[one].add_theme_stylebox_override("focus", DexLook.dark_ring() if one == type else MenuLook.ring())


# ---- the camera and the names ----

## So far off that the titans' whole field is in the picture, whatever the screen's shape.
func _aim() -> void:
	if size.x < 16.0 or size.y < 16.0:
		return
	var half: float = tan(deg_to_rad(FOV) / 2.0)
	var away: float = maxf(HALF_WIDE / (half * size.x / size.y), NEAREST)
	var down: float = deg_to_rad(PITCH)
	camera.position = LOOK_AT + Vector3(0.0, sin(down), cos(down)) * away
	camera.look_at_from_position(camera.position, LOOK_AT, Vector3.UP)
	if corner != null:
		_follow()


func _process(_delta: float) -> void:
	_follow()


func _follow() -> void:
	for tag: LandTag in tags:
		tag.follow(camera)
		if tag.picked:
			_ring.position = tag.titan.position
			_ring.position.y = corner.ground(tag.titan.at()) + 0.06


func _pick(tag: LandTag, on: bool) -> void:
	if tag.picked == on:
		return
	if on:
		for other: LandTag in tags:
			if other.picked:
				other.pick(false)
		_last = tag.titan.fighter.uid
		(_ring.mesh as QuadMesh).size = Vector2.ONE * tag.titan.tall * 1.9
		TeamLook.sound(self, "look")
		# (The way back from the corners and the team leads to this one.)
		_link()
	tag.pick(on)
	_ring.visible = tags.any(func(t: LandTag) -> bool: return t.picked)


func _on_tag(tag: LandTag) -> void:
	if _swiped:
		return
	_last = tag.titan.fighter.uid
	GameAudio.of(self).cry(tag.titan.fighter.species.look_id())
	picked.emit(_last)


# ---- the team ----

func _fill_strip() -> void:
	for old: Node in _slots.get_children():
		_slots.remove_child(old)
		old.queue_free()
	slots.clear()
	var words: Label = TeamLook.light("Words", "My\nteam", 27, TeamLook.SUN)
	words.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_slots.add_child(words)
	var team: Array[Fighter] = party.team()
	for i: int in BattleRules.TEAM_SIZE:
		if i >= team.size():
			var free := Panel.new()
			free.name = "Free%d" % i
			free.mouse_filter = Control.MOUSE_FILTER_IGNORE
			free.custom_minimum_size = SLOT
			free.add_theme_stylebox_override("panel", TeamLook.face(Color(TeamLook.PAPER, 0.08), 18, Color(TeamLook.PAPER, 0.35), 3))
			_slots.add_child(free)
			continue
		var slot := Button.new()
		slot.name = "Slot%d" % i
		slot.custom_minimum_size = SLOT
		slot.pressed.connect(func() -> void: picked.emit(team[i].uid))
		slot.focus_entered.connect(func() -> void: TeamLook.sound(self, "look"))
		var face: TeamFace = TeamFace.make(team[i].species)
		face.set_anchors_preset(Control.PRESET_FULL_RECT)
		face.offset_left = 9.0
		face.offset_right = -9.0
		face.offset_top = 8.0
		face.offset_bottom = -42.0
		face.sleep(not team[i].is_up())
		slot.add_child(face)
		var who: Label = TeamLook.ink("Name", team[i].title(), 23)
		who.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
		who.offset_left = 7.0
		who.offset_right = -7.0
		who.offset_top = -42.0
		who.offset_bottom = -10.0
		who.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		who.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
		who.clip_text = true
		who.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		who.resized.connect(TeamLook.fit.bind(who, 23))
		slot.add_child(who)
		_slots.add_child(slot)
		slots.append(slot)


# ---- the buttons' ways ----

## The titans from left to right, as they live.
func _in_row() -> Array[LandTag]:
	var row: Array[LandTag] = tags.duplicate()
	row.sort_custom(func(a: LandTag, b: LandTag) -> bool: return a.titan.home.x < b.titan.home.x)
	return row


## The d-pad: along the titans, up to the corners, down to the team.
func _link() -> void:
	if at < 0:
		return
	var tab: Button = tabs[str(places[at][0])]
	var row: Array[LandTag] = _in_row()
	for i: int in row.size():
		var slot: Control = slots[clampi(roundi(float(i) / maxi(row.size() - 1, 1) * (slots.size() - 1)), 0, slots.size() - 1)] if not slots.is_empty() else null
		_ways(row[i], row[i - 1] if i > 0 else null, row[i + 1] if i + 1 < row.size() else null, tab, slot)
	var middle: Control = first_focus() if not row.is_empty() else null
	var along: Array[Button] = [back]
	along.append_array(tabs.values())
	along.append(book)
	for i: int in along.size():
		_ways(along[i], along[i - 1] if i > 0 else null, along[i + 1] if i + 1 < along.size() else null, null,
				middle if middle != null else (slots[0] if not slots.is_empty() else null))
	for i: int in slots.size():
		_ways(slots[i], slots[i - 1] if i > 0 else null, slots[i + 1] if i + 1 < slots.size() else null, middle if middle != null else tab, null)


func _ways(on: Control, to_left: Control, to_right: Control, up: Control, down: Control) -> void:
	on.focus_neighbor_left = on.get_path_to(to_left if to_left != null else on)
	on.focus_neighbor_right = on.get_path_to(to_right if to_right != null else on)
	on.focus_neighbor_top = on.get_path_to(up if up != null else on)
	on.focus_neighbor_bottom = on.get_path_to(down if down != null else on)


## Past the last titan of the row: on to the next place.
func _on_tag_input(event: InputEvent, tag: LandTag) -> void:
	var row: Array[LandTag] = _in_row()
	for way: int in [-1, 1]:
		if event.is_action_pressed("ui_left" if way < 0 else "ui_right") and not event.is_echo() and tag == row[0 if way < 0 else row.size() - 1]:
			tag.accept_event()
			turn(way, true)


func _unhandled_input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not _all.visible or event.is_echo():
		return
	for way: int in [-1, 1]:
		if event.is_action_pressed(PauseMenu.PAGE_BEFORE if way < 0 else PauseMenu.PAGE_AFTER):
			get_viewport().set_input_as_handled()
			turn(way)
			return


## A swipe over the field turns the place. (The project makes the mouse's drags a finger's too.) The press it began with
## opens nothing: the button lets go before this sees the finger go up.
func _input(event: InputEvent) -> void:
	if not is_visible_in_tree() or not _all.visible:
		return
	var touch := event as InputEventScreenTouch
	if touch != null:
		if touch.pressed and _finger < 0:
			_finger = touch.index
			_finger_from = touch.position
			_swiped = false
		elif not touch.pressed and touch.index == _finger:
			_finger = -1
			_swiped = false
		return
	var drag := event as InputEventScreenDrag
	if drag == null or drag.index != _finger or _swiped or _strip.get_global_rect().has_point(_finger_from):
		return
	var way: Vector2 = drag.position - _finger_from
	if absf(way.x) > SWIPE and absf(way.x) > absf(way.y) * 1.5:
		_swiped = true
		turn(-1 if way.x > 0.0 else 1)
