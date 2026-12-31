class_name MainMenu
extends Control
## The main menu: an evening scene (the tamer and Diamondknite on a hill, looking out over the town;
## rendered in Blender from the game's models) that lives and moves in depth, and a row of five mode
## cards along the bottom. The card in front is big and in full colour, the others sit beside it,
## smaller and greyed. Moving the choice slides the row round (it wraps: past the last mode comes
## the first again).
##
## Devices: tap or click the front card to open it, a grey card to bring it to the front; swipe or
## drag the row, or turn the mouse wheel; the d-pad, stick or arrow keys move it and A or Enter opens.
##
## The first time the game starts an opening plays (the scene rises into view from the sky and the
## logo drops in), then the intro (the logo shines, the cards pop up one by one). Any press (tap,
## click, key, controller button) skips both and does nothing else. Coming back from a section plays
## only a short fade-up of the cards, with the mode you came from in front.
##
## At the top right a button says whose game is open and leads to the players and "New game" (PlayerPicker): up from the
## front card. On a computer or the ROG "Close the game" (CloseGame) stands over it: up once more.

signal intro_finished

const READY_MARK: String = "TT_READY"

## The painted scene is 16:9. It covers the screen with OVERSCAN to spare on each side, so its
## layers can drift without showing an edge; ART_SHIFT moves it up (a share of its height) so the
## tamer and titan stand clear of the cards on a 4:3 screen too.
const ART_ASPECT: float = 16.0 / 9.0
const OVERSCAN: float = 0.07
const ART_SHIFT: float = 0.075
## The slow drift of the whole scene (pixels at depth 1) and how fast it goes.
const DRIFT: Vector2 = Vector2(34.0, 9.0)
const DRIFT_SPEED: float = 0.12
## Clouds drift right (pixels a second at the scene's size) and come round again.
const CLOUD_SPEED: float = 9.0
## The tamer and titan breathe: a little taller and back, feet staying put.
const BREATH: float = 0.006
const BREATH_SPEED: float = 1.5
## Now and then a few birds cross the sky (seconds between flights, random within).
const BIRDS_EVERY_MIN: float = 14.0
const BIRDS_EVERY_MAX: float = 26.0
const BIRDS_TIME: float = 11.0

## The cards: the front one's size, how small the ones beside it are (one and two steps away), the
## gap between them and how far above the bottom edge they stand.
const CARD_SIZE: Vector2 = Vector2(360.0, 300.0)
const SIDE_SCALES: PackedFloat32Array = [1.0, 0.68, 0.52]
const CARD_GAP: float = 16.0
const CARD_BOTTOM: float = 30.0
## How fast the row slides to the chosen card (higher is quicker; about 0.4 s).
const SLIDE_RATE: float = 11.0
## A finger or mouse must move this far (pixels) before a press becomes a swipe.
const SWIPE_START: float = 22.0
## Wheel events closer together than this are one scroll (a touchpad sends a burst): one card each.
const WHEEL_GAP: float = 0.15
## A scroll that goes on (no pause of WHEEL_GAP) turns one more card this often (seconds).
const WHEEL_REPEAT: float = 0.3
## Card sizes on top of their place in the row: highlighted (controller, keyboard) or pointed at
## (mouse), held down, and opening.
const FOCUS_SCALE: float = 1.05
const HOVER_SCALE: float = 1.05
const PRESS_SCALE: float = 0.94
const OPEN_SCALE: float = 1.1
const SCALE_TIME: float = 0.14

## Where the logo rests (top left), how far above it drops from, and its shine.
const LOGO_REST: Vector2 = Vector2(56.0, 40.0)
const LOGO_DROP: float = 320.0
const LOGO_TIME: float = 0.8
const SHINE_WIDTH: float = 150.0
const SHINE_TIME: float = 0.7
const SHINE_EVERY: float = 6.0

## The opening, before the intro the first time the game starts: the scene starts lowered by
## OPENING_LIFT (at depth 1, so the sky fills the screen) and rises into place; the logo drops in at
## its end.
const OPENING_TIME: float = 2.4
const OPENING_LIFT: float = 900.0
## The intro's glide: the scene starts this much bigger and settles.
const INTRO_ZOOM: float = 0.05

## Intro timings (seconds). The cards start after the logo begins to fall, one after another.
const INTRO_TIME: float = 1.8
const CARD_DELAY: float = 0.55
const CARD_STAGGER: float = 0.09
const CARD_POP_TIME: float = 0.45
const CARD_RISE: float = 110.0
## The short animation when you come back from a section.
const RETURN_TIME: float = 0.22
const RETURN_RISE: float = 24.0
## The tap-to-open moment, during the router's fade out: the scene leans in this much.
const OPEN_TIME: float = 0.18
const OPEN_ZOOM: float = 0.06
const UNDO_RECHECK: float = 0.1
const PRESS_SOUND_COPY: String = "MenuPressSound"

## Once per game start: the opening has played.
static var _opened_once: bool = false

