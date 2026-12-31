class_name PackScreen
extends SectionScreen
## The Rip a Pack screen, Benny's Card Shop: Benny stands behind his counter and a sealed pack waits; the player tears it open by swiping or dragging across
## it, or by holding A (Enter on a keyboard). A pack costs GameItems.PACK_PRICE coins: the cards are
## pulled, paid for and SAVED in one write at that moment, before any animation (PackOpening.buy).
## Too few coins: the pack stays shut and the hint says kindly how to earn some (Stage.SHORT). Then the build-up (bigger for a rarer best card, PackShow), the
## burst, and the slow peel: the five cards lie in a pile under a card back, and the top card slides
## away (dragged by finger or mouse, or by a tap or button press) to uncover the next, the best last.
## "Check the sides" shows the pile edge-on. A tap or a button press skips the build-up.

enum Stage { READY, CHARGE, REVEAL, DONE, EMPTY, SHORT }

## A swipe or drag this share of the pack's width rips it.
const SWIPE_SHARE: float = 0.6
## Holding A this long rips it.
const HOLD_SECONDS: float = 0.9
## Let go early, and the tear closes again at this many packs-widths a second.
const TEAR_HEAL_SPEED: float = 1.6
## A press that moves less than this is a tap, not a swipe.
const TAP_SLOP: float = 24.0
## The card on show, the cards in the end row, and the space between those.
const SHOW_SCALE: float = 1.04
const ROW_SCALE: float = 0.54
## The last card is the best one: it stands larger in the row, in its own light.
const BEST_SCALE: float = 0.61
const ROW_GAP: float = 19.0
## A dragged card let go this far (as a share of its width) goes; less, and it springs back.
const PEEL_SHARE: float = 0.35
const SLIDE_SECONDS: float = 0.45
## A tap or press this soon after a card shows is ignored, so a quick hand does not skip it.
const SETTLE_SECONDS: float = 0.35
## How dark the shop is behind the cards while they are uncovered, and behind the end row.
const SHOW_DIM: float = 0.62
const ROW_DIM: float = 0.62
## What Benny says in his bubble.
const GREETINGS: Dictionary[String, String] = {
	"ready": "Welcome in! Rip it open!",
	"opening": "Here we go!",
	"reveal": "Take it slow...",
	"wow": "WOW! Lucky you!",
	"empty": "Come back soon!",
	"short": "Win fights in Story Mode to earn coins!",
}
## Where Benny stands (left, top, right, bottom from the screen's middle and top): behind the pack and
## the card, or beside his till while the five cards are out.
const BENNY_STANDS: Rect2 = Rect2(-572.0, 478.0, 215.0, 520.0)
const BENNY_ASIDE: Rect2 = Rect2(-888.0, 478.0, 215.0, 520.0)
const EMPTY_TEXT: String = "No packs right now. Come back soon!"
## The hint when the coins do not cover a pack: its price and the player's coins.
## (Benny's bubble says how to earn more: GREETINGS "short".)
const SHORT_TEXT: String = "A pack costs %d coins. You have %d."
## The coins corner: the player's coins and a pack's price.
const PURSE_TEXT: String = "Coins %d\nA pack costs %d"
## The same corner with several packs picked: what they cost together.
const PURSE_TEXT_MANY: String = "Coins %d\n%d packs cost %d"
const PURSE_COIN: int = 66
## How many packs one rip can open. The player picks beside the pack; a choice costing more coins than
## they have is greyed out.
const COUNTS: Array[int] = [1, 3, 5, 10]
## The words on a choice, and the end panel's heading after one pack and after several.
const COUNT_TEXT: String = "%d packs"
const COUNT_TEXT_ONE: String = "1 pack"
const DONE_TEXT: String = "You got %d titans!"
const DONE_TEXT_MANY: String = "You got %d titans!\nHere are the best %d."
## What the warning says when the cards could not be saved, by the save's result.
const SAVE_WARNINGS: Dictionary[Error, String] = {
	ERR_UNAVAILABLE: "This save is from a newer version of the game, so the pack was not opened. Your coins are safe.",
	ERR_FILE_ALREADY_IN_USE: "Another copy of the game is using your save, so the pack was not opened. Your coins are safe.",
}
const SAVE_WARNING_OTHER: String = "The pack could not be saved, so it was not opened. Your coins are safe. Ask a grown-up to check this device has space."

## The hint by what the player uses; "any" names both ways, for the ROG before its first touch or press.
## {pick} is the controller's button that picks now. In "next" and "last" %s is the card just uncovered ("Gold Obsidraan"); "sides" stands under the edges.
const HINTS: Dictionary[String, Dictionary] = {
	"ready": {"touch": "Swipe across the pack to rip it!", "mouse": "Drag across the pack to rip it!",
			"controller": "Hold {pick} to rip the pack!", "keyboard": "Hold Enter to rip the pack!",
			"any": "Swipe the pack or hold {pick} to rip it!"},
	"peel": {"touch": "Slide the top card away, slowly!", "mouse": "Drag the top card away, slowly!",
			"controller": "Press {pick} to slide the top card away!", "keyboard": "Press Enter to slide the top card away!",
			"any": "Slide the top card away, or press {pick}!"},
	"next": {"touch": "%s! Tap for the next card.", "mouse": "%s! Click for the next card.",
			"controller": "%s! Press {pick} for the next card.", "keyboard": "%s! Press Enter for the next card.",
			"any": "%s! Tap or press {pick} for the next card."},
	"last": {"touch": "%s! Tap to see all five.", "mouse": "%s! Click to see all five.",
			"controller": "%s! Press {pick} to see all five.", "keyboard": "%s! Press Enter to see all five.",
			"any": "%s! Tap or press {pick} to see all five."},
	"sides": {"touch": "The top card is first. Tap to go back.", "mouse": "The top card is first. Click to go back.",
			"controller": "The top card is first. Press {pick} to go back.", "keyboard": "The top card is first. Press Enter to go back.",
			"any": "The top card is first. Tap or press {pick} to go back."},
}
const KEEP_HOLDING: String = "Keep holding!"
## "Keep holding!" stays at least this long, then (once the tear has closed) the usual hint returns.
const KEEP_HOLDING_SECONDS: float = 1.5
## The pointer index a mouse drag uses (fingers use their touch index, 0 and up).
const MOUSE_INDEX: int = -1

