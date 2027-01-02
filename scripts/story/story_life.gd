class_name StoryLife
extends Node
## The story side of Story Mode (StoryLife.attach, after BattleLife): plays the StoryBook
## (data/story/). People stand in the town, the wild and the rooms; walking up to one shows a Talk
## button (or press accept). Trainers spot the tamer once, walk up, talk and fight (BattleLife's
## trainer fight: no catching, a prize). Beaten trainers outdoors offer a rematch. The goal line (the
## screen's Title) says what to do next; first-time tips and story events (a person walking up,
## gifts, flags, a fight) come from triggers on hooks (data/story/README.md lists them).
## While anyone talks the tamer, the wild titans and the counters stand still and Back is hidden.
## Flags and gifts go into the save through BattleLife's Party (one copy, so nothing is lost).
## Under a test or tool script it stays out of the way unless `in_scripts` is set (as WildLife).
## The gym's two members, who come before the leader, and their gates are GymLife's (`gym`).

## Set by tests that play the story; otherwise a script run (tests, stills) has no story.
static var in_scripts: bool = false

## Walking this close (m) to a person outdoors shows Talk.
const TALK_REACH: float = 1.9
## In a room, standing this close to the room's Counter spot talks to the person behind it.
const ROOM_REACH: float = 1.0
## A trainer or a person walking up stops this far from the tamer.
const MEET_GAP: float = 1.3
## Someone who speaks this near the tamer (m) is framed with it by the low camera (FollowCamera.talk_with).
const TWO_SHOT: float = 5.0
## Near tall grass (m from a patch's edge) for the "near_grass" hook.
const GRASS_NEAR: float = 1.5
## A trainer who did not win waits until the tamer is this much past their range before spotting again.
const SPOT_AGAIN: float = 2.0
## The goal line's font size and the room it leaves either side (for Pause and the coins); it also
## starts GOAL_GAP past the Pause button and ends GOAL_GAP before the coins, so a long goal never
## runs under either.
const GOAL_SIZE: int = 30
const GOAL_SIDE: float = 300.0
const GOAL_GAP: float = 20.0
## The goal line stays out of the way of signs at the top of the view: it
## shows for GOAL_SHOW seconds when it changes (and on arriving in a place), then
## fades out over GOAL_FADE seconds while the tamer walks; it shows again once the tamer has
## stood still for GOAL_IDLE seconds.
const GOAL_SHOW: float = 6.0
const GOAL_FADE: float = 0.6
const GOAL_IDLE: float = 2.5
const TALK_PROMPT: String = "Talk"
## Said when someone loses to a trainer who has no lines for it.
const LOST_LINE: String = "Good fight! Heal your titans and come back."
## After the ending (the flag GAME_COMPLETE), rare titans met in a place's wild area: their ids,
## their levels (lowest, highest) and the share of meetings that are one of them.
const GAME_COMPLETE: String = "game_complete"
const AFTER_GAME_WILDS: Dictionary[String, Dictionary] = {
	"hearthfield": {"pool": ["fossiblaze"], "levels": Vector2i(36, 40), "share": 0.12},
	"starfall-summit": {"pool": ["obsidraan", "crownadon", "nibula"], "levels": Vector2i(40, 45), "share": 0.3},
}

var screen: StoryScreen
var life: BattleLife
var tamer: Tamer
var doors: BuildingDoors
var rooms: RoomLife
## The island's other places (null in a run without travel): people stand in their own place.
var travel: PlaceTravel
var book: StoryBook
var box: TalkBox
var talk_button: Button
var _greeting: bool = false
var _fish_button: Button
var _talk: Button
var goal_label: Label
## The gym's members and gates (null in a scene without a gym hall).
var gym: GymLife
## The secret quests (data/story/quests/).
var quests: QuestLife
## Person or trainer id -> their figure in the world (Hearthfield's, and those of the places visited since).
var figures: Dictionary[String, StoryFigure] = {}
## The passers-by of each place visited so far (null where there are none).
var folk: Dictionary[String, TownFolk] = {}
## Who last walked up to the tamer (_come), and their id: a figure of their own, gone again after the talk.
var _comer: StoryFigure
var _comer_id: String = ""
## The person the Talk button would talk to now ("" when none).
var near: String = ""
## Hooks heard, oldest first (tests read it).
var heard: Array[String] = []
var _queue: Array[Callable] = []
var _busy: bool = false
var _holds: int = 0
var _hidden: Array[CanvasItem] = []
var _in_wild: bool = false
var _near_grass: bool = false
## Metres walked towards each distance trigger or tip ("trigger<i>" / "tip<i>"), since it last fired.
var _distance: Dictionary[String, float] = {}
var _last_feet: Vector3
## Seconds the goal line has shown since it last changed, and the tamer has stood still.
var _goal_age: float = 0.0
var _still: float = 0.0
var _resting: Dictionary[String, bool] = {}
## A friendly fight gives XP as usual, without firing the story's hooks.
var _rematch: bool = false
## Event id -> the triggers waiting for it to run.
var _queued_events: Dictionary[String, Array] = {}
## The gym leader had their say this visit to the gym (said once until the tamer comes in again).
var _gym_said: bool = false
## The music an event asks for while it runs ("" for the place's own; StoryMusic plays it).
var music_now: String = ""
## No music at all: something with a sound of its own has the screen (the opening's film).
var quiet: bool = false
## The crests' glow or the credits while an event shows them (tests read these).
var crests: CrestsGlow
var credits: CreditsRoll
## Where the player types the hero's name, while it is open.
var name_screen: HeroNameScreen
## A new player's opening (the dream and the waking), while it is there.
var opening: Opening


