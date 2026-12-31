class_name QuestLife
extends Node
## The secret quests in Story Mode (StoryLife.attach's `quests`): puts each quest's things into the place the tamer is in while
## their conditions hold (QuestThing), shows their button, keeps the goal line on the quest the player follows, and says when a
## quest is found, a part is done and it is over (QuestNote). The talking, the gifts and the fights are StoryLife's: a quest's
## people and events are in its book (StoryBook, QuestBook), and its progress in the player's save (Party.quests, QuestLog).

const FOUND: String = "Secret quest"
const DONE: String = "Quest done!"
## Somebody who comes out of a thing stands this far (m) before its middle first.
const DOOR_STEP: float = 1.35
## How long the view takes to a show and back (s), and how wide it is there (degrees).
const SHOT_TIME: float = 0.7
const SHOT_FOV: float = 42.0
const OVER_FOV: float = 50.0
## Farther off than this (m) a quest's things are not drawn.
const SEEN_FROM: float = 26.0
## The hidden node with what may still come (_get_ready); the place's name follows.
const AHEAD: String = "QuestAhead"

var story: StoryLife
var prompt: Button
## The things in the world now.
var things: Dictionary[String, QuestThing] = {}
## The thing the button is for now (null: none).
var near: QuestThing
## Notes still to show: [small words, big words, is it over].
var notes: Array[Array] = []
var note: QuestNote
## The camera of a show from near (null: none, the view is the tamer's own).
var shot: Camera3D
## The puzzle the view stands over now, from its own high spot ("overlook"), or null.
var over: QuestThing
var _gliding: Tween
## Parts done of each quest begun, as last seen.
var _parts: Dictionary[String, int] = {}


static func attach(of: StoryLife) -> QuestLife:
	var out := QuestLife.new()
	out.name = "QuestLife"
	out.story = of
	of.add_child(out)
	return out


func _ready() -> void:
	process_priority = 10  # After the camera: while the view stands over a puzzle, up on the stick is up in that picture.
	var layer := CanvasLayer.new()
	layer.name = "QuestHud"
	layer.layer = 11
	add_child(layer)
	prompt = Button.new()
	prompt.name = "Prompt"
	prompt.focus_mode = Control.FOCUS_NONE
	prompt.custom_minimum_size = Vector2(420.0, float(GameTheme.BUTTON_MIN_HEIGHT))
	story.life._place(prompt, 0)
	prompt.visible = false
	prompt.pressed.connect(use_near)
	layer.add_child(prompt)
	for id: String in book().quests:
		if log_of().started(id):
			_parts[id] = book().parts_done(id, log_of())
	refresh()
	_get_ready()


func book() -> QuestBook:
	return story.book.quests


func log_of() -> QuestLog:
	return story.life.party.quests


## What the quest the player follows wants now ("": none).
func goal() -> String:
	return book().goal(log_of())


## Puts the things there that should be there now, and takes away those that should not.
func refresh() -> void:
	var here: String = story.area()
	for id: String in book().things:
		var data: Dictionary = book().things[id]
		var wanted: bool = str(data["area"]) == here and StoryBook.meets(data.get("if", []), story.has)
		if wanted and not things.has(id):
			var thing: QuestThing = QuestThing.make(id, data, self)
			things[id] = thing
			var world: Node3D = story.screen.get_node("World") as Node3D
			var into: Node = world.get_node_or_null("Places") if here != GamePlaces.HEARTHFIELD else null
			if not thing.room().is_empty():
				into = QuestRoom.node(str(data["room"]), story)
			(into if into != null else world).add_child(thing)
			thing.stand()
			thing.clear_ground(world)
			for part: Node in thing.find_children("*", "GeometryInstance3D", true, false):
				(part as GeometryInstance3D).visibility_range_end = SEEN_FROM
			story._light(thing, world)
		elif not wanted and things.has(id):
			if near == things[id]:
				near = null
			if over == things[id]:
				over = null
				end_shot()
			things[id].queue_free()
			things.erase(id)
		elif wanted:
			things[id].flags_changed()


