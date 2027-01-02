class_name DaycarePanel
extends Control
## The Titan Daycare's counter, laid over the room (DaycareLife opens it): three beds, each a big card. A titan's card shows
## what level it is now, how far the next one is and what taking it home costs; a free bed takes a titan from the team or from
## Glimmerland. Taking one home asks first when it costs coins, says plainly what happens without enough of them, lets the
## player see the titan grow, and tells where it went. Every step is written to the save at once (Daycare.bring, pick_up).
## B and Escape go one step back. Works by touch, mouse, controller and keyboard: every choice is a big card or button.

## It is over.
signal done
## Posy says one of her lines (DaycareLife.LINES).
signal said(line: String)
## Someone was brought or picked up.
signal changed

enum View { BEDS, CHOOSE, ASK, HOME, POSTCARD, READ }

const WIDEST: float = 1240.0
const EDGE: float = 48.0
const HOW: String = "They learn while you walk and win fights."
const WHO: String = "Who wants to train?"

var party: Party
var view: View = View.BEDS
## The big cards of the view on show, and its other buttons (first the one the highlight starts on).
var cards: Array[Button] = []
var buttons: Array[Button] = []
var speech: TextBox
var note: Label
var purse: Purse
## The titan asked about, or just picked up.
var about: String = ""
var last: Daycare.PickUp
var weather: Weather
## func(fighter, from_id, from_level): shows it growing, awaitable (none: it is only told).
var grow: Callable = Callable()
var swap: TeamSwap
var _column: VBoxContainer
var _body: Control
var _grid: GridContainer
var _scroll: ScrollContainer
var _wait: bool = false
var _over: bool = false
## Since Posy's last line (s).
var _talked: float = 0.0


static func make(of_party: Party) -> DaycarePanel:
	var made := DaycarePanel.new()
	made.name = "DaycarePanel"
	made.party = of_party
	made._build()
	return made


func _build() -> void:
	theme = MenuLook.theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim := ColorRect.new()
	dim.name = "Dim"
	dim.color = Color(MenuLook.NIGHT, 0.9)
	dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	var middle := CenterContainer.new()
	middle.name = "Middle"
	middle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	middle.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(middle)
	_column = VBoxContainer.new()
	_column.name = "Column"
	_column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_column.add_theme_constant_override("separation", 18)
	middle.add_child(_column)
	_column.add_child(_head())
	note = TeamLook.light("Note", "", 28, TeamLook.SUN)
	note.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	note.custom_minimum_size = Vector2(0.0, 40.0)
	_column.add_child(note)
	resized.connect(_lay_out)
	show_beds()
	speech.say(DaycareLife.WELCOME if party.daycare.guests.is_empty() else DaycareLife.WELCOME_BACK)


## Posy's words in the box everybody talks in (TextBox), her face standing out over it, and the coins beside it.
func _head() -> MarginContainer:
	var over := MarginContainer.new()
	over.name = "Head"
	over.mouse_filter = Control.MOUSE_FILTER_IGNORE
	over.add_theme_constant_override("margin_top", int(TextBox.OUT))
	var head := HBoxContainer.new()
	head.name = "Row"
	head.mouse_filter = Control.MOUSE_FILTER_IGNORE
	head.add_theme_constant_override("separation", 26)
	over.add_child(head)
	speech = TextBox.new(TextBox.SMALL)
	speech.name = "Speech"
	speech.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(speech)
	TalkFace.ahead([DaycareLife.KEEPER] as Array[String])
	speech.show_who(TalkFace.of(DaycareLife.KEEPER))
	purse = Purse.make(false)
	purse.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	purse.show_counts(party.coins, party.balls, true)
	purse.wanted = true
	head.add_child(purse)
	return over


func _ready() -> void:
	GameInput.of(self).kind_changed.connect(_on_kind_changed)
	_lay_out()
	TeamLook.sound(self, "lift")
	_highlight()


