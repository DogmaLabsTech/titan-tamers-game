class_name BattleLife
extends Node
## The fighting side of Story Mode, added to the screen when it opens (BattleLife.attach): wild
## titans in the wild area, the fight when the tamer meets one, and what the buildings' counters do:
## the healer heals, the shop's counter sells every item (ShopPanel, beside "Rip a pack"), the gym
## leader fights for the badge (the gym's data: GameGyms, by gym_id(): the gym of the place the tamer
## is in, PlaceTravel). Losing wakes the tamer healed in that place's Medical Center, and the same foe
## is gentler the next time. Each fight gets its rhythm and its cues here (FightPace, FightCues).

## The shop's buy button also answers this action: E, or the controller's X.
const SHOP_ACTION: StringName = &"story_buy"
## Hearthfield's gym (GameGyms). The other places' gyms are GamePlaces' (gym_id()).
const GYM_ID: String = GameGyms.FIRST
## The shop's "Shop" button beside the room's "Rip a pack": at least this wide, this far from it.
const SHOP_BUTTON_WIDTH: float = 320.0
const BUTTON_GAP: float = 24.0
## Who speaks at the Medical Center (StoryVoice's name for them).
const HEALER: String = "Healer"

## Every fight's end: "won", "caught", "badge", "lost" or "fled", and who it was against (a
## trainer's or gym's id, "" for a wild titan). The story (StoryLife) listens.
signal fight_done(outcome: String, against: String)

## The world's parts that go on while a fight covers it (_rest_world).
const AWAKE: Array[NodePath] = [^"DayCycle", ^"Sound"]

## Asked before the gym's fight question: (gym id, then: Callable) -> bool. True when it took over
## and will call `then` once the leader has had their say (StoryLife sets it); unset, the question
## comes straight away.
var before_gym: Callable

var screen: StoryScreen
var tamer: Tamer
var doors: BuildingDoors
var rooms: RoomLife
## Hearthfield's wild titans, and every wild area's (a place the tamer travelled to adds its own).
var wild: WildLife
var wilds: Array[WildLife] = []
var party: Party
var fight: BattleScreen
var prompt: Button
var buy_prompt: Button
var panel: PanelContainer
var panel_text: Label
var panel_buttons: VBoxContainer
var purse: Purse
var shop: ShopPanel
## The badge screen after a first gym win (BadgeCard), while it shows.
var badge_card: BadgeCard
## The keeper who speaks while the panel is up (_speak).
var _speaker: PersonLife
var _building: String = ""
var _hud: CanvasLayer
var _hidden: Array[CanvasItem] = []
var _save_failed: bool = false
## The gym fight now running is for a badge the player does not have yet.
var _new_badge: bool = false
## The gym of the fight that is on, for its badge screen.
var _gym_fought: String = GYM_ID
var _against: String = ""
## Since the game opened: the foes fought (a trainer's or gym's id, a wild titan's species), whose
## entrance is shorter the next time, and the losses in a row to each ("" any wild titan), which make
## the next fight gentler (Battle.ease_by). Never saved, but kept in `_kept` by the save's path, so
## leaving Story Mode for the menu does not forget them.
var _met: Dictionary = {}
var _losses: Dictionary = {}
static var _kept: Dictionary[String, Array] = {}


static func attach(story: StoryScreen) -> BattleLife:
	var life := BattleLife.new()
	life.name = "BattleLife"
	life.screen = story
	story.add_child(life)
	return life


static func ensure_actions() -> void:
	if InputMap.has_action(SHOP_ACTION):
		return
	InputMap.add_action(SHOP_ACTION)
	var key := InputEventKey.new()
	key.physical_keycode = KEY_E
	InputMap.action_add_event(SHOP_ACTION, key)
	var button := InputEventJoypadButton.new()
	button.button_index = JOY_BUTTON_X
	button.device = -1
	InputMap.action_add_event(SHOP_ACTION, button)


func _ready() -> void:
	ensure_actions()
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	rooms = screen.get_node("RoomLife") as RoomLife
	party = Party.open(GameSave.of(self), GameTitans.of(self))
	var kept: Array = _kept.get_or_add(GameSave.of(self).path, [{}, {}])
	_met = kept[0]
	_losses = kept[1]
	wild = WildLife.new()
	wild.tamer = tamer
	wild.titans = GameTitans.of(self)
	screen.get_node("World").add_child(wild)
	add_wild(wild)
	if FightWarm.wanted():
		FightWarm.warm()
	_build()
	GameInput.of(self).kind_changed.connect(_on_kind_changed)