## Everything the quests of this place may still bring, built once and kept hidden under the world: its files are read and the
## graphics card's programs for it are made behind the dark screen (DrawAhead), not in the middle of the player's walk.
func _get_ready() -> void:
	var here: String = story.area()
	var world: Node3D = story.screen.get_node("World") as Node3D
	if world.has_node(AHEAD + here.to_pascal_case()):
		return
	var ahead := Node3D.new()
	ahead.name = AHEAD + here.to_pascal_case()
	ahead.visible = false
	ahead.process_mode = Node.PROCESS_MODE_DISABLED
	world.add_child(ahead)
	for id: String in book().things:
		var data: Dictionary = book().things[id]
		if str(data["area"]) != here or things.has(id) or book().is_done(str(data["quest"]), log_of()):
			continue
		var thing: QuestThing = QuestThing.make(id, data, self)
		ahead.add_child(thing)
		thing.stand()
		thing.get_ready()
		for body: Node in thing.find_children("*", "CollisionObject3D", true, false):
			body.free()
	for one: String in book().from_file:
		var who: Dictionary = story.book.trainers.get(one.trim_prefix("trainers/"), {})
		if who.has("wears"):
			var hood: Node3D = (load(str(who["wears"])) as PackedScene).instantiate() as Node3D
			LookToon.apply(hood)
			ahead.add_child(hood)


## Something happened in the story (StoryLife.hook).
func heard(hook: String) -> void:
	if hook.begins_with("arrive:"):
		refresh()
		_get_ready()
	elif hook.begins_with("flag:"):
		refresh()
		var flag: String = hook.trim_prefix("flag:")
		if QuestLog.owns(flag):
			_look_at_parts(flag.split(".")[1])


## A quest begun, a part of it done, or all of it: says so once.
func _look_at_parts(id: String) -> void:
	if not book().quests.has(id) or not log_of().started(id):
		return
	var parts: int = book().parts_done(id, log_of())
	var quest: Dictionary = book().quests[id]
	if not _parts.has(id):
		_parts[id] = parts
		follow(id)
		notes.append([FOUND, str(quest["title"]), false])
	elif parts > _parts[id]:
		_parts[id] = parts
		if book().is_done(id, log_of()):
			notes.append([DONE, str(quest["title"]), true])
			if log_of().follow == id:
				follow("")
		else:
			notes.append(["Part %d of %d done" % [parts, (quest["parts"] as Array).size()], str(quest["parts"][parts]["name"]), false])
	story.refresh_goal()


## The goal line follows quest `id` from now on ("": the story's own goal). Kept in the save.
func follow(id: String) -> void:
	log_of().follow = id
	story.life.party.persist()
	story.refresh_goal()


## Sets a flag of a quest and keeps it, then lets the story hear of it.
func keep_flag(flag: String) -> void:
	if flag.is_empty() or story.has(flag):
		return
	story.life.party.set_flag(flag)
	story.life.party.persist()
	story.hook("flag:" + flag)


## An event of the book, in its turn (the story is busy meanwhile). The tamer turns to `by` first.
func tell_event(event: String, by: QuestThing = null) -> void:
	var who: int = by.get_instance_id() if by != null else 0  # It may be gone by then.
	story.queue_job(func() -> void:
		var thing: QuestThing = instance_from_id(who) as QuestThing if is_instance_id_valid(who) else null
		if thing != null and thing.is_inside_tree() and thing.gap(feet()) < 4.0:
			story.tamer.turn_to(thing.global_position)
		await story.run_event(event))


## Plays thing `id`'s show. Awaitable.
func show(id: String) -> void:
	if things.has(id):
		await things[id].play_show()


## An event begins: its "look" is the thing the view goes close to. Awaitable.
func look(e: Dictionary) -> void:
	var thing: QuestThing = things.get(str(e.get("look", "")))
	if thing != null and shot == null:
		await thing.look_close()


## And what it had to say and show is over: back to the tamer, unless the next event looks too. Awaitable.
func look_away(e: Dictionary) -> void:
	if over == null and not story.book.events.get(str(e.get("then", "")), {}).has("look"):
		await end_shot()


## The view leaves the tamer's back and glides to `from`, looking at `at`: for a show the player should see from near. Awaitable.
func begin_shot(from: Vector3, at: Vector3, fov: float = SHOT_FOV) -> void:
	var own: Camera3D = story.screen.camera()
	if own == null or not own.is_current() or shot != null:
		return
	shot = Camera3D.new()
	shot.name = "QuestShot"
	shot.fov = own.fov
	shot.near = own.near
	shot.far = own.far
	story.screen.get_node("World").add_child(shot)
	shot.make_current()
	await _glide(own.global_transform, Transform3D(Basis.IDENTITY, from).looking_at(at), fov)


## And back behind the tamer. Awaitable.
func end_shot() -> void:
	while _gliding != null and _gliding.is_running():
		await _gliding.finished
		await get_tree().process_frame  # Whoever began that glide goes on first.
	if shot == null:
		return
	var own: Camera3D = story.screen.camera()
	await _glide(shot.global_transform, own.global_transform, own.fov)
	own.make_current()
	shot.queue_free()
	shot = null