var _time: float = 0.0
var _intro_playing: bool = false
## Seconds of the opening still to go (0 when it is not playing).
var _opening_left: float = 0.0
## Added to every intro delay while the opening plays first.
var _lead: float = 0.0
## The row: _target is the chosen card, counted on round the ring (posmod 5 gives the card), and
## _scroll where the row is now (it slides towards _target).
var _target: int = 0
var _scroll: float = 0.0
## A swipe or drag on the row: where it began, the row's place then, and whether it moved far
## enough to count (then the press under it does not act as a tap).
var _drag_active: bool = false
var _drag_from: Vector2 = Vector2.ZERO
var _drag_scroll: float = 0.0
var _drag_moved: bool = false
## Which way the stick points now (-1, 0, 1): the row moves once each time it is pushed.
var _stick_dir: int = 0
## Where the mouse was last seen (from its own events: cards under it are found by place).
var _mouse_at: Vector2 = Vector2(-1.0, -1.0)
## True when the mouse's last event was a move (not a click).
var _mouse_moved: bool = false
## The press that skipped the intro ("" when none), until that same key, button or pointer is let
## go: a button acts on Enter or A when it is released, and that release must not open a card.
var _swallow_id: String = ""
var _cards_moving: bool = false
## Frames until the cards fade up on coming back from a section (0: not waiting).
var _return_in: int = 0
## How many cards are still popping or fading in.
var _cards_left: int = 0
## The intro's glide (0 at its start, 1 settled) and how far the scene leans in to open a card.
var _glide: float = 1.0
var _push: float = 0.0
## Fingers and mouse buttons held down now (touch index, or 1000 + mouse button).
var _pointers_down: Dictionary[int, bool] = {}
var _opening_card: Button = null
## The game has just started: who is playing is asked as soon as the intro is over, and its press let go.
var _ask_who: bool = false
## Per card: how far below its place it is (the intro's pop), and its size on top of its place.
var _rise: Dictionary[Button, float] = {}
var _boost: Dictionary[Button, float] = {}
var _boost_tweens: Dictionary[Button, Tween] = {}
var _card_tweens: Dictionary[Button, Tween] = {}
var _hovered: Dictionary[Button, bool] = {}
## When the last wheel event came (ms), to tell one scroll from the next.
var _last_wheel_ms: int = -100000
## When the wheel last turned the row (ms), and which way.
var _last_wheel_turn_ms: int = -100000
var _wheel_dir: int = 0
## Whether the scroll going on now is up/down (true) or left/right.
var _wheel_vertical: bool = true
var _held: Dictionary[Button, bool] = {}
var _intro_tween: Tween
var _logo_tween: Tween
var _shine_tween: Tween
var _open_tween: Tween
var _next_birds: float = BIRDS_EVERY_MIN
var _birds_left: float = 0.0
## How many times the hover blip was started (for tests: it is too short to be sure of catching it while it plays).
var blips: int = 0
var _cards: Array[Button] = []
## Looked up once: every layer the painting is placed from, and each card's face, its grey shader
## and its name.
var _layers: Array[Control] = []
var _faces: Dictionary[Button, Control] = {}
var _greys: Dictionary[Button, ShaderMaterial] = {}
var _name_labels: Dictionary[Button, Label] = {}
## The way out of the game (null where the device closes games itself).
var way_out: CloseGame
## Whose game is open, and the way to another one or a new one.
var picker: PlayerPicker
@onready var _scene: Control = $Scene
@onready var _heroes: TextureRect = $Scene/Heroes
@onready var _sparkles: Node2D = $Scene/Heroes/Sparkles
@onready var _clouds: Control = $Scene/Clouds
@onready var _birds: Node2D = $Scene/Birds
@onready var _title: Label = $UI/Layout/Title
@onready var _shine: TextureRect = $UI/Layout/Title/Shine
@onready var _catcher: Control = $UI/Layout/IntroCatcher
@onready var _hover_sound: AudioStreamPlayer = $HoverSound
@onready var _press_sound: AudioStreamPlayer = $PressSound


## Forgets that the opening played this game start, as if the game had just started (for tests).
static func forget_session() -> void:
	_opened_once = false
	PlayerPicker.forget_session()


## The rectangle the 16:9 painting covers on a screen of `view` size, at rest.
static func art_rect(view: Vector2) -> Rect2:
	var size := Vector2(view.y * ART_ASPECT, view.y)
	if view.x > size.x:
		size = Vector2(view.x, view.x / ART_ASPECT)
	size *= 1.0 + OVERSCAN * 2.0
	var at: Vector2 = (view - size) / 2.0 - Vector2(0.0, size.y * ART_SHIFT)
	return Rect2(at, size)


## Where card `d` steps from the front stands (centre, sideways from the row's middle) and its
## size; fractions of a step go smoothly between.
static func slot_offset(d: float) -> float:
	var steps: PackedFloat32Array = [0.0]
	for i: int in range(1, SIDE_SCALES.size()):
		steps.append(steps[i - 1] + CARD_SIZE.x / 2.0 * (SIDE_SCALES[i - 1] + SIDE_SCALES[i]) + CARD_GAP)
	var a: float = absf(d)
	var last: int = SIDE_SCALES.size() - 1
	var out: float
	if a >= last:
		out = steps[last] + (a - last) * (steps[last] - steps[last - 1])
	else:
		var i: int = int(a)
		out = lerpf(steps[i], steps[i + 1], a - i)
	return out * signf(d)


static func slot_scale(d: float) -> float:
	var a: float = minf(absf(d), SIDE_SCALES.size() - 1.0)
	var i: int = mini(int(a), SIDE_SCALES.size() - 2)
	return lerpf(SIDE_SCALES[i], SIDE_SCALES[i + 1], a - i)


## How grey a card `d` steps from the front is (0 full colour, 1 greyed).
static func slot_grey(d: float) -> float:
	return clampf(absf(d), 0.0, 1.0)


