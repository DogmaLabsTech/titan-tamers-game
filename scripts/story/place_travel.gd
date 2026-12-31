class_name PlaceTravel
extends Node
## Travel between the island's places. Each town has a signpost by its start (Hearthfield's is the
## sign beside its main path; another place's stands by its own, PlaceMaps.SIGN): standing near it
## shows "Travel" (tap or click it, or press Enter, Space or the controller's A), which opens a panel
## of every other place, each open one with its miles (GamePlaces.MILES), over a line for the road's
## far end, Fernwick, and the place's own signpost words (road_lines). An open one (GamePlaces.is_open: its road flag, or the badge before it)
## takes the tamer there: a circle closes, the place is built (PlaceArea) and Hearthfield's
## outdoors is hidden, and the circle opens with the tamer at the place's start. A closed one says why
## ("The road is closed. Win the Tide Badge first."). Back, B, Escape or Start closes the panel.
## Added by StoryScreen before StoryPlace (which puts a saved tamer back in its place) and before
## RoomLife.come_back: coming back from the pack screen into a shop, the place that shop stands in is
## built first (come_back_area).

## Where Hearthfield's signpost stands (TownLayout.PROPS' sign by the main path, near the start).
const HOME_SIGN: Vector3 = Vector3(-2.9, 0.0, 7.8)
## The world's parts that stay when the tamer is in another place: the rest of Hearthfield's
## outdoors is hidden (BuildingDoors.SHOWN_INSIDE, the places and the day's lights).
const KEPT: Array[StringName] = [&"Rooms", &"Tamer", &"Camera", &"Sun", &"WorldEnvironment", &"GroundMarks", &"Weather",
	&"Places", &"DayCycle", &"Sound"]
## Seconds for each half of the fade (as the doors').
const FADE_TIME: float = 0.35
const SIGN_HEIGHT: float = 2.3

## The tamer has arrived in a place (tests and StoryLife listen).
signal arrived(place: String)

## The place the tamer was in when Story Mode closed for the pack screen (RoomLife.come_back_to
## set), so Story Mode opens in it again; empty otherwise.
static var come_back_area: String = ""

## The list of places: its width, a row's height, its gap from the right edge, and a closed place's paint.
const PANEL_WIDE: float = 720.0
const ROW_TALL: float = 92.0
const PANEL_GAP: int = 56
const SHUT: Color = Color(0.34, 0.33, 0.44)

var screen: StoryScreen
var tamer: Tamer
var doors: BuildingDoors
var life: BattleLife
## The place the tamer is in now, and its built area (null in Hearthfield).
var area: String = GamePlaces.HEARTHFIELD
var place: PlaceArea
## Every place's built area lives under this World node.
var places: Node3D
var prompt: Button
var panel: PanelContainer
var choices: VBoxContainer
## The signpost's own lines over the choices (road_lines).
var road: Label
var note: Label
## How many trips have been made (tests read it).
var trips: int = 0
var _home_houses: HouseLife
var _veil: ColorRect
var _going: String = ""
var _time: float = 0.0
var _coming: bool = false
## The new place is being drawn for the first time behind the veil (DrawAhead): it stays down until that is done.
var _drawing: bool = false
var _hidden: Array[Node3D] = []
## The trip under way is through a star gate (go_through): it comes out at the gate, not at the place's start.
var _by_gate: bool = false


static func attach(story: StoryScreen) -> PlaceTravel:
	var travel := PlaceTravel.new()
	travel.name = "PlaceTravel"
	travel.screen = story
	story.add_child(travel)
	return travel