## Fights the wild titans of `wilds_of` (a place's WildLife) as Hearthfield's.
func add_wild(wilds_of: WildLife) -> void:
	wilds_of.met.connect(_on_met)
	wilds.append(wilds_of)


## The wild areas the tamer can meet titans in: not one left behind (PlaceTravel lets it go with
## drop_wild before freeing it), nor Hearthfield's while the tamer is away (switched off).
func live_wilds() -> Array[WildLife]:
	var out: Array[WildLife] = []
	for w: WildLife in wilds:
		if w.process_mode != Node.PROCESS_MODE_DISABLED:
			out.append(w)
	return out


## Stops fighting the wild titans of `wilds_of` (a place about to be freed).
func drop_wild(wilds_of: WildLife) -> void:
	wilds.erase(wilds_of)
	if wilds_of.met.is_connected(_on_met):
		wilds_of.met.disconnect(_on_met)


## True while a wild titan is meeting the tamer anywhere.
func meeting() -> bool:
	for w: WildLife in live_wilds():
		if not w.meeting.is_empty():
			return true
	return false


## The gym of the place the tamer is in (Hearthfield's without travel).
func gym_id() -> String:
	var travel: PlaceTravel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
	return GYM_ID if travel == null else GamePlaces.gym_of(travel.area)


func _on_kind_changed(_kind: String) -> void:
	if fight == null and panel.visible and GameInput.of(self).wants_highlight() \
			and panel.get_viewport().gui_get_focus_owner() == null:
		ScreenKit.focus_soon(panel_buttons.get_child(0) as Control)


func _build() -> void:
	var layer := CanvasLayer.new()
	layer.name = "BattleHud"
	layer.layer = 11
	add_child(layer)
	prompt = _prompt("Ask", layer)
	prompt.pressed.connect(accept)
	buy_prompt = _prompt("Buy", layer)
	buy_prompt.text = "Shop"
	buy_prompt.pressed.connect(open_shop)
	# Above the pack screen's own button.
	_place(buy_prompt, 1)
	# The coins and balls as their models: in the shop, and for a while after they change (coins won).
	purse = Purse.make()
	purse.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 32)
	purse.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	purse.show_counts(party.coins, party.balls)
	layer.add_child(purse)
	panel = PanelContainer.new()
	panel.name = "Panel"
	panel.add_theme_stylebox_override("panel", GameTheme.box(Color(GameTheme.NIGHT, 0.96), GameTheme.CREAM, 6))
	panel.custom_minimum_size = Vector2(760.0, 0.0)
	panel.visible = false
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 16)
	panel_text = Label.new()
	panel_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	panel_text.custom_minimum_size = Vector2(700.0, 0.0)
	panel_buttons = VBoxContainer.new()
	panel_buttons.name = "Choices"
	panel_buttons.add_theme_constant_override("separation", 12)
	column.add_child(panel_text)
	column.add_child(panel_buttons)
	panel.add_child(column)
	layer.add_child(panel)
	shop = ShopPanel.make(party)
	shop.visible = false
	shop.closed.connect(_on_shop_closed)
	layer.add_child(shop)
	_hud = layer


func _prompt(node_name: String, layer: CanvasLayer) -> Button:
	var b := Button.new()
	b.name = node_name
	b.focus_mode = Control.FOCUS_NONE
	b.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	_place(b, 0)
	b.visible = false
	layer.add_child(b)
	return b


## Bottom middle, `row` buttons up from the lowest place; on the iPad at the right thumb.
func _place(b: Button, row: int) -> void:
	if ThumbPlace.wanted(self):
		ThumbPlace.put(b, row)
		return
	var lift: float = 60.0 + row * (GameTheme.BUTTON_MIN_HEIGHT + 24.0)
	b.anchor_left = 0.5
	b.anchor_right = 0.5
	b.anchor_top = 1.0
	b.anchor_bottom = 1.0
	b.offset_left = -b.custom_minimum_size.x / 2.0
	b.offset_right = b.custom_minimum_size.x / 2.0
	b.offset_top = -lift - GameTheme.BUTTON_MIN_HEIGHT
	b.offset_bottom = -lift
	b.grow_horizontal = Control.GROW_DIRECTION_BOTH
	b.grow_vertical = Control.GROW_DIRECTION_BEGIN