static func attach(story: StoryScreen) -> StoryLife:
	var story_life := StoryLife.new()
	story_life.name = "StoryLife"
	story_life.screen = story
	story.add_child(story_life)
	return story_life


## False under a test or tool script that did not ask for the story.
static func wanted() -> bool:
	return in_scripts or Engine.get_main_loop().get_script() == null


func _ready() -> void:
	life = screen.get_node("BattleLife") as BattleLife
	tamer = screen.tamer()
	doors = screen.get_node("Doors") as BuildingDoors
	rooms = screen.get_node("RoomLife") as RoomLife
	travel = screen.get_node_or_null("PlaceTravel") as PlaceTravel
	book = StoryBook.open()
	TalkFace.book = book
	StoryVoice.warm()
	for problem: String in book.validate(GameTitans.of(self)):
		push_error("StoryBook: " + problem)
	_build()
	place_people(GamePlaces.HEARTHFIELD)
	place_people(area())
	life.fight_done.connect(_on_fight_done)
	life.before_gym = _before_gym
	doors.entered.connect(_on_entered)
	if travel != null:
		travel.arrived.connect(_on_arrived)
	gym = GymLife.attach(self)
	quests = QuestLife.attach(self)
	_show_room_people()
	_after_game_wilds()
	_last_feet = tamer.global_position
	_in_wild = GamePlaces.in_wild(area(), tamer.global_position)
	refresh_goal()
	# Only a new player: a save with a story of its own opens as it always did, and Settings can give it a name.
	if Opening.is_new(life.party) and HeroNameScreen.wanted(life.party.save):
		queue_job(_ask_name)
	if Opening.wanted(life.party):
		opening = Opening.attach(self)
		queue_job(_play_opening)
	hook.call_deferred("open")


func _build() -> void:
	box = TalkBox.new()
	screen.camera().talk_box = box
	box.line_shown.connect(_on_line_shown)
	add_child(box)
	TextBox.warm(self)
	var layer := CanvasLayer.new()
	layer.name = "StoryHud"
	layer.layer = 11
	add_child(layer)
	talk_button = Button.new()
	talk_button.name = "Talk"
	talk_button.text = TALK_PROMPT
	talk_button.focus_mode = Control.FOCUS_NONE
	talk_button.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	life._place(talk_button, 0)
	talk_button.visible = false
	TextLook.button(talk_button, TextLook.PLAIN, "a", BattleLife.PROMPT_INSET)
	talk_button.pressed.connect(talk_to_near)
	layer.add_child(talk_button)
	_talk = talk_button
	goal_label = screen.get_node_or_null("Title") as Label
	if goal_label != null:
		goal_label.add_theme_font_size_override("font_size", GOAL_SIZE)
		TextLook.plate(goal_label)
		goal_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		goal_label.offset_left = GOAL_SIDE
		goal_label.offset_right = -GOAL_SIDE
		var pause: PauseMenu = screen.get_node_or_null("PauseMenu") as PauseMenu
		if pause != null and pause.button != null:
			goal_label.offset_left = maxf(GOAL_SIDE, pause.button.position.x + pause.button.custom_minimum_size.x + GOAL_GAP)


## Has the player this condition: "flag", "badge:id", "team:n" (at least n titans) or "place:id"
## (the tamer is there now) (StoryBook.holds).
func has(condition: String) -> bool:
	return StoryBook.holds(condition, life.party, area())


func refresh_goal() -> void:
	if goal_label != null:
		_fit_goal_right()
		var text: String = goal()
		if goal_label.text != text:
			goal_label.text = text
			show_goal()


## Shows the goal line again in full (it fades out GOAL_SHOW seconds later while the tamer walks).
func show_goal() -> void:
	_goal_age = 0.0
	if goal_label != null:
		goal_label.modulate.a = 1.0


## Fades the goal line out while the tamer walks and back in when it stands still (`step`: metres
## walked this tick).
func _fade_goal(step: float, delta: float) -> void:
	if goal_label == null:
		return
	_still = _still + delta if step < 0.001 else 0.0
	_goal_age += delta
	if _still >= GOAL_IDLE:
		_goal_age = 0.0
	# While somebody talks or asks, their words are what to read (and a leader's face may be up there).
	var talking: bool = box.is_open() or life.panel.visible
	var target: float = 1.0 if _goal_age <= GOAL_SHOW and not talking else 0.0
	goal_label.modulate.a = move_toward(goal_label.modulate.a, target, delta / GOAL_FADE)


## The goal line ends GOAL_GAP before the coins (top right; their width grows with the count).
func _fit_goal_right() -> void:
	var purse: Purse = life.purse
	var right: float = GOAL_SIDE
	if purse != null:
		right = maxf(right, purse.get_viewport_rect().size.x - purse.get_rect().position.x + GOAL_GAP)
	goal_label.offset_right = -right


## The goal line's words now: in a gym not won yet, who to beat next; then the secret quest the player follows; else the story's.
func goal() -> String:
	var in_gym: String = gym.goal() if gym != null else ""
	if in_gym.is_empty() and quests != null:
		in_gym = quests.goal()
	return in_gym if not in_gym.is_empty() else book.goal(has)


## The place the tamer is in (Hearthfield without travel).
func area() -> String:
	return travel.area if travel != null else GamePlaces.HEARTHFIELD


## The place a person or trainer belongs to (their "area", Hearthfield when they have none).
static func area_of(data: Dictionary) -> String:
	return str(data.get("area", GamePlaces.HEARTHFIELD))