func _ready() -> void:
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	life = screen.get_node("BattleLife") as BattleLife
	_home_houses = doors.houses
	places = Node3D.new()
	places.name = "Places"
	screen.get_node("World").add_child(places)
	var words := Label3D.new()
	words.name = "TravelSign"
	words.text = "Signpost"
	words.font_size = 56
	words.pixel_size = 0.006
	words.outline_size = 16
	words.modulate = Color(1.0, 0.97, 0.88)
	words.outline_modulate = Color(0.16, 0.12, 0.2)
	words.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	words.position = HOME_SIGN + Vector3(0.0, SIGN_HEIGHT, 0.0)
	screen.get_node("World").add_child(words)
	_build_ui()
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	var back_to: String = come_back_area
	come_back_area = ""
	if not RoomLife.come_back_to.is_empty() and GameRouter.of(self).came_from == "pack" \
			and PlaceMaps.has(back_to) and GamePlaces.is_open(back_to, life.party.badges, life.party.flags):
		go_now(back_to)


func _exit_tree() -> void:
	come_back_area = area if not RoomLife.come_back_to.is_empty() else ""


func _build_ui() -> void:
	var layer := CanvasLayer.new()
	layer.name = "TravelHud"
	layer.layer = 12
	add_child(layer)
	prompt = Button.new()
	prompt.name = "Travel"
	prompt.text = "Travel"
	prompt.focus_mode = Control.FOCUS_NONE
	prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM, Control.PRESET_MODE_MINSIZE, 60)
	if ThumbPlace.wanted(self):
		ThumbPlace.put(prompt, 0)
	prompt.visible = false
	TextLook.button(prompt, TextLook.PLAIN, "a", BattleLife.PROMPT_INSET)
	prompt.pressed.connect(open_panel)
	layer.add_child(prompt)
	panel = PanelContainer.new()
	panel.name = "Panel"
	TextLook.card(panel)
	panel.custom_minimum_size = Vector2(PANEL_WIDE, 0.0)
	panel.visible = false
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 14)
	var ask := Label.new()
	ask.name = "Ask"
	ask.text = "Where do you want to go?"
	ask.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ask.add_theme_font_override("font", HudArt.font("title"))
	ask.add_theme_font_size_override("font_size", 40)
	column.add_child(ask)
	road = Label.new()
	road.name = "Road"
	road.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	road.add_theme_color_override("font_color", HudArt.QUIET)
	road.add_theme_font_size_override("font_size", 28)
	road.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	road.custom_minimum_size = Vector2(PANEL_WIDE - 100.0, 0.0)
	column.add_child(road)
	choices = VBoxContainer.new()
	choices.name = "Choices"
	choices.add_theme_constant_override("separation", 10)
	column.add_child(choices)
	note = Label.new()
	note.name = "Note"
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(PANEL_WIDE - 100.0, 0.0)
	note.add_theme_color_override("font_color", GameTheme.SUN)
	column.add_child(note)
	panel.add_child(column)
	layer.add_child(panel)
	var fade := CanvasLayer.new()
	fade.name = "Fade"
	fade.layer = 50
	add_child(fade)
	_veil = ScreenKit.veil()
	fade.add_child(_veil)


func _on_kind_changed(_kind: String) -> void:
	if panel.visible and GameInput.of(self).wants_highlight() and panel.get_viewport().gui_get_focus_owner() == null:
		ScreenKit.focus_soon(choices.get_child(0) as Control)


## Where the signpost of the place the tamer is in stands.
func sign_spot() -> Vector3:
	return HOME_SIGN if area == GamePlaces.HEARTHFIELD else PlaceMaps.sign(area)


## True when the tamer stands by the signpost, free to travel (outdoors, on foot or riding, nothing
## else going on, no one near to talk to: Talk stands on the same spot, and the accept button talks).
func at_sign() -> bool:
	if area != GamePlaces.HEARTHFIELD and PlaceMaps.is_pocket(area):
		return false  # Behind a star gate there is no signpost: the gate leads home.
	if panel.visible or not _going.is_empty() or doors.trip != BuildingDoors.Trip.OUTSIDE or tamer.held:
		return false
	if life.fight != null or life.panel.visible or life.shop.visible or life.meeting():
		return false
	var story: StoryLife = screen.get_node_or_null("StoryLife") as StoryLife
	if story != null and not story.near.is_empty():
		return false
	var feet: Vector3 = tamer.global_position
	var sign: Vector3 = sign_spot()
	return Vector2(feet.x - sign.x, feet.z - sign.z).length() <= PlaceMaps.SIGN_REACH


