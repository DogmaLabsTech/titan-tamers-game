extends SceneBuilder
## Builds scenes/multiplayer/multiplayer.tscn, the Multiplayer screen: a start view (your name, Host,
## or type the host's number on a number pad and Join), a lobby view (the game's number, the
## players with their teams and Trade and Fight buttons, Say hi, Leave), an ask view (someone asks
## you, or you wait for their answer), a trade view (pick what you give, see what you get, Confirm)
## and a fight view (pick your lead, then moves, until someone wins). Run: godot --headless --script scenes/multiplayer/build_multiplayer.gd

const SCENE_PATH: String = "res://scenes/multiplayer/multiplayer.tscn"
const FIELD_HEIGHT: float = 84.0
const KEY_SIZE: Vector2 = Vector2(150.0, 68.0)
const CARD_WIDTH: float = 560.0
const VIEW_TOP: float = 172.0
const VIEW_BOTTOM: float = 24.0
const WIDE_BUTTON: Vector2 = Vector2(360.0, 120.0)
## The scroll boxes the fighter lists sit in (the lists themselves are filled by the screen).
const LIST_SIZE: Vector2 = Vector2(1180.0, 360.0)
const STATUS_LINE: float = 48.0


func _initialize() -> void:
	var color: Color = GameTheme.SECTION_COLORS["multiplayer"]
	var root := Control.new()
	root.name = "Multiplayer"
	root.set_script(load("res://scripts/multiplayer/multiplayer.gd"))
	var screen: SectionScreen = root as SectionScreen
	screen.section = "multiplayer"
	screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	screen.add_child(ScreenKit.backdrop(color.lightened(0.25), color.darkened(0.35)))
	screen.add_child(ScreenKit.title(GameRouter.TITLES["multiplayer"]))
	screen.add_child(_start_view())
	screen.add_child(_lobby_view())
	screen.add_child(_ask_view())
	screen.add_child(_trade_view())
	screen.add_child(_fight_view())
	screen.add_child(ScreenKit.back_button())
	save_scene(root, SCENE_PATH)


func _view(view_name: String) -> VBoxContainer:
	var v := VBoxContainer.new()
	v.name = view_name
	v.unique_name_in_owner = true
	v.set_anchors_preset(Control.PRESET_FULL_RECT)
	v.offset_top = VIEW_TOP
	v.offset_left = ScreenKit.MARGIN
	v.offset_right = -ScreenKit.MARGIN
	v.offset_bottom = -VIEW_BOTTOM
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	v.add_theme_constant_override("separation", 16)
	return v


func _start_view() -> VBoxContainer:
	var v: VBoxContainer = _view("StartView")
	var name_row := HBoxContainer.new()
	name_row.name = "NameRow"
	name_row.alignment = BoxContainer.ALIGNMENT_CENTER
	name_row.add_theme_constant_override("separation", 20)
	name_row.add_child(_label("NameLabel", "Your name"))
	var field: LineEdit = _field("NameField", "Your name")
	field.max_length = LobbySession.MAX_NAME
	field.custom_minimum_size.x = 520.0
	name_row.add_child(field)
	v.add_child(name_row)

	var message: Label = _label("Message", "")
	message.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	message.custom_minimum_size.x = CARD_WIDTH * 2.0
	message.visible = false
	v.add_child(message)

	var cards := HBoxContainer.new()
	cards.name = "Cards"
	cards.alignment = BoxContainer.ALIGNMENT_CENTER
	cards.add_theme_constant_override("separation", 40)
	cards.add_child(_host_card())
	cards.add_child(_join_card())
	v.add_child(cards)
	return v


func _host_card() -> PanelContainer:
	var card: PanelContainer = _card("HostCard")
	var box: VBoxContainer = card.get_child(0) as VBoxContainer
	box.add_child(_ink(_label("HostHeading", "Host a game")))
	var hint: Label = _ink(_label("HostHint", "You get a number. Friends type it in to join you."))
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(hint)
	box.add_child(_button("HostButton", "Host", Vector2(0.0, float(GameTheme.BUTTON_MIN_HEIGHT))))
	return card