## Her face: there as soon as its picture is, and talking while she is heard (or, not recorded, while DaycareLife has her talk).
func _process(delta: float) -> void:
	if not visible:
		return
	if speech.look.strip == null and TalkFace.coming(speech.look):
		var strip: Texture2D = TalkFace.strip(speech.look)
		if strip != null:
			speech.show_strip(strip)
	_talked += delta
	var voices: GameVoices = GameAudio.of(self).voices if has_node(^"/root/Audio") else null
	if voices != null and voices.player.playing:
		speech.face.mouth(voices.mouth())
	else:
		speech.face.mouth(absf(sin(PI * PersonLife.FLAPS * _talked)) if _talked < DaycareLife.TALK_TIME else 0.0)
	speech.advance(delta)


func _on_kind_changed(_kind: String) -> void:
	var on: Control = get_viewport().gui_get_focus_owner()
	if on == null or not is_ancestor_of(on):
		_highlight()


func first_focus() -> Control:
	if view == View.READ and buttons.size() == 3:
		return buttons[1]  # Keep the highlight on Next card as the player turns through them.
	if view == View.ASK or view == View.HOME:
		return buttons[0]
	return cards[0] if not cards.is_empty() else buttons[0]


func _highlight() -> void:
	if is_inside_tree() and swap == null and GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(first_focus())


func _speak(line: String) -> void:
	speech.say(line)
	_talked = 0.0
	said.emit(line)


# ---- the views ----

## Puts `body` in the middle and `foot` (its buttons) under the note.
func _show_view(which: View, body: Control, foot: Array[Button]) -> void:
	view = which
	_column.add_theme_constant_override("separation", 30 if view == View.POSTCARD else 18)
	_column.get_node("Head").visible = view not in [View.POSTCARD, View.READ]
	note.visible = view != View.POSTCARD
	for old: Node in [_body, _column.get_node_or_null("Foot")]:
		if old != null:
			_column.remove_child(old)
			old.queue_free()
	_body = body
	_column.add_child(body)
	_column.move_child(body, 1)
	var row := HBoxContainer.new()
	row.name = "Foot"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.alignment = BoxContainer.ALIGNMENT_CENTER
	row.add_theme_constant_override("separation", 26)
	for b: Button in foot:
		row.add_child(b)
	_column.add_child(row)
	buttons = foot
	_lay_out()
	if is_inside_tree():
		for i: int in mini(cards.size(), 8):
			TeamLook.arrive(cards[i], 0.03 * i)
		_highlight()


func _button(node_name: String, words: String, on_press: Callable, main: bool = false) -> Button:
	var b := Button.new()
	b.name = node_name
	b.text = words
	b.custom_minimum_size = Vector2(320.0, 92.0)
	b.add_theme_font_size_override("font_size", 32)
	if main:
		b.theme_type_variation = "SunButton"
	b.pressed.connect(on_press)
	return b


## The three beds.
func show_beds() -> void:
	about = ""
	cards.clear()
	var row := HBoxContainer.new()
	row.name = "Beds"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 26)
	for i: int in maxi(Daycare.BEDS, party.daycare.guests.size()):
		var card: Button = _bed(party.daycare.guests[i]) if i < party.daycare.guests.size() else _free_bed(i)
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		row.add_child(card)
		cards.append(card)
	note.text = "%s %d coins a level when you pick them up." % [HOW, Daycare.COINS_A_LEVEL]
	var foot: Array[Button] = [_button("Bye", "Bye, Posy!", close)]
	if not DaycareMail.recent(party).is_empty():
		foot.append(_button("Postcards", "Postcards", _read))
	_show_view(View.BEDS, row, foot)


func _card(node_name: String, on_press: Callable) -> Button:
	var card := Button.new()
	card.name = node_name
	card.custom_minimum_size = Vector2(0.0, 470.0)
	card.pressed.connect(on_press)
	var margin := MarginContainer.new()
	margin.name = "Inside"
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side: String in ["left", "top", "right"]:
		margin.add_theme_constant_override("margin_" + side, 20)
	margin.add_theme_constant_override("margin_bottom", 28)
	card.add_child(margin)
	var column := VBoxContainer.new()
	column.name = "Column"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.add_theme_constant_override("separation", 9)
	margin.add_child(column)
	card.focus_entered.connect(func() -> void: TeamLook.sound(self, "look"))
	card.button_down.connect(func() -> void: TeamLook.swell(card, 0.98, 0.07))
	card.button_up.connect(func() -> void: TeamLook.swell(card, 1.0))
	return card