func _ready() -> void:
	for node: Node in find_children("*Card", "Button", true, false):
		_cards.append(node as Button)
	var came_from: String = GameRouter.of(self).came_from
	for node: Node in _scene.get_children() + _clouds.get_children():
		if node is Control and node.has_meta("art_rect"):
			_layers.append(node as Control)
	for i: int in _cards.size():
		var card: Button = _cards[i]
		_faces[card] = card.get_node("Face") as Control
		_greys[card] = _faces[card].material as ShaderMaterial
		_name_labels[card] = card.get_node("Face/Name") as Label
		card.size = CARD_SIZE
		card.pivot_offset = Vector2(CARD_SIZE.x / 2.0, CARD_SIZE.y)
		_rise[card] = 0.0
		_boost[card] = 1.0
		card.pressed.connect(_on_card_pressed.bind(card))
		card.focus_entered.connect(_on_focus.bind(card, true))
		card.focus_exited.connect(_on_focus.bind(card, false))
		card.mouse_entered.connect(_on_hover.bind(card, true))
		card.mouse_exited.connect(_on_hover.bind(card, false))
		card.button_down.connect(_on_hold.bind(card, true))
		card.button_up.connect(_on_hold.bind(card, false))
		# The d-pad never moves the highlight off the front card: the menu turns the row instead.
		for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
			card.set_focus_neighbor(side, card.get_path_to(card))
		if str(card.get_meta("section")) == came_from:
			_target = i
	_scroll = float(_target)
	if CloseGame.offered():
		way_out = CloseGame.make()
		way_out.may_ask = func() -> bool: return _takes_presses() and _opening_card == null and not _asking()
		_catcher.add_sibling(way_out)
		_catcher.get_parent().move_child(way_out, _catcher.get_index())
	picker = PlayerPicker.make()
	picker.may_ask = func() -> bool: return _takes_presses() and _opening_card == null and not _asking()
	picker.new_game.connect(_open_new_game)
	picker.changed.connect(_highlight_if_wanted.call_deferred)
	if way_out != null:
		picker.stand_under(way_out.button)
	_catcher.add_sibling(picker)
	_catcher.get_parent().move_child(picker, _catcher.get_index())
	_mark_front()
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	# Under the intro's catcher no card is pointed at: once it goes, the resting mouse points again.
	_catcher.visibility_changed.connect(func() -> void:
		if not _catcher.visible:
			_hover_under_pointer.call_deferred(false))
	_next_birds = randf_range(BIRDS_EVERY_MIN * 0.4, BIRDS_EVERY_MAX * 0.4)
	_layout_scene()
	_layout_cards()
	if came_from.is_empty():
		_ask_who = not _opened_once
		play_intro(not _opened_once)
		_opened_once = true
	else:
		_play_return()
		_show_way_out(true)
		_highlight_if_wanted.call_deferred()
	if ReadAhead.wanted():
		var party: Party = Party.open(GameSave.of(self), GameTitans.of(self))
		GameRouter.of(self).ahead.read(StoryAhead.files() + FightWarm.files(party))
		if DrawAhead.wanted():
			# A function of the menu, not one written here: FightWarm keeps it while it waits, and one written here would be
			# touched after its script is gone when the game is closed meanwhile (Godot 4.7), which would crash it on the way out.
			var asking: Callable = _is_asking_who
			FightWarm.begin(get_tree(), GameRouter.of(self).ahead, asking)
			picker.changed.connect(func() -> void: FightWarm.player_changed(get_tree(), GameRouter.of(self).ahead, asking))
	# tests/check.sh looks for this line to know the game reached its first screen.
	print(READY_MARK)


## Somebody is asked who plays, or is about to be: the fight of FightWarm waits for the answer.
func _is_asking_who() -> bool:
	return _ask_who or _asking()


func _process(delta: float) -> void:
	_time += delta
	if _return_in > 0:
		_return_in -= 1
		if _return_in == 0:
			_move_cards_in(false)
	if _ask_who and _takes_presses() and _pointers_down.is_empty():
		_ask_who = false
		picker.ask_at_start()
	if _opening_left > 0.0:
		# The same frame time the logo and card tweens use, so all of them stay in step even when a
		# first frame is slow: the opening then skips ahead with them.
		_opening_left = maxf(_opening_left - delta, 0.0)
	elif _glide < 1.0:
		_glide = minf(_glide + delta / INTRO_TIME, 1.0)
	var scroll_was: float = _scroll
	if not _drag_moved:
		_scroll = lerpf(_scroll, float(_target), 1.0 - exp(-SLIDE_RATE * delta))
		if absf(_scroll - _target) < 0.001:
			_scroll = float(_target)
	_animate_life(delta)
	_layout_scene()
	_layout_cards()
	if _scroll != scroll_was:
		# Godot sends no mouse_entered or mouse_exited when a card slides under a resting pointer.
		_hover_under_pointer(false)


## The scene's small loops: clouds, the tamer and titan breathing, birds now and then.
func _animate_life(delta: float) -> void:
	var art: Rect2 = art_rect(size)
	var scale_by: float = art.size.y / 1080.0
	# In a zero-size frame (a window minimised) the clouds wait: their drift is a share of the width.
	if art.size.x > 0.0:
		for cloud: Node in _clouds.get_children():
			var piece: TextureRect = cloud as TextureRect
			var along: float = float(piece.get_meta("along")) + CLOUD_SPEED * float(piece.get_meta("speed")) * delta / art.size.x * scale_by
			piece.set_meta("along", wrapf(along, -0.35, 1.05))
	var breath: float = sin(_time * BREATH_SPEED)
	_heroes.scale = Vector2(1.0 - breath * BREATH * 0.5, 1.0 + breath * BREATH)
	_next_birds -= delta
	if _next_birds <= 0.0:
		fly_birds()
	if _birds_left > 0.0:
		_birds_left = maxf(_birds_left - delta, 0.0)
		var t: float = 1.0 - _birds_left / BIRDS_TIME
		_birds.position = art.position + art.size * Vector2(lerpf(-0.05, 1.05, t), 0.22 - 0.06 * t)
		_birds.scale = Vector2.ONE * scale_by
		for i: int in _birds.get_child_count():
			var bird: Node2D = _birds.get_child(i) as Node2D
			bird.scale.y = sin(_time * 9.0 + i * 1.7)
	_birds.visible = _birds_left > 0.0