## The building whose counter the tamer stands at ("" when none).
func at_counter_of() -> String:
	if doors.trip != BuildingDoors.Trip.INSIDE or fight != null or panel.visible or shop.visible or badge_card != null:
		return ""
	if not ["shop", "medical", "gym"].has(doors.building):
		return ""
	var spot: Vector3 = rooms.counter_spot(doors.building)
	var feet: Vector3 = tamer.global_position
	return doors.building if Vector2(feet.x - spot.x, feet.z - spot.z).length() <= RoomLife.COUNTER_REACH else ""


func _physics_process(_delta: float) -> void:
	_building = at_counter_of()
	prompt.visible = _building == "medical" or _building == "gym"
	if prompt.visible:
		prompt.text = "Heal my titans" if _building == "medical" else "Fight the gym leader"
	buy_prompt.visible = _building == "shop"
	if buy_prompt.visible:
		_beside_pack_button()
	if fight == null:
		# The shop's counter shows its own purse counting; this one just takes the new numbers.
		purse.show_counts(party.coins, party.balls, shop.visible or badge_card != null)
	purse.wanted = doors.building == "shop" and doors.trip == BuildingDoors.Trip.INSIDE and fight == null and not shop.visible and badge_card == null
	if shop.visible:
		purse.visible = false


## "Shop" stands left of the room's "Rip a pack" (RoomLife's button), the same size, on its row; on the iPad over it.
func _beside_pack_button() -> void:
	var pack: Control = rooms.get_node_or_null("Prompt/RipAPack") as Control
	if pack == null or not pack.visible:
		# Back to its own place, bottom middle.
		buy_prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
		_place(buy_prompt, 1)
		return
	var rect: Rect2 = pack.get_global_rect()
	if rect.size.x <= 0.0:
		return
	buy_prompt.custom_minimum_size = Vector2(maxf(rect.size.x, SHOP_BUTTON_WIDTH), rect.size.y)
	if ThumbPlace.wanted(self):
		ThumbPlace.put(buy_prompt, 1)
		return
	buy_prompt.anchor_left = 0.0
	buy_prompt.anchor_right = 0.0
	buy_prompt.anchor_top = 0.0
	buy_prompt.anchor_bottom = 0.0
	buy_prompt.position = Vector2(rect.position.x - BUTTON_GAP - buy_prompt.custom_minimum_size.x, rect.position.y)
	buy_prompt.size = buy_prompt.custom_minimum_size


func _unhandled_input(event: InputEvent) -> void:
	if fight != null:
		return
	if panel.visible or shop.visible:
		if event.is_action_pressed("ui_cancel"):
			get_viewport().set_input_as_handled()
			if shop.visible:
				shop.close()
			else:
				close_panel()
		return
	if event.is_action_pressed(SHOP_ACTION) and not event.is_echo() and at_counter_of() == "shop":
		get_viewport().set_input_as_handled()
		open_shop()
	elif event.is_action_pressed("ui_accept") and not event.is_echo():
		var here: String = at_counter_of()
		if here == "medical" or here == "gym":
			get_viewport().set_input_as_handled()
			accept()


## The counter's button: heal at the Medical Center, ask at the gym.
func accept() -> void:
	match at_counter_of():
		"medical":
			var team_before: Array = HealView.before(party.team())
			# The healer heals every titan, the ones at home too; the bars show the team.
			var anyone_hurt: bool = party.fighters.any(func(f: Fighter) -> bool: return f.hurt > 0)
			var given: int = party.visit_healer()
			var healing: HealView = HealView.make(team_before, given)
			tamer.act(Tamer.GIVE, GameItems.TAMER_BALL)
			if anyone_hurt or given > 0:
				GameAudio.of(self).sfx("heal")
			var said: String = healer_says(anyone_hurt, given)
			_saved_or_say(said, healing)
			_speak("Medical", HEALER, said)
		"gym":
			if before_gym.is_valid() and before_gym.call(gym_id(), _ask_gym):
				return
			_ask_gym()