static func _name_label(node_name: String, words: String, pixels: int) -> Label:
	var l: Label = TeamLook.plump(TeamLook.ink(node_name, words, pixels))
	l.clip_text = true
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.resized.connect(func() -> void: TeamLook.fit(l, pixels))
	return l


static func _centred(l: Label) -> Label:
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	return l


static func price(coins: int) -> String:
	return "%d coins" % coins if coins > 0 else "Free"


## A titan's bed: its face, its level now, how far the next is, and what it costs to take it home.
func _bed(one: Daycare.Guest) -> Button:
	var f: Fighter = one.fighter
	var card: Button = _card("Bed_" + f.uid, _on_guest.bind(f.uid))
	var column: Node = card.get_node("Inside/Column")
	var face: TeamFace = TeamFace.make(f.species)
	face.custom_minimum_size = Vector2(0.0, 178.0)
	face.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(face)
	card.focus_entered.connect(face.hop)
	column.add_child(_name_label("Name", f.title(), 36))
	var levels := HBoxContainer.new()
	levels.name = "Levels"
	levels.mouse_filter = Control.MOUSE_FILTER_IGNORE
	levels.alignment = BoxContainer.ALIGNMENT_CENTER
	levels.add_theme_constant_override("separation", 12)
	levels.add_child(TeamLook.ink("Now", "Level %d" % one.level_now(), 32))
	if one.levels() > 0:
		levels.add_child(TeamLook.pill("Gained", "+%d" % one.levels(), TeamLook.GOOD, TeamLook.PAPER, 26))
	column.add_child(levels)
	var caught_up: bool = Daycare.caught_up(party, one)
	var meter: TeamMeter = TeamMeter.make("Learned", 26.0, TeamLook.SUN if caught_up else TeamLook.LEARN)
	column.add_child(meter)
	var share: float = 1.0 if caught_up else one.share()
	meter.ready.connect(func() -> void: meter.fill_to(share))
	column.add_child(_centred(TeamLook.ink("State", "As strong as your best!" if caught_up else "Training for level %d" % (one.level_now() + 1), 23, TeamLook.SOFT)))
	var pay: PanelContainer = TeamLook.pill("Price", "Take home: %s" % price(one.cost()).to_lower(), TeamLook.INK, TeamLook.PAPER, 26)
	pay.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	column.add_child(pay)
	return card


func _free_bed(index: int) -> Button:
	var card: Button = _card("Free%d" % index, show_choose)
	var column: VBoxContainer = card.get_node("Inside/Column")
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	var plus: Label = TeamLook.plump(TeamLook.ink("Plus", "+", 150, DaycareLife.KEEPER_TINT), DaycareLife.KEEPER_TINT)
	plus.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	column.add_child(plus)
	column.add_child(_centred(TeamLook.plump(TeamLook.ink("Words", "Leave a titan", 36))))
	column.add_child(_centred(TeamLook.ink("State", "This bed is free.", 26, TeamLook.SOFT)))
	return card


## Everyone the player has with them or in Glimmerland, to pick one to leave.
func show_choose() -> void:
	if _wait:
		return
	cards.clear()
	_grid = GridContainer.new()
	_grid.name = "Choices"
	_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_grid.add_theme_constant_override("h_separation", int(TeamSwap.GAP.x))
	_grid.add_theme_constant_override("v_separation", int(TeamSwap.GAP.y))
	# Room inside for the highlight's ring and the flag at a card's corner: the list cuts off what sticks out.
	var room := MarginContainer.new()
	room.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for side: String in ["left", "top", "right", "bottom"]:
		room.add_theme_constant_override("margin_" + side, 16)
	room.add_child(_grid)
	_scroll = ScreenKit.scroll_list("List")
	_scroll.add_child(room)
	for i: int in party.fighters.size():
		var card: TeamCard = TeamCard.make(party.fighters[i], i)
		card.name = "Pick%d" % i
		card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		card.grip.visible = false
		card.pressed.connect(_on_pick.bind(card.uid))
		card.focus_entered.connect(func() -> void: TeamLook.sound(self, "look"))
		_grid.add_child(card)
		card.slide_meter(party.fighters[i].health_share())
		cards.append(card)
	speech.say(WHO)
	note.text = "Pick one. It can come home any time."
	_show_view(View.CHOOSE, _scroll, [_button("Back", "Not now", _back_to_beds)] as Array[Button])


