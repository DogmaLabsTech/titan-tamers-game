class_name DexDetail
extends Control
## The Titan-dex detail view, over the grid: the book open at one titan. On the left page a photo of a caught titan in its
## home (its 3D model turning: DexModelView, or its big card) and what is said about it; on the right its name,
## type, stats, moves and evolution line ("Began as a drawing" for the drawn ones). A titan not caught yet shows only its
## shape in ink, "???" and a clue where to look for it (DexClue), and the evolution line when a titan of theirs is in it. Tapping a titan in the evolution line shows that one instead; Before and
## After (the shoulder buttons, Q and E) turn the page to the next titan.
## The screen (scripts/dex/dex.gd) opens it with show_titan() and closes it with close().

signal closed
## Another titan was shown by turning the page.
signal page_turned(id: String)

const DRAWN_BY: String = "Began as a drawing"
const LOCKED_TEXT: String = "Not caught yet! Find this titan to see it here."
const ONE_OF_A_KIND: String = "One of a kind! It does not evolve."
## What the book wonders about a titan not caught yet: another line on every page.
const WONDERS: Array[String] = [
	"Who could this be?", "Shhh! It is still hiding.", "What do you think it eats?", "Look, somebody walked here!",
	"What color could it be?", "Is it big or small? Find out!", "I wonder what sound it makes.",
]
const WONDER: String = "%s\nCatch it, and its photo goes here."
const UNKNOWN: String = "???"
## The colour a titan not caught yet is drawn in: only its outline shows.
const SILHOUETTE: Color = Color(0.03, 0.05, 0.13)
const EVOLUTION_SIZE: Vector2 = Vector2(142.0, 178.0)
## On a wide screen (16:9).
const EVOLUTION_WIDE: Vector2 = Vector2(206.0, 196.0)
const WIDE_SCREEN: float = 1600.0
const EVOLUTION_FONT: int = 23
const MOVE_FONT: int = 25

## The titan showing now (empty while closed).
var titan_id: String = ""
var _caught: Dictionary[String, bool] = {}
var _maxes: Dictionary[String, int] = {}
var _bars: Dictionary[String, MenuMeter] = {}
var _photo_box: StyleBox
var _sketch: DexSketch

@onready var _close: Button = $CloseButton
@onready var _before: Button = $Pager/Before
@onready var _after: Button = $Pager/After
@onready var _where: Label = $Pager/WherePlate/Where
@onready var _book: ColorRect = $Book
@onready var _leaf: DexLeaf = $Leaf
@onready var _panel: PanelContainer = $Panel
@onready var _photo: PanelContainer = $Panel/Row/PicturePage/Photo
@onready var _card: TextureRect = $Panel/Row/PicturePage/Photo/CardFrame/Card
@onready var _model: DexModelView = $Panel/Row/PicturePage/Photo/CardFrame/Model
@onready var _hello: Button = $Panel/Row/PicturePage/Photo/CardFrame/Hello
@onready var _flavor: Label = $Panel/Row/PicturePage/Said/Flavor
@onready var _lore: Label = $Panel/Row/PicturePage/Said/Lore
@onready var _number: Label = $Panel/Row/Info/Number
@onready var _name: Label = $Panel/Row/Info/Name
@onready var _tags: HBoxContainer = $Panel/Row/Info/Tags
@onready var _locked: Label = $Panel/Row/Info/Locked
@onready var _clue_heading: Control = $Panel/Row/Info/ClueHeading
@onready var _clue: Label = $Panel/Row/Info/Clue
@onready var _wonder: Label = $Panel/Row/PicturePage/Said/Wonder
@onready var _trail: DexTrail = $Panel/Row/PicturePage/Said/Trail
@onready var _stamp: DexStamp = $Panel/Row/Info/Blank/Stamp
@onready var _airs: Array[Control] = [$Panel/Row/Info/Air1, $Panel/Row/Info/Air2]
@onready var _blank: DexBlank = $Panel/Row/Info/Blank
@onready var _stats: GridContainer = $Panel/Row/Info/Stats
@onready var _moves: HFlowContainer = $Panel/Row/Info/Moves
@onready var _evolution: HBoxContainer = $Panel/Row/Info/Evolution
@onready var _caught_only: Array[Control] = [
	_tags, _stats, $Panel/Row/Info/MovesHeading, _moves, $Panel/Row/Info/EvolutionHeading, _evolution, _flavor, _lore,
]