## Sends a few birds across the sky now; the next flight comes later on its own.
func fly_birds() -> void:
	_birds_left = BIRDS_TIME
	_next_birds = BIRDS_TIME + randf_range(BIRDS_EVERY_MIN, BIRDS_EVERY_MAX)


## Places every layer of the painting: its spot in the picture, moved by the slow drift, the
## opening's rise and the intro's glide, each by its own depth (far layers move least).
func _layout_scene() -> void:
	var art: Rect2 = art_rect(size)
	var phase: float = _time * DRIFT_SPEED
	var drift := Vector2(sin(phase) * DRIFT.x, sin(phase * 1.6 + 1.0) * DRIFT.y)
	var lift: float = opening_lift()
	for layer: Control in _layers:
		var place: Rect2 = layer.get_meta("art_rect")
		if layer.has_meta("along"):
			place.position.x = float(layer.get_meta("along"))
		var depth: float = layer.get_meta("depth")
		var rise: float = layer.get_meta("lift")
		layer.position = art.position + place.position * art.size + drift * depth + Vector2(0.0, lift * rise)
		layer.size = place.size * art.size
		layer.pivot_offset = Vector2(layer.size.x / 2.0, layer.size.y)
	_sparkles.position = _heroes.size * Vector2(0.5, 0.45)
	_sparkles.scale = Vector2.ONE * art.size.y / 1080.0
	# The intro's glide and the open moment zoom on the tamer and titan, where they stand at rest.
	var heroes_at: Rect2 = _heroes.get_meta("art_rect")
	_scene.pivot_offset = art.position + heroes_at.get_center() * art.size
	var glide: float = 1.0 - pow(1.0 - _glide, 3.0)
	_scene.scale = Vector2.ONE * (1.0 + INTRO_ZOOM * (1.0 - glide) + OPEN_ZOOM * _push)


## How far the scene is still lowered by the opening (pixels at depth 1; 0 once it is over).
func opening_lift() -> float:
	if _opening_left <= 0.0:
		return 0.0
	var t: float = 1.0 - _opening_left / OPENING_TIME
	return OPENING_LIFT * (1.0 - t * t * (3.0 - 2.0 * t))


## How much bigger than at rest the scene is drawn now (the intro's glide, the open moment).
func scene_zoom() -> float:
	return _scene.scale.x


## Where the tamer and titan are on screen now.
func heroes_rect() -> Rect2:
	return _heroes.get_global_rect()


## Places the cards along the row from where it is now: the front one in the middle, the others
## beside it smaller and greyer, the ones going round the back faded out.
func _layout_cards() -> void:
	var count: int = _cards.size()
	var centre_x: float = size.x / 2.0
	var bottom: float = size.y - CARD_BOTTOM
	for i: int in count:
		var card: Button = _cards[i]
		var d: float = wrapf(float(i) - _scroll, -count / 2.0, count / 2.0)
		card.position = Vector2(centre_x + slot_offset(d) - CARD_SIZE.x / 2.0, bottom - CARD_SIZE.y + _rise[card])
		card.scale = Vector2.ONE * slot_scale(d) * _boost[card]
		card.z_index = 10 - int(roundf(absf(d) * 2.0))
		var shown: float = clampf((count / 2.0 - absf(d)) / 0.4, 0.0, 1.0)
		_faces[card].modulate.a = shown
		# A card going round the back, all but faded out, takes no taps.
		card.mouse_filter = Control.MOUSE_FILTER_STOP if shown > 0.2 else Control.MOUSE_FILTER_IGNORE
		var grey: float = slot_grey(d)
		if _hovered.get(card, false):
			grey *= 0.6
		_greys[card].set_shader_parameter("grey", grey)
		_name_labels[card].modulate = Color.WHITE.lerp(Color(0.86, 0.86, 0.9), grey)


## How grey a card is drawn now (0 full colour, 1 greyed).
func card_grey(card: Button) -> float:
	return float(_greys[card].get_shader_parameter("grey"))


## True while the intro is playing (a press skips it).
func is_intro_playing() -> bool:
	return _intro_playing


## True while the cards are still popping or fading in.
func is_animating_tiles() -> bool:
	return _cards_moving


## True while the row is still sliding to the chosen card.
func is_sliding() -> bool:
	return _drag_moved or not is_equal_approx(_scroll, float(_target))


## Where the row is now, in cards (the front card's number when it rests; fractions mid-slide,
## counted on round the ring).
func row_position() -> float:
	return _scroll


## The card in front (chosen).
func front_card() -> Button:
	return _cards[posmod(_target, _cards.size())]


## How far below its place a card still is (the intro's pop; 0 at rest).
func card_rise(card: Button) -> float:
	return _rise[card]


