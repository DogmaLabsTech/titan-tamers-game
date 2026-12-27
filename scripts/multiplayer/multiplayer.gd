class_name MultiplayerScreen
extends SectionScreen
## The Multiplayer screen: host a game or join one with the host's number, then the shared lobby
## (everyone's name and team, a "Say hi" test message, Leave), and from another player's row a trade
## or a friendly fight with them. The network side is LobbySession, a trade's or fight's steps are
## DealDesk's; this script only shows them. Leave and every problem (wrong number, host left, other version)
## come back to the start view with a plain message. Back leaves the lobby and goes to the menu.

const DEVICE_NAMES: Dictionary[String, String] = {
	GameInput.IPAD: "iPad player",
	GameInput.ROG: "ROG player",
	GameInput.PC: "PC player",
}
const SAYING_TEXTS: Dictionary[String, String] = {"hi": "%s says hi!"}
const MAX_SAID_LINES: int = 3
## Two rows side by side, a little wider than the builder's CARD_WIDTH * 2 (room for Trade and Fight).
const ROW_WIDTH: float = 620.0
const LOOKING: String = "Looking for the game..."
## Fighter and move buttons in the trade and fight views.
const PICK_SIZE: Vector2 = Vector2(372.0, 112.0)
const PICK_FONT: int = 28
## Trade and Fight on another player's row.
const ACTION_SIZE: Vector2 = Vector2(116.0, 54.0)
const FIGHT_LOG_LINES: int = 3
## Lines of a player's team on their row, at most.
const TEAM_LINES: int = 3
const ASK_TEXTS: Dictionary[String, String] = {
	DealDesk.TRADE: "%s wants to trade titans with you!",
	DealDesk.FIGHT: "%s wants a friendly fight with you! Nothing is won or lost.",
}
const WAIT_TEXT: String = "Waiting for %s to say yes..."

## The network side (tests set its address and port before pressing Host or Join).
var session: LobbySession

var _said_lines: PackedStringArray = []
## This player's side of trades and fights while in a lobby (null outside one).
var desk: DealDesk
## What the desk said last (shown in the lobby, or with the start view's message when the lobby closed).
var _deal_note: String = ""

@onready var start_view: Control = %StartView
@onready var lobby_view: Control = %LobbyView
@onready var name_field: LineEdit = %NameField
@onready var message: Label = %Message
@onready var host_button: Button = %HostButton
@onready var code_field: LineEdit = %CodeField
@onready var keypad: GridContainer = %Keypad
@onready var join_button: Button = %JoinButton
@onready var code_label: Label = %CodeLabel
@onready var code_hint: Label = %CodeHint
@onready var player_list: GridContainer = %PlayerList
@onready var say_hi_button: Button = %SayHiButton
@onready var leave_button: Button = %LeaveButton
@onready var said_log: Label = %SaidLog
@onready var deal_note: Label = %DealNote
@onready var ask_view: Control = %AskView
@onready var ask_text: Label = %AskText
@onready var yes_button: Button = %YesButton
@onready var no_button: Button = %NoButton
@onready var trade_view: Control = %TradeView
@onready var trade_heading: Label = %TradeHeading
@onready var give_list: GridContainer = %GiveList
@onready var get_text: Label = %GetText
@onready var trade_status: Label = %TradeStatus
@onready var confirm_button: Button = %ConfirmButton
@onready var stop_trade_button: Button = %StopTradeButton
@onready var fight_view: Control = %FightView
@onready var fight_heading: Label = %FightHeading
@onready var fight_status: Label = %FightStatus
@onready var lead_scroll: Control = %LeadScroll
@onready var lead_list: GridContainer = %LeadList
@onready var fight_cards: Control = %FightCards
@onready var move_list: GridContainer = %MoveList
@onready var fight_log: Label = %FightLog
@onready var give_up_button: Button = %GiveUpButton
@onready var fight_done_button: Button = %FightDoneButton