func _physics_process(delta: float) -> void:
	prompt.visible = at_sign()
	if not _going.is_empty():
		_fade_on(delta)


func _unhandled_input(event: InputEvent) -> void:
	if panel.visible:
		if event.is_action_pressed("ui_cancel") or event.is_action_pressed(PauseMenu.PAUSE_ACTION):
			get_viewport().set_input_as_handled()
			close_panel()
		return
	if event.is_action_pressed("ui_accept") and not event.is_echo() and at_sign():
		get_viewport().set_input_as_handled()
		open_panel()


## The panel of places: every place but this one, open ones to go to, closed ones saying why.
func open_panel() -> void:
	if panel.visible:
		return
	for child: Node in choices.get_children():
		choices.remove_child(child)
		child.queue_free()
	for id: String in GamePlaces.ORDER:
		if id == area:
			continue
		var b := Button.new()
		b.name = id.to_pascal_case().replace("-", "")
		b.custom_minimum_size = Vector2(0.0, ROW_TALL)
		var open: bool = GamePlaces.is_open(id, life.party.badges, life.party.flags)
		b.text = GamePlaces.miles_words(area, id) if open else "%s (closed)" % GamePlaces.title(id)
		var type: String = str(GameGyms.of(GamePlaces.gym_of(id)).get("type", "nature"))
		TextLook.button(b, HudArt.paint_of(type) if open else SHUT, "", 0.0, 34)
		b.icon = HudArt.icon(type)
		b.add_theme_constant_override("icon_max_width", 44)
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		if not open:
			b.modulate = Color(1.0, 1.0, 1.0, 0.72)
		b.pressed.connect(pick.bind(id))
		choices.add_child(b)
	var stay := Button.new()
	stay.name = "Stay"
	stay.text = "Stay here"
	stay.custom_minimum_size = Vector2(0.0, ROW_TALL)
	TextLook.button(stay, TextLook.QUIET, "", 0.0, 34)
	stay.pressed.connect(close_panel)
	choices.add_child(stay)
	road.text = "\n".join(road_lines())
	note.text = ""
	note.visible = false
	panel.visible = true
	panel.reset_size()
	# At the right: the tamer with the map stays in view.
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT, Control.PRESET_MODE_MINSIZE, PANEL_GAP)
	tamer.held = true
	tamer.act(Tamer.LOOK_MAP, TamerThing.MAP)
	tamer.held_push = Vector2.ZERO
	prompt.visible = false
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(choices.get_child(0) as Control)


## The signpost's own lines over the places: the place's own words (its "signpost" key,
## docs/world-kit.md), then the road's far end, Fernwick, with its miles (GamePlaces.MILES).
func road_lines() -> Array[String]:
	var out: Array[String] = []
	if area != GamePlaces.HEARTHFIELD:
		var own: Array = (PlaceMaps.of(area).get("signpost", {}) as Dictionary).get("words", [])
		for words: Variant in own.slice(0, PlaceKit.SIGNPOST_LINES):
			out.append(str(words))
	out.append(GamePlaces.miles_words(area, GamePlaces.FERNWICK))
	return out


func close_panel() -> void:
	if not panel.visible:
		return
	panel.visible = false
	tamer.held = false
	tamer.end_act()


## A press on place `id` in the panel: an open one goes there, a closed one says why.
func pick(id: String) -> void:
	var why: String = GamePlaces.why_closed(id, life.party.badges, life.party.flags)
	if not why.is_empty():
		note.text = why
		note.visible = true
		panel.reset_size.call_deferred()
		return
	close_panel()
	go(id)


## Travels to place `id` as the circle closes and opens. False when it cannot (not a place, closed, or already going).
func go(id: String) -> bool:
	if not _going.is_empty() or not GamePlaces.has(id):
		return false
	if not GamePlaces.is_open(id, life.party.badges, life.party.flags):
		return false
	_going = id
	_coming = false
	_time = 0.0
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	_veil.visible = true
	return true