func _on_pick(uid: String) -> void:
	if _wait or view != View.CHOOSE:
		return
	var at: int = party.index_of(uid)
	var who: String = party.fighters[at].title() if at >= 0 else ""
	var team: Array[String] = _team()
	var problem: String = Daycare.bring(party, uid)
	if not problem.is_empty():
		note.text = problem
		TeamLook.sound(self, "no")
		for card: Button in cards:
			(card as TeamCard).allow()
			if (card as TeamCard).uid == uid:
				(card as TeamCard).refuse()
		return
	TeamLook.sound(self, "swap")
	changed.emit()
	_speak(DaycareLife.TAKEN_IN)
	show_beds()
	var words: String = "%s stays with Posy now." % who
	for now: String in _team():
		if not team.has(now):
			words += " %s joins your team!" % party.fighters[party.index_of(now)].title()
	note.text = words


func _team() -> Array[String]:
	var out: Array[String] = []
	for f: Fighter in party.team():
		out.append(f.uid)
	return out


func _back_to_beds() -> void:
	speech.say(DaycareLife.WELCOME if party.daycare.guests.is_empty() else DaycareLife.WELCOME_BACK)
	show_beds()


## A titan's bed was pressed: does it go home?
func _on_guest(uid: String) -> void:
	var one: Daycare.Guest = party.daycare.guest(uid)
	if _wait or one == null:
		return
	about = uid
	cards.clear()
	var who: String = one.fighter.title()
	var paid_for: int = one.levels_for(party.coins)
	var words: Array[String] = []
	var yes: String = "Yes, take it home"
	if one.levels() == 0:
		words = ["%s has no new level yet, so it is free." % who, "What it learned so far goes home with it."]
	elif paid_for == one.levels():
		words = ["%s is level %d now!" % [who, one.level_now()], "That costs %s." % price(one.cost())]
		yes = "Yes, %s" % price(one.cost())
	elif paid_for > 0:
		words = ["You have %d coins. All %d levels cost %d." % [party.coins, one.levels(), one.cost()],
			"Take %s home at level %d for %d coins, or let it stay until you have more. The other levels would be lost." % [who, one.fighter.level + paid_for, paid_for * Daycare.COINS_A_LEVEL]]
		yes = "Level %d, %d coins" % [one.fighter.level + paid_for, paid_for * Daycare.COINS_A_LEVEL]
	else:
		words = ["You have %d coins. %s costs %d." % [party.coins, who, one.cost()],
			"Let it stay until you have more. If it goes home now, it is still level %d." % one.fighter.level]
		yes = "Take it home, level %d" % one.fighter.level
	var body: PanelContainer = _about(one.fighter.species, "Take %s home?" % who, words)
	var enough: bool = paid_for == one.levels()
	var go: Button = _button("Yes", yes, _take_home, enough)
	var stay: Button = _button("Stay", "Let it stay", _let_stay, not enough)
	note.text = ""
	speech.say("Do you want to take %s home?" % who)
	var foot: Array[Button] = [go, stay]
	if not enough:
		foot.reverse()
	_show_view(View.ASK, body, foot)


func _let_stay() -> void:
	_speak(DaycareLife.NOT_YET)
	show_beds()


## A paper with a titan's face beside a few words.
func _about(species: GameTitans.Titan, title: String, words: Array[String]) -> PanelContainer:
	var paper: PanelContainer = MenuLook.card("About", 400.0)
	var row := HBoxContainer.new()
	row.name = "Row"
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	row.add_theme_constant_override("separation", 34)
	paper.add_child(row)
	var face: TeamFace = TeamFace.make(species)
	face.custom_minimum_size = Vector2(380.0, 330.0)
	row.add_child(face)
	face.ready.connect(face.hop)
	var column := VBoxContainer.new()
	column.name = "Words"
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.alignment = BoxContainer.ALIGNMENT_CENTER
	column.add_theme_constant_override("separation", 14)
	row.add_child(column)
	var big: Label = TeamLook.plump(TeamLook.ink("Title", title, 46))
	big.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	column.add_child(big)
	for i: int in words.size():
		var l: Label = TeamLook.ink("Line%d" % i, words[i], 30, TeamLook.INK if i == 0 else TeamLook.SOFT)
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		column.add_child(l)
	return paper