## After a trip: the people in rooms are the ones of the place the tamer is in now (the rooms are
## shared by every place), and the town or wild area starts over; then "arrive:<place>".
func _on_arrived(place: String) -> void:
	place_people(place)
	_show_room_people()
	_after_game_wilds()
	_last_feet = tamer.global_position
	_in_wild = GamePlaces.in_wild(area(), tamer.global_position)
	show_goal()
	hook("arrive:" + place)


## The rooms are shared by every place: the people in them are the place's own, and the gym's keeper is this
## place's leader, with this gym's members and colours round them (GymLife).
func _show_room_people() -> void:
	var leader: Node3D = rooms.place_keeper("Gym", PeopleLooks.leader_path(leader_of(area())))
	if leader == null:
		push_warning("StoryLife: the gym has no keeper")
	else:
		_light(leader, screen.get_node("World") as Node3D)
	if gym != null:
		gym.dress(area())
	for id: String in figures:
		var data: Dictionary = book.who(id)
		if str(data.get("where", "")).begins_with("room:"):
			figures[id].visible = area_of(data) == area()


## The gym leader of place `place` (their person id, "" when the book has none).
func leader_of(place: String) -> String:
	for id: String in book.people:
		var person: Dictionary = book.people[id]
		if str(person.get("where", "")) == "counter:gym" and area_of(person) == place:
			return id
	return ""


## After the ending, the rare titans of AFTER_GAME_WILDS join the wild area of the place the tamer is in.
func _after_game_wilds() -> void:
	if not has(GAME_COMPLETE) or not AFTER_GAME_WILDS.has(area()):
		return
	var rare: Dictionary = AFTER_GAME_WILDS[area()]
	var wild: WildLife = travel.place.wild if travel != null and travel.place != null else life.wild
	wild.rare.assign(rare["pool"])
	wild.rare_levels = rare["levels"]
	wild.rare_share = float(rare["share"])


## Puts the people and trainers of place `place` in the world, once: Hearthfield's when Story Mode opens, another
## place's when the tamer first comes there. (Everyone at once held the opening up for people far out of sight.)
func place_people(place: String) -> void:
	var world: Node3D = screen.get_node("World") as Node3D
	for people: Dictionary in [book.people, book.trainers]:
		for id: String in people:
			if area_of(people[id]) == place and not figures.has(id):
				_place(id, people[id], world)
	if folk.has(place):
		return
	folk[place] = TownFolk.make(place, self)
	if folk[place] != null:
		var places: Node = world.get_node_or_null("Places") if place != GamePlaces.HEARTHFIELD else null
		(places if places != null else world).add_child(folk[place])
		_light(folk[place], world)
		# Some of them have something to say.
		for id: String in book.people:
			var person: Dictionary = book.people[id]
			if str(person.get("where", "")) == QuestBook.PASSER_BY and area_of(person) == place:
				figures[id] = folk[place].who(str(person["as"]))


func _place(id: String, data: Dictionary, world: Node3D) -> void:
	var where: String = str(data.get("where", ""))
	if not (where in ["town", "wild"] or where.begins_with("room:")):
		return
	var figure: StoryFigure = make_figure(id, data)
	if where.begins_with("room:"):
		# In the room's own node: the outdoors is hidden while the tamer is inside, the rooms are not.
		var room: Node3D = world.get_node_or_null("Rooms/" + where.trim_prefix("room:").capitalize()) as Node3D
		var spot: Node3D = room.find_child("Npc", true, false) as Node3D if room != null else null
		if spot == null:
			push_error("StoryLife: '%s' stands in a room with no Npc spot: %s" % [id, where])
			figure.free()
			return
		room.add_child(figure)
		# The spot faces the counter along its +z; a figure's front is -z.
		figure.global_transform = spot.global_transform.rotated_local(Vector3.UP, PI)
	elif area_of(data) == GamePlaces.HEARTHFIELD:
		world.add_child(figure)
		var at: Array = data["at"]
		figure.stand_at(Vector2(float(at[0]), float(at[1])), float(data.get("face", 0.0)))
	else:
		# Another place's person: "at" is from that place's middle (PlaceMaps), on its flat ground,
		# kept with the places (Hearthfield's outdoors is hidden while the tamer is away).
		var places: Node = world.get_node_or_null("Places")
		(places if places != null else world).add_child(figure)
		var at: Array = data["at"]
		var spot: Vector3 = PlaceMaps.world(area_of(data), Vector2(float(at[0]), float(at[1])))
		figure.stand_at(Vector2(spot.x, spot.z), float(data.get("face", 0.0)))
	figures[id] = figure
	_light(figure, world)


## Anyone added after DayCycle has gone through the World would stand in noon's light at night.
func _light(newcomer: Node3D, world: Node3D) -> void:
	var day: DayCycle = world.get_node_or_null("DayCycle") as DayCycle
	if day != null:
		day.light_newcomer(newcomer)


## The figure of person or trainer `id` (`data`), not in the world yet.
func make_figure(id: String, data: Dictionary) -> StoryFigure:
	var tint: Color = Color.html(str(data.get("tint", TownFolk.tint(str(data.get("as", ""))))))
	var model: String = str(data.get("model", "tamer"))
	# A passer-by who walks up is the one from the town ("as"); "wears" is somebody's own hood, made round the head's middle.
	var looks_as: String = str(data.get("as", id))
	var look: Dictionary = people_look(area_of(data), looks_as, model)
	if data.has("wears"):
		look = {"hat": str(data["wears"]), "hat_at": Vector3(0.0, PeopleLooks.HAT_FROM.get(model, PeopleLooks.HAT_HEAD) * float(data.get("size", 1.0)), 0.0)}
	var figure: StoryFigure = StoryFigure.make(looks_as, model, tint * (look.get("tint", Color.WHITE) as Color))
	figure.dress(float(data.get("size", look.get("scale", 1.0))), str(look.get("hat", "")), look.get("hat_at", Vector3.INF))
	return figure