## The gym leader's question: fight for the badge, or not now.
func _ask_gym() -> void:
	if fight != null or panel.visible:
		return
	var gym: Dictionary = GameGyms.of(gym_id())
	var has: bool = party.badges.has(str(gym.get("badge", "")))
	var leader: String = str(gym.get("leader", ""))
	var asked: String = gym_question(gym_id(), has)
	var ask: String = asked if has else "%s, the gym leader:\n%s" % [leader, asked]
	_speak("Gym", leader, asked)
	# Which titan to bring, said before the fight rather than found out in it.
	var strong: String = BattleRules.beats(str(gym.get("type", "")))
	if not strong.is_empty():
		ask += "\n(Tip: %s titans beat %s titans.)" % [strong, gym.get("type", "")]
	var choices: Array = [["Fight", "Fight!", start_gym], ["NotNow", "Not now", close_panel]]
	if has:
		choices.reverse()
	_open_panel(ask, choices)


## What the healer says: whether a titan was hurt, and how many balls were given.
static func healer_says(hurt: bool, given: int) -> String:
	var said: String = "All your titans are healthy again." if hurt else "Your titans were already healthy."
	return said if given <= 0 else said + "\nHere are %d Tamer Balls to get you going." % given


## What the leader of `gym` asks at the counter; `has`: the player has the badge.
static func gym_question(gym: String, has: bool) -> String:
	if has:
		return "You already have this badge. Fight again?"
	var data: Dictionary = GameGyms.of(gym)
	return "I have %d titans. No balls in here. Beat them and the %s is yours." % [(data.get("team", []) as Array).size(), data.get("badge_name", "badge")]


## The shop's counter: every item, with the coins and counts (ShopPanel).
func open_shop() -> void:
	if shop.visible:
		return
	tamer.held = true
	prompt.visible = false
	buy_prompt.visible = false
	_hold_rooms()
	# The counter is wide: the title makes room (Done, B or Escape close it).
	_hidden.clear()
	for path: NodePath in [^"Title"]:
		var item: CanvasItem = screen.get_node_or_null(path) as CanvasItem
		if item != null and item.visible:
			item.visible = false
			_hidden.append(item)
	shop.open()
	tamer.act(Tamer.TELL)


func _on_shop_closed() -> void:
	for item: CanvasItem in _hidden:
		item.visible = true
	_hidden.clear()
	tamer.held = false
	_give_back_rooms()


func _saved_or_say(said: String, extra: Control = null) -> void:
	if party.persist() != OK:
		said += "\nThis could not be saved."
	_open_panel(said, [["Done", "Thanks", close_panel]], extra)


## The panel: `text`, then `extra` (a picture such as HealView, or null), then the choices'
## buttons ([node name, words, what it does]).
func _open_panel(text: String, choices: Array, extra: Control = null) -> void:
	panel_text.text = text
	var column: Node = panel_buttons.get_parent()
	var old: Node = column.get_node_or_null("Extra")
	if old != null:
		column.remove_child(old)
		old.queue_free()
	if extra != null:
		var holder := MarginContainer.new()
		holder.name = "Extra"
		holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
		holder.add_child(extra)
		column.add_child(holder)
		column.move_child(holder, panel_buttons.get_index())
	for child: Node in panel_buttons.get_children():
		panel_buttons.remove_child(child)
		child.queue_free()
	for choice: Array in choices:
		var b := Button.new()
		b.name = choice[0]
		b.text = choice[1]
		b.custom_minimum_size = Vector2(0.0, float(GameTheme.BUTTON_MIN_HEIGHT))
		b.pressed.connect(choice[2])
		panel_buttons.add_child(b)
	panel.visible = true
	panel.reset_size()
	panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER, Control.PRESET_MODE_MINSIZE)
	tamer.held = true
	prompt.visible = false
	buy_prompt.visible = false
	_hold_rooms()
	if GameInput.of(self).wants_highlight():
		ScreenKit.focus_soon(panel_buttons.get_child(0) as Control)


## `who`, the keeper of `room_name`, says `said` aloud, their mouth going with it, until the panel closes.
func _speak(room_name: String, who: String, said: String) -> void:
	var voices: GameVoices = GameAudio.of(self).voices
	voices.say(StoryVoice.key_of(who, said))
	var keeper: Node3D = rooms.keeper_of(room_name)
	_speaker = PersonLife.give(keeper) if keeper != null else null
	if _speaker != null:
		_speaker.mouth_from = voices.mouth


