class_name CardBinder
extends Control
## The card binder: a leather book with steel rings (scripts/pack/blender/build_binder.py) whose cloth pages hold clear
## pockets, with the cards the player owns, page by page (BinderBook: two rows of five slots, in
## Titan-dex order). A page turns over when the next is asked for; the card the highlight or mouse is on comes out a little
## and lives. An owned card shows its most special version, "x2" and up for doubles and "New!"
## until its page has been seen; a missing one is the titan's dark shape. Pressing a card opens it
## big, with every version the player has of it. The arrows at the sides turn the pages. Every part
## is a button, so touch, mouse, keyboard and controller all work; the d-pad moves between the cards
## and reaches the arrows at the row's ends. Cards are only for collecting: nothing here changes a
## fight. Looking writes the save only to take shown cards off the new list (BinderBook.NEW_FIELD).
## Used as a pause menu page (PauseMenu: cancel_step() closes the big card first) and over Benny's
## shop (BinderOverlay).

## The cards in the slots, the big card, and the space a slot takes.
const SLOT_SCALE: float = 0.42
const BIG_SCALE: float = 1.12
const BIG_WIDTH: float = 1290.0
const SLOT_SIZE: Vector2 = Vector2(196.0, 304.0)
const GAP: int = 12
## Between the pockets, and from the book's edges to them (left, top, right, bottom): on the left are the spine and the
## rings, on the right and below the edges of the pages underneath.
const POCKET_GAP: int = 3
const BOOK_EDGE: Vector4 = Vector4(103.0, 46.0, 64.0, 58.0)
const ARROW_SIZE: Vector2 = Vector2(56.0, 220.0)
const NAME_SIZE: int = 23
const COVER: Texture2D = preload("res://assets/pack/binder-cover.webp")
const RING: Texture2D = preload("res://assets/pack/binder-ring.webp")
const POCKET_SHADER: Shader = preload("res://assets/pack/pocket.gdshader")
## Where the cover's picture is cut in nine (build_binder.py: MARGIN), and how far its outside is see-through.
const COVER_MARGIN: float = 144.0
const COVER_OUTSIDE: float = 8.0
## Seconds a page takes to turn, and how much the picked card comes out of its pocket.
const TURN_TIME: float = 0.5
const PAGE_SHADER: Shader = preload("res://assets/pack/page_turn.gdshader")
## Room round a turning page, which swings out of its place.
const PAGE_ROOM: float = 190.0
## The cloth beyond the pockets of a loose page, and its colour.
const PAGE_EDGE: Vector2 = Vector2(14.0, 11.0)
const PAGE_COLOR: Color = Color("323d72")
const PICKED: float = 1.06
const LINE_SIZE: int = 30
## The missing card's shape: the cut-out in this colour, printed on the cloth behind the empty pocket.
const SHAPE_COLOR: Color = Color(0.27, 0.34, 0.64, 0.95)
const SHAPE_SHADER: Shader = preload("res://assets/pack/shape.gdshader")
const COLLECTED_TEXT: String = "%d of %d collected"
const ALL_CARDS_TEXT: String = "   %d cards in all"
const PAGE_TEXT: String = "Page %d of %d"
const MISSING_TEXT: String = "Not found yet. Rip packs in Benny's shop to find it!"
const HAVE_TEXT: String = "You have %d."

## A page was shown or the big card opened or closed: first_focus() may be another control now.
signal pages_changed

var save: GameSave
var titans: GameTitans
## Where d-pad up goes from the top row and the arrows (the host's Back or Close button).
var exit_up: Control
var slot_list: Array[GameTitans.Titan] = []
var _all_slots: Array[GameTitans.Titan] = []
var filters: CollectionFilters
var owned: Dictionary[String, int] = {}
## The cards that were new when the binder opened: they keep their "New!" for this visit.
var new_at_open: Dictionary[String, bool] = {}
var page: int = 0
## The titan on the big card ("" when it is closed).
var big_id: String = ""

var page_box: VBoxContainer
var count_label: Label
var page_label: Label
var book: PanelContainer
var grid: GridContainer
## How much of the binder is full, beside the words that say so.
var full_bar: ProgressBar
var prev_button: Button
var next_button: Button
var note: Label
var big: Control
var big_card: CardView
var big_glow: TextureRect
var big_name: Label
var big_have: Label
var versions_box: GridContainer
var close_big_button: Button
var _slot_before_big: String = ""
## The page being turned over, and the old page lying under it when it turns back.
var _leaf: Control
var _under: Control
var _turning: Tween