## How the people of place `area` look (the world kit's "people" key, docs/world-kit.md): {tint
## (over each person's own), scale, hat (a model on the head), hat_at}, with "who": {person id: its
## own look} over it for one person. Titans (the villains) keep their own look.
static func people_look(area: String, id: String, model: String) -> Dictionary:
	if model.begins_with(StoryFigure.TITAN):
		return {}
	var people: Dictionary = PlaceMaps.of(area).get("people", {})
	var look: Dictionary = people.duplicate()
	look.erase("who")
	look.merge((people.get("who", {}) as Dictionary).get(id, {}), true)
	if id in PeopleLooks.BAREHEADED or id.begins_with(TownFolk.ID):
		look.erase("hat")
	return look


## True while the story, a fight, a counter or a door fade has the tamer.
func busy() -> bool:
	return _busy or box.is_open() or life.fight != null or life.panel.visible or life.shop.visible \
			or life.meeting() or DaycareLife.holds(screen) or (travel != null and (travel.panel.visible or travel.travelling())) \
			or not (doors.trip == BuildingDoors.Trip.OUTSIDE or doors.trip == BuildingDoors.Trip.INSIDE) \
			or GameRouter.of(self).is_busy()


func _physics_process(delta: float) -> void:
	var feet: Vector3 = tamer.global_position
	var free: bool = not busy()
	if free:
		refresh_goal()
	_fade_goal(Vector2(feet.x - _last_feet.x, feet.z - _last_feet.z).length(), delta)
	if free and not tamer.held:
		_track_walking(feet)
	_last_feet = feet
	var beside: String = _nearest_person() if free else ""
	if beside != near and not beside.is_empty():
		TalkFace.ahead([book.name_of(beside)] as Array[String])  # They may be spoken to next.
	near = beside
	Buddy.follow(self, free, delta)
	var by_post: bool = free and near.is_empty() and Fishing.by_post(self)
	var greet: bool = free and near.is_empty() and not by_post and _can_greet()
	if greet != _greeting:
		_greeting = greet
		# At the bottom in the middle, Talk would hide the little hop.
		if greet:
			ThumbPlace.put(_talk, 0)
		else:
			life._place(_talk, 0)
	if by_post and _fish_button == null:
		_fish_button = Fishing.prompt(self)
	if _fish_button != null:
		_fish_button.visible = by_post
	_talk.visible = not near.is_empty() or greet
	talk_button = _fish_button if by_post else _talk
	# One thing at a time: each of these marks the story busy before it waits on anything.
	if not _queue.is_empty() and not busy():
		_run_next()
	if not busy():
		_spot_trainers()


func _track_walking(feet: Vector3) -> void:
	if doors.is_inside():
		return
	var step: float = Vector2(feet.x - _last_feet.x, feet.z - _last_feet.z).length()
	if step > 2.0:
		return  # A jump (back to the start, out of a room), not a walk.
	var wild_now: bool = GamePlaces.in_wild(area(), feet)
	_measure("walk", step)
	if wild_now:
		_measure("wild_walk", step)
	if wild_now != _in_wild:
		_in_wild = wild_now
		hook("area:wild" if wild_now else "area:town")
	var grass: bool = wild_now and _by_grass(Vector2(feet.x, feet.z))
	if grass and not _near_grass:
		hook("near_grass")
	_near_grass = grass


func _by_grass(at: Vector2) -> bool:
	var patches: Array[Array] = WildLayout.TALL_GRASS
	if travel != null and travel.place != null:
		patches = travel.place.wild.grass_patches()
	for patch: Array in patches:
		var grass := Rect2((patch[0] as Vector2) - (patch[1] as Vector2) / 2.0, patch[1])
		if grass.grow(GRASS_NEAR).has_point(at):
			return true
	return false


## Adds `step` metres to every trigger and tip listening for the distance hook `hook_name`; one
## that has come its `meters` (and whose conditions hold) is queued; a trigger starts counting again.
func _measure(hook_name: String, step: float) -> void:
	for kind: String in ["trigger", "tip"]:
		var list: Array = book.triggers if kind == "trigger" else book.tips
		for i: int in list.size():
			var entry: Dictionary = list[i]
			if str(entry.get("on", "")) != hook_name:
				continue
			var key: String = "%s%d" % [kind, i]
			var walked: float = _distance.get(key, 0.0) + step
			_distance[key] = walked
			if walked < float(entry.get("meters", 0.0)):
				continue
			if kind == "trigger" and StoryBook.meets(entry.get("if", []), has):
				_distance[key] = 0.0
				_queue_trigger(entry)
			elif kind == "tip" and not has(StoryBook.tip_flag(entry)) and StoryBook.meets(entry.get("if", []), has):
				_distance[key] = -INF  # A tip shows once: never counted again this visit.
				_queue_tip(entry)


## Something happened: queue every trigger and tip listening for it.
func hook(hook_name: String) -> void:
	if _rematch:
		return
	heard.append(hook_name)
	if hook_name == "walk" or hook_name == "wild_walk":
		return  # Only by distance (_measure).
	if quests != null:
		quests.heard(hook_name)
	for t: Variant in book.triggers_for(hook_name, has):
		_queue_trigger(t)
	for tip: Variant in book.tips_for(hook_name, has):
		_queue_tip(tip)