func _ready() -> void:
	PauseMenu.ensure_actions()
	DexLook.wear($Dim as Control, DexLook.cover_look())
	DexLook.wear(_book, DexLook.page_look(0.5))
	_book.resized.connect(_fit_leaf)
	_fit_leaf()
	_photo_box = MenuLook.paper("bright").duplicate() as StyleBox
	_photo_box.set_content_margin_all(13.0)
	_photo_box.content_margin_bottom = 20.0
	_photo.add_theme_stylebox_override("panel", _photo_box)
	_sketch = DexSketch.new()
	_sketch.name = "Sketch"
	_sketch.set_anchors_preset(Control.PRESET_FULL_RECT)
	_card.add_sibling(_sketch)
	_sketch.get_parent().move_child(_sketch, 0)
	for key: String in DexBook.STAT_NAMES:
		var bar: MenuMeter = DexLook.brushed(MenuMeter.make("StatBar_" + key, 22.0, false), 0.27 * _bars.size())
		_stats.get_node("StatSlot_" + key).add_child(bar)
		_bars[key] = bar
	_add_arrow(_before, true)
	_add_arrow(_after, false)
	for b: Button in [_close, _hello]:
		MenuLook.rounded_button(b)
	_hello.add_theme_stylebox_override("focus", DexLook.dark_ring())
	_close.pressed.connect(close)
	_before.pressed.connect(turn_page.bind(-1))
	_after.pressed.connect(turn_page.bind(1))
	_hello.pressed.connect(_model.hello)
	_link()
	# A tap on the cover around the pages closes it too.
	($Dim as Control).gui_input.connect(_on_dim_input)


## The leaf that is turned can lie on either page.
func _fit_leaf() -> void:
	_leaf.position = _book.position
	_leaf.size = _book.size


func _add_arrow(b: Button, back: bool) -> void:
	var icon: TextureRect = HudArt.icon_view("next", 40.0)
	icon.self_modulate = MenuLook.INK
	icon.flip_h = back
	icon.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_KEEP_SIZE)
	icon.offset_top -= 4.0
	icon.offset_bottom -= 4.0
	b.add_child(icon)


## Which species the player caught, and each stat's highest value (for the bars).
func setup(caught: Dictionary[String, bool], maxes: Dictionary[String, int]) -> void:
	_caught = caught
	_maxes = maxes


## Shows one titan: all of it when caught, else only "???".
func show_titan(t: GameTitans.Titan) -> void:
	var before: int = _place_of(titan_id)
	titan_id = t.id
	var now: int = _place_of(t.id)
	if before != now:
		_leaf.swing(-1 if before > now else 1)
		MenuLook.sound(self, "page")
	_number.text = "No. %d" % (now + 1)
	_where.text = "%d / %d" % [now + 1, GameTitans.of(self).count()]
	if _caught.has(t.id):
		_fill_caught(t)
	else:
		_fill_locked(t)
	visible = true
	_link()
	_keep_highlight()
	_model.load_ahead(_neighbours(now))


## The page changed under a controller's highlight and took its button away: it goes to the shown titan in the line, else
## to first_wanted(). (Opened from the grid, the highlight is still on the card: the screen moves it.)
func _keep_highlight() -> void:
	var on: Control = get_viewport().gui_get_focus_owner()
	if not GameInput.of(self).wants_highlight() or (on != null and on.is_visible_in_tree()):
		return
	for stage: Button in evolution_buttons():
		if (stage as DexCard).chosen:
			ScreenKit.focus_soon(stage)
			return
	ScreenKit.focus_soon(first_wanted())


## The caught titans on the pages before and after this one.
func _neighbours(place: int) -> PackedStringArray:
	var all: Array[GameTitans.Titan] = GameTitans.of(self).all()
	var found: PackedStringArray = []
	for way: int in [1, -1]:
		var id: String = all[posmod(place + way, all.size())].id
		if _caught.has(id):
			found.append(id)
	return found


## Where a titan is in the book (-1: nowhere).
func _place_of(id: String) -> int:
	var all: Array[GameTitans.Titan] = GameTitans.of(self).all()
	for i: int in all.size():
		if all[i].id == id:
			return i
	return -1


## On to the next titan (1) or back to the one before (-1), round from the last to the first.
func turn_page(way: int) -> void:
	var all: Array[GameTitans.Titan] = GameTitans.of(self).all()
	if not visible or all.size() < 2:
		return
	var next: int = posmod(_place_of(titan_id) + way, all.size())
	show_titan(all[next])
	page_turned.emit(titan_id)


func _unhandled_input(event: InputEvent) -> void:
	if not visible or event.is_echo():
		return
	for way: int in [-1, 1]:
		if event.is_action_pressed(PauseMenu.PAGE_BEFORE if way < 0 else PauseMenu.PAGE_AFTER):
			get_viewport().set_input_as_handled()
			turn_page(way)
			return


## Hides the view and tells the screen.
func close() -> void:
	if not visible:
		return
	visible = false
	titan_id = ""
	_leaf.stop()
	_model.clear()
	_model.load_ahead([])
	closed.emit()