## `up_to` is where d-pad up goes from the top row (the host's Back or Close button).
static func make(of_save: GameSave, of_titans: GameTitans, up_to: Control = null) -> CardBinder:
	var binder := CardBinder.new()
	binder.name = "Binder"
	binder.exit_up = up_to
	binder.save = of_save
	binder.titans = of_titans
	binder.slot_list = BinderBook.slots(of_titans, of_save)
	binder._all_slots = binder.slot_list
	binder.owned = BinderBook.counts(of_save)
	binder.new_at_open = BinderBook.new_ids(of_save)
	binder._build()
	return binder


func _build() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	page_box = VBoxContainer.new()
	page_box.name = "Page"
	page_box.set_anchors_preset(Control.PRESET_FULL_RECT)
	page_box.add_theme_constant_override("separation", 5)
	add_child(page_box)
	var top := HBoxContainer.new()
	top.name = "Top"
	page_box.add_child(top)
	top.add_theme_constant_override("separation", 22)
	count_label = _label("Count", 26, GameTheme.SUN)
	top.add_child(count_label)
	full_bar = _bar()
	top.add_child(full_bar)
	note = _label("Note", 26, GameTheme.SUN)
	note.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	top.add_child(note)
	page_label = _label("PageNumber", 26, GameTheme.CREAM)
	page_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	top.add_child(page_label)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 4)
	page_box.add_child(row)
	prev_button = _arrow("Prev", "Page back", -1)
	row.add_child(prev_button)
	book = PanelContainer.new()
	book.name = "Book"
	book.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	book.mouse_filter = Control.MOUSE_FILTER_IGNORE
	book.add_theme_stylebox_override("panel", cover_box())
	row.add_child(book)
	book.add_child(_shadow_of(book))
	grid = GridContainer.new()
	grid.name = "Grid"
	grid.columns = BinderBook.COLUMNS
	grid.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	grid.add_theme_constant_override("h_separation", POCKET_GAP)
	grid.add_theme_constant_override("v_separation", POCKET_GAP)
	# The last page is as large as a full one.
	grid.custom_minimum_size = SLOT_SIZE * Vector2(BinderBook.COLUMNS, BinderBook.ROWS) \
			+ Vector2(BinderBook.COLUMNS - 1, BinderBook.ROWS - 1) * POCKET_GAP
	book.add_child(grid)
	var rings := Control.new()
	rings.name = "Rings"
	rings.mouse_filter = Control.MOUSE_FILTER_IGNORE
	rings.draw.connect(_draw_rings.bind(rings))
	book.add_child(rings)
	next_button = _arrow("Next", "Next page", 1)
	row.add_child(next_button)
	filters = CollectionFilters.make(PackRules.RARITIES + PackedStringArray(["new"]))
	filters.picked.connect(_filter)
	page_box.add_child(filters)
	_build_big()
	# Only cards with a slot: a card of a titan the data no longer has is nowhere on the pages.
	var total: int = 0
	for t: GameTitans.Titan in slot_list:
		total += owned.get(t.id, 0)
	full_bar.max_value = maxi(slot_list.size(), 1)
	full_bar.value = BinderBook.collected(slot_list, owned)
	count_label.text = COLLECTED_TEXT % [BinderBook.collected(slot_list, owned), slot_list.size()] \
			+ (ALL_CARDS_TEXT % total if total > 0 else "")
	show_page(0)


func _ready() -> void:
	# The d-pad paths reach the host's button, so they are set once the binder is in the tree.
	_link_focus()


## The book's cover, cut in nine so that its corners and stitches keep their shape at any size.
static func cover_box() -> StyleBoxTexture:
	var box := StyleBoxTexture.new()
	box.texture = COVER
	box.set_texture_margin_all(COVER_MARGIN)
	box.set_expand_margin_all(COVER_OUTSIDE)
	box.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	box.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		box.set_content_margin(side, BOOK_EDGE[side])
	return box