## Plays the intro from the start, after the opening when `with_opening`. The menu calls it the
## first time it opens (with the opening only the first time the game starts).
func play_intro(with_opening: bool = false) -> void:
	_intro_playing = true
	_lead = OPENING_TIME if with_opening else 0.0
	_opening_left = _lead
	# No card holds the highlight during the intro, so a button press there only skips it. Also
	# after this frame: _ready may have asked for the highlight before the intro began.
	get_viewport().gui_release_focus()
	get_viewport().gui_release_focus.call_deferred()
	_catcher.show()
	_glide = 0.0
	_show_way_out(false)
	_title.position = LOGO_REST - Vector2(0.0, LOGO_DROP)
	_title.modulate.a = 0.0
	_kill(_logo_tween)
	_kill(_shine_tween)
	_logo_tween = create_tween()
	if with_opening:
		# The logo arrives as the scene settles.
		_logo_tween.tween_interval(OPENING_TIME - LOGO_TIME * 0.6)
	_logo_tween.tween_property(_title, "modulate:a", 1.0, 0.25)
	_logo_tween.parallel().tween_property(_title, "position:y", LOGO_REST.y, LOGO_TIME) \
			.set_trans(Tween.TRANS_BOUNCE).set_ease(Tween.EASE_OUT)
	_logo_tween.tween_callback(_loop_shine.bind(true))
	_move_cards_in(true)
	_kill(_intro_tween)
	_intro_tween = create_tween()
	_intro_tween.tween_interval(_lead + INTRO_TIME)
	_intro_tween.tween_callback(skip_intro)


## True while the opening (the scene rising into view from the sky) is playing.
func is_opening_playing() -> bool:
	return _opening_left > 0.0


## Ends the intro now: logo, cards and scene jump to where they rest. Does nothing after it.
func skip_intro() -> void:
	if not _intro_playing:
		return
	_intro_playing = false
	_kill(_intro_tween)
	_kill(_logo_tween)
	_title.position = LOGO_REST
	_title.modulate.a = 1.0
	_snap_cards()
	_opening_left = 0.0
	_lead = 0.0
	_glide = 1.0
	if _pointers_down.is_empty():
		_catcher.hide()
	_loop_shine(false)
	_show_way_out(true)
	# At the end of the frame: Controls sees the press that skipped the intro after the menu does.
	_highlight_if_wanted.call_deferred()
	intro_finished.emit()


func _show_way_out(on: bool) -> void:
	if way_out != null:
		way_out.show_button(on)
	picker.show_button(on)


func _highlight_if_wanted() -> void:
	if not is_inside_tree() or _intro_playing or _asking():
		return
	if GameInput.of(self).wants_highlight() and get_viewport().gui_get_focus_owner() == null:
		front_card().grab_focus()


func _play_return() -> void:
	_catcher.hide()
	_loop_shine(false)
	# Hidden now, fading up once the new screen's first, slow frames are over and the router's circle opens (_process).
	_cards_moving = true
	for card: Button in _cards:
		card.modulate.a = 0.0
	_return_in = GameRouter.FIRST_FRAMES