## Queues the trigger's event once: a second trigger for an event already waiting joins it, and
## when its turn comes the event runs if any of them still holds (flags may have changed meanwhile).
func _queue_trigger(trigger: Dictionary) -> void:
	var event_id: String = str(trigger.get("do", ""))
	if _queued_events.has(event_id):
		(_queued_events[event_id] as Array).append(trigger)
		return
	_queued_events[event_id] = [trigger]
	_queue.append(func() -> void:
		var waiting: Array = _queued_events[event_id]
		_queued_events.erase(event_id)
		if waiting.any(func(t: Dictionary) -> bool: return StoryBook.meets(t.get("if", []), has)):
			await run_event(event_id))


func _queue_tip(tip: Dictionary) -> void:
	_queue.append(func() -> void: await _show_tip(tip))


## Queues something of the story's own (GymLife's meetings): run when it is its turn, the story busy
## meanwhile. `job` is awaitable.
func queue_job(job: Callable) -> void:
	_queue.append(job)


func _run_next() -> void:
	var job: Callable = _queue.pop_front()
	_busy = true
	await job.call()
	_busy = false


## Runs one event of the book (awaitable): its music starts, someone comes, says their lines, a
## show (the crests), gives (items and titans), sets flags, fights, leaves, travels, the credits,
## then the next event.
func run_event(id: String) -> void:
	var e: Dictionary = book.events.get(id, {})
	if e.is_empty():
		push_error("StoryLife: no event '%s'" % id)
		return
	var was_busy: bool = _busy
	var music_before: String = music_now
	_busy = true
	_hold()
	if e.has("music"):
		music_now = str(e["music"])
	var speaker: String = str(e.get("who", e.get("come", "")))
	var comer: StoryFigure = null
	if e.has("come"):
		comer = await _come(str(e["come"]), e.get("from", [3.0, 2.0]))
	await quests.look(e)
	await _say(book.lines(e.get("say", []), speaker))
	if str(e.get("show", "")) == "crests":
		crests = CrestsGlow.make(screen.camera())
		screen.add_child(crests)
		tamer.act(Tamer.HOLD_UP)
		await crests.finished
		crests = null
	elif str(e.get("show", "")).begins_with(QuestBook.SHOW):
		await quests.show(str(e["show"]).trim_prefix(QuestBook.SHOW))
	await quests.look_away(e)
	for entry: Variant in e.get("titans", []):
		var given: Fighter = Fighter.make(GameTitans.of(self), str(entry[0]), int(entry[1]))
		if given != null:
			life.party.fighters.append(given)  # Past the team's TEAM_SIZE it goes home.
		else:
			push_error("StoryLife: event '%s' gives a titan the data does not know: %s" % [id, entry])
	var gift: Dictionary = e.get("give", {})
	for item: Variant in gift:
		var count: int = int(gift[item])
		match str(item):
			"balls":
				life.party.balls += count
			"coins":
				life.party.coins += count
			_:
				life.party.add_item(str(item), count)
	for flag: Variant in e.get("set", []):
		life.party.set_flag(str(flag))
	if not gift.is_empty() or e.has("set") or e.has("titans"):
		await _persist()
	if not gift.is_empty() or e.has("titans"):
		tamer.act(Tamer.HOLD_UP, _to_show(gift, e.has("titans")))
	if e.has("fight"):
		await _trainer_fight(str(e["fight"]), comer)
	_release()
	if comer != null and (bool(e.get("leave", false)) or e.has("fight")):
		_walk_off(comer)
	if e.has("travel") and travel != null:
		if travel.go(str(e["travel"])):
			while travel.travelling():
				await get_tree().physics_frame
		elif travel.place == null or travel.place.id != str(e["travel"]):
			push_warning("StoryLife: event '%s' could not travel to %s" % [id, e["travel"]])
	if bool(e.get("credits", false)):
		_hold()
		credits = CreditsRoll.make(CreditsRoll.DATA, HeroName.of(life.party.save) if HeroName.is_set(life.party.save) else "")
		add_child(credits)
		await credits.finished
		credits = null
		_release()
	music_now = music_before
	refresh_goal()
	for flag: Variant in e.get("set", []):
		hook("flag:" + str(flag))
	if e.has("then"):
		await run_event(str(e["then"]))
	_busy = was_busy


## Which of a gift's things the kid holds up: a titan's ball, the balls, an item, a coin.
static func _to_show(gift: Dictionary, titan: bool) -> String:
	if titan or gift.has("balls"):
		return GameItems.TAMER_BALL
	for item: Variant in gift:
		if ItemModel.has_model(str(item)):
			return str(item)
	return "coin" if gift.has("coins") else ""


## A person who came walks away (the tamer may walk meanwhile) and is gone.
func _walk_off(comer: StoryFigure) -> void:
	if comer == _comer:
		_comer = null  # their next words come from afar: no talking pose over the walk
	var back: Vector3 = comer.global_position + (comer.global_position - tamer.global_position).normalized() * 5.0
	tamer.act(Tamer.WAVE)
	await comer.walk_to(back)
	comer.queue_free()