func _ready() -> void:
	super()
	session = LobbySession.new()
	session.name = "Session"
	add_child(session)
	session.joined.connect(_on_joined)
	session.players_changed.connect(_show_players)
	session.said.connect(_on_said)
	session.ended.connect(_show_start)
	var save: GameSave = GameSave.of(self)
	name_field.text = HeroName.of(save) if HeroName.is_set(save) else str(DEVICE_NAMES.get(GameInput.of(self).device, "Player"))
	host_button.pressed.connect(_on_host_pressed)
	join_button.pressed.connect(_on_join_pressed)
	code_field.text_changed.connect(_on_code_typed)
	code_field.text_submitted.connect(func(_text: String) -> void: _on_join_pressed())
	for key: Node in keypad.get_children():
		if key != join_button:
			(key as Button).pressed.connect(_on_key_pressed.bind(key as Button))
	say_hi_button.pressed.connect(func() -> void: session.say("hi"))
	leave_button.pressed.connect(_on_leave_pressed)
	yes_button.pressed.connect(func() -> void: desk.answer(true))
	no_button.pressed.connect(func() -> void:
		if desk.stage == DealDesk.Stage.ASKED:
			desk.answer(false)
		else:
			desk.cancel())
	confirm_button.pressed.connect(func() -> void: desk.confirm())
	stop_trade_button.pressed.connect(func() -> void: desk.cancel())
	give_up_button.pressed.connect(func() -> void: desk.cancel())
	fight_done_button.pressed.connect(func() -> void: desk.close())
	ScreenKit.highlight_when_wanted(host_button)
	GameInput.of(self).kind_changed.connect(_on_input_kind_changed)


## Leaving the screen lets go of the deals too (their links would keep them, and the player's titans, in memory).
func _exit_tree() -> void:
	_drop_desk()


## A player who picks up the controller (or keyboard) in the lobby or while joining gets the
## highlight back on the view's first button.
func _on_input_kind_changed(_kind: String) -> void:
	if get_viewport().gui_get_focus_owner() == null:
		_focus_if_wanted(_first_button())


func _first_button() -> Control:
	if ask_view.visible:
		return yes_button if yes_button.visible else no_button
	if trade_view.visible:
		return _first_enabled([give_list, confirm_button, stop_trade_button])
	if fight_view.visible:
		return _first_enabled([lead_list, move_list, fight_done_button, give_up_button])
	if lobby_view.visible:
		return say_hi_button
	if host_button.disabled:
		return find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control
	return host_button


## The first visible, enabled button among `places` (a button, or a list of them).
func _first_enabled(places: Array) -> Control:
	for place: Control in places:
		var buttons: Array = [place] if place is Button else place.get_children()
		for b: Variant in buttons:
			if b is Button and (b as Button).is_visible_in_tree() and not (b as Button).disabled:
				return b
	return find_child(ScreenKit.BACK_BUTTON_NAME, true, false) as Control


## Shows the start view, with `text` as the message (none when empty). A trade or fight still going
## ends here (as if the other left), and what it says is shown too.
func _show_start(text: String = "") -> void:
	_deal_note = ""
	_drop_desk()
	if not _deal_note.is_empty():
		text = _deal_note if text.is_empty() else text + "\n" + _deal_note
	_show_only(start_view)
	_set_start_buttons_enabled(true)
	_show_message(text)
	_focus_if_wanted(host_button)


func _show_message(text: String) -> void:
	message.text = text
	message.visible = not text.is_empty()


func _set_start_buttons_enabled(enabled: bool) -> void:
	host_button.disabled = not enabled
	for key: Node in keypad.get_children():
		(key as Button).disabled = not enabled


func _on_host_pressed() -> void:
	var problem: String = session.host(name_field.text, _my_team())
	if not problem.is_empty():
		_show_message(problem)


func _on_join_pressed() -> void:
	if join_button.disabled:
		return
	var problem: String = session.join(code_field.text, name_field.text, _my_team())
	if not problem.is_empty():
		_show_message(problem)
		return
	_show_message(LOOKING)
	_set_start_buttons_enabled(false)
	# The pressed key is now disabled: a controller player keeps a highlight on Back (to cancel).
	_focus_if_wanted(_first_button())


func _on_key_pressed(key: Button) -> void:
	if key.name == "KeyDelete":
		code_field.text = code_field.text.left(-1)
	elif code_field.text.length() < JoinCode.MAX_LENGTH:
		code_field.text += key.text
	code_field.caret_column = code_field.text.length()