## Three steel rings hold the page to the spine, over its empty pockets.
func _draw_rings(on: Control) -> void:
	# The last page's empty places are pockets too.
	var empty := StyleBoxFlat.new()
	empty.bg_color = Color(0.10, 0.14, 0.33, 0.30)
	empty.border_color = Color(0.62, 0.70, 1.0, 0.30)
	empty.set_border_width_all(2)
	empty.set_corner_radius_all(10)
	for i: int in range(BinderBook.page_slots(slot_list, page).size(), BinderBook.PER_PAGE):
		@warning_ignore("integer_division")
		var place := Vector2(i % BinderBook.COLUMNS, i / BinderBook.COLUMNS) * (SLOT_SIZE + Vector2.ONE * POCKET_GAP)
		on.draw_style_box(empty, Rect2(place, Vector2(SLOT_SIZE.x, CardView.DESIGN.y * SLOT_SCALE + 16.0)).grow(-2.0))
	var shown: Vector2 = RING.get_size() * 0.56
	for share: float in [0.13, 0.5, 0.87]:
		var at := Vector2(-BOOK_EDGE.x + 17.0, on.size.y * share - shown.y / 2.0)
		on.draw_texture_rect(RING, Rect2(at + Vector2(1.0, 7.0), shown), false, Color(0.0, 0.0, 0.05, 0.4))
		on.draw_texture_rect(RING, Rect2(at, shown), false)


## The book's soft shadow on whatever it lies on: a child drawn behind the book itself.
static func _shadow_of(book_: Control) -> Control:
	var under := Control.new()
	under.name = "Shadow"
	under.mouse_filter = Control.MOUSE_FILTER_IGNORE
	under.show_behind_parent = true
	under.draw.connect(func() -> void:
		var soft := StyleBoxFlat.new()
		soft.bg_color = Color.TRANSPARENT
		soft.shadow_color = Color(0.03, 0.01, 0.08, 0.5)
		soft.shadow_size = 34
		soft.set_corner_radius_all(30)
		# In a container this child lies inside the book's margins.
		under.draw_style_box(soft, Rect2(Vector2(14.0, 24.0) - under.position, book_.size - Vector2(28.0, 28.0))))
	return under


func _bar() -> ProgressBar:
	var bar := ProgressBar.new()
	bar.name = "Full"
	bar.show_percentage = false
	bar.custom_minimum_size = Vector2(230.0, 22.0)
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for part: Array in [["background", Color(MenuLook.NIGHT, 0.6)], ["fill", MenuLook.SUN]]:
		var box := StyleBoxFlat.new()
		box.bg_color = part[1]
		box.set_corner_radius_all(11)
		box.border_color = Color(MenuLook.PAPER, 0.85) if part[0] == "background" else Color(1.0, 0.95, 0.7)
		box.set_border_width_all(3 if part[0] == "background" else 0)
		if part[0] == "fill":
			box.border_width_top = 5
			box.border_blend = true
			box.set_expand_margin_all(-3.0)
		bar.add_theme_stylebox_override(part[0], box)
	return bar


func _arrow(arrow_name: String, text: String, step: int) -> Button:
	var b := Button.new()
	b.name = arrow_name
	b.tooltip_text = text
	b.custom_minimum_size = ARROW_SIZE
	b.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	b.draw.connect(_draw_arrow.bind(b, step))
	b.pressed.connect(turn.bind(step))
	return b


## A plump arrowhead, pressed into the paper.
func _draw_arrow(on: Button, step: int) -> void:
	var middle: Vector2 = on.size / 2.0 + Vector2(0.0, -2.0 if not on.button_pressed else 1.0)
	var shape: PackedVector2Array = [middle + Vector2(-8.0 * step, -26.0), middle + Vector2(10.0 * step, 0.0), middle + Vector2(-8.0 * step, 26.0)]
	for part: Array in [[Vector2(0.0, 2.5), Color.WHITE], [Vector2.ZERO, MenuLook.INK]]:
		var line: PackedVector2Array = []
		for point: Vector2 in shape:
			line.append(point + part[0])
			on.draw_circle(point + part[0], 6.0, part[1], true, -1.0, true)
		on.draw_polyline(line, part[1], 12.0, true)


func _label(label_name: String, font_size: int, color: Color) -> Label:
	var l := Label.new()
	l.name = label_name
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	l.add_theme_font_size_override("font_size", font_size)
	l.add_theme_color_override("font_color", color)
	return l


func page_total() -> int:
	return BinderBook.page_count(slot_list.size())