func _take_home() -> void:
	if _wait or view != View.ASK:
		return
	var came: Daycare.PickUp = Daycare.pick_up(party, about, weather.kind if weather != null else "")
	if not came.problem.is_empty():
		TeamLook.sound(self, "no")
		_back_to_beds()
		note.text = came.problem
		return
	last = came
	purse.show_counts(party.coins, party.balls)
	changed.emit()
	if not came.postcard.is_empty():
		var next: Button = _button("Next", "Next", _go_on, true)
		_show_view(View.POSTCARD, DaycarePostcard.make(party.titans, came.postcard), [next] as Array[Button])
		return
	_go_on()


func _go_on() -> void:
	var came: Daycare.PickUp = last
	if came.levels > 0 and grow.is_valid():
		_wait = true
		visible = false
		await grow.call(came.fighter, came.from_id, came.from_level)
		if not is_inside_tree():
			return
		visible = true
		_wait = false
	show_home()


## From the beds: read the latest first. Nothing here takes a titan home again.
func _read(index: int = 0) -> void:
	var mail: Array[Dictionary] = DaycareMail.recent(party)
	cards.clear()
	var foot: Array[Button] = [_button("Back", "Back", _back_to_beds)]
	if mail.size() > 1:
		foot.append(_button("Next", "Next card", _read.bind((index + 1) % mail.size())))
	foot.append(_button("Switch", _switch_words(), _switch_postcards))
	note.text = "Postcard %d of %d" % [index + 1, mail.size()]
	_show_view(View.READ, DaycarePostcard.make(party.titans, mail[index]), foot)


func _switch_words() -> String:
	return "Postcards on" if DaycareMail.on(party) else "Postcards off"


func _switch_postcards() -> void:
	if DaycareMail.change(party) == OK:
		buttons[-1].text = _switch_words()
	else:
		note.text = Daycare.NOT_SAVED


## It is home again: how it grew, what it can do now, and where it is.
func show_home() -> void:
	cards.clear()
	var f: Fighter = last.fighter
	var words: Array[String] = []
	var title: String = "Welcome home, %s!" % f.title()
	if last.evolved():
		var was: GameTitans.Titan = party.titans.get_titan(last.from_id)
		title = "%s is %s %s now!" % [f.nickname if not f.nickname.is_empty() else was.name, "an" if f.species.name.left(1) in "AEIO" else "a", f.species.name]
	elif last.levels > 0:
		title = "%s is level %d!" % [f.title(), f.level]
	if last.levels > 0:
		words.append("It came at level %d and goes home at level %d." % [last.from_level, f.level])
	if last.evolved():
		var new_moves: Array[String] = _new_moves()
		if not new_moves.is_empty():
			words.append("New moves: %s." % ", ".join(new_moves))
	var on_team: bool = party.on_team(f.uid)
	words.append("%s is on your team." % f.title() if on_team else "Your team is full, so %s is in %s." % [f.title(), TeamSwap.LAND])
	var foot: Array[Button] = [_button("Great", "Great!", _back_to_beds, true)]
	if not on_team and TeamSwap.can_swap(party, f.uid):
		foot.append(_button("Join", "Put it on my team", _open_swap))
	note.text = ""
	_speak(DaycareLife.GROWN if last.levels > 0 else DaycareLife.NOT_YET)
	if last.levels == 0:
		speech.say("Come and train with us again soon!")
	var body: PanelContainer = _about(f.species, title, words)
	_show_view(View.HOME, body, foot)
	if last.levels > 0 and is_inside_tree():
		TeamLook.sound(self, "named")
		await get_tree().process_frame
		if is_instance_valid(body) and body.is_inside_tree():
			TeamLook.sparkle(body.get_node("Row/Face"))