## Keeps only digits in the number field (the number pad and a keyboard both type there).
func _on_code_typed(text: String) -> void:
	var digits: String = ""
	for c: String in text:
		if c >= "0" and c <= "9":
			digits += c
	if digits != text:
		code_field.text = digits
		code_field.caret_column = digits.length()


func _on_leave_pressed() -> void:
	session.leave()
	_show_start()


## Back (the button, B, Escape) during a trade or fight steps back out of it: No, Stop, Give up, or
## back to the lobby after a fight. Only from the lobby or the start view does it leave the screen.
func _on_back_pressed() -> void:
	if not _step_out_of_deal():
		super._on_back_pressed()


## B or Escape: the router would leave the screen, so a deal takes it first.
func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and _in_deal():
		get_viewport().set_input_as_handled()
		_step_out_of_deal()


func _in_deal() -> bool:
	return desk != null and desk.stage != DealDesk.Stage.NONE and session.is_in_lobby()


## True when Back was used up by a deal.
func _step_out_of_deal() -> bool:
	if not _in_deal():
		return false
	match desk.stage:
		DealDesk.Stage.ASKED:
			desk.answer(false)
		DealDesk.Stage.OVER:
			desk.close()
		_:
			desk.cancel()
	return true


func _drop_desk() -> void:
	if desk == null:
		return
	desk.detach()
	desk = null


func _show_only(view: Control) -> void:
	for v: Control in [start_view, lobby_view, ask_view, trade_view, fight_view]:
		v.visible = v == view


func _on_joined() -> void:
	_show_only(lobby_view)
	_said_lines.clear()
	said_log.text = ""
	_show_deal_note("")
	_drop_desk()
	desk = DealDesk.make(Party.open(GameSave.of(self), GameTitans.of(self)), GameTitans.of(self))
	desk.changed.connect(_show_deal)
	desk.told.connect(_on_told)
	desk.attach(session)
	if session.is_listening():
		var codes: PackedStringArray = session.codes()
		code_label.text = "Game number: " + JoinCode.pretty(codes[0])
		var hint: String = "Friends open Multiplayer and type this number."
		for other: String in codes.slice(1):
			hint += "\nOn %s: %s" % [JoinCode.network_name(other), JoinCode.pretty(other)]
		code_hint.text = hint
	else:
		code_label.text = "You joined %s's game" % _host_name()
		code_hint.text = "Waiting for everyone. Say hi!"
	_show_players()
	_focus_if_wanted(say_hi_button)


func _host_name() -> String:
	for player: Dictionary in session.player_list():
		if player["host"]:
			return str(player["name"])
	return "the host"


## Makes the rows anew. A highlight on somebody's button stays there; when that player left, it goes to Say hi.
func _show_players() -> void:
	var highlighted: Control = get_viewport().gui_get_focus_owner()
	var on_peer: int = -1
	for row: Node in player_list.get_children():
		if highlighted != null and row.is_ancestor_of(highlighted):
			on_peer = int(row.get_meta("peer"))
	for row: Node in player_list.get_children():
		player_list.remove_child(row)
		row.queue_free()
	for player: Dictionary in session.player_list():
		var row: PanelContainer = _player_row(player)
		player_list.add_child(row)
		if int(player["id"]) == on_peer:
			(row.find_child(highlighted.name, true, false) as Control).grab_focus()
			on_peer = -1
	if on_peer >= 0:
		say_hi_button.grab_focus()
	if not session.is_listening() and session.is_in_lobby():
		code_label.text = "You joined %s's game" % _host_name()