## True when the open titan is one the player has not caught.
func is_locked() -> bool:
	return visible and not _caught.has(titan_id)


## The 3D picture (shown for caught titans that have a model).
func model_view() -> DexModelView:
	return _model


## The button that closes the view.
func first_button() -> Button:
	return _close


## The button a controller highlights when the view opens: what a child wants first, not the way out.
func first_wanted() -> Button:
	return _hello if _hello.visible else _after


## The evolution line's buttons, first stage first.
func evolution_buttons() -> Array[Button]:
	var found: Array[Button] = []
	for child: Node in _evolution.get_children():
		if child is Button and not child.is_queued_for_deletion():
			found.append(child as Button)
	return found


func _fill_caught(t: GameTitans.Titan) -> void:
	var color: Color = DexLook.colour_of(t.type)
	_set_book(color, 0.34)
	_sketch.visible = false
	# A titan with a 3D model shows it turning in place of the card; the rest keep the card.
	_model.show_home(t.type)
	_card.visible = not _model.show_titan(t.id)
	_hello.visible = not _card.visible
	# The card picture is loaded only when it shows.
	if _card.visible:
		_card.texture = load(t.card) as Texture2D
	else:
		_card.texture = null
	_card.self_modulate = Color.WHITE
	_card.material = null
	_name.text = t.name
	for part: Control in _caught_only:
		part.visible = true
	for part: Control in [_locked, _wonder, _trail, _clue_heading, _clue]:
		part.visible = false
	_stamp.words = DexStamp.CAUGHT
	_stamp.colour = color
	_flavor.text = t.flavor
	_lore.text = t.lore
	_clear(_tags)
	_tags.add_child(DexLook.tag("TypeBadge", HudArt.type_icon(t.type), DexBook.type_name(t.type), color, 27))
	_tags.find_child("Words", true, false).name = "TypeName"
	if t.from_drawing:
		var drawn: PanelContainer = MenuLook.pill("DrawnTag", DRAWN_BY, MenuLook.SUN, MenuLook.INK, 26)
		var box := drawn.get_theme_stylebox("panel") as StyleBoxFlat
		box.set_corner_radius_all(22)
		box.content_margin_top = 5.0
		box.content_margin_bottom = 6.0
		box.border_color = Color(0.80, 0.55, 0.10)
		box.border_width_bottom = 4
		_tags.add_child(drawn)
		drawn.get_node("Words").name = "DrawnBy"
	var k: int = 0
	for key: String in DexBook.STAT_NAMES:
		var bar: MenuMeter = _bars[key]
		bar.colour = color
		bar.show_share(0.0)
		bar.fill_to(stat_share(t, key), 0.24 + 0.05 * k, 0.55)
		(_stats.get_node("StatValue_" + key) as Label).text = str(DexBook.stat(t, key))
		k += 1
	_fill_moves(t)
	_fill_evolution(t)


## The foot of the right page: a stamp (over what the clue shows: DexBlank.picture) where there is room, else air between the sections.
func _show_foot(stamped: bool, picture: String) -> void:
	_blank.visible = stamped
	_blank.picture = picture
	for air: Control in _airs:
		air.visible = not stamped


## How full a stat's bar gets: 1 for the highest any titan has.
func stat_share(t: GameTitans.Titan, key: String) -> float:
	return float(DexBook.stat(t, key)) / float(maxi(1, _maxes.get(key, 1)))


func _set_book(wash: Color, much: float) -> void:
	var look := _book.material as ShaderMaterial
	look.set_shader_parameter(&"wash", wash)
	look.set_shader_parameter(&"wash_much", much)


func _fill_locked(t: GameTitans.Titan) -> void:
	_set_book(DexLook.PENCIL, 0.22)
	_sketch.visible = true
	_card.texture = DexLook.outline_of(t)
	_card.self_modulate = SILHOUETTE
	_card.material = DexLook.shape_look()
	_card.visible = true
	_hello.visible = false
	_model.clear()
	_name.text = UNKNOWN
	for part: Control in _caught_only:
		part.visible = false
	_locked.visible = true
	var clue: DexClue = DexClue.of(self, t, _caught)
	_clue.text = clue.words
	for part: Control in [_wonder, _trail, _clue_heading, _clue]:
		part.visible = true
	_wonder.text = WONDER % WONDERS[_place_of(t.id) % WONDERS.size()]
	_show_foot(true, clue.picture)
	_stamp.words = DexStamp.NOT_YET
	_stamp.colour = Color(MenuLook.INK_SOFT, 0.85)
	_clear(_tags)
	_clear(_moves)
	_clear(_evolution)
	# The line of a titan of theirs is known already: it is on that titan's page too.
	if DexBook.evolution_line(GameTitans.of(self), t.id).any(func(one: GameTitans.Titan) -> bool: return _caught.has(one.id)):
		$Panel/Row/Info/EvolutionHeading.visible = true
		_evolution.visible = true
		_fill_evolution(t)