## Pulls a pack (5 titan ids). Tests and screenshots swap it for a fixed pull.
var draw_pack: Callable = func() -> PackedStringArray:
	return PackRules.open(_pool, func() -> float: return randf())
## Rolls the five cards' versions, plainest first. Tests and screenshots swap it too.
var draw_prints: Callable = func() -> PackedStringArray:
	return PackPrints.roll(func() -> float: return randf())
var stage: Stage = Stage.READY
## How many packs the next rip opens (one of COUNTS).
var count: int = 1
## The last pack pulled, in reveal order (rarest last).
var pulled: PackedStringArray = []
## The version of each of those cards, plainest first.
var versions: PackedStringArray = []
## What the last save of a pack returned (OK when the cards are safe on disk).
var save_result: Error = OK
## The coins corner (made here, top right).
var purse: Label

var _pool: Dictionary[String, PackedStringArray] = {}
var _time: float = 0.0
var _dragging: bool = false
var _drag_start: Vector2 = Vector2.ZERO
var _drag_moved: float = 0.0
var _keep_holding_until: float = 0.0
## Which finger (or MOUSE_INDEX) is tearing; other fingers are ignored meanwhile.
var _drag_index: int = MOUSE_INDEX
var _holding: bool = false
var _build_up: PackShow.BuildUp
var _charge_time: float = 0.0
var _show: Tween
## The cards flying from the pack to the pile.
var _deal_tween: Tween
## The wiggle after a tap on the sealed pack.
var _nudge_tween: Tween
## The top card sliding away, or springing back.
var _slide_tween: Tween
## The rays, banner and shake of the card just uncovered.
var _flourish_tween: Tween
## The five cards, in the order they are uncovered, and the card back lying on the first.
var _cards: Array[CardView] = []
var _cover: CardView = null
var _fade_tween: Tween
## Which of them are titans the player did not have before this pack.
var _new: Array[bool] = []
## How many cards have been uncovered.
var _seen: int = 0
var _seen_at: float = 0.0
var _sliding: bool = false
## A finger or the mouse is down on the pile, and whether it holds the top card.
var _pressed: bool = false
var _peeling: bool = false

@onready var tap_area: Control = $TapArea
@onready var pack_view: PackView = $Stage/PackArt
@onready var card_layer: Control = $Stage/Cards
@onready var pile: PileEdges = $Stage/Pile
@onready var peek_button: Button = $PeekButton
@onready var skip_button: Button = $SkipButton
@onready var count_box: Control = $CountBox
@onready var sides: PileSides = $Sides
@onready var new_tag: Label = $NewTag
@onready var keeper: ShopKeeper = $Keeper
@onready var room: ShopRoom = $Room
@onready var counter: ShopCounter = $Counter
@onready var bubble: Label = $Bubble
@onready var shop_sign: Label = $ShopSign
@onready var back_fx: FxLayer = $BackFx
@onready var front_fx: FxLayer = $FrontFx
@onready var hint: Label = $Hint
@onready var banner: Label = $Banner
@onready var title: Label = $Title
@onready var warning: Label = $Warning
@onready var done_box: Control = $DoneBox
@onready var again_button: Button = $DoneBox/Buttons/AgainButton
@onready var dex_button: Button = $DoneBox/Buttons/DexButton
@onready var binder_button: Button = $DoneBox/Buttons/BinderButton
## The card binder over the shop while it is open (null when it is not).
var binder: BinderOverlay
## The end row's cards on their way to their places.
var _row_moves: Array[Tween] = []


func _ready() -> void:
	super()
	# The paper buttons and words of the pause menu, where the binder also opens.
	theme = MenuLook.theme()
	_pool = PackRules.pool_from(GameTitans.of(self).all())
	tap_area.gui_input.connect(_on_tap_area_input)
	again_button.pressed.connect(_on_again_pressed)
	dex_button.pressed.connect(_on_dex_pressed)
	binder_button.pressed.connect(open_binder)
	peek_button.pressed.connect(open_sides)
	skip_button.pressed.connect(show_all)
	for n: int in COUNTS:
		count_button(n).pressed.connect(set_count.bind(n))
	sides.dismissed.connect(close_sides)
	resized.connect(_on_resized)
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	GameInput.of(self).buttons_changed.connect(_on_kind_changed.bind(""))
	_make_purse()
	# A controller player's A goes to the pack, not to Back (d-pad up reaches Back).
	ScreenKit.highlight_when_wanted(tap_area)
	_to_ready()


func _process(delta: float) -> void:
	_time += delta
	match stage:
		Stage.READY:
			# It floats while untouched, and holds still once the player starts tearing.
			pack_view.bob = sin(_time * 2.2) * 8.0 if pack_view.tear <= 0.0 else 0.0
			if _fading():
				return
			if _holding and not Input.is_action_pressed("ui_accept"):
				# The release went elsewhere (the highlight moved, the window lost focus): stop holding.
				_holding = false
			if _holding:
				pack_view.tear += delta / HOLD_SECONDS
				if pack_view.tear >= 1.0:
					_rip()
			elif not _dragging and pack_view.tear > 0.0:
				pack_view.tear -= delta * TEAR_HEAL_SPEED
			if hint.text == KEEP_HOLDING and not _holding and pack_view.tear <= 0.0 and _time >= _keep_holding_until:
				_update_hint()
		Stage.CHARGE:
			_charge_time += delta
			var t: float = clampf(_charge_time / _build_up.seconds, 0.0, 1.0)
			pack_view.shake_offset = _jitter(_build_up.shake * t)


## True while the router changes screens. This screen still runs in that fade, but the pack tears no
## further: it would be paid for and opened where nobody sees it.
func _fading() -> bool:
	return GameRouter.of(self).is_busy()


func _jitter(amount: float) -> Vector2:
	return Vector2(randf_range(-amount, amount), randf_range(-amount, amount))


## A controller's A with nothing highlighted lands here (with the pack highlighted it comes through
## the tap area).
func _unhandled_input(event: InputEvent) -> void:
	if sides.visible and event.is_action_pressed("ui_cancel"):
		# Back closes the sides first, not the screen.
		close_sides()
		get_viewport().set_input_as_handled()
		return
	if event.is_action("ui_accept") and not event.is_echo():
		_on_accept(event.is_pressed())
		get_viewport().set_input_as_handled()