func _player_row(player: Dictionary) -> PanelContainer:
	var row := PanelContainer.new()
	row.name = "Player%d" % int(player["seat"])
	row.set_meta("peer", int(player["id"]))
	row.custom_minimum_size.x = ROW_WIDTH
	row.size_flags_vertical = Control.SIZE_FILL
	var box := VBoxContainer.new()
	row.add_child(box)
	# The name, and on another player's row Trade and Fight beside it (so four players still fit on
	# the iPad); the team below, the row's full width.
	var top := HBoxContainer.new()
	top.name = "Top"
	top.add_theme_constant_override("separation", 10)
	box.add_child(top)
	var who: String = str(player["name"])
	if player["host"]:
		who += " (host)"
	if player["me"]:
		who += " (you)"
	var name_label := Label.new()
	name_label.name = "PlayerName"
	name_label.text = who
	name_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	name_label.clip_text = true
	name_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	top.add_child(_ink(name_label))
	if not player["me"]:
		for kind: String in [DealDesk.TRADE, DealDesk.FIGHT]:
			var b := Button.new()
			b.name = kind.capitalize() + "Button"
			b.text = "Trade" if kind == DealDesk.TRADE else "Fight"
			b.custom_minimum_size = ACTION_SIZE
			b.add_theme_font_size_override("font_size", PICK_FONT)
			b.focus_mode = Control.FOCUS_ALL
			b.pressed.connect(_on_ask_pressed.bind(int(player["id"]), kind))
			top.add_child(b)
			_compact(b)
	var team_label := Label.new()
	team_label.name = "Team"
	team_label.text = _team_text(player["team"])
	team_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	# Six long nicknames: the end is left out, so four players still fit.
	team_label.max_lines_visible = TEAM_LINES
	team_label.text_overrun_behavior = TextServer.OVERRUN_TRIM_WORD_ELLIPSIS
	team_label.add_theme_font_size_override("font_size", 26)
	box.add_child(_ink(team_label))
	return row


## Less padding above and below the text, for the small buttons on a player's row (the theme's is
## for the big ones). The boxes come from the game's theme (the project's), so this works before the
## row is on screen.
func _compact(b: Button) -> void:
	for state: String in ["normal", "hover", "pressed", "disabled", "focus", "hover_pressed"]:
		if not b.has_theme_stylebox(state):
			continue
		var box: StyleBox = b.get_theme_stylebox(state).duplicate()
		box.content_margin_top = 4.0
		box.content_margin_bottom = 4.0
		b.add_theme_stylebox_override(state, box)


## Dark text without the outline, for labels on the white rows.
func _ink(l: Label) -> Label:
	l.add_theme_color_override("font_color", GameTheme.INK)
	l.add_theme_constant_override("outline_size", 0)
	l.add_theme_constant_override("shadow_offset_y", 0)
	return l


func _team_text(team: Array) -> String:
	if team.is_empty():
		return "No titans yet"
	var titans: GameTitans = GameTitans.of(self)
	var names: PackedStringArray = []
	for member: Dictionary in team:
		var nickname: String = str(member.get("nickname", ""))
		var titan: GameTitans.Titan = titans.get_titan(str(member.get("id", "")))
		var species: String = titan.name if titan != null else "?"
		names.append(species if nickname.is_empty() else "%s (%s)" % [nickname, species])
	return ", ".join(names)


func _on_said(player_name: String, what: String) -> void:
	_said_lines.append(SAYING_TEXTS.get(what, "%s says something") % player_name)
	if _said_lines.size() > MAX_SAID_LINES:
		_said_lines = _said_lines.slice(_said_lines.size() - MAX_SAID_LINES)
	said_log.text = "\n".join(_said_lines)


func _on_ask_pressed(peer: int, kind: String) -> void:
	if desk == null:
		return
	var problem: String = desk.ask(peer, kind)
	if not problem.is_empty():
		_show_deal_note(problem)


func _on_told(text: String) -> void:
	_deal_note = text
	_show_deal_note(text)


func _show_deal_note(text: String) -> void:
	deal_note.text = text
	deal_note.visible = not text.is_empty()


## Shows the view for the desk's stage: the lobby, the question, the trade or the fight.
func _show_deal() -> void:
	if desk == null or not session.is_in_lobby():
		return
	var was_visible: Control = _visible_view()
	match desk.stage:
		DealDesk.Stage.NONE:
			_show_only(lobby_view)
			session.change_team(_my_team())  # A trade may have changed it.
			_show_players()
		DealDesk.Stage.ASKING, DealDesk.Stage.ASKED:
			_show_ask()
		DealDesk.Stage.PICKING, DealDesk.Stage.WAITING:
			_show_trade()
		_:
			_show_fight()
	var now_visible: Control = _visible_view()
	if now_visible != was_visible or get_viewport().gui_get_focus_owner() == null \
			or not get_viewport().gui_get_focus_owner().is_visible_in_tree() \
			or (get_viewport().gui_get_focus_owner() is Button and (get_viewport().gui_get_focus_owner() as Button).disabled):
		_focus_if_wanted(_first_button())