func _fill_moves(t: GameTitans.Titan) -> void:
	_clear(_moves)
	var titans: GameTitans = GameTitans.of(self)
	for move_id: String in t.moves:
		var move: GameTitans.Move = titans.get_move(move_id)
		if move == null:
			push_warning("DexDetail: %s has an unknown move %s" % [t.id, move_id])
			continue
		_moves.add_child(DexLook.tag("Move_" + move.id, HudArt.move_icon(move), move.name, HudArt.move_paint(move), MOVE_FONT))


## The whole line, first stage first, with the level each step happens at. The shown titan has a
## bright border; titans not caught yet stay dark and nameless.
func _fill_evolution(t: GameTitans.Titan) -> void:
	_clear(_evolution)
	var line: Array[GameTitans.Titan] = DexBook.evolution_line(GameTitans.of(self), t.id)
	if _caught.has(t.id):
		_show_foot(line.size() <= 1, DexBlank.NOTHING)
	if line.size() <= 1:
		_evolution.add_child(MenuLook.ink("NoEvolution", ONE_OF_A_KIND, 26, MenuLook.INK_SOFT))
		return
	var room: Vector2 = EVOLUTION_WIDE if get_viewport_rect().size.x > WIDE_SCREEN else EVOLUTION_SIZE
	for i: int in line.size():
		if i > 0:
			_evolution.add_child(_arrow(line[i - 1].evolves_at_level))
		var stage: DexCard = DexCard.make(line[i], _caught.has(line[i].id), room, 0, EVOLUTION_FONT, line[i].id == t.id)
		stage.name = "Stage_" + line[i].id
		stage.pressed.connect(_on_stage_pressed.bind(line[i].id))
		_evolution.add_child(stage)
		stage.wake()


func _arrow(level: int) -> VBoxContainer:
	var arrow := VBoxContainer.new()
	arrow.alignment = BoxContainer.ALIGNMENT_CENTER
	arrow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	arrow.add_theme_constant_override("separation", 0)
	var icon: TextureRect = HudArt.icon_view("next", 34.0)
	icon.self_modulate = MenuLook.PAGE_COLOURS["Dex"].darkened(0.12)
	arrow.add_child(icon)
	if level > 0:
		var words: Label = MenuLook.ink("Level", "Lv %d" % level, 23, MenuLook.INK_SOFT)
		words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		arrow.add_child(words)
	return arrow


## The d-pad's and Tab's ways round the view, so the highlight never leaves it for the grid under it. Close (top left)
## goes right to Before and After and down to the evolution line (or "Say hi!" when there is none); the line goes left to "Say hi!"
## and up to Close.
func _link() -> void:
	var stages: Array[Button] = evolution_buttons()
	var hello: Button = _hello if _hello.visible else null
	var below: Button = stages[0] if not stages.is_empty() else hello
	_ways(_close, null, _before, null, below)
	_ways(_before, _close, _after, null, below)
	_ways(_after, _before, null, null, below)
	if hello != null:
		_ways(hello, null, stages[0] if not stages.is_empty() else null, _close, stages[0] if not stages.is_empty() else null)
	for i: int in stages.size():
		_ways(stages[i], stages[i - 1] if i > 0 else hello, stages[i + 1] if i + 1 < stages.size() else null, _close, null)
	var ring: Array[Button] = [_close, _before, _after]
	if hello != null:
		ring.append(hello)
	ring.append_array(stages)
	for i: int in ring.size():
		ring[i].focus_next = ring[i].get_path_to(ring[(i + 1) % ring.size()])
		ring[i].focus_previous = ring[i].get_path_to(ring[posmod(i - 1, ring.size())])


## Where each way from `b` leads; nowhere (null) stays on it.
func _ways(b: Button, left: Button, right: Button, up: Button, down: Button) -> void:
	b.focus_neighbor_left = b.get_path_to(left if left != null else b)
	b.focus_neighbor_right = b.get_path_to(right if right != null else b)
	b.focus_neighbor_top = b.get_path_to(up if up != null else b)
	b.focus_neighbor_bottom = b.get_path_to(down if down != null else b)


func _on_stage_pressed(id: String) -> void:
	var stage: GameTitans.Titan = GameTitans.of(self).get_titan(id)
	if stage != null and id != titan_id:
		show_titan(stage)


func _on_dim_input(event: InputEvent) -> void:
	if (event is InputEventMouseButton and (event as InputEventMouseButton).button_index == MOUSE_BUTTON_LEFT) \
			and not event.is_pressed():
		close()


func _clear(box: Container) -> void:
	for child: Node in box.get_children():
		box.remove_child(child)
		child.queue_free()