func _join_card() -> PanelContainer:
	var card: PanelContainer = _card("JoinCard")
	var box: VBoxContainer = card.get_child(0) as VBoxContainer
	box.add_child(_ink(_label("JoinHeading", "Join a game")))
	var code: LineEdit = _field("CodeField", "The host's number")
	code.max_length = JoinCode.MAX_LENGTH
	code.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_NUMBER
	code.alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(code)
	var pad := GridContainer.new()
	pad.name = "Keypad"
	pad.unique_name_in_owner = true
	pad.columns = 3
	pad.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	pad.add_theme_constant_override("h_separation", 12)
	pad.add_theme_constant_override("v_separation", 12)
	for digit: String in ["1", "2", "3", "4", "5", "6", "7", "8", "9"]:
		pad.add_child(_key("Key" + digit, digit))
	pad.add_child(_key("KeyDelete", "Del"))
	pad.add_child(_key("Key0", "0"))
	var join: Button = _key("JoinButton", "Join")
	join.unique_name_in_owner = true
	pad.add_child(join)
	box.add_child(pad)
	return card


func _lobby_view() -> VBoxContainer:
	var v: VBoxContainer = _view("LobbyView")
	v.visible = false
	var code: Label = _label("CodeLabel", "")
	code.theme_type_variation = "HeadingLabel"
	v.add_child(code)
	var hint: Label = _label("CodeHint", "")
	hint.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(hint)
	# Two players a row, so four fit with their teams on the iPad's 4:3 screen.
	var list := GridContainer.new()
	list.name = "PlayerList"
	list.unique_name_in_owner = true
	list.columns = 2
	list.add_theme_constant_override("h_separation", 16)
	list.add_theme_constant_override("v_separation", 16)
	list.custom_minimum_size.x = CARD_WIDTH * 2.0
	list.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	v.add_child(list)
	var buttons := HBoxContainer.new()
	buttons.name = "LobbyButtons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 40)
	var button_size := Vector2(360.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	buttons.add_child(_button("SayHiButton", "Say hi", button_size))
	buttons.add_child(_button("LeaveButton", "Leave", button_size))
	v.add_child(buttons)
	var said: Label = _label("SaidLog", "")
	said.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(said)
	var note: Label = _label("DealNote", "")
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size.x = CARD_WIDTH * 2.0
	note.visible = false
	v.add_child(note)
	return v


func _ask_view() -> VBoxContainer:
	var v: VBoxContainer = _view("AskView")
	v.visible = false
	var card: PanelContainer = _card("AskCard")
	card.custom_minimum_size.x = CARD_WIDTH * 2.0
	card.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var box: VBoxContainer = card.get_child(0) as VBoxContainer
	var text: Label = _ink(_label("AskText", ""))
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(text)
	var buttons := HBoxContainer.new()
	buttons.name = "AskButtons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 40)
	buttons.add_child(_button("YesButton", "Yes!", WIDE_BUTTON))
	buttons.add_child(_button("NoButton", "No, thanks", WIDE_BUTTON))
	box.add_child(buttons)
	v.add_child(card)
	return v


func _trade_view() -> VBoxContainer:
	var v: VBoxContainer = _view("TradeView")
	v.visible = false
	var heading: Label = _label("TradeHeading", "Trade")
	heading.theme_type_variation = "HeadingLabel"
	v.add_child(heading)
	v.add_child(_label("GiveLabel", "Pick a titan to give"))
	var give: ScrollContainer = _scroll_list("GiveScroll", "GiveList", 3)
	give.custom_minimum_size.y -= STATUS_LINE  # Room for a second line of TradeStatus (DealDesk.TOO_OLD with long names).
	v.add_child(give)
	var get_card: PanelContainer = _card("GetCard")
	get_card.custom_minimum_size.x = CARD_WIDTH * 2.0
	get_card.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var get_text: Label = _ink(_label("GetText", ""))
	get_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	(get_card.get_child(0) as VBoxContainer).add_child(get_text)
	v.add_child(get_card)
	var status: Label = _label("TradeStatus", "")
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.custom_minimum_size.x = CARD_WIDTH * 2.0
	v.add_child(status)
	var buttons := HBoxContainer.new()
	buttons.name = "TradeButtons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 40)
	buttons.add_child(_button("ConfirmButton", "Confirm", WIDE_BUTTON))
	buttons.add_child(_button("StopTradeButton", "Stop", WIDE_BUTTON))
	v.add_child(buttons)
	return v


func _fight_view() -> VBoxContainer:
	var v: VBoxContainer = _view("FightView")
	v.visible = false
	var heading: Label = _label("FightHeading", "Friendly fight")
	heading.theme_type_variation = "HeadingLabel"
	v.add_child(heading)
	var status: Label = _label("FightStatus", "")
	status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	status.custom_minimum_size.x = CARD_WIDTH * 2.0
	v.add_child(status)
	v.add_child(_scroll_list("LeadScroll", "LeadList", 3))
	var cards := HBoxContainer.new()
	cards.name = "FightCards"
	cards.unique_name_in_owner = true
	cards.alignment = BoxContainer.ALIGNMENT_CENTER
	cards.add_theme_constant_override("separation", 40)
	for side: String in ["Mine", "Theirs"]:
		var card: PanelContainer = _card(side + "Card")
		var box: VBoxContainer = card.get_child(0) as VBoxContainer
		var who: Label = _ink(_label(side + "Name", ""))
		who.clip_text = true
		who.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
		box.add_child(who)
		var bar := ProgressBar.new()
		bar.name = side + "Health"
		bar.unique_name_in_owner = true
		bar.custom_minimum_size.y = 36.0
		bar.show_percentage = false
		bar.max_value = 1.0
		bar.step = 0.001
		box.add_child(bar)
		box.add_child(_ink(_label(side + "Hp", "")))
		cards.add_child(card)
	v.add_child(cards)
	var moves := GridContainer.new()
	moves.name = "MoveList"
	moves.unique_name_in_owner = true
	moves.columns = 3
	moves.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	moves.add_theme_constant_override("h_separation", 24)
	moves.add_theme_constant_override("v_separation", 16)
	v.add_child(moves)
	var log_label: Label = _label("FightLog", "")
	log_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	log_label.custom_minimum_size.x = CARD_WIDTH * 2.0
	v.add_child(log_label)
	var buttons := HBoxContainer.new()
	buttons.name = "FightButtons"
	buttons.alignment = BoxContainer.ALIGNMENT_CENTER
	buttons.add_theme_constant_override("separation", 40)
	buttons.add_child(_button("GiveUpButton", "Give up", WIDE_BUTTON))
	buttons.add_child(_button("FightDoneButton", "Back to the lobby", Vector2(480.0, 120.0)))
	v.add_child(buttons)
	return v


## A scroll box holding a grid the screen fills with one button per fighter.
func _scroll_list(scroll_name: String, list_name: String, columns: int) -> ScrollContainer:
	var scroll: ScrollContainer = ScreenKit.scroll_list(scroll_name)
	scroll.unique_name_in_owner = true
	scroll.custom_minimum_size = LIST_SIZE
	scroll.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var grid := GridContainer.new()
	grid.name = list_name
	grid.unique_name_in_owner = true
	grid.columns = columns
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 16)
	scroll.add_child(grid)
	return scroll