func _visible_view() -> Control:
	for v: Control in [start_view, lobby_view, ask_view, trade_view, fight_view]:
		if v.visible:
			return v
	return null


func _show_ask() -> void:
	_show_only(ask_view)
	var asked: bool = desk.stage == DealDesk.Stage.ASKED
	ask_text.text = (ASK_TEXTS[desk.what] if asked else WAIT_TEXT) % desk.partner_name
	yes_button.visible = asked
	no_button.text = "No, thanks" if asked else "Stop"


func _show_trade() -> void:
	_show_only(trade_view)
	trade_heading.text = "Trade with %s" % desk.partner_name
	var locked: bool = desk.stage == DealDesk.Stage.WAITING or desk.i_confirmed
	_fill_fighters(give_list, desk.party.fighters, desk.my_uid, locked, func(uid: String) -> void: desk.offer(uid))
	if desk.their_offer.is_empty():
		get_text.text = "%s is picking a titan..." % desk.partner_name
	else:
		get_text.text = "You get: %s" % _wire_text(desk.their_offer)
	confirm_button.disabled = not desk.can_confirm()
	stop_trade_button.disabled = desk.stage == DealDesk.Stage.WAITING and not desk.can_step_away()
	if desk.stage == DealDesk.Stage.WAITING:
		trade_status.text = "Both said yes! Swapping..."
	elif desk.i_confirmed:
		trade_status.text = "Waiting for %s to press Confirm..." % desk.partner_name
	elif not desk.hint.is_empty():
		trade_status.text = desk.hint
	elif desk.they_confirmed:
		trade_status.text = "%s pressed Confirm. Your turn!" % desk.partner_name
	elif desk.my_offer.is_empty():
		trade_status.text = "Tap the titan you want to give."
	else:
		trade_status.text = "Happy with it? Press Confirm."


func _show_fight() -> void:
	_show_only(fight_view)
	fight_heading.text = "Friendly fight with %s" % desk.partner_name
	var stage: DealDesk.Stage = desk.stage
	var fighting: bool = stage == DealDesk.Stage.FIGHTING or (stage == DealDesk.Stage.OVER and not desk.fighters.is_empty())
	lead_scroll.visible = stage == DealDesk.Stage.FIGHT_PICK or stage == DealDesk.Stage.FIGHT_WAIT
	fight_cards.visible = fighting
	move_list.visible = stage == DealDesk.Stage.FIGHTING
	fight_log.visible = fighting
	give_up_button.visible = stage != DealDesk.Stage.OVER
	fight_done_button.visible = stage == DealDesk.Stage.OVER
	match stage:
		DealDesk.Stage.FIGHT_PICK:
			fight_status.text = "Pick who fights for you." if desk.hint.is_empty() else desk.hint
			give_up_button.text = "Stop"
		DealDesk.Stage.FIGHT_WAIT:
			fight_status.text = "Waiting for %s to pick..." % desk.partner_name
			give_up_button.text = "Stop"
		DealDesk.Stage.FIGHTING:
			fight_status.text = "Waiting for %s..." % desk.partner_name if desk.move_sent else "Pick a move!"
			give_up_button.text = "Give up"
		DealDesk.Stage.OVER:
			fight_status.text = desk.result
	if lead_scroll.visible:
		_fill_fighters(lead_list, desk.party.team(), desk.lead_uid, stage == DealDesk.Stage.FIGHT_WAIT, func(uid: String) -> void: desk.pick_lead(uid))
	if fighting:
		_show_fighter("Mine", desk.fighters[desk.my_side])
		_show_fighter("Theirs", desk.fighters[1 - desk.my_side])
		var lines: PackedStringArray = desk.fight_lines
		fight_log.text = "\n".join(lines.slice(maxi(0, lines.size() - FIGHT_LOG_LINES)))
	if move_list.visible:
		_fill_moves()