## Turns `step` pages (-1 back, 1 on); nothing past the first or last page.
func turn(step: int) -> void:
	var to: int = clampi(page + step, 0, page_total() - 1)
	if to == page:
		return
	var from_arrow: bool = prev_button.has_focus() or next_button.has_focus()
	_drop_leaf()
	if step > 0:
		_leaf = _loose_page("Leaf", _take_slots())
		show_page(to)
		_swing(_leaf, 0.0, 1.0)
	else:
		# The old page stays while the one before it comes back over the rings and covers it.
		_under = _loose_page("LeafUnder", _take_slots())
		show_page(to)
		var slots: Array[Button] = []
		for t: GameTitans.Titan in BinderBook.page_slots(slot_list, page):
			slots.append(_slot(t))
		_leaf = _loose_page("Leaf", slots)
		_swing(_leaf, 1.0, 0.0)
	MenuLook.sound(self, "page")
	# Only for keys and controllers: a finger or mouse sees no ring.
	if from_arrow and GameInput.of(self).wants_highlight():
		# A controller player keeps turning with the same arrow, or lands on the cards at the end.
		var arrow: Button = prev_button if step < 0 else next_button
		ScreenKit.focus_soon(arrow if arrow.focus_mode != Control.FOCUS_NONE else slot_at(0))


## The page's pockets, taken out of the book (show_page puts the new page's in at once, so nothing waits for the turn).
func _take_slots() -> Array[Button]:
	var slots: Array[Button] = []
	for child: Node in grid.get_children():
		var slot: Button = child as Button
		slot.release_focus()
		grid.remove_child(slot)
		slots.append(slot)
	return slots


## A page of cloth with these pockets, lying over the book's own. It is only to be looked at.
func _loose_page(page_name: String, slots: Array[Button]) -> Control:
	var loose := Control.new()
	loose.name = page_name
	loose.mouse_filter = Control.MOUSE_FILTER_IGNORE
	loose.z_index = 2
	loose.position = grid.global_position - global_position - PAGE_EDGE
	loose.size = grid.custom_minimum_size + PAGE_EDGE * 2.0
	var cloth := Panel.new()
	cloth.name = "Cloth"
	cloth.mouse_filter = Control.MOUSE_FILTER_IGNORE
	cloth.size = loose.size
	var box := StyleBoxFlat.new()
	box.bg_color = PAGE_COLOR
	box.set_corner_radius_all(14)
	cloth.add_theme_stylebox_override("panel", box)
	loose.add_child(cloth)
	for i: int in slots.size():
		var slot: Button = slots[i]
		slot.focus_mode = Control.FOCUS_NONE
		slot.disabled = true
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		loose.add_child(slot)
		@warning_ignore("integer_division")
		slot.position = PAGE_EDGE + (SLOT_SIZE + Vector2.ONE * POCKET_GAP) * Vector2(i % BinderBook.COLUMNS, i / BinderBook.COLUMNS)
		slot.size = SLOT_SIZE
	add_child(loose)
	return loose


## Turns a loose page over the rings: drawn into one picture first, which page_turn.gdshader bends.
func _swing(loose: Control, from: float, to: float) -> void:
	var bend := ShaderMaterial.new()
	bend.shader = PAGE_SHADER
	bend.set_shader_parameter(&"page", loose.size)
	bend.set_shader_parameter(&"back_colour", PAGE_COLOR)
	bend.set_shader_parameter(&"turning", from)
	loose.material = bend
	RenderingServer.canvas_item_set_canvas_group_mode(loose.get_canvas_item(), RenderingServer.CANVAS_GROUP_MODE_TRANSPARENT, PAGE_ROOM, true, PAGE_ROOM, false)
	_turning = loose.create_tween().set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	_turning.tween_property(bend, "shader_parameter/turning", to, TURN_TIME)
	_turning.tween_callback(_drop_leaf)


func _drop_leaf() -> void:
	if _turning != null:
		_turning.kill()
		_turning = null
	for loose: Control in [_leaf, _under]:
		if loose != null:
			loose.queue_free()
	_leaf = null
	_under = null


## Start again at the first pocket. New follows the New! marks for this visit.
func _filter(key: String) -> void:
	_drop_leaf()
	slot_list = _all_slots
	if key == "new":
		slot_list = slot_list.filter(func(t: GameTitans.Titan) -> bool: return owned.has(t.id) and new_at_open.has(t.id))
	elif key != "all":
		slot_list = slot_list.filter(func(t: GameTitans.Titan) -> bool: return t.type == key or t.rarity == key)
	show_page(0)