## A person walks up to the tamer from `from` ([x, z] metres off the tamer, or a quest's thing, "quest:<thing>": out of its
## door): a figure of their own.
func _come(id: String, from: Variant) -> StoryFigure:
	var off: Vector2 = Vector2(float(from[0]), float(from[1])) if from is Array else Vector2(3.0, 2.0)
	var figure: StoryFigure = make_figure(id, book.who(id))
	figure.name = "Comer_" + id
	_comer = figure
	_comer_id = id
	screen.get_node("World").add_child(figure)
	var feet: Vector3 = tamer.global_position
	var start: Vector2 = Vector2(feet.x + off.x, feet.z + off.y)
	figure.stand_at(quests.door_of(str(from).trim_prefix(QuestBook.SHOW), start) if from is String else start)
	figure.collision_layer = 0  # Only walks up and away again: it never blocks anything.
	await figure.walk_to(feet, MEET_GAP)
	if not is_inside_tree():
		await tree_entered  # Story Mode was left while they walked: no one meets, and this goes with it.
	figure.face(feet)
	_turn_tamer_to(figure)
	return figure


## Turns the tamer on foot to face `figure` (on the bike it stays as it is).
func _turn_tamer_to(figure: Node3D) -> void:
	tamer.turn_to(figure.global_position)


## A trainer's fight from start to end: before lines, the fight, then their lines for how it went.
## A win sets "beat_<id>". Awaitable.
func _trainer_fight(id: String, figure: StoryFigure) -> void:
	var t: Dictionary = book.trainers.get(id, {})
	if figure != null:
		_turn_tamer_to(figure)
	await _say(book.lines(t.get("before", []), id))
	_release_all()
	if not life.start_trainer(id, book.name_of(id), QuestLife.team_for(t, life.party), int(t.get("prize", 0))):
		_hold()
		return
	var outcome: String = (await life.fight_done)[0]
	_hold()
	if outcome == "won":
		life.party.set_flag("beat_" + id)
		await _persist()
		await _say(book.lines(t.get("won", []), id))
		hook("flag:beat_" + id)
	elif outcome == "lost":
		var said: Array = t.get("lost", [LOST_LINE])
		await _say(book.lines(said, id))
	refresh_goal()


func _show_tip(tip: Dictionary) -> void:
	if has(StoryBook.tip_flag(tip)) or not StoryBook.meets(tip.get("if", []), has):
		return
	_hold()
	# The bike's tip names a controller's button: the one the player has for it.
	var words: String = str(tip.get("text", "")).replace("or Y on a controller", "or %s on a controller" % PadLayout.name_of("y"))
	await _say([{"who": "Tip", "text": words}] as Array[Dictionary])
	life.party.set_flag(StoryBook.tip_flag(tip))
	await _persist()
	_release()


## The hero's name, before anyone says a word: a new game's first screen.
func _ask_name() -> void:
	_hold()
	name_screen = HeroNameScreen.make()
	add_child(name_screen)
	var said: Array = await name_screen.finished
	name_screen = null
	if HeroName.keep(life.party, str(said[0])) != OK:
		await _say([{"who": "", "text": "This could not be saved."}] as Array[Dictionary])
	_release()


## A new player's first minute: the dream, then the hero wakes up at home (Opening). Once in a save.
func _play_opening() -> void:
	_hold()
	await opening.play()
	life.party.set_flag(Opening.FLAG)
	await _persist()
	opening.queue_free()
	opening = null
	_release()
	show_goal()
	hook("flag:" + Opening.FLAG)


## Says `lines` with the hero's name put in.
func _say(lines: Array[Dictionary]) -> void:
	if lines.is_empty():
		return
	# A message is read off the phone; told face to face, the kid nods along.
	var message: bool = book.is_message(lines)
	if message:
		tamer.act(Tamer.READ, TamerThing.PHONE)
	var named: Array[Dictionary] = []
	for line: Dictionary in lines:
		named.append(line.merged({"text": HeroName.fill(str(line.get("text", "")), life.party.save),
				"voice": StoryVoice.key_of(str(line.get("who", "")), str(line.get("text", "")))}, true))
	box.say(named)
	var here: Dictionary[String, StoryFigure] = {}
	here.assign(figures)
	if is_instance_valid(_comer):
		here[_comer_id] = _comer
	for id: String in here:
		var speaks: bool = lines.any(func(line: Dictionary) -> bool: return str(line.get("who", "")) == book.name_of(id))
		here[id].talk(speaks)
		if speaks and here[id].life != null:
			here[id].life.mouth_from = _mouth_of.bind(book.name_of(id))
		# The low camera frames the tamer and whoever speaks beside it.
		if speaks and here[id].visible and here[id].global_position.distance_to(tamer.global_position) < TWO_SHOT:
			screen.camera().talk_with = here[id]
	# A gym's leader is not one of the figures: the keeper of its room.
	var leader: PersonLife = gym.leader_life() if gym != null and gym.in_gym() else null
	if leader != null:
		leader.mouth_from = _mouth_of.bind(str(GameGyms.of(gym.gym).get("leader", "")))
	await box.finished
	if is_instance_valid(leader):
		leader.mouth_from = Callable()
	# Only the phone goes away: a gift still held up when the message came is held up to its end.
	if message and tamer._act == Tamer.READ:
		tamer.end_act()
	screen.camera().talk_with = null
	for id: String in here:
		if is_instance_valid(here[id]):
			here[id].talk(false)
			if here[id].life != null:
				here[id].life.mouth_from = Callable()


## How open the mouth of `who` is while the talking box is up: as their voice goes, shut while somebody else speaks, and -1
## (PersonLife moves it by itself) for a line that is only read.
func _mouth_of(who: String) -> float:
	if box.queue.is_empty() or str(box.queue[0].get("who", "")) != who:
		return 0.0
	return box.voices().mouth() if not box.voice().is_empty() else -1.0


