class_name ShopPanel
extends PanelContainer
## The shop's counter: every item of GameItems in a row, its 3D model turning (ItemPicture), what it
## does, how many the player has and a Buy button with its price and the coin; the player's coins and
## balls on top (Purse). A Buy that the coins do not cover is greyed (its words still dark and
## readable) and says how many coins it needs; every Buy is the same width, whatever it says. A buy
## makes the item jump, its count flash and the purse count down. Each buy is written at once
## (Party.persist). Done (or cancel, which the screen it is on passes to close()) closes it.
## Touch, mouse, keyboard and controller: buttons only; the highlight shows for keys and controllers.

signal closed

## Size of each item's turning picture, and how fast it turns (radians a second).
const PICTURE: int = 112
const TURN_SPEED: float = 0.8
## Every Buy button's size: wide enough for "Need 300 more" and the coin.
const BUY_SIZE: Vector2 = Vector2(380.0, 96.0)
## The coin on the Buy buttons (pixels).
const COIN_ICON: int = 44
## Greyed button words: dark on the grey, so they can be read.
const GREYED_INK: Color = Color(0.3, 0.32, 0.4)
## How long a bought item's count stays gold.
const FLASH_TIME: float = 0.9

var party: Party
var purse: Purse
var coin_view: SubViewport
var note: Label
var rows: VBoxContainer
var done_button: Button
var _flash: Dictionary[String, Tween] = {}


static func make(of_party: Party) -> ShopPanel:
	var panel := ShopPanel.new()
	panel.party = of_party
	panel._build()
	return panel


func _build() -> void:
	name = "Shop"
	add_theme_stylebox_override("panel", GameTheme.box(Color(GameTheme.NIGHT, 0.96), GameTheme.CREAM, 6))
	custom_minimum_size = Vector2(980.0, 0.0)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 10)
	add_child(column)
	# One still coin, drawn into a texture every Buy button shows: drawn once each time the counter
	# opens (open()), never while it is closed.
	coin_view = ItemPicture.make_view("coin", COIN_ICON)
	coin_view.name = "CoinIcon"
	coin_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(coin_view)
	var top := HBoxContainer.new()
	var title := Label.new()
	title.text = "Benny's counter"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(title)
	purse = Purse.make()
	purse.wanted = true
	top.add_child(purse)
	column.add_child(top)
	rows = VBoxContainer.new()
	rows.name = "Rows"
	rows.add_theme_constant_override("separation", 8)
	column.add_child(rows)
	for item: String in GameItems.ORDER:
		rows.add_child(_row(item))
	note = Label.new()
	note.name = "Note"
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(900.0, 0.0)
	note.add_theme_font_size_override("font_size", 30)
	column.add_child(note)
	done_button = Button.new()
	done_button.name = "Done"
	done_button.text = "Done"
	done_button.custom_minimum_size = Vector2(0.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	done_button.pressed.connect(close)
	column.add_child(done_button)
	refresh()


func _row(item: String) -> Control:
	var row := HBoxContainer.new()
	row.name = item.to_pascal_case().replace("-", "")
	row.add_theme_constant_override("separation", 18)
	var picture: ItemPicture = ItemPicture.make(item, PICTURE, TURN_SPEED)
	row.add_child(picture)
	var words := VBoxContainer.new()
	words.name = "Words"
	words.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	words.alignment = BoxContainer.ALIGNMENT_CENTER
	var line := HBoxContainer.new()
	line.name = "Line"
	line.add_theme_constant_override("separation", 24)
	var name_label := Label.new()
	name_label.name = "Name"
	name_label.text = GameItems.title(item)
	line.add_child(name_label)
	var have := Label.new()
	have.name = "Have"
	have.add_theme_font_size_override("font_size", 28)
	have.size_flags_vertical = Control.SIZE_SHRINK_END
	line.add_child(have)
	words.add_child(line)
	var says := Label.new()
	says.text = GameItems.says(item)
	says.name = "Says"
	says.add_theme_font_size_override("font_size", 28)
	words.add_child(says)
	row.add_child(words)
	var buy_button := Button.new()
	buy_button.name = "Buy"
	buy_button.custom_minimum_size = BUY_SIZE
	buy_button.clip_text = true
	buy_button.icon = coin_view.get_texture()
	buy_button.icon_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	buy_button.expand_icon = false
	buy_button.add_theme_color_override("font_disabled_color", GREYED_INK)
	buy_button.add_theme_color_override("icon_disabled_color", Color(1.0, 1.0, 1.0, 0.6))
	buy_button.pressed.connect(buy.bind(item))
	row.add_child(buy_button)
	return row


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)


## The first key or controller press after a tap or click brings the highlight back (and buys nothing).
func _on_kind_changed(_kind: String) -> void:
	if visible and GameInput.of(self).wants_highlight() and get_viewport().gui_get_focus_owner() == null:
		highlight()


## The Buy button of an item.
func buy_button(item: String) -> Button:
	return rows.get_node("%s/Buy" % item.to_pascal_case().replace("-", "")) as Button


## Shows the coins, each item's count, and greys what the coins do not cover.
func refresh() -> void:
	purse.show_counts(party.coins, party.balls)
	for item: String in GameItems.ORDER:
		var row: Control = _row_of(item)
		(row.get_node("Words/Line/Have") as Label).text = "You have %d" % party.item_count(item)
		var b: Button = row.get_node("Buy") as Button
		var short: int = GameItems.price(item) - party.coins
		b.disabled = short > 0
		b.text = "Buy  %d" % GameItems.price(item) if short <= 0 else "Need %d more" % short


func _row_of(item: String) -> Control:
	return rows.get_node(item.to_pascal_case().replace("-", "")) as Control


## The bought item jumps and its count flashes gold.
func _show_bought(item: String) -> void:
	var row: Control = _row_of(item)
	(row.get_node("Picture") as ItemPicture).pop()
	var have: Label = row.get_node("Words/Line/Have") as Label
	if _flash.has(item):
		_flash[item].kill()
	have.add_theme_color_override("font_color", GameTheme.SUN)
	var tween: Tween = create_tween()
	tween.tween_interval(FLASH_TIME)
	tween.tween_callback(have.remove_theme_color_override.bind("font_color"))
	_flash[item] = tween


## Buys one and writes it at once.
func buy(item: String) -> void:
	if not party.buy(item, 1):
		note.text = "You need more coins. Win fights in the wild to earn some!"
		return
	var result: Error = party.persist()
	note.text = "You bought a %s!" % GameItems.title(item) if result == OK else "This could not be saved."
	var had_focus: bool = get_viewport().gui_get_focus_owner() == buy_button(item)
	refresh()
	if result == OK:
		_show_bought(item)
	# A button that just went grey loses the highlight: give it to Done.
	if had_focus and buy_button(item).disabled:
		done_button.grab_focus.call_deferred()


## Opens it (fresh counts) and, for keys and controllers, highlights the first Buy the coins cover.
func open() -> void:
	note.text = ""
	# Coins won since it was last open are not a buy: the purse takes them without counting.
	purse.show_counts(party.coins, party.balls, true)
	refresh()
	coin_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	visible = true
	reset_size()
	set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_MINSIZE)
	if GameInput.of(self).wants_highlight():
		highlight()


func highlight() -> void:
	for item: String in GameItems.ORDER:
		if not buy_button(item).disabled:
			ScreenKit.focus_soon(buy_button(item))
			return
	ScreenKit.focus_soon(done_button)


func close() -> void:
	if not visible:
		return
	visible = false
	closed.emit()