## The cards pop up from below one after another (the intro), or fade up together (the return).
func _move_cards_in(intro: bool) -> void:
	if not intro and not _cards_moving:
		return  # a tap already stopped the return before it began
	_cards_moving = true
	_cards_left = _cards.size()
	for i: int in _cards.size():
		var card: Button = _cards[i]
		_kill(_card_tweens.get(card))
		card.modulate.a = 0.0
		var rise: float = CARD_RISE if intro else RETURN_RISE
		var time: float = CARD_POP_TIME if intro else RETURN_TIME
		_rise[card] = rise
		var tween: Tween = create_tween()
		if intro:
			# Front card first, then outwards.
			var order: int = _order_from_front(card)
			tween.tween_interval(_lead + CARD_DELAY + CARD_STAGGER * order)
		tween.tween_method(_set_rise.bind(card), rise, 0.0, time) \
				.set_trans(Tween.TRANS_BACK if intro else Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		tween.parallel().tween_property(card, "modulate:a", 1.0, time * 0.6)
		tween.tween_callback(_card_settled)
		_card_tweens[card] = tween


func _set_rise(value: float, card: Button) -> void:
	_rise[card] = value


func _card_settled() -> void:
	_cards_left -= 1
	if _cards_left <= 0:
		_cards_moving = false


## 0 for the front card, 1 for the two beside it, 2 for the outer two.
func _order_from_front(card: Button) -> int:
	var count: int = _cards.size()
	return int(absf(wrapf(float(_cards.find(card)) - float(_target), -count / 2.0, count / 2.0)))


## Stops the cards' moves without jumping their fade: each goes to its place.
func _stop_card_moves() -> void:
	_cards_moving = false
	for card: Button in _cards:
		_kill(_card_tweens.get(card))
		_rise[card] = 0.0
	_card_tweens.clear()


## Every card to its place, fully shown.
func _snap_cards() -> void:
	_stop_card_moves()
	for card: Button in _cards:
		card.modulate.a = 1.0


## Sweeps the light band across the logo every few seconds (first one now when `now`).
func _loop_shine(now: bool) -> void:
	_kill(_shine_tween)
	_shine_tween = create_tween().set_loops()
	if not now:
		_shine_tween.tween_interval(SHINE_EVERY)
	# The logo's width is read during each sweep: it may not be laid out yet when this is built.
	_shine_tween.tween_method(_place_shine, 0.0, 1.0, SHINE_TIME) \
			.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	if now:
		_shine_tween.tween_interval(SHINE_EVERY)


func _place_shine(progress: float) -> void:
	_shine.position.x = lerpf(-SHINE_WIDTH, _title.size.x + SHINE_WIDTH, progress)


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_MOUSE_EXIT:
		_mouse_at = Vector2(-1.0, -1.0)  # off the window: no card is under it
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_mouse_at = Vector2(-1.0, -1.0)
		# The release of the press that skipped the intro may never come back to this window.
		_swallow_id = ""
		_pointers_down.clear()
		_end_drag()
		if not _intro_playing:
			_catcher.hide()


func _input(event: InputEvent) -> void:
	if (event is InputEventMouseMotion or event is InputEventMouseButton) and event.device != InputEvent.DEVICE_ID_EMULATION:
		_mouse_at = (event as InputEventMouse).position
		_mouse_moved = event is InputEventMouseMotion
	elif event is InputEventKey or event is InputEventJoypadButton or event is InputEventJoypadMotion \
			or event is InputEventScreenTouch:
		_mouse_moved = false
	var pointer: bool = event is InputEventScreenTouch or (event is InputEventMouseButton and not _is_wheel(event))
	if pointer:
		_track_pointer(event)
		if _pointers_down.is_empty() and not _intro_playing and _catcher.visible:
			# Hidden once the last finger or button is up and this release has landed on it too, so
			# no card below ever gets half a tap.
			_catcher.hide.call_deferred()
	var id: String = _press_id(event, pointer)
	if not _swallow_id.is_empty() and id == _swallow_id and not event.is_pressed() \
			and (not pointer or _pointers_down.is_empty()):
		# After this release has reached the cards (they act on it), presses count again.
		set_deferred("_swallow_id", "")
	if _intro_playing:
		_skip_on_press(event, id)
		return
	if not _swallow_id.is_empty() or GameRouter.of(self).is_busy() or _opening_card != null or _asking():
		if event is InputEventJoypadMotion and _is_side_stick(event):
			# Still follow where the stick is, so a push after it came back to rest here turns the row.
			_stick_dir = _stick_direction(event)
		if pointer and not event.is_pressed() and _drag_active:
			# The release that ends a swipe must never be lost, or the row stays held. Cleared after
			# this frame, like any swipe's end, so the card under the finger does not take it as a tap.
			_drag_active = false
			_end_drag.call_deferred()
		return
	_steer(event)


## True while the question whether to close the game, or who is playing, is up: the cards wait.
func _asking() -> bool:
	return (way_out != null and way_out.is_asking()) or (picker != null and picker.is_asking())


## During the intro: any press skips it, and is remembered so its release does nothing either.
func _skip_on_press(event: InputEvent, id: String) -> void:
	if not event.is_pressed() or event.is_echo():
		return
	var stick: bool = event is InputEventJoypadMotion \
			and absf((event as InputEventJoypadMotion).axis_value) > GameInput.STICK_DEADZONE
	if not id.is_empty() or stick:
		_swallow_id = id
		if stick and _is_side_stick(event):
			_stick_dir = _stick_direction(event)
		skip_intro()


## Turns the row by keys, controller, wheel, swipe or drag.
func _steer(event: InputEvent) -> void:
	if event is InputEventJoypadMotion:
		if not _is_side_stick(event):
			return
		var dir: int = _stick_direction(event)
		if dir != 0 and dir != _stick_dir and not _come_down() and _highlight_shown():
			move_choice(dir)
		_stick_dir = dir
		return
	if event is InputEventKey or event is InputEventJoypadButton:
		for action: StringName in [&"ui_left", &"ui_right"]:
			if event.is_action_pressed(action, true, true):
				# The first press after touch or mouse only shows the highlight (Controls gives it).
				if not _come_down() and _highlight_shown():
					move_choice(-1 if action == &"ui_left" else 1)
				get_viewport().set_input_as_handled()
		return
	if event is InputEventMouseButton and _is_wheel(event) and event.is_pressed():
		# One scroll turns one card: a touchpad sends a burst of events, each one close to the last.
		# A scroll the other way on the same axis turns at once; a long scroll (a touchpad's glide, a
		# fast-spun wheel) keeps turning, one card every WHEEL_REPEAT. While a scroll lasts, only its
		# first axis counts, so a diagonal swipe (up/down and left/right mixed) never flips back and
		# forth. The price: two wheel clicks closer than WHEEL_GAP turn one card (Godot does not tell
		# a wheel's click from a touchpad's step on every system).
		var now: int = Time.get_ticks_msec()
		var button: MouseButton = (event as InputEventMouseButton).button_index
		var dir: int = -1 if button in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_LEFT] else 1
		var vertical: bool = button in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN]
		var new_scroll: bool = now - _last_wheel_ms > int(WHEEL_GAP * 1000.0)
		_last_wheel_ms = now
		if new_scroll:
			_wheel_vertical = vertical
		elif vertical != _wheel_vertical:
			get_viewport().set_input_as_handled()
			return  # the other axis of a diagonal swipe
		if new_scroll or dir != _wheel_dir or now - _last_wheel_turn_ms > int(WHEEL_REPEAT * 1000.0):
			_wheel_dir = dir
			_last_wheel_turn_ms = now
			move_choice(dir)
		get_viewport().set_input_as_handled()
		return
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return  # a copy of a finger or mouse event: the original moves the row
	if event is InputEventScreenTouch or event is InputEventMouseButton:
		if (event is InputEventMouseButton) and (event as InputEventMouseButton).button_index != MOUSE_BUTTON_LEFT:
			return
		if event.is_pressed():
			_begin_drag((event as InputEventMouse).position if event is InputEventMouse else (event as InputEventScreenTouch).position)
		else:
			_release_drag()
	elif event is InputEventScreenDrag or (event is InputEventMouseMotion and ((event as InputEventMouseMotion).button_mask & MOUSE_BUTTON_MASK_LEFT)):
		var at: Vector2 = (event as InputEventScreenDrag).position if event is InputEventScreenDrag else (event as InputEventMouseMotion).position
		_follow_drag(at)


## True for a stick moving along ui_left and ui_right (at rest too), not up and down.
func _is_side_stick(event: InputEvent) -> bool:
	return event.is_action(&"ui_left") or event.is_action(&"ui_right")


## Which way along ui_left and ui_right the stick points (-1, 0, 1).
func _stick_direction(event: InputEvent) -> int:
	var along: float = event.get_action_strength(&"ui_right") - event.get_action_strength(&"ui_left")
	if absf(along) <= GameInput.STICK_DEADZONE:
		return 0
	return 1 if along > 0.0 else -1