func _on_tap_area_input(event: InputEvent) -> void:
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		# A touch made from a mouse click (or the reverse) is a copy: the real event already came.
		return
	if event.is_action("ui_accept") and not event.is_echo():
		_on_accept(event.is_pressed())
		tap_area.accept_event()
		return
	var at: Vector2 = tap_area.get_global_transform() * _pointer_position(event)
	var index: int = _pointer_index(event)
	if event is InputEventScreenTouch or event is InputEventMouseButton:
		if event is InputEventMouseButton and (event as InputEventMouseButton).button_index != MOUSE_BUTTON_LEFT:
			return
		if event.is_pressed():
			_on_pointer_down(at, index)
		else:
			_on_pointer_up(at, index, event.is_canceled())
	elif event is InputEventScreenDrag:
		_on_pointer_move(at, index)
	elif event is InputEventMouseMotion:
		var held: bool = (event as InputEventMouseMotion).button_mask & MOUSE_BUTTON_MASK_LEFT
		if _dragging or _pressed:
			if _drag_index != MOUSE_INDEX:
				return
			if held:
				_on_pointer_move(at, index)
			else:
				# The button came up where this screen did not see it: the drag is over.
				_on_pointer_up(at, index, true)
		elif stage == Stage.REVEAL:
			_shine_at(at)
		elif stage == Stage.READY:
			_lean_pack(at)


func _pointer_index(event: InputEvent) -> int:
	if event is InputEventScreenTouch:
		return (event as InputEventScreenTouch).index
	if event is InputEventScreenDrag:
		return (event as InputEventScreenDrag).index
	return MOUSE_INDEX


func _pointer_position(event: InputEvent) -> Vector2:
	if event is InputEventScreenTouch:
		return (event as InputEventScreenTouch).position
	if event is InputEventScreenDrag:
		return (event as InputEventScreenDrag).position
	if event is InputEventMouse:
		return (event as InputEventMouse).position
	return Vector2.ZERO


func _on_accept(pressed: bool) -> void:
	match stage:
		Stage.READY:
			if pressed:
				_holding = true
				# A hold has no direction: the tear runs from the left.
				pack_view.tear_from_right = false
			elif _holding:
				_holding = false
				hint.text = KEEP_HOLDING
				_keep_holding_until = _time + KEEP_HOLDING_SECONDS
		Stage.CHARGE:
			if pressed:
				skip_build_up()
		Stage.REVEAL:
			if pressed:
				if sides.visible:
					close_sides()
				else:
					advance()
		Stage.DONE:
			# The highlight goes to "Rip another!" (it wins over any other highlight given this frame);
			# with it there, the next press opens a new pack.
			if pressed and get_viewport().gui_get_focus_owner() != again_button:
				ScreenKit.focus_soon(again_button)


func _on_pointer_down(at: Vector2, index: int) -> void:
	match stage:
		Stage.READY:
			if not _dragging and pack_view.get_global_rect().grow(60.0).has_point(at):
				_dragging = true
				_drag_index = index
				_drag_start = at
				_drag_moved = 0.0
		Stage.CHARGE:
			skip_build_up()
		Stage.REVEAL:
			# The same finger (or the mouse) down again means its release was lost: start over.
			if sides.visible or (_pressed and index != _drag_index):
				return
			_pressed = true
			_drag_index = index
			_drag_start = at
			_drag_moved = 0.0
			_land_deal()
			_peeling = not _sliding and _seen < _cards.size()
			if _peeling:
				_stop_slide()


func _on_pointer_move(at: Vector2, index: int) -> void:
	if index != _drag_index:
		return
	if stage == Stage.READY and _dragging:
		if _fading():
			return
		var dx: float = at.x - _drag_start.x
		_drag_moved = maxf(_drag_moved, _drag_start.distance_to(at))
		if pack_view.tear <= 0.0 or absf(dx) > 4.0:
			pack_view.tear_from_right = dx < 0.0
		pack_view.tear = absf(dx) / (pack_view.size.x * SWIPE_SHARE)
		_lean_pack(at)
		if pack_view.tear >= 1.0:
			_dragging = false
			_rip()
	elif stage == Stage.REVEAL and _pressed:
		_drag_moved = maxf(_drag_moved, _drag_start.distance_to(at))
		_shine_at(at)
		if not _peeling:
			return
		# The top card follows the finger, and the glow of the card under it grows.
		var card: CardView = top_card()
		var moved: Vector2 = at - _drag_start
		var width: float = CardView.DESIGN.x * SHOW_SCALE
		card.position = _spot_centre() - CardView.DESIGN / 2.0 + moved
		card.rotation = deg_to_rad(moved.x / width * 14.0)
		back_fx.aura = maxf(0.12 if _seen == 0 else 0.6, minf(moved.length() / width, 1.0) * 0.9)
		if _drag_moved >= TAP_SLOP:
			new_tag.visible = false
			_show_aura_of(_seen)


## `canceled`: the release was lost or taken back, so it is neither a tap nor a throw.
func _on_pointer_up(at: Vector2, index: int, canceled: bool = false) -> void:
	if index != _drag_index:
		return
	if stage == Stage.READY and _dragging:
		_dragging = false
		if _drag_moved < TAP_SLOP and not canceled:
			_nudge()
		if index != MOUSE_INDEX:
			pack_view.light = Vector2.ZERO  # A lifted finger is nowhere; the mouse still points.
		return
	_dragging = false
	if stage != Stage.REVEAL or not _pressed:
		return
	var peeled: bool = _peeling
	if index != MOUSE_INDEX:
		top_card().light = Vector2.ZERO  # A lifted finger is nowhere; the mouse still points.
	_pressed = false
	_peeling = false
	var moved: Vector2 = at - _drag_start
	if peeled and not canceled and moved.length() > CardView.DESIGN.x * SHOW_SCALE * PEEL_SHARE:
		_slide(moved)
		return
	if peeled:
		_spring_back()
	if not canceled and _drag_moved < TAP_SLOP:
		advance()


## A tap on the sealed pack: it wiggles and the hint says how to open it.
func _nudge() -> void:
	_stop_nudge()
	_nudge_tween = create_tween()
	for x: float in [14.0, -12.0, 8.0, 0.0]:
		_nudge_tween.tween_property(pack_view, "shake_offset", Vector2(x, 0.0), 0.06)
	_update_hint()