func show_page(to: int) -> void:
	page = clampi(to, 0, page_total() - 1)
	for child: Node in grid.get_children():
		grid.remove_child(child)
		child.queue_free()
	var shown: PackedStringArray = []
	for t: GameTitans.Titan in BinderBook.page_slots(slot_list, page):
		grid.add_child(_slot(t))
		if owned.get(t.id, 0) > 0:
			shown.append(t.id)
	(book.get_node("Rings") as Control).queue_redraw()
	page_label.text = PAGE_TEXT % [page + 1, page_total()]
	note.text = "No new cards yet." if slot_list.is_empty() else ""
	count_label.visible = note.text.is_empty()
	full_bar.visible = count_label.visible
	_set_arrow(prev_button, page > 0)
	_set_arrow(next_button, page < page_total() - 1)
	if is_inside_tree():
		_link_focus()
	pages_changed.emit()
	if BinderBook.mark_seen(save, shown):
		var result: Error = save.save_game()
		if result != OK:
			push_warning("CardBinder: could not write which cards were seen (%s)" % error_string(result))


func _set_arrow(arrow: Button, usable: bool) -> void:
	arrow.disabled = not usable
	arrow.focus_mode = Control.FOCUS_ALL if usable else Control.FOCUS_NONE
	arrow.modulate.a = 1.0 if usable else 0.25


func _slot(t: GameTitans.Titan) -> Button:
	var have: int = owned.get(t.id, 0)
	var b := Button.new()
	b.name = t.id
	b.custom_minimum_size = SLOT_SIZE
	b.set_meta("owned", have > 0)
	b.pressed.connect(_on_slot_pressed.bind(t.id))
	for state: String in ["normal", "hover", "pressed", "hover_pressed", "disabled"]:
		b.add_theme_stylebox_override(state, StyleBoxEmpty.new())
	b.add_theme_stylebox_override("focus", _pocket_ring())
	var holder := Control.new()
	holder.name = "Card"
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var card_size: Vector2 = CardView.DESIGN * SLOT_SCALE
	holder.position = Vector2((SLOT_SIZE.x - card_size.x) / 2.0, 8.0)
	holder.size = card_size
	b.add_child(holder)
	if have > 0:
		var card := CardView.new()
		card.name = "CardView"
		card.scale = Vector2.ONE * SLOT_SCALE
		card.pivot_offset = Vector2.ZERO
		card.brief = true
		card.show_titan(t, BinderBook.best_version(save, t.id), _number(t), titans.count())
		holder.add_child(card)
		holder.pivot_offset = card_size / 2.0
		for sign_: Signal in [b.focus_entered, b.mouse_entered]:
			sign_.connect(_pick_up.bind(b, true))
		for sign_: Signal in [b.focus_exited, b.mouse_exited]:
			sign_.connect(_pick_up.bind(b, false))
		if have > 1:
			holder.add_child(_pill("Count", "x%d" % have, true))
		if new_at_open.has(t.id):
			holder.add_child(_pill("New", "New!", false))
	else:
		holder.add_child(_shape(t, card_size))
	b.add_child(_pocket(t.id, Vector2(SLOT_SIZE.x, CardView.DESIGN.y * SLOT_SCALE + 16.0)))
	var words: Label = MenuLook.light("Name", "", NAME_SIZE, MenuLook.PAPER_BRIGHT if have > 0 else Color(0.70, 0.75, 0.92))
	words.text = t.name if have > 0 else "No. %03d" % _number(t)
	words.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	words.position = Vector2(0.0, card_size.y + 17.0)
	words.size = Vector2(SLOT_SIZE.x, 32.0)
	words.clip_text = true
	b.add_child(words)
	return b


## The picked card comes out a little and lives; it goes back when neither the highlight nor the mouse is on it.
func _pick_up(slot: Button, up: bool) -> void:
	var held: bool = up or slot.has_focus() or slot.is_hovered()
	var holder: Control = slot.get_node("Card") as Control
	(holder.get_node("CardView") as CardView).alive = held
	slot.z_index = 1 if held else 0
	MenuLook.swell(holder, PICKED if held else 1.0)