## Travels through a star gate to place `id` (StarGate), as go().
func go_through(id: String) -> bool:
	if not go(id):
		return false
	_by_gate = true
	return true


## Is the circle closing or opening for a trip now (tests read this).
func travelling() -> bool:
	return not _going.is_empty()


func _fade_on(delta: float) -> void:
	if _drawing:
		return
	# The frame after a place is built is a long one: counted whole, the circle would be open before it was drawn.
	_time += minf(delta, GameRouter.SLOWEST)
	var share: float = clampf(_time / FADE_TIME, 0.0, 1.0)
	_veil.color.a = 1.0 - share if _coming else share
	if share < 1.0:
		return
	_time = 0.0
	if not _coming:
		go_now(_going)
		_coming = true
		if DrawAhead.wanted():
			_draw_ahead()
		return
	_veil.visible = false
	_veil.color.a = 0.0
	_going = ""
	tamer.held = false


func _draw_ahead() -> void:
	_drawing = true
	await DrawAhead.once(screen.get_node("World"))
	await FightWarm.know_gym(self, area)
	_drawing = false


## Puts the tamer in place `id` at once (no fade): its start, its area built and shown, Hearthfield's
## hidden (or shown again, for Hearthfield). StoryPlace calls this to put a saved tamer back.
func go_now(id: String) -> void:
	var by_gate: bool = _by_gate
	_by_gate = false
	if place != null:
		life.drop_wild(place.wild)
		places.remove_child(place)
		place.queue_free()
		place = null
	area = id
	if id == GamePlaces.HEARTHFIELD:
		_show_home(true)
		doors.houses = _home_houses
		screen.camera().world_rect = FollowCamera.WORLD
		tamer.start = TownLayout.START
		tamer.other_doors.clear()
	else:
		place = PlaceArea.make(id, tamer, GameTitans.of(self))
		places.add_child(place)
		_show_home(false)
		doors.houses = place.houses
		screen.camera().world_rect = PlaceMaps.ground_rect(id)
		tamer.start = PlaceMaps.start(id)
		tamer.other_doors.clear()
		for i: int in place.houses.shapes.size():
			tamer.other_doors.append((place.houses.get_child(i) as Node3D).to_global(place.houses.door_offset(i)))
		life.add_wild(place.wild)
		var sound: StorySound = screen.get_node_or_null("World/Sound") as StorySound
		if sound != null:
			sound.listen_to(place.houses)
			if place.sounds != null:
				place.sounds.master = sound
	tamer.place_at(tamer.start)
	if by_gate and not StarGate.home(id).is_empty():
		tamer.place_at(StarGate.way_out(id), PI)
		if place != null:
			place.gate.stand_open()  # The gate they came through.
	screen.camera().snap()
	var day: DayCycle = screen.get_node_or_null("World/DayCycle") as DayCycle
	# DayCycle must find everything's own materials, not the ones it is opened with.
	var clear: ClearView = screen.get_node_or_null("ClearView") as ClearView
	if clear != null:
		clear.put_back()
	if day != null:
		day.find_shaded()
		day.watch_place(place.get_node("Props") as PropRows if place != null else null, place)
		var mood: Dictionary = place.data if place != null else {}
		day.set_mood(mood.get("sky", {}), mood.get("light", {}))
	screen.see_through().watch_place(place)
	trips += 1
	arrived.emit(id)


## Shows Hearthfield's outdoors again, or hides it (all but KEPT) while the tamer is away; its wild
## titans stand still meanwhile (they do not wander or rustle unseen).
func _show_home(on: bool) -> void:
	life.wild.process_mode = Node.PROCESS_MODE_INHERIT if on else Node.PROCESS_MODE_DISABLED
	if on:
		for part: Node3D in _hidden:
			if is_instance_valid(part):
				part.visible = true
		_hidden.clear()
		return
	for part: Node in screen.get_node("World").get_children():
		if part is Node3D and not KEPT.has(part.name) and (part as Node3D).visible:
			(part as Node3D).visible = false
			_hidden.append(part as Node3D)