func _on_kind_changed(_kind: String) -> void:
	if is_inside_tree():
		_update_hint()


func _update_hint() -> void:
	sides.note = _hint_for("sides")
	if stage == Stage.READY:
		hint.text = _hint_for("ready")
	elif stage == Stage.REVEAL and _seen == 0:
		hint.text = _hint_for("peel")
	elif stage == Stage.REVEAL:
		var card: CardView = _cards[_seen - 1]
		var said: String = "%s %s" % [PackPrints.NAMES[card.version], card.titan_name]
		hint.text = _hint_for("next" if _seen < _cards.size() else "last") % said
		if _cards.size() > PackRules.PACK_SIZE:
			# After several packs the end row holds the best five, not every card.
			hint.text = hint.text.replace("all five", "the best five")


func _hint_for(key: String) -> String:
	return str(HINTS[key].get(hint_kind(), HINTS[key]["any"])).replace("{pick}", PadLayout.name_of("a"))


## Which hint wording fits: what the player used last, but on the ROG (controller and touch screen)
## the starting "mouse" only means nothing was used yet, so the hint names both ways.
func hint_kind() -> String:
	var controls: GameInput = GameInput.of(self)
	if controls.device == GameInput.ROG and controls.last_kind == GameInput.MOUSE:
		return "any"
	return controls.last_kind


# ---- a sealed pack -----------------------------------------------------------------------------

func _make_purse() -> void:
	purse = Label.new()
	purse.name = "Purse"
	purse.add_theme_font_size_override("font_size", 27)
	purse.add_theme_color_override("font_color", MenuLook.SUN)
	purse.add_theme_color_override("font_outline_color", Color(MenuLook.NIGHT, 0.6))
	purse.add_theme_constant_override("outline_size", 6)
	purse.add_theme_constant_override("line_spacing", 0)
	var plate: StyleBoxFlat = MenuLook.plate(0.62)
	plate.content_margin_left = PURSE_COIN + 22.0
	plate.content_margin_top = 8.0
	plate.content_margin_bottom = 8.0
	purse.add_theme_stylebox_override("normal", plate)
	purse.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(purse)
	var coin: MenuIcon = MenuIcon.make("coin", PURSE_COIN)
	coin.name = "Coin"
	purse.add_child(coin)
	coin.size = Vector2.ONE * PURSE_COIN


func coins() -> int:
	return PackOpening.coins(GameSave.of(self), GameTitans.of(self))


## The choice for `n` packs (one of COUNTS).
func count_button(n: int) -> Button:
	return count_box.get_node("Count%d" % n) as Button


## What the next rip costs: every pack of it.
func price() -> int:
	return GameItems.PACK_PRICE * count


## The player picks how many packs the next rip opens. Only while a sealed pack waits, and only a
## number they can pay for.
func set_count(n: int) -> void:
	if stage == Stage.READY and n in COUNTS and coins() >= GameItems.PACK_PRICE * n:
		count = n
	_show_counts()


## The choices show beside a sealed pack only. One the coins do not cover is greyed out, and the
## pick falls back to the most packs the player can pay for.
func _show_counts() -> void:
	count_box.visible = stage == Stage.READY
	var have: int = coins()
	while count > 1 and have < GameItems.PACK_PRICE * count:
		count = COUNTS[COUNTS.find(count) - 1]
	for n: int in COUNTS:
		var button: Button = count_button(n)
		button.disabled = have < GameItems.PACK_PRICE * n
		button.set_pressed_no_signal(n == count)
		button.focus_mode = Control.FOCUS_NONE if button.disabled else Control.FOCUS_ALL
	_show_purse()
	# D-pad right from the pack reaches the choices.
	tap_area.focus_neighbor_right = tap_area.get_path_to(count_button(count)) if count_box.visible else NodePath(".")


func _show_purse() -> void:
	purse.text = PURSE_TEXT % [coins(), GameItems.PACK_PRICE] if count == 1 else PURSE_TEXT_MANY % [coins(), count, price()]
	purse.reset_size()
	purse.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 20)
	purse.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	(purse.get_node("Coin") as Control).position = Vector2(12.0, (purse.size.y - PURSE_COIN) / 2.0)


func _to_ready() -> void:
	_stop_slide()
	_stop_nudge()
	if _deal_tween != null and _deal_tween.is_valid():
		_deal_tween.kill()
	for player: Node in $Sounds.get_children():
		(player as AudioStreamPlayer).stop()
	if _fade_tween != null:
		_fade_tween.kill()
	pack_view.tear_from_right = false
	_kill_flourish()
	pack_view.light = Vector2.ZERO
	warning.visible = false
	back_fx.clear()
	front_fx.clear()
	for card: CardView in _cards:
		card.queue_free()
	_cards.clear()
	if _cover != null:
		_cover.queue_free()
		_cover = null
	_seen = 0
	_sliding = false
	_pressed = false
	_peeling = false
	_holding = false
	_dragging = false
	pile.count = 0
	sides.visible = false
	peek_button.visible = false
	skip_button.visible = false
	new_tag.visible = false
	pack_view.visible = true
	pack_view.tear = 0.0
	pack_view.opened = 0.0
	pack_view.glow = 0.0
	pack_view.burst = 0.0
	pack_view.shake_offset = Vector2.ZERO
	done_box.visible = false
	_show_banner("", Color.WHITE)
	_stand_benny(BENNY_STANDS)
	keeper.visible = true
	counter.named = true
	_say("ready")
	room.decor = true
	hint.visible = true
	_place_hint(false)
	_point_back_down_to(tap_area)
	tap_area.focus_neighbor_bottom = NodePath(".")
	_show_purse()
	if not PackRules.pool_problem(_pool).is_empty():
		_show_empty()
		return
	if coins() < GameItems.PACK_PRICE:
		_show_short()
		return
	stage = Stage.READY
	_show_counts()
	_update_hint()


## No pack can be pulled: the pack goes and the hint says so (Back still works).
func _show_empty() -> void:
	stage = Stage.EMPTY
	_show_counts()
	pack_view.visible = false
	pack_view.tear = 0.0
	hint.text = EMPTY_TEXT
	_say("empty")


## Too few coins: the pack stays shut, and the hint says how to earn some (Back still works).
func _show_short() -> void:
	stage = Stage.SHORT
	_show_counts()
	hint.text = SHORT_TEXT % [GameItems.PACK_PRICE, coins()]
	_say("short")