## Left or right on the buttons at the top right only brings the highlight back down to the cards.
func _come_down() -> bool:
	if not picker.button.has_focus() and (way_out == null or not way_out.button.has_focus()):
		return false
	front_card().grab_focus()
	return true


func _highlight_shown() -> bool:
	return get_viewport().gui_get_focus_owner() != null


## Turns the row `steps` cards (positive: the next cards come to the front from the right).
func move_choice(steps: int) -> void:
	if steps == 0:
		return
	_target += steps
	_after_choice_changed()


## Brings card `index` to the front, the short way round.
func choose(index: int) -> void:
	var count: int = _cards.size()
	var step: int = int(wrapf(float(index - posmod(_target, count)), -count / 2.0, count / 2.0))
	move_choice(step)


func _after_choice_changed() -> void:
	var had_focus: bool = _highlight_shown()
	_mark_front()
	if had_focus or GameInput.of(self).wants_highlight():
		front_card().grab_focus()
	_blip()


## Only the front card can hold the highlight (the controller ring is always on it).
func _mark_front() -> void:
	var front: Button = front_card()
	for card: Button in _cards:
		card.focus_mode = Control.FOCUS_ALL if card == front else Control.FOCUS_NONE
	picker.stand_over(front, way_out.button if way_out != null else null)


## The row only takes a swipe that starts on it (low on the screen), not on the sky.
func _begin_drag(at: Vector2) -> void:
	if _drag_active:
		return  # a second finger: the first one steers
	if at.y < size.y - CARD_BOTTOM - CARD_SIZE.y * 1.2:
		return
	_drag_active = true
	_drag_moved = false
	_drag_from = at
	_drag_scroll = _scroll


func _follow_drag(at: Vector2) -> void:
	if not _drag_active:
		return
	var dx: float = at.x - _drag_from.x
	if not _drag_moved and absf(dx) < SWIPE_START:
		return
	if not _drag_moved:
		_drag_moved = true
		# A card held down under the press is no longer pressed: the press is a swipe now.
		for card: Button in _cards:
			if _held.get(card, false):
				_refresh(card)
	# The row follows the finger: one card's step of movement turns it one card. The front card stays
	# under the finger; the smaller cards further out move less (the row's perspective), by design.
	_scroll = _drag_scroll - dx / slot_offset(1.0)


## The finger or button is let go: the row settles on the nearest card. A quick short swipe still
## turns it one card. The press under the swipe does not act as a tap (cleared after this frame,
## once the card under the finger has seen the release).
func _release_drag() -> void:
	if not _drag_active:
		return
	_drag_active = false
	if not _drag_moved:
		return
	var nearest: int = roundi(_scroll)
	var turned: float = _scroll - _drag_scroll
	if nearest == roundi(_drag_scroll) and absf(turned) > 0.05:
		nearest += 1 if turned > 0.0 else -1
	if nearest != _target:
		_target = nearest
		_after_choice_changed()
	_end_drag.call_deferred()


func _end_drag() -> void:
	_drag_active = false
	_drag_moved = false


## Names the key, controller button or pointer an event belongs to, so the press that skipped the
## intro is matched with its own release ("" for anything else). All pointers count as one.
func _press_id(event: InputEvent, pointer: bool) -> String:
	if pointer:
		return "pointer"
	if event is InputEventKey:
		return "key %d" % (event as InputEventKey).physical_keycode
	if event is InputEventJoypadButton:
		return "pad %d" % (event as InputEventJoypadButton).button_index
	return ""


func _is_wheel(event: InputEvent) -> bool:
	return (event as InputEventMouseButton).button_index in [MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN, MOUSE_BUTTON_WHEEL_LEFT, MOUSE_BUTTON_WHEEL_RIGHT]


## Keeps count of the fingers and mouse buttons down. The copy mouse event a finger makes counts
## too: it comes before the finger's own event, and it is let go with it.
func _track_pointer(event: InputEvent) -> void:
	var id: int = (event as InputEventScreenTouch).index if event is InputEventScreenTouch \
			else 1000 + (event as InputEventMouseButton).button_index
	if event.is_pressed():
		_pointers_down[id] = true
	else:
		_pointers_down.erase(id)


## The five cards, in menu order (Story Mode first).
func tiles() -> Array[Button]:
	return _cards.duplicate()


## False while a press must do nothing: during the intro (and the press that skipped it), a swipe or a switch.
func _takes_presses() -> bool:
	return not (GameRouter.of(self).is_busy() or _intro_playing or not _swallow_id.is_empty() or _drag_moved)


func _on_card_pressed(card: Button) -> void:
	var router: GameRouter = GameRouter.of(self)
	if not _takes_presses():
		return
	if card != front_card():
		# A grey card comes to the front; a second tap opens it.
		choose(_cards.find(card))
		return
	_play_press_sound()
	_play_open(card)
	router.go(str(card.get_meta("section")))


## Another player's new game goes straight to Story Mode, which asks the name and plays the film.
func _open_new_game() -> void:
	choose(0)
	_play_press_sound()
	_play_open(front_card())
	GameRouter.of(self).go(str(front_card().get_meta("section")))


func _blip() -> void:
	blips += 1
	_hover_sound.play()


## The menu is gone 0.18 s after the press, too soon for the tone: a copy plays from the root and
## frees itself when done.
func _play_press_sound() -> void:
	var player: AudioStreamPlayer = _press_sound.duplicate() as AudioStreamPlayer
	player.name = PRESS_SOUND_COPY
	get_tree().root.add_child(player)
	player.play()
	get_tree().create_timer(player.stream.get_length() + 0.2).timeout.connect(player.queue_free)