func _glide(from: Transform3D, to: Transform3D, fov: float) -> void:
	var fov_before: float = shot.fov
	var tween: Tween = shot.create_tween()
	_gliding = tween
	tween.tween_method(func(u: float) -> void:
		shot.global_transform = from.interpolate_with(to, u)
		shot.fov = lerpf(fov_before, fov, u), 0.0, 1.0, SHOT_TIME).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	await tween.finished


## Some puzzles are seen best from above ("overlook": {"from": [x, z, up], "at": [x, z, up], "near": m}): while the player is at
## one, the view stands there, and glides back behind the tamer as they walk off.
func _look_over(at: Vector2, free: bool) -> void:
	if _gliding != null and _gliding.is_running():
		return
	var wanted: QuestThing = null
	for id: String in things:
		var look: Dictionary = things[id].data.get("overlook", {})
		if look.is_empty() or not things[id].playing() or not (free or over == things[id]):
			continue
		if things[id].gap(at) < float(look["near"]) + (1.0 if over == things[id] else 0.0):
			wanted = things[id]
	if over != null and wanted != over:
		over = null
		end_shot()
	elif over == null and wanted != null and shot == null and free:
		over = wanted
		var look: Dictionary = wanted.data["overlook"]
		begin_shot(wanted.here(look["from"]) + Vector3(0.0, float(look["from"][2]), 0.0), wanted.here(look["at"]) + Vector3(0.0, float(look["at"][2]), 0.0), float(look.get("fov", OVER_FOV)))


func _process(_delta: float) -> void:
	if over != null and shot != null:
		story.tamer.view_yaw = shot.global_rotation.y


## Nothing solid stands between these two spots.
func sees(from: Vector3, to: Vector3) -> bool:
	var ray := PhysicsRayQueryParameters3D.create(from, to)
	ray.exclude = [story.tamer.get_rid()]
	return story.tamer.get_world_3d().direct_space_state.intersect_ray(ray).is_empty()


## Where somebody comes out of thing `id` (`otherwise` when it is not here).
func door_of(id: String, otherwise: Vector2) -> Vector2:
	if not things.has(id):
		return otherwise
	var out: Vector3 = things[id].to_global(Vector3(0.0, 0.0, DOOR_STEP))
	return Vector2(out.x, out.z)


func feet() -> Vector2:
	return Vector2(story.tamer.global_position.x, story.tamer.global_position.z)


## The level a quest's trainer meets this player at: "match" (levels under or over the player's best) for each titan of the
## team, never under the level written there. A secret quest can be found at any time, and is a fair fight at any time.
static func team_for(trainer: Dictionary, party: Party) -> Array:
	var team: Array = trainer.get("team", [])
	if not trainer.has("match"):
		return team
	var best: int = 1
	for f: Fighter in party.team():
		best = maxi(best, f.level)
	return team.map(func(entry: Array) -> Array:
		return [entry[0], clampi(best + int(trainer["match"]), int(entry[1]), BattleRules.MAX_LEVEL)])


func _physics_process(delta: float) -> void:
	var inside: String = story.doors.building if story.doors.trip == BuildingDoors.Trip.INSIDE else ""
	var steady: bool = story.doors.trip == BuildingDoors.Trip.OUTSIDE or story.doors.in_hidden() and story.doors.trip == BuildingDoors.Trip.INSIDE
	var free: bool = not story.busy() and steady and not story.tamer.held
	var at: Vector2 = feet()
	near = null
	var best: float = INF
	for id: String in things:
		var thing: QuestThing = things[id]
		if thing.room() != inside:
			continue
		thing.step(delta, at, free)
		if not things.has(id):
			break  # It was solved and is gone: the others wait for the next step.
		if thing.wants_calm(at):
			_calm_the_wild()
		if free and story.near.is_empty() and thing.gap(at) < best and not thing.prompt(at).is_empty():
			best = thing.gap(at)
			near = thing
	_look_over(at, free)
	prompt.visible = near != null
	if near != null:
		prompt.text = near.prompt(at)
	_show_notes()


## No wild titan starts a fight now.
func _calm_the_wild() -> void:
	var wild: WildLife = story.life.wild
	if story.travel != null and story.travel.place != null:
		wild = story.travel.place.wild
	if wild != null:
		wild.keep_calm()


func _show_notes() -> void:
	if notes.is_empty() or is_instance_valid(note) or story.busy() or not story._queue.is_empty():
		return
	var next: Array = notes.pop_front()
	note = QuestNote.make(str(next[0]), str(next[1]), bool(next[2]))
	story.screen.add_child(note)


func use_near() -> void:
	if near == null or not prompt.visible or story.busy():
		return
	prompt.visible = false
	near.use(feet())


func _unhandled_input(event: InputEvent) -> void:
	if prompt.visible and event.is_action_pressed("ui_accept") and not event.is_echo():
		get_viewport().set_input_as_handled()
		use_near()