# ---- the rip: pull and SAVE first, then the show ----------------------------------------------

## The pack is open: pull the cards and write them to the save before anything moves.
func _rip() -> void:
	_holding = false
	_dragging = false
	_stop_nudge()
	pack_view.tear = 1.0
	# Every pack of the rip is pulled first; they are paid for and saved together, in one write.
	var ids: PackedStringArray = []
	var prints: PackedStringArray = []
	for n: int in count:
		var pack: PackedStringArray = draw_pack.call()
		if pack.is_empty():
			_show_empty()
			return
		var looks: PackedStringArray = draw_prints.call()
		while looks.size() < pack.size():
			looks.insert(0, "normal")
		ids.append_array(pack)
		prints.append_array(looks)
	var owned: Dictionary[String, bool] = {}
	for titan: GameSave.OwnedTitan in GameSave.of(self).titans:
		owned[titan.id] = true
	# The versions are rolled before the save, so each card is saved with its own.
	pulled = _in_reveal_order(ids)
	versions = _plainest_first(prints)
	warning.visible = false  # A warning from an earlier failed rip goes, whatever this one does.
	save_result = PackOpening.buy(GameSave.of(self), GameTitans.of(self), ids, _in_pull_order(ids, versions), price())
	if save_result != OK:
		# Not paid, not kept: the pack closes again (too few coins shows how to earn some).
		_to_ready()
		if save_result != PackOpening.TOO_FEW_COINS:
			warning.visible = true
			warning.text = SAVE_WARNINGS.get(save_result, SAVE_WARNING_OTHER)
		return
	_show_purse()
	_new.clear()
	for id: String in pulled:
		_new.append(not owned.has(id))
		owned[id] = true
	count_box.visible = false
	var focused: Control = get_viewport().gui_get_focus_owner()
	if focused != null and count_box.is_ancestor_of(focused):
		# The highlight was on a choice (a mouse rip with the d-pad parked there): back to the pack.
		tap_area.grab_focus()
	keeper.cheer()
	_say("opening")
	_start_build_up()


## Several packs' versions as one pile's: plainest first, so the most special is the last card
## uncovered (one pack's come sorted already and stay as they are).
func _plainest_first(prints: PackedStringArray) -> PackedStringArray:
	var out: PackedStringArray = []
	for rank: int in PackPrints.VERSIONS.size():
		for version: String in prints:
			if PackPrints.rank(version) == rank:
				out.append(version)
	# A version the game does not know keeps its place at the plain end.
	for version: String in prints:
		if PackPrints.rank(version) < 0:
			out.insert(0, version)
	return out


## Rarest last, so the best card is the final turn; same rarity keeps the pulled order.
func _in_reveal_order(ids: PackedStringArray) -> PackedStringArray:
	var titans: GameTitans = GameTitans.of(self)
	var order: PackedStringArray = []
	for rank: int in PackRules.RARITIES.size():
		for id: String in ids:
			if PackRules.rank(titans.get_titan(id).rarity) == rank:
				order.append(id)
	return order


## The versions (in reveal order) put back beside their titans in the order they were pulled.
func _in_pull_order(ids: PackedStringArray, revealed: PackedStringArray) -> PackedStringArray:
	var titans: GameTitans = GameTitans.of(self)
	var out: PackedStringArray = ids.duplicate()
	var next: int = 0
	for rank: int in PackRules.RARITIES.size():
		for i: int in ids.size():
			if PackRules.rank(titans.get_titan(ids[i]).rarity) == rank:
				out[i] = revealed[next]
				next += 1
	return out


## True while the top card is sliding away.
func is_sliding() -> bool:
	return _sliding


## How many cards have been uncovered.
func seen_count() -> int:
	return _seen


## The card on top of the pile: the card back first, then the card last uncovered.
func top_card() -> CardView:
	if _cards.is_empty():
		return null
	return _cover if _seen == 0 else _cards[_seen - 1]


func rarest_pulled() -> String:
	var rarities: PackedStringArray = []
	for id: String in pulled:
		rarities.append(GameTitans.of(self).get_titan(id).rarity)
	return PackRules.rarest(rarities)


func _start_build_up() -> void:
	stage = Stage.CHARGE
	hint.text = ""
	hint.visible = false
	var rarest: String = rarest_pulled()
	_build_up = PackShow.build_up(rarest)
	_charge_time = 0.0
	var color: Color = PackShow.COLORS[rarest]
	pack_view.glow_color = color
	back_fx.focus = pack_view.get_global_rect().get_center()
	front_fx.focus = back_fx.focus
	back_fx.rays_color = color
	_play("rip")
	Rumble.roll(self)
	if _build_up.drumroll:
		_play("drumroll")
	_show = create_tween()
	_show.tween_property(pack_view, "opened", 1.0, 0.35)
	_show.parallel().tween_property(pack_view, "glow", 1.0, _build_up.seconds)
	if _build_up.rays:
		_show.parallel().tween_property(back_fx, "rays", 1.0, _build_up.seconds)
	if _build_up.dim:
		_show.parallel().tween_property(back_fx, "dim", 1.0, _build_up.seconds * 0.5)
	for i: int in _build_up.blips:
		var at: float = _build_up.seconds * i / maxf(_build_up.blips - 1, 1)
		_show.parallel().tween_callback(_play.bind("charge")).set_delay(at)
	_show.tween_callback(_burst)
	var gentle: bool = GameAudio.of(self).settings.gentle_effects
	_show.tween_property(front_fx, "flash", 0.12 if gentle else 1.0, 0.32 if gentle else 0.08)
	_show.parallel().tween_property(pack_view, "burst", 1.0, PackShow.BURST_SECONDS)
	# The cards are dealt as the flash fades (_enter_reveal fades it).
	_show.tween_callback(_enter_reveal)


func _burst() -> void:
	_play("sting")
	_stop_sound("drumroll")
	front_fx.burst(_build_up.sparks, pack_view.glow_color, _build_up.dim)


## A tap or press during the build-up: straight to the cards.
func skip_build_up() -> void:
	if stage != Stage.CHARGE:
		return
	_stop_show()
	_stop_sound("drumroll")
	_stop_sound("charge")
	front_fx.flash = 0.0
	_enter_reveal()


# ---- the cards ---------------------------------------------------------------------------------