func _show_fighter(side: String, f: Fighter) -> void:
	(fight_cards.find_child(side + "Name", true, false) as Label).text = "%s  Lv %d" % [f.title(), f.level]
	var bar: ProgressBar = fight_cards.find_child(side + "Health", true, false) as ProgressBar
	bar.value = f.health_share()
	# Coloured by the titan's type, as in a story fight.
	bar.add_theme_stylebox_override("fill", GameTheme.box(GameTheme.TYPE_COLORS.get(f.species.type, GameTheme.SKY)))
	(fight_cards.find_child(side + "Hp", true, false) as Label).text = "%d / %d" % [f.hp(), f.max_hp()]


func _fill_moves() -> void:
	var moves: Array[GameTitans.Move] = desk.my_moves()
	var names: PackedStringArray = []
	for move: GameTitans.Move in moves:
		names.append(move.name)
	# Rebuilt when the moves change (the next fight's lead has other moves, often as many).
	if move_list.get_meta("moves", PackedStringArray()) != names:
		_clear(move_list)
		move_list.set_meta("moves", names)
		for i: int in moves.size():
			var b: Button = _pick_button("Move%d" % i, moves[i].name)
			b.pressed.connect(func() -> void: desk.pick_move(i))
			move_list.add_child(b)
	for b: Node in move_list.get_children():
		(b as Button).disabled = desk.move_sent


## One button per fighter in `list`; `picked` (a uid) is marked; `locked` disables them all.
func _fill_fighters(list: GridContainer, fighters: Array[Fighter], picked: String, locked: bool, on_pick: Callable) -> void:
	var uids: PackedStringArray = []
	for f: Fighter in fighters:
		uids.append(f.uid)
	if list.get_meta("uids", PackedStringArray()) != uids:
		_clear(list)
		for f: Fighter in fighters:
			var second: String = "Lv %d" % f.level if f.nickname.is_empty() else "%s  Lv %d" % [f.species.name, f.level]
			var b: Button = _pick_button("Fighter_" + f.uid.validate_node_name(), "%s\n%s" % [f.title(), second])
			b.set_meta("uid", f.uid)
			b.pressed.connect(func() -> void: on_pick.call(b.get_meta("uid")))
			list.add_child(b)
		list.set_meta("uids", uids)
	for b: Node in list.get_children():
		var button: Button = b
		button.disabled = locked
		var is_picked: bool = button.get_meta("uid") == picked
		button.text = ("> " if is_picked else "") + button.text.trim_prefix("> ")
		button.modulate = GameTheme.HIGHLIGHT if is_picked else Color.WHITE


func _pick_button(button_name: String, text: String) -> Button:
	var b := Button.new()
	b.name = button_name
	b.text = text
	b.custom_minimum_size = PICK_SIZE
	b.focus_mode = Control.FOCUS_ALL
	b.add_theme_font_size_override("font_size", PICK_FONT)
	b.clip_text = true
	b.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	b.mouse_filter = Control.MOUSE_FILTER_PASS  # A drag that starts on a titan still scrolls the list.
	return b


func _clear(container: Node) -> void:
	for child: Node in container.get_children():
		container.remove_child(child)
		child.queue_free()


func _wire_text(wire: Dictionary) -> String:
	var titan: GameTitans.Titan = GameTitans.of(self).get_titan(str(wire.get("id", "")))
	var species: String = titan.name if titan != null else "?"
	var nickname: String = str(wire.get("nickname", ""))
	var title: String = species if nickname.is_empty() else "%s (%s)" % [nickname, species]
	return "%s, level %d" % [title, int(wire.get("level", 1))]


## The player's story team, as the others see it (not the cards: those are not titans they caught).
func _my_team() -> Array:
	var party: Party = desk.party if desk != null else Party.open(GameSave.of(self), GameTitans.of(self))
	return party.team().map(func(f: Fighter) -> Dictionary: return {"id": f.id, "nickname": f.nickname})


func _focus_if_wanted(control: Control) -> void:
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(control)
	elif get_viewport() != null and get_viewport().gui_get_focus_owner() is BaseButton:
		get_viewport().gui_release_focus()