## The names of the moves its new shape has and its old one had not.
func _new_moves() -> Array[String]:
	var old: PackedStringArray = party.titans.get_titan(last.from_id).moves
	var out: Array[String] = []
	for id: String in last.fighter.species.moves:
		if not old.has(id) and party.titans.get_move(id) != null:
			out.append(party.titans.get_move(id).name)
	return out


func _open_swap() -> void:
	if swap != null:
		return
	swap = TeamSwap.make(party, last.fighter.uid)
	swap.done.connect(func(swapped: bool) -> void:
		var words: String = swap.said
		swap = null
		if swapped:
			changed.emit()
			_back_to_beds()
			note.text = words
		else:
			_highlight())
	add_child(swap)


# ---- laying out, ways round, stepping back ----

func _lay_out() -> void:
	if size.x < 16.0 or _body == null:
		return
	_column.custom_minimum_size.x = minf(size.x - 2.0 * EDGE, WIDEST)
	if view == View.CHOOSE:
		_grid.columns = 2 if _column.custom_minimum_size.x >= TeamSwap.TWO_ACROSS else 1
		var lines: int = ceili(float(cards.size()) / _grid.columns)
		var tall: float = lines * TeamCard.TALL + maxi(lines - 1, 0) * TeamSwap.GAP.y + 32.0
		_scroll.custom_minimum_size.y = minf(tall, size.y - 530.0)
	_link()


## The d-pad's and Tab's ways: round the cards and the buttons, never out to the room underneath.
func _link() -> void:
	if not _body.is_inside_tree():
		if is_inside_tree():
			_link.call_deferred()
		return
	var across: int = _grid.columns if view == View.CHOOSE else maxi(cards.size(), 1)
	for i: int in cards.size():
		var card: Button = cards[i]
		card.focus_neighbor_left = card.get_path_to(cards[i - 1] if i % across > 0 else card)
		card.focus_neighbor_right = card.get_path_to(cards[i + 1] if i % across < across - 1 and i + 1 < cards.size() else card)
		card.focus_neighbor_top = card.get_path_to(cards[i - across] if i >= across else card)
		card.focus_neighbor_bottom = card.get_path_to(cards[i + across] if i + across < cards.size() else buttons[0])
	for i: int in buttons.size():
		var b: Button = buttons[i]
		b.focus_neighbor_left = b.get_path_to(buttons[maxi(i - 1, 0)])
		b.focus_neighbor_right = b.get_path_to(buttons[mini(i + 1, buttons.size() - 1)])
		b.focus_neighbor_bottom = b.get_path_to(b)
		b.focus_neighbor_top = b.get_path_to(cards[cards.size() - 1 if view == View.CHOOSE else mini(1, cards.size() - 1)] if not cards.is_empty() else b)
	var ring: Array[Button] = cards + buttons
	for i: int in ring.size():
		ring[i].focus_next = ring[i].get_path_to(ring[(i + 1) % ring.size()])
		ring[i].focus_previous = ring[i].get_path_to(ring[posmod(i - 1, ring.size())])


func step_back() -> void:
	if _wait:
		return
	match view:
		View.BEDS:
			close()
		View.ASK:
			_let_stay()
		View.POSTCARD:
			_go_on()
		_:
			_back_to_beds()


func close() -> void:
	if _over or _wait:
		return
	_over = true
	done.emit()
	queue_free()


## B, Escape and Start step back here and go no further: the pause menu listens for them too. The overlay that swaps two
## titans takes B itself.
func _input(event: InputEvent) -> void:
	if _over or not visible:
		return
	if view == View.POSTCARD and event.is_pressed() and not event.is_echo() \
			and (event is InputEventKey or event is InputEventJoypadButton or event is InputEventScreenTouch or event is InputEventMouseButton):
		get_viewport().set_input_as_handled()
		_go_on()
		return
	var pause: bool = event.is_action_pressed(PauseMenu.PAUSE_ACTION)
	if not (pause or event.is_action_pressed("ui_cancel")) or event.is_echo():
		return
	get_viewport().set_input_as_handled()
	if swap != null:
		swap.close()
	else:
		step_back()