func _enter_reveal() -> void:
	if stage == Stage.REVEAL:
		return
	_stop_show()
	stage = Stage.REVEAL
	create_tween().tween_property(front_fx, "flash", 0.0, 0.5 if GameAudio.of(self).settings.gentle_effects else 0.3)
	pack_view.visible = false
	pack_view.shake_offset = Vector2.ZERO
	back_fx.rays = 0.0
	_fade_shop(SHOW_DIM, 0.35)
	var titans: GameTitans = GameTitans.of(self)
	var all: Array[GameTitans.Titan] = titans.all()
	# The last card goes in first, so each lies on the ones after it, and the back on them all.
	for i: int in range(pulled.size() - 1, -1, -1):
		var species: GameTitans.Titan = titans.get_titan(pulled[i])
		var number: int = 0
		for n: int in all.size():
			if all[n].id == species.id:
				number = n + 1
		var card: CardView = _new_card("Card%d" % (i + 1))
		card.show_titan(species, versions[i], number, all.size())
		card.visible = i == 0
		_cards.push_front(card)
	_cover = _new_card("Back")
	_cover.face_up = false
	_hold_top_card()
	_deal_tween = create_tween().set_parallel()
	for card: CardView in [_cards[0], _cover]:
		_deal_tween.tween_property(card, "position", _spot_centre() - CardView.DESIGN / 2.0, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_deal_tween.tween_property(card, "scale", Vector2.ONE * SHOW_SCALE, 0.3)
	var shown: Vector2 = CardView.DESIGN * SHOW_SCALE
	pile.card_rect = Rect2(_spot_centre() - shown / 2.0, shown)
	pile.count = 2
	back_fx.focus = _spot_centre()
	front_fx.focus = back_fx.focus
	back_fx.aura_size = shown * Vector2(1.5, 1.45)
	_show_aura_of(0)
	back_fx.aura = 0.12
	peek_button.visible = true
	# Several packs make a tall pile: the player may jump to the end.
	skip_button.visible = _cards.size() > PackRules.PACK_SIZE
	peek_button.focus_neighbor_right = peek_button.get_path_to(skip_button) if skip_button.visible else NodePath(".")
	_say("reveal")
	hint.visible = true
	_place_hint(true)
	_point_back_down_to(tap_area)
	tap_area.focus_neighbor_bottom = tap_area.get_path_to(peek_button)
	_update_hint()


## The shop darkens to `dim` behind the cards. Stopped when a fresh pack comes (_to_ready), or it would darken that.
func _fade_shop(dim: float, seconds: float) -> void:
	if _fade_tween != null:
		_fade_tween.kill()
	_fade_tween = create_tween().set_parallel()
	_fade_tween.tween_property(back_fx, "dim", dim, seconds)


func _new_card(card_name: String) -> CardView:
	var card := CardView.new()
	card.name = card_name
	card.position = pack_view.get_global_rect().get_center() - CardView.DESIGN / 2.0
	card.scale = Vector2.ONE * 0.3
	card.z_index = 1
	card_layer.add_child(card)
	return card


## The cards land in the pile at once, so the deal never moves a card that is being handled.
func _land_deal() -> void:
	if _deal_tween != null and _deal_tween.is_valid():
		_deal_tween.custom_step(60.0)


## Whether a tap or press now would move on.
func can_advance() -> bool:
	return stage == Stage.REVEAL and not _sliding and not sides.visible and (_seen == 0 or _time - _seen_at >= SETTLE_SECONDS)


## A tap or a press: the top card slides away and the one under it shows; after the last, the end
## panel. Ignored while a card is still sliding, and just after one has shown.
func advance() -> void:
	if not can_advance():
		return
	_land_deal()
	if _seen >= _cards.size():
		_show_done()
		return
	_stop_slide()
	_slide(Vector2.RIGHT)


## The top card leaves, the way it was pushed.
func _slide(direction: Vector2) -> void:
	var card: CardView = top_card()
	_stop_slide()
	_sliding = true
	_pressed = false
	_peeling = false
	_leave_card()
	_show_aura_of(_seen)
	var way: Vector2 = direction.normalized()
	var far: float = maxf(get_rect().size.x, get_rect().size.y)
	_slide_tween = create_tween().set_parallel().set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	_slide_tween.tween_property(card, "position", _spot_centre() - CardView.DESIGN / 2.0 + way * far, SLIDE_SECONDS)
	_slide_tween.tween_property(card, "rotation", deg_to_rad(way.x * 24.0), SLIDE_SECONDS)
	_slide_tween.tween_property(card, "modulate:a", 0.0, SLIDE_SECONDS)
	_slide_tween.chain().tween_callback(_uncovered.bind(card))
	_play("flip")


## A dragged card let go too early goes back onto the pile.
func _spring_back() -> void:
	var card: CardView = top_card()
	_stop_slide()
	_slide_tween = create_tween().set_parallel()
	_slide_tween.tween_property(card, "position", _spot_centre() - CardView.DESIGN / 2.0, 0.25)
	_slide_tween.tween_property(card, "rotation", 0.0, 0.25)
	_slide_tween.tween_property(back_fx, "aura", 0.12 if _seen == 0 else 0.6, 0.25)
	new_tag.visible = _seen > 0 and _new[_seen - 1]
	if _seen > 0:
		_show_aura_of(_seen - 1)


func _stop_slide() -> void:
	if _slide_tween != null and _slide_tween.is_valid():
		_slide_tween.kill()
	_slide_tween = null


func _uncovered(gone: CardView) -> void:
	gone.visible = false
	_sliding = false
	_seen += 1
	_seen_at = _time
	if _seen < _cards.size():
		# The next one lies ready under the card just uncovered.
		_cards[_seen].position = _spot_centre() - CardView.DESIGN / 2.0
		_cards[_seen].scale = Vector2.ONE * SHOW_SCALE
		_cards[_seen].visible = true
	else:
		pile.count = 0
		if peek_button.has_focus() or skip_button.has_focus():
			tap_area.grab_focus()
		peek_button.visible = false
		skip_button.visible = false
	_hold_top_card()
	_flourish(_seen - 1)
	_update_hint()


## The glow behind the pile takes the colour of card `index`: a slow slide shows it first.
func _show_aura_of(index: int) -> void:
	if index < _cards.size():
		var card: CardView = _cards[index]
		back_fx.aura_color = PackShow.TIER_COLORS[PackShow.tier(card.version, card.rarity)]


## The card's show, the moment it is uncovered: banner, sparks, sounds, rays, flash.
func _flourish(index: int) -> void:
	var card: CardView = _cards[index]
	if card.rarity == "legendary":
		Rumble.thump(self)
	var tier: int = PackShow.tier(card.version, card.rarity)
	var show: PackShow.Reveal = PackShow.reveal(card.version, card.rarity)
	var color: Color = PackShow.TIER_COLORS[tier]
	for sound: String in show.sounds:
		_play(sound)
	_show_aura_of(index)
	card.glow_color = color
	_kill_flourish()
	_flourish_tween = create_tween().set_parallel()
	# It comes up to the player a little.
	_flourish_tween.tween_property(card, "scale", Vector2.ONE * SHOW_SCALE, 0.32).from(Vector2.ONE * SHOW_SCALE * 0.94) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_flourish_tween.tween_property(back_fx, "aura", 0.6, 0.4)
	_flourish_tween.tween_property(card, "glow", 0.8 if tier > 0 else 0.0, 0.3)
	if show.sparks > 0:
		front_fx.burst(show.sparks, color, show.confetti)
		back_fx.ring_color = color
		_flourish_tween.tween_property(back_fx, "ring", 1.0, 0.6).from(0.01)
	if show.rays:
		back_fx.rays_color = color
		_flourish_tween.tween_property(back_fx, "rays", 1.0, 0.4)
	if show.flash:
		if GameAudio.of(self).settings.gentle_effects:
			_flourish_tween.tween_property(front_fx, "flash", 0.12, 0.2)
			_flourish_tween.tween_property(front_fx, "flash", 0.0, 0.5).from(0.12).set_delay(0.2)
		else:
			_flourish_tween.tween_property(front_fx, "flash", 0.0, 0.5).from(0.8)
		var shakes: Tween = card.create_tween()
		for x: float in [-14.0, 12.0, -9.0, 6.0, -3.0, 0.0]:
			shakes.tween_property(card, "shake_offset", Vector2(x, -x / 2.0), 0.07)
	new_tag.visible = _new[index]
	if not show.banner.is_empty():
		_show_banner(show.banner, color)
		_say("wow")
		keeper.cheer()
		banner.pivot_offset = banner.size / 2.0
		banner.scale = Vector2.ONE * 0.3
		_flourish_tween.tween_property(banner, "scale", Vector2.ONE, 0.35).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)