func close_panel() -> void:
	panel.visible = false
	GameAudio.of(self).voices.hush()
	if is_instance_valid(_speaker):
		_speaker.mouth_from = Callable()
	tamer.held = false
	_give_back_rooms()


func _hold_rooms() -> void:
	rooms.set_physics_process(false)
	rooms.set_process_unhandled_input(false)
	(rooms.get_node("Prompt") as CanvasLayer).visible = false


func _give_back_rooms() -> void:
	rooms.set_physics_process(true)
	rooms.set_process_unhandled_input(true)
	(rooms.get_node("Prompt") as CanvasLayer).visible = true


func start_gym() -> void:
	close_panel()
	var id: String = gym_id()
	var leader: Array[Fighter] = GameGyms.team_of(id, GameTitans.of(self), GameGyms.is_rematch(id, party.badges, party.flags))
	if leader.is_empty():
		return
	var opening: String = "The gym leader wants to fight!"
	if id != GYM_ID:
		opening = "Gym leader %s wants to fight!" % str(GameGyms.of(id).get("leader", ""))
	_gym_fought = id
	_new_badge = not party.badges.has(str(GameGyms.of(id).get("badge", "")))
	start_fight(leader, true, opening, id)


## A trainer's fight (Battle.start_trainer): `team` is [[species, level], ...]; their titans
## cannot be caught and beating them pays `prize`. `id` comes back in fight_done.
func start_trainer(id: String, who: String, team: Array, prize: int) -> bool:
	var their: Array[Fighter] = []
	for entry: Variant in team:
		var f: Fighter = Fighter.make(GameTitans.of(self), str(entry[0]), int(entry[1]))
		if f != null:
			their.append(f)
		else:
			push_error("BattleLife: trainer '%s' has a titan the data does not know: %s" % [id, entry[0]])
	if their.is_empty() or fight != null:
		return false
	_begin(Battle.start_trainer(party, their, who, prize), "%s wants to fight!" % who, id)
	return true


func _on_met(species: String, level: int, surprise: bool) -> void:
	var f: Fighter = Fighter.make(GameTitans.of(self), species, level)
	var their: Array[Fighter] = [f]
	start_fight(their, false, "%sA wild %s!" % ["Surprise! " if surprise else "", f.title()])


func start_fight(their: Array[Fighter], is_gym: bool, opening: String, gym_id: String = GYM_ID) -> void:
	if fight != null:
		return
	_begin(Battle.start(party, their, is_gym, -1, gym_id), opening, gym_id if is_gym else "")


func _begin(battle: Battle, opening: String, against: String) -> void:
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	rooms.set_process_unhandled_input(false)
	rooms.set_physics_process(false)
	_hide_story()
	fight = BattleScreen.new()
	fight.where = fight_where(battle)
	add_child(fight)
	fight.finished.connect(_on_finished)
	fight.changed.connect(_keep)
	_save_failed = false
	_against = against
	battle.ease_by = _losses.get(against, 0)
	fight.begin(battle, opening)
	var who: String = against if not against.is_empty() else "wild " + battle.foe().species.look_id()
	if BattleScreen.shows_on():
		FightPace.attach(fight, _met.has(who))
	_met[who] = true


## Left in the middle of a fight, the next screen's world must be drawn.
func _exit_tree() -> void:
	if fight != null:
		get_viewport().disable_3d = false


## Where `battle` stands (FightPlaces): the place the tamer is in, its town or wild area, its gym.
func fight_where(battle: Battle) -> Dictionary:
	var travel: PlaceTravel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
	var area: String = GamePlaces.HEARTHFIELD if travel == null else travel.area
	var room: String = doors.building if doors.trip == BuildingDoors.Trip.INSIDE else ""
	return FightPlaces.of_fight(area, room, tamer.global_position, battle)


## The fight covers the screen: the world behind it is not drawn, and the walking controls go.
func _hide_story() -> void:
	_hidden.clear()
	for path: NodePath in [^"Title", ^"TouchStick", ^"RideButton"]:
		var item: CanvasItem = screen.get_node_or_null(path) as CanvasItem
		if item != null and item.visible:
			item.visible = false
			_hidden.append(item)
	for layer: CanvasLayer in [rooms.get_node("Prompt") as CanvasLayer, get_node("BattleHud") as CanvasLayer]:
		layer.visible = false
	(screen.get_node("World") as Node3D).visible = false
	_rest_world(true)