## The clear pocket over a card, or over the place where one is missing.
func _pocket(id: String, pocket_size: Vector2) -> ColorRect:
	var pocket := ColorRect.new()
	pocket.name = "Pocket"
	pocket.mouse_filter = Control.MOUSE_FILTER_IGNORE
	pocket.size = pocket_size
	var clear := ShaderMaterial.new()
	clear.shader = POCKET_SHADER
	clear.set_shader_parameter(&"pocket", pocket.size)
	clear.set_shader_parameter(&"hang", float(hash(id) % 100) / 100.0)
	pocket.material = clear
	return pocket


## The highlight round a pocket: it stands close, as the pockets do.
static func _pocket_ring() -> StyleBoxFlat:
	var ring: StyleBoxFlat = MenuLook.ring(10)
	ring.set_expand_margin_all(3.0)
	ring.set_corner_radius_all(13)
	return ring


## A missing card: the titan's dark shape on the cloth behind the empty pocket.
func _shape(t: GameTitans.Titan, card_size: Vector2) -> Control:
	var panel := Panel.new()
	panel.name = "Missing"
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.size = card_size
	var place := StyleBoxFlat.new()
	place.bg_color = Color(0.10, 0.14, 0.33, 0.75)
	place.border_color = Color(0.55, 0.63, 0.92, 0.35)
	place.set_border_width_all(2)
	place.set_corner_radius_all(11)
	panel.add_theme_stylebox_override("panel", place)
	var art: Texture2D = load(t.cutout) as Texture2D if ResourceLoader.exists(t.cutout) else null
	if art != null:
		var shape := TextureRect.new()
		shape.name = "Shape"
		shape.mouse_filter = Control.MOUSE_FILTER_IGNORE
		shape.texture = art
		shape.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		shape.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		shape.position = Vector2(12.0, 24.0)
		shape.size = card_size - Vector2(24.0, 48.0)
		shape.modulate = SHAPE_COLOR
		var flat := ShaderMaterial.new()
		flat.shader = SHAPE_SHADER
		shape.material = flat
		panel.add_child(shape)
	var mark: Label = MenuLook.light("Mark", "?", 64, Color(0.74, 0.80, 1.0, 0.85))
	mark.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	mark.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	mark.size = card_size
	panel.add_child(mark)
	return panel


## A small sign on a card: "x2" at the picture's top right, "New!" at its top left: the name and the stars stay free.
func _pill(pill_name: String, text: String, right: bool) -> Control:
	var pill: PanelContainer = MenuLook.pill(pill_name, text, MenuLook.INK if right else MenuLook.SUN,
			MenuLook.PAPER_BRIGHT if right else MenuLook.INK, 24)
	var face: StyleBoxFlat = pill.get_theme_stylebox("panel") as StyleBoxFlat
	face.border_color = MenuLook.PAPER_BRIGHT
	face.set_border_width_all(3)
	face.shadow_color = Color(0.0, 0.0, 0.05, 0.4)
	face.shadow_size = 4
	var card_width: float = CardView.DESIGN.x * SLOT_SCALE
	pill.position = Vector2(card_width - 56.0 if right else -8.0, 34.0)
	pill.rotation = 0.0 if right else deg_to_rad(-5.0)
	return pill


## The titan's number in the Titan-dex, from 1.
func _number(t: GameTitans.Titan) -> int:
	return titans.all().find(t) + 1


## The slot button at index `i` of this page (null past the end).
func slot_at(i: int) -> Button:
	return grid.get_child(i) as Button if i >= 0 and i < grid.get_child_count() else null


func slot_of(id: String) -> Button:
	return grid.get_node_or_null(id) as Button


## d-pad paths between the slots and the arrows, set by hand so the highlight never leaves the binder
## for something behind it.
func _link_focus() -> void:
	var n: int = grid.get_child_count()
	var cols: int = BinderBook.COLUMNS
	for i: int in n:
		var b: Button = slot_at(i)
		var col: int = i % cols
		var left: Control = slot_at(i - 1) if col > 0 else _arrow_or_self(prev_button, b)
		var right: Control = slot_at(i + 1) if col < cols - 1 and i + 1 < n else _arrow_or_self(next_button, b)
		var above: Control = slot_at(i - cols) if i >= cols else (exit_up if exit_up != null else b)
		# Down to the next row, then to the buttons under the book.
		var below: Control = slot_at(mini(i + cols, n - 1)) if i < cols and n > cols else filters.active
		_point(b, left, right, above, below)
	filters.link(slot_at(0) if n > 0 else exit_up, null)
	var first: Control = slot_at(0) if n > 0 else prev_button
	var row_end: Control = slot_at(mini(cols, n) - 1) if n > 0 else next_button
	var top: Control = exit_up
	_point(prev_button, prev_button, first, top if top != null else prev_button, prev_button)
	_point(next_button, row_end, next_button, top if top != null else next_button, next_button)