## The card on show is leaving: its banner, rays and flash go with it.
func _leave_card() -> void:
	_kill_flourish()
	back_fx.ring = 0.0
	front_fx.flash = 0.0
	create_tween().tween_property(back_fx, "rays", 0.0, 0.25)
	new_tag.visible = false
	if bubble.visible:
		_say("reveal")
	_show_banner("", Color.WHITE)


func _kill_flourish() -> void:
	if _flourish_tween != null and _flourish_tween.is_valid():
		_flourish_tween.kill()
	_flourish_tween = null


## The top card leans to the finger or mouse, and lies straight again when they are away from it.
func _shine_at(at: Vector2) -> void:
	var card: CardView = top_card()
	if card == null:
		return
	var from: Vector2 = (at - global_position - _spot_centre()) / (CardView.DESIGN * SHOW_SCALE)
	card.light = from if maxf(absf(from.x), absf(from.y)) < 0.62 else Vector2.ZERO


## The sealed pack's foil leans the same way.
func _lean_pack(at: Vector2) -> void:
	var area: Rect2 = pack_view.get_global_rect()
	var from: Vector2 = (at - area.get_center()) / area.size
	pack_view.light = from.limit_length(0.7) if area.grow(60.0).has_point(at) else Vector2.ZERO


## The top card is the one in the player's hand: it sways and turns; the others lie still.
func _hold_top_card() -> void:
	var held: CardView = top_card() if stage == Stage.REVEAL else null
	for card: CardView in _cards:
		card.alive = card == held
	if _cover != null:
		_cover.alive = _cover == held


# ---- check the sides ---------------------------------------------------------------------------

## The cards still to be uncovered, edge-on.
func open_sides() -> void:
	if stage != Stage.REVEAL or _sliding or _seen >= _cards.size():
		return
	_land_deal()
	if _peeling:
		_spring_back()
	_pressed = false
	_peeling = false
	sides.open(versions.slice(_seen))
	sides.note = _hint_for("sides")
	sides.grab_focus()
	_play("flip")


func close_sides() -> void:
	if not sides.visible:
		return
	sides.visible = false
	if GameInput.of(self).wants_highlight():
		tap_area.grab_focus()
	else:
		sides.release_focus()


# ---- the end -----------------------------------------------------------------------------------

## "Show them all" on a pile of several packs: straight to the end panel. Every card is in the save
## and the binder already, so nothing is lost by not turning each one.
func show_all() -> void:
	if stage != Stage.REVEAL or sides.visible:
		return
	_land_deal()
	_sliding = false
	_pressed = false
	_peeling = false
	_show_done()


## The cards of the end row: all five of one pack, or the best five of several (the pile is
## rarest last, so they are its last five).
func row_cards() -> Array[CardView]:
	return _cards.slice(maxi(_cards.size() - PackRules.PACK_SIZE, 0))