## Under a fight nobody sees the world, so its people, titans and trees stand still too: more than
## half of what a frame of a fight had to work out was theirs. Its sky, light and glow are not drawn either: hiding its
## things alone left them, for an eighth of the graphics card's time in a fight. AWAKE goes on (the day passes, the town's sound fades
## out by itself), and what the tamer bumps into stays in its place.
func _rest_world(on: bool) -> void:
	var world: Node = screen.get_node("World")
	for part: NodePath in AWAKE:
		if world.has_node(part):
			world.get_node(part).process_mode = Node.PROCESS_MODE_PAUSABLE if on else Node.PROCESS_MODE_INHERIT
	if on:
		for body: Node in world.find_children("*", "CollisionObject3D", true, false):
			(body as CollisionObject3D).disable_mode = CollisionObject3D.DISABLE_MODE_KEEP_ACTIVE
	world.process_mode = Node.PROCESS_MODE_DISABLED if on else Node.PROCESS_MODE_INHERIT
	get_viewport().disable_3d = on


func _show_story() -> void:
	for item: CanvasItem in _hidden:
		item.visible = true
	_hidden.clear()
	# The stick and bike button follow how the player plays now, which the fight may have changed.
	var touching: bool = GameInput.of(self).last_kind == GameInput.TOUCH
	for path: NodePath in [^"TouchStick", ^"RideButton"]:
		var item: CanvasItem = screen.get_node_or_null(path) as CanvasItem
		if item != null:
			item.visible = touching
	(get_node("BattleHud") as CanvasLayer).visible = true
	(screen.get_node("World") as Node3D).visible = true
	_rest_world(false)
	_give_back_rooms()
	screen.camera().current = true


func _keep() -> void:
	var battle: Battle = fight.battle if fight != null else null
	if battle != null and battle.is_trainer() and battle.outcome == "won":
		# Saved with the prize, so a quit before the end card cannot pay it twice.
		party.set_flag("beat_" + _against)
	_save_failed = party.persist() != OK


func _on_finished(outcome: String) -> void:
	if outcome == "lost":
		_losses[_against] = _losses.get(_against, 0) + 1
	elif outcome != "fled":
		_losses.erase(_against)
	var finished_coins: int = fight.battle.coins_won
	remove_child(fight)
	fight.queue_free()
	fight = null
	_show_story()
	tamer.held = false
	for w: WildLife in live_wilds():
		w.refill()
	if outcome == "lost":
		var travel: PlaceTravel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
		if travel != null and GamePlaces.on_map(travel.area) != travel.area:
			# There is no Medical Center behind a star gate: the one of the town the gate stands in.
			travel.go_now(GamePlaces.on_map(travel.area))
		var at: Vector3 = rooms.counter_spot("medical")
		doors.start_inside("medical", at, 0.0)
	var new_badge: bool = outcome == "badge" and _new_badge
	_new_badge = false
	if new_badge:
		# The story hears of the win once the badge screen closes, so the leader talks after it.
		show_badge(GameGyms.of(_gym_fought), finished_coins)
		return
	if _save_failed:
		_open_panel("The fight could not be saved.", [["Done", "OK", close_panel]])
	fight_done.emit(outcome, _against)


## The badge screen (BadgeCard) over the room; the tamer waits until it closes.
func show_badge(gym: Dictionary, prize: int) -> void:
	if badge_card != null:
		return
	tamer.held = true
	_hold_rooms()
	badge_card = BadgeCard.make(gym, prize)
	badge_card.closed.connect(_on_badge_closed)
	_hud.add_child(badge_card)


func _on_badge_closed() -> void:
	badge_card.queue_free()
	badge_card = null
	# The prize was taken quietly behind the card: the purse shows the new total now.
	purse.hold()
	tamer.held = false
	tamer.act(Tamer.HOLD_UP, "badge-1" if _gym_fought == GameGyms.FIRST else "")
	_give_back_rooms()
	if _save_failed:
		_open_panel("The fight could not be saved.", [["Done", "OK", close_panel]])
	fight_done.emit("badge", _against)