## The kid nods along as the next line comes (the first is only listened to).
func _on_line_shown(index: int) -> void:
	if index > 0 and not book.is_message(box.queue):
		tamer.act(Tamer.NOD)


## Says `lines` ([{who, text}]) with the tamer held still. Awaitable.
func tell(lines: Array[Dictionary]) -> void:
	_hold()
	await _say(lines)
	_release()


## Says `lines` once in a save: the flag is set and saved while the tamer is still held. Awaitable.
func tell_once(lines: Array[Dictionary], flag: String) -> void:
	_hold()
	await _say(lines)
	life.party.set_flag(flag)
	await _persist()
	_release()


func _persist() -> void:
	if life.party.persist() != OK:
		await _say([{"who": "", "text": "This could not be saved."}] as Array[Dictionary])


## The person the tamer can talk to now: outdoors (and among a gym's members) the nearest within
## TALK_REACH; in a room, the room's person when the tamer stands at its counter.
func _nearest_person() -> String:
	var feet: Vector3 = tamer.global_position
	var best: String = ""
	var best_gap: float = TALK_REACH
	for id: String in figures:
		var figure: StoryFigure = figures[id]
		var where: String = str(book.who(id).get("where", ""))
		if not figure.visible or figure.collision_layer == 0:
			continue  # Not here, or on their way somewhere.
		if where.begins_with("room:"):
			var building: String = where.trim_prefix("room:")
			if doors.trip == BuildingDoors.Trip.INSIDE and doors.building == building:
				var spot: Vector3 = rooms.counter_spot(building)
				if Vector2(feet.x - spot.x, feet.z - spot.z).length() <= ROOM_REACH:
					return id
			continue
		if doors.is_inside() != (where == GameGyms.IN_GYM):
			continue
		var gap: float = Vector2(feet.x - figure.global_position.x, feet.z - figure.global_position.z).length()
		if gap < best_gap:
			best_gap = gap
			best = id
	return best


## While the story holds the tamer (someone walking up, a pause, a save) cancel must not reach the
## router's Back: the talking box and the choice panel take it while open.
func _input(event: InputEvent) -> void:
	if (_holds > 0 or _busy) and name_screen == null and not box.is_open() and life.fight == null \
			and not life.panel.visible and event.is_action("ui_cancel"):
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept") and not event.is_echo() and talk_button.visible and not busy():
		get_viewport().set_input_as_handled()
		talk_to_near()


## People, the lab, the clothing shop, a signpost, a shut star gate and the daycare's desk get the button before the walking titan.
func _can_greet() -> bool:
	if tamer.buddy == null or not tamer.buddy.can_greet() or (quests != null and quests.near != null) or (travel != null and travel.at_sign()):
		return false
	if DaycareLife.asks(screen):
		return false
	var lab := screen.get_node_or_null("LabDoor") as LabDoor
	if lab != null and lab.at_door():
		return false
	var clothes := screen.get_node_or_null("ClothesDoor") as ClothesDoor
	if clothes != null and clothes.at_door():
		return false
	var gate := screen.get_node_or_null("World/StarGate") as StarGate
	return gate == null or not gate.prompt.visible


## Talks to the person beside the tamer or greets the titan (the Talk button, or accept).
func talk_to_near() -> void:
	if busy():
		return
	if near.is_empty():
		if talk_button == _fish_button and Fishing.by_post(self):
			_busy = true
			await Fishing.play(self)
			_busy = false
		elif _can_greet():
			tamer.buddy.greet()
		return
	var id: String = near
	_busy = true
	tamer.act(Tamer.TELL)
	await talk_to(id)
	_busy = false


## One talk with `id`: a person's lines for now, or a trainer's chat (their before lines and a
## fight when not yet beaten). Then their line set's event, if it has one.
func talk_to(id: String) -> void:
	var figure: StoryFigure = figures.get(id)
	_hold()
	if figure != null and not str(book.who(id).get("where", "")).begins_with("room:"):
		figure.face(tamer.global_position)
		_turn_tamer_to(figure)
	var then: String = ""
	if book.trainers.has(id):
		if not has("beat_" + id) and not (gym != null and gym.only_chats(id)):
			_resting[id] = true
			if gym != null:
				gym.rest(id)
			await _trainer_fight(id, figure)
			_release()
			return
		await _say(book.lines(book.trainers[id].get("chat", []), id))
		if book.trainers[id]["where"] in ["town", "wild"]:
			await _ask_rematch(id, figure)
	else:
		var talk: Dictionary = book.talk_of(id, has)
		await _say(book.lines(talk.get("say", []), id))
		then = str(talk.get("then", ""))
	_release()
	hook("talk:" + id)
	if not then.is_empty():
		await run_event(then)


## Keep both faces in view above the question. As at a gym already won, Not now comes first.
func _ask_rematch(id: String, figure: StoryFigure) -> void:
	screen.camera().talk_with = figure
	life._open_panel("Battle again?", [["NotNow", "Not now", life.close_panel], ["Fight", "Yes!", _fight_again.bind(id)]], null, book.name_of(id))
	# A double tap to finish the chat must not start a fight.
	var yes := life.panel_buttons.get_node("Fight") as Button
	yes.mouse_filter = Control.MOUSE_FILTER_IGNORE
	get_tree().create_timer(PauseChoice.TOO_SOON).timeout.connect(yes.set_mouse_filter.bind(Control.MOUSE_FILTER_STOP))
	await life.panel.hidden
	screen.camera().talk_with = null