func _show_done() -> void:
	stage = Stage.DONE
	_stop_slide()
	_leave_card()
	hint.visible = false
	peek_button.visible = false
	skip_button.visible = false
	pile.count = 0
	var row: Array[CardView] = row_cards()
	(done_box.get_node("Heading") as Label).text = DONE_TEXT % _cards.size() if _cards.size() == row.size() \
			else DONE_TEXT_MANY % [_cards.size(), row.size()]
	done_box.visible = true
	_say("")
	_stand_keeper_aside()
	room.decor = false
	_cover.visible = false
	_hold_top_card()
	for card: CardView in _cards:
		card.visible = false
	for i: int in row.size():
		var card: CardView = row[i]
		card.visible = true
		card.modulate.a = 1.0
		card.rotation = 0.0
		card.shake_offset = Vector2.ZERO
		card.light = Vector2.ZERO
		card.brief = true
		card.glow = 0.0
		# The cards slid away come back out from the pile.
		card.position = _spot_centre() - CardView.DESIGN / 2.0
		card.add_child(_caption(card.version))
		card.rotation = deg_to_rad(-10.0 + 5.0 * i)
		var move: Tween = create_tween().set_parallel().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		_row_moves.append(move)
		var after: float = 0.03 * i
		move.tween_property(card, "position", _slot_centre(i) - CardView.DESIGN / 2.0, 0.3).set_delay(after)
		move.tween_property(card, "scale", Vector2.ONE * _row_scale(i), 0.3).set_delay(after)
		move.tween_property(card, "rotation", 0.0, 0.3).set_delay(after)
	_fade_shop(ROW_DIM, 0.3)
	# The best card keeps its light.
	_show_aura_of(_cards.size() - 1)
	back_fx.focus = _slot_centre(row.size() - 1)
	back_fx.aura_size = CardView.DESIGN * BEST_SCALE * Vector2(1.5, 1.4)
	_fade_tween.tween_property(back_fx, "rays", 0.0, 0.3)
	_fade_tween.tween_property(back_fx, "aura", 0.6, 0.5).from(0.0)
	tap_area.focus_neighbor_bottom = NodePath(".")
	_point_back_down_to(again_button)
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(again_button)


## The window changed shape (a PC player drags its edge): the end row, its light and Benny follow.
func _on_resized() -> void:
	if stage != Stage.DONE:
		return
	for move: Tween in _row_moves:
		move.kill()
	_row_moves.clear()
	var row: Array[CardView] = row_cards()
	for i: int in row.size():
		row[i].position = _slot_centre(i) - CardView.DESIGN / 2.0
		row[i].scale = Vector2.ONE * _row_scale(i)
		row[i].rotation = 0.0
	back_fx.focus = _slot_centre(row.size() - 1)
	_stand_keeper_aside.call_deferred()


## On a narrow screen there is no room beside the till: he is off to fetch the next pack.
func _stand_keeper_aside() -> void:
	_stand_benny(BENNY_ASIDE)
	keeper.visible = keeper.get_global_rect().position.x > -30.0
	counter.named = keeper.visible


## The version's name under a card of the end row.
func _caption(version: String) -> Label:
	var label := Label.new()
	label.name = "Caption"
	label.text = PackPrints.NAMES[version]
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.position = Vector2(0.0, CardView.DESIGN.y + 12.0)
	label.size = Vector2(CardView.DESIGN.x, 60.0)
	label.add_theme_font_size_override("font_size", 44)
	return label


func _on_again_pressed() -> void:
	_to_ready()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(tap_area)


## Where d-pad down (and right) goes from Back: the pack, or "Rip another!" on the end panel.
func _point_back_down_to(target: Control) -> void:
	var back: Control = find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control
	back.focus_neighbor_bottom = back.get_path_to(target)
	back.focus_neighbor_right = back.focus_neighbor_bottom


## The card binder over the shop; Close or cancel brings the end panel back.
func open_binder() -> void:
	if binder == null:
		binder = BinderOverlay.open_over(self)
		_show_signs(false)
		binder.closed.connect(func() -> void:
			binder = null
			_show_signs(true))


## The shop's own words and buttons fade behind the binder, so that none shows through its.
func _show_signs(shown: bool) -> void:
	for part: CanvasItem in [title, shop_sign, purse, hint, done_box, bubble, count_box, get_node("BackButton")]:
		part.modulate.a = 1.0 if shown else 0.0


func _on_dex_pressed() -> void:
	GameRouter.of(self).go("dex")


## Benny's bubble, or none for "".
func _say(greeting: String) -> void:
	bubble.visible = not greeting.is_empty()
	bubble.text = GREETINGS.get(greeting, "")
	keeper.tail = bubble.visible


func _stand_benny(spot: Rect2) -> void:
	keeper.offset_left = spot.position.x
	keeper.offset_top = spot.position.y
	keeper.offset_right = spot.position.x + spot.size.x
	keeper.offset_bottom = spot.end.y


## The hint stands at the bottom, or above "Check the sides" while the cards are uncovered.
func _place_hint(above_button: bool) -> void:
	hint.offset_top = -200.0 if above_button else -92.0
	hint.offset_bottom = -142.0 if above_button else -34.0


## Where the card on show stands (its middle), and where row card `slot` lies.
func _spot_centre() -> Vector2:
	var area: Vector2 = get_rect().size
	return Vector2(area.x / 2.0, area.y * 0.48)


func _slot_centre(slot: int) -> Vector2:
	var area: Vector2 = get_rect().size
	var slots: int = maxi(row_cards().size(), 1)
	var width: float = ROW_GAP * (slots - 1)
	var before: float = ROW_GAP * slot
	for i: int in slots:
		var wide: float = CardView.DESIGN.x * _row_scale(i)
		width += wide
		before += wide if i < slot else (wide / 2.0 if i == slot else 0.0)
	# They all stand on one line, the best one reaching higher.
	return Vector2((area.x - width) / 2.0 + before, area.y * 0.395 - (_row_scale(slot) - ROW_SCALE) * CardView.DESIGN.y / 2.0)


func _row_scale(slot: int) -> float:
	return BEST_SCALE if slot == row_cards().size() - 1 else ROW_SCALE


# ---- helpers -----------------------------------------------------------------------------------

## Shows the shout ("LEGENDARY!") in the title's place, or with "" puts the title back.
func _show_banner(text: String, color: Color) -> void:
	banner.text = text
	banner.add_theme_color_override("font_color", color)
	banner.visible = not text.is_empty()
	title.visible = text.is_empty()
	shop_sign.visible = text.is_empty()
	purse.visible = text.is_empty()  # The biggest shouts reach over to its corner.

func _stop_show() -> void:
	if _show != null and _show.is_valid():
		_show.kill()
	_show = null


func _stop_nudge() -> void:
	if _nudge_tween != null and _nudge_tween.is_valid():
		_nudge_tween.kill()
	_nudge_tween = null
	pack_view.shake_offset = Vector2.ZERO


func _play(sound: String) -> void:
	var player: AudioStreamPlayer = get_node_or_null("Sounds/" + sound.capitalize()) as AudioStreamPlayer
	if player == null:
		push_warning("PackScreen: no sound " + sound)
		return
	player.play()


func _stop_sound(sound: String) -> void:
	var player: AudioStreamPlayer = get_node_or_null("Sounds/" + sound.capitalize()) as AudioStreamPlayer
	if player != null:
		player.stop()