## Sets where the d-pad goes from `from`, each way.
static func _point(from: Control, left: Control, right: Control, up: Control, down: Control) -> void:
	from.focus_neighbor_left = from.get_path_to(left)
	from.focus_neighbor_right = from.get_path_to(right)
	from.focus_neighbor_top = from.get_path_to(up)
	from.focus_neighbor_bottom = from.get_path_to(down)


func _arrow_or_self(arrow: Button, fallback: Control) -> Control:
	return arrow if arrow.focus_mode != Control.FOCUS_NONE else fallback


func _on_slot_pressed(id: String) -> void:
	if _turning != null and not GameInput.of(self).wants_highlight():
		# The page is still coming over, and hides what lies there: a finger's or mouse's press only lays it flat.
		# (A controller's or keyboard's goes to the highlight, which the player moved there.)
		_drop_leaf()
		return
	if owned.get(id, 0) <= 0:
		count_label.visible = false
		full_bar.visible = false
		note.text = MISSING_TEXT
		return
	open_big(id)


# ---- the big card ------------------------------------------------------------------------------

func _build_big() -> void:
	big = Control.new()
	big.name = "Big"
	big.set_anchors_preset(Control.PRESET_FULL_RECT)
	big.visible = false
	add_child(big)
	# The card lies on the book's cloth.
	var shade := Panel.new()
	shade.name = "Shade"
	shade.add_theme_stylebox_override("panel", cover_box())
	shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	# No wider than the card and the sheet need.
	big.resized.connect(func() -> void:
		var beside: float = maxf(30.0, (big.size.x - BIG_WIDTH) / 2.0)
		shade.offset_left = beside
		shade.offset_right = -beside)
	shade.mouse_filter = Control.MOUSE_FILTER_STOP
	shade.gui_input.connect(_on_big_input)
	big.add_child(shade)
	shade.add_child(_shadow_of(shade))
	var row := HBoxContainer.new()
	row.name = "Row"
	# A finger or the mouse over the card reaches the book under it, which leans the card (_on_big_input).
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.set_anchors_preset(Control.PRESET_FULL_RECT)
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 62)
	big.add_child(row)
	var holder := Control.new()
	holder.name = "CardSpot"
	holder.custom_minimum_size = CardView.DESIGN * BIG_SCALE
	holder.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_child(holder)
	big_glow = TextureRect.new()
	big_glow.name = "Glow"
	big_glow.texture = ShopRoom.soft_spot()
	big_glow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	big_glow.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	big_glow.size = CardView.DESIGN * BIG_SCALE * Vector2(2.3, 1.7)
	big_glow.position = (holder.custom_minimum_size - big_glow.size) / 2.0
	holder.add_child(big_glow)
	# The large pocket it was taken out of.
	var pocket: ColorRect = _pocket("big", holder.custom_minimum_size + Vector2(34.0, 34.0))
	pocket.position = Vector2(-17.0, -17.0)
	holder.add_child(pocket)
	big_card = CardView.new()
	big_card.scale = Vector2.ONE * BIG_SCALE
	big_card.pivot_offset = Vector2.ZERO
	big_card.name = "BigCard"
	holder.add_child(big_card)
	# What there is to say about it, on a sheet of paper beside it.
	var sheet: PanelContainer = MenuLook.card("Sheet", 440.0)
	sheet.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(sheet)
	var side := VBoxContainer.new()
	side.name = "Side"
	side.custom_minimum_size = Vector2(440.0, 0.0)
	side.add_theme_constant_override("separation", 20)
	sheet.add_child(side)
	big_name = MenuLook.rounded(MenuLook.ink("Name", "", 58))
	big_name.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side.add_child(big_name)
	big_have = MenuLook.ink("Have", "", LINE_SIZE + 4)
	big_have.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	side.add_child(big_have)
	versions_box = GridContainer.new()
	versions_box.name = "Versions"
	versions_box.columns = 2
	versions_box.add_theme_constant_override("h_separation", GAP)
	versions_box.add_theme_constant_override("v_separation", GAP)
	side.add_child(versions_box)
	close_big_button = Button.new()
	close_big_button.name = "CloseCard"
	close_big_button.text = "Close"
	close_big_button.custom_minimum_size = Vector2(440.0, 110.0)
	close_big_button.pressed.connect(close_big)
	side.add_child(close_big_button)