## Straight to the fight, with the same team. Only the first win pays coins.
func _fight_again(id: String) -> void:
	life.close_panel()
	_rematch = life.start_trainer(id, book.name_of(id), book.trainers[id]["team"], 0)


## A trainer not yet beaten sees the tamer in range: "!", walks up, and the fight begins.
func _spot_trainers() -> void:
	if doors.is_inside():
		return
	var feet: Vector3 = tamer.global_position
	for id: String in book.trainers:
		if not figures.has(id) or has("beat_" + id):
			continue
		var figure: StoryFigure = figures[id]
		var reach: float = float(book.trainers[id].get("spot", 0.0))
		var gap: float = Vector2(feet.x - figure.global_position.x, feet.z - figure.global_position.z).length()
		if _resting.get(id, false):
			if gap > reach + SPOT_AGAIN:
				_resting[id] = false
			continue
		if reach > 0.0 and gap <= reach:
			_resting[id] = true
			_busy = true
			await _spotted(id, figure)
			_busy = false
			return


## A trainer who stands their ground (a gym's member) sees the tamer: "!" for `notice` seconds, then
## their fight. Awaitable.
func meet_trainer(id: String, figure: StoryFigure, notice: float) -> void:
	_hold()
	figure.face(tamer.global_position)
	figure.exclaim(true)
	tamer.act(Tamer.STARTLE)
	tamer.turn_to(figure.global_position)
	await get_tree().create_timer(notice, false, true).timeout
	figure.exclaim(false)
	await _trainer_fight(id, figure)
	_release()


func _spotted(id: String, figure: StoryFigure) -> void:
	_hold()
	var home: Transform3D = figure.global_transform
	figure.face(tamer.global_position)
	figure.exclaim(true)
	tamer.act(Tamer.STARTLE)
	tamer.turn_to(figure.global_position)
	await get_tree().create_timer(0.7, false, true).timeout
	figure.exclaim(false)
	var layer: int = figure.collision_layer
	figure.collision_layer = 0
	await figure.walk_to(tamer.global_position, MEET_GAP)
	await _trainer_fight(id, figure)
	await figure.walk_to(home.origin)
	figure.global_transform = home
	figure.collision_layer = layer
	_release()


## Gives the gym leader their say before the gym's question (BattleLife.before_gym). Until the gym's
## members are beaten they only say who comes first: no question.
func _before_gym(gym_id: String, then: Callable) -> bool:
	var leader: String = ""
	for id: String in book.people:
		var person: Dictionary = book.people[id]
		if str(person.get("where", "")) == "counter:gym" and gym_id == GamePlaces.gym_of(area_of(person)):
			leader = id
	if gym != null and not gym.next_member().is_empty():
		if not busy():
			queue_job(func() -> void: await tell(gym.first_the_members()))
		return true
	if leader.is_empty() or _gym_said:
		return false
	if busy():
		return true  # The story has the tamer: the press is let go, the question does not open.
	var talk: Dictionary = book.talk_of(leader, has)
	if talk.is_empty():
		return false
	_gym_said = true
	_talk_then(leader, talk, then)
	return true


## The leader's lines, their line set's event (before the question: it may set what the question
## asks about), then the gym's question (`then`).
func _talk_then(id: String, talk: Dictionary, then: Callable) -> void:
	_busy = true
	_hold()
	await _say(book.lines(talk.get("say", []), id))
	_release()
	if talk.has("then"):
		await run_event(str(talk["then"]))
	_busy = false
	hook("talk:" + id)
	then.call()


func _on_entered(building: String) -> void:
	if building == "gym":
		_gym_said = false
	hook("enter:" + building)


func _on_fight_done(outcome: String, against: String) -> void:
	if _rematch:
		_rematch = false
		return
	hook("fight:any")
	hook("fight:" + outcome)
	if not against.is_empty():
		hook("fight:%s:%s" % [outcome, against])


## Holds the tamer, the wild titans and the counters still and hides Back, the stick and the bike
## button; nested holds need as many releases.
func _hold() -> void:
	_holds += 1
	if _holds > 1:
		return
	tamer.held = true
	tamer.held_push = Vector2.ZERO
	for wild: WildLife in life.live_wilds():
		wild.set_physics_process(false)
	life.set_physics_process(false)
	life.prompt.visible = false
	life.buy_prompt.visible = false
	rooms.set_physics_process(false)
	rooms.set_process_unhandled_input(false)
	(rooms.get_node("Prompt") as CanvasLayer).visible = false
	talk_button.visible = false
	_hidden.clear()
	for path: NodePath in [^"TouchStick", ^"RideButton"]:
		var item: CanvasItem = screen.get_node_or_null(path) as CanvasItem
		if item != null and item.visible:
			item.visible = false
			_hidden.append(item)


func _release() -> void:
	if _holds <= 0:
		return
	_holds -= 1
	if _holds > 0:
		return
	tamer.held = false
	for wild: WildLife in life.live_wilds():
		wild.set_physics_process(true)
	life.set_physics_process(true)
	rooms.set_physics_process(true)
	rooms.set_process_unhandled_input(true)
	(rooms.get_node("Prompt") as CanvasLayer).visible = true
	var touching: bool = GameInput.of(self).last_kind == GameInput.TOUCH
	for item: CanvasItem in _hidden:
		item.visible = touching if item.name in ["TouchStick", "RideButton"] else true
	_hidden.clear()


## Lets go of every hold (a fight takes the screen over and gives it back itself).
func _release_all() -> void:
	while _holds > 0:
		_release()


## How many holds are on (tests read it).
func holds() -> int:
	return _holds