## The opening moment, while the router fades out: the card swells and brightens, the others and
## the logo fade, the scene leans in. If no new screen came (the switch failed), it all comes back.
func _play_open(card: Button) -> void:
	# A tap during the return fade-up: stop it where it is, or it would bring the other cards
	# back; the fades below go on from there.
	_stop_card_moves()
	_opening_card = card
	_refresh(card)
	_kill(_open_tween)
	_open_tween = create_tween().set_parallel()
	_open_tween.tween_property(self, "_push", 1.0, OPEN_TIME)
	_open_tween.tween_property(card, "modulate", Color(1.25, 1.25, 1.25), OPEN_TIME)
	for other: Button in _cards:
		if other != card:
			_open_tween.tween_property(other, "modulate:a", 0.0, OPEN_TIME)
	_open_tween.tween_property(_title, "modulate:a", 0.0, OPEN_TIME)
	_show_way_out(false)
	var router: GameRouter = GameRouter.of(self)
	_open_tween.chain().tween_interval(router.fade_time * 2.0 + 0.5)
	_open_tween.chain().tween_callback(_undo_open)


func _undo_open() -> void:
	if not is_inside_tree():
		return  # a late look: the menu has already been left
	var router: GameRouter = GameRouter.of(self)
	if router.is_busy():
		# Still switching (a slow screen): look again shortly.
		get_tree().create_timer(UNDO_RECHECK).timeout.connect(_undo_open)
		return
	if router.current != GameRouter.MENU:
		return
	var card: Button = _opening_card
	_opening_card = null
	if card != null:
		_refresh(card)
	# Ease everything back (scene, logo, cards) rather than jump.
	_kill(_open_tween)
	_open_tween = create_tween().set_parallel()
	_open_tween.tween_property(self, "_push", 0.0, OPEN_TIME * 2.0)
	_open_tween.tween_property(_title, "modulate:a", 1.0, OPEN_TIME * 2.0)
	_show_way_out(true)
	for each: Button in _cards:
		_open_tween.tween_property(each, "modulate", Color.WHITE, OPEN_TIME * 2.0)


func _on_focus(card: Button, _has: bool) -> void:
	_refresh(card)


## Off the mouse (keys, controller, touch): the card under the resting pointer is no longer pointed
## at. Back on the mouse: the card it rests on is pointed at again (Godot sends no new mouse_entered
## while the pointer stays inside it). On keys or a controller: the front card gets the highlight.
func _on_kind_changed(kind: String) -> void:
	if kind == GameInput.MOUSE:
		# Read at the end of the frame, once this menu has seen the mouse event behind the change too.
		_hover_under_pointer_now.call_deferred()
		return
	for card: Button in _hovered.keys():
		if _hovered[card]:
			_hovered[card] = false
			_refresh(card)
	if GameInput.of(self).wants_highlight():
		_highlight_if_wanted.call_deferred()


func _hover_under_pointer_now() -> void:
	_hover_under_pointer(_mouse_moved)


## Marks the card the mouse rests on as pointed at, and no other: the front-most one that takes
## taps (a card all but faded out behind the row is never pointed at). `blip`: also play the hover
## sound (only when the mouse itself moved onto it; not when the intro ends under it, a click hands
## back to the mouse, or the row slides a card under the resting mouse).
func _hover_under_pointer(blip: bool) -> void:
	if not is_inside_tree() or _asking() or GameInput.of(self).last_kind != GameInput.MOUSE:
		return
	if _catcher.visible:
		return  # the intro's catcher is over the cards; asked again when it goes
	var top: Button = null
	for card: Button in _cards:
		if card.mouse_filter == Control.MOUSE_FILTER_STOP and card.get_global_rect().has_point(_mouse_at) \
				and (top == null or card.z_index > top.z_index):
			top = card
	for card: Button in _cards:
		var now: bool = card == top
		if now == _hovered.get(card, false):
			continue
		if now and blip:
			_blip()
		_hovered[card] = now
		_refresh(card)


func _on_hover(card: Button, inside: bool) -> void:
	# Godot sends this before Controls sees the event that caused it: decide at the end of the frame.
	_hover_settled.call_deferred(card, inside)


func _hover_settled(card: Button, inside: bool) -> void:
	if not is_inside_tree():
		return  # the player left the menu in the meantime
	# A finger also makes a copy mouse event: only a real mouse grows the card it points at.
	if inside and GameInput.of(self).last_kind != GameInput.MOUSE:
		return
	if inside:
		_hover_under_pointer(true)  # only the front-most card under the pointer
		return
	if _hovered.get(card, false):
		_hovered[card] = false
		_refresh(card)


func _on_hold(card: Button, down: bool) -> void:
	_held[card] = down
	_refresh(card)


## The size a card should be on top of its place in the row: opening, held down, highlighted or
## pointed at, or plain.
func target_scale(card: Button) -> float:
	if card == _opening_card:
		return OPEN_SCALE
	if _held.get(card, false) and not _drag_moved:
		return PRESS_SCALE
	if card.has_focus():
		return FOCUS_SCALE
	if _hovered.get(card, false):
		return HOVER_SCALE
	return 1.0


## The size a card has on top of its place in the row now.
func card_boost(card: Button) -> float:
	return _boost[card]


func _refresh(card: Button) -> void:
	_kill(_boost_tweens.get(card))
	var tween: Tween = create_tween()
	tween.tween_method(_set_boost.bind(card), _boost[card], target_scale(card), SCALE_TIME) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_boost_tweens[card] = tween


func _set_boost(value: float, card: Button) -> void:
	_boost[card] = value


func _kill(tween: Variant) -> void:
	if tween is Tween and (tween as Tween).is_valid():
		(tween as Tween).kill()