## Shows titan `id`'s card big, in its most special version.
func open_big(id: String) -> void:
	var t: GameTitans.Titan = titans.get_titan(id)
	if t == null or owned.get(id, 0) <= 0:
		return
	_drop_leaf()
	big_id = id
	_slot_before_big = id
	var have: int = owned[id]
	big_name.text = t.name
	big_have.text = HAVE_TEXT % have
	for child: Node in versions_box.get_children():
		versions_box.remove_child(child)
		child.queue_free()
	var looks: Dictionary[String, int] = BinderBook.versions_of(save, id)
	for look: String in looks:
		var b := Button.new()
		b.name = look
		b.text = "%s x%d" % [PackPrints.NAMES[look], looks[look]]
		b.custom_minimum_size = Vector2(214.0, 80.0)
		b.add_theme_font_size_override("font_size", 26)
		b.pressed.connect(show_version.bind(look))
		versions_box.add_child(b)
	show_version(BinderBook.best_version(save, id))
	page_box.visible = false
	big.visible = true
	big_card.light = Vector2.ZERO
	big_card.alive = true
	var spot: Control = big_card.get_parent() as Control
	spot.scale = Vector2.ONE * 0.9
	MenuLook.swell(spot, 1.0, MenuLook.ARRIVE_TIME)
	_link_big_focus()
	pages_changed.emit()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(close_big_button)


## Shows the big card in one of the versions the player has of it.
func show_version(look: String) -> void:
	var t: GameTitans.Titan = titans.get_titan(big_id)
	if t == null:
		return
	big_card.show_titan(t, look, _number(t), titans.count())
	big_glow.modulate = Color(PackShow.TIER_COLORS[PackShow.tier(look, t.rarity)], 0.5)
	for b: Node in versions_box.get_children():
		var face: String = "sun" if b.name == look else "paper"
		(b as Button).add_theme_stylebox_override("normal", MenuLook.paper(face))
		(b as Button).add_theme_stylebox_override("hover", MenuLook.paper("sun_bright" if b.name == look else "bright"))


## The big card leans to a finger or the mouse on it, and lies straight again after.
func _on_big_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch and not event.is_pressed():
		big_card.light = Vector2.ZERO
	elif event is InputEventMouseMotion or event is InputEventScreenDrag or event is InputEventScreenTouch:
		var at: Vector2 = big_card.get_global_transform().affine_inverse() * ((big.get_node("Shade") as Control).get_global_transform() * (event.get("position") as Vector2))
		var from: Vector2 = at / CardView.DESIGN - Vector2(0.5, 0.5)
		big_card.light = from if maxf(absf(from.x), absf(from.y)) < 0.62 else Vector2.ZERO


## The versions sit two to a row with Close under them.
func _link_big_focus() -> void:
	var looks: Array[Node] = versions_box.get_children()
	var n: int = looks.size()
	for i: int in n:
		var b: Control = looks[i] as Control
		var left: Control = looks[i - 1] as Control if i % 2 == 1 else b
		var right: Control = looks[i + 1] as Control if i % 2 == 0 and i + 1 < n else b
		var up: Control = looks[i - 2] as Control if i >= 2 else b
		var down: Control = looks[i + 2] as Control if i + 2 < n else close_big_button
		_point(b, left, right, up, down)
	var above: Control = looks[n - 1] as Control if n > 0 else close_big_button
	_point(close_big_button, close_big_button, close_big_button, above, close_big_button)


func is_big_open() -> bool:
	return big.visible


func close_big() -> void:
	if not big.visible:
		return
	big.visible = false
	big_card.alive = false
	big_id = ""
	page_box.visible = true
	pages_changed.emit()
	if GameInput.of(self).wants_highlight():
		var back_to: Button = slot_of(_slot_before_big)
		ScreenKit.focus_soon(back_to if back_to != null else first_focus())


## For PauseMenu: cancel closes the big card before the page.
func cancel_step() -> bool:
	if big.visible:
		close_big()
		return true
	return false


func first_focus() -> Control:
	if big.visible:
		return close_big_button
	return slot_at(0) if slot_at(0) != null else filters.active