func _card(card_name: String) -> PanelContainer:
	var card := PanelContainer.new()
	card.name = card_name
	card.custom_minimum_size.x = CARD_WIDTH
	var box := VBoxContainer.new()
	box.name = "Box"
	box.add_theme_constant_override("separation", 20)
	card.add_child(box)
	return card


func _label(label_name: String, text: String) -> Label:
	var l := Label.new()
	l.name = label_name
	l.unique_name_in_owner = true
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Dark text without the outline, for labels on the white cards.
func _ink(l: Label) -> Label:
	l.add_theme_color_override("font_color", GameTheme.INK)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_constant_override("shadow_offset_y", 0)
	return l


func _field(field_name: String, placeholder: String) -> LineEdit:
	var f := LineEdit.new()
	f.name = field_name
	f.unique_name_in_owner = true
	f.placeholder_text = placeholder
	f.custom_minimum_size.y = FIELD_HEIGHT
	return f


func _button(button_name: String, text: String, min_size: Vector2) -> Button:
	var b := Button.new()
	b.name = button_name
	b.unique_name_in_owner = true
	b.text = text
	b.custom_minimum_size = min_size
	b.focus_mode = Control.FOCUS_ALL
	return b


func _key(key_name: String, text: String) -> Button:
	return _button(key_name, text, KEY_SIZE)
