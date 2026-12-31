extends ChapterKit
## Nothing stops the first walk to be drawn for the first time: Story Mode and every trip draw all there is once while
## the screen is still dark (DrawAhead). The headless renderer makes no programs, so this checks what the freeze came
## from: that the wait happens behind the veil, covers what is hidden, and leaves everything as it was.
## tests/story/profile_first_walk.gd times it on a hidden screen.

const PLACE: String = "cinder-hollow"


## Hears what is pressed in the game.
class Ear:
	extends Node
	var heard: int = 0
	func _unhandled_input(event: InputEvent) -> void:
		heard += int(event.is_pressed())


func run() -> void:
	router = GameRouter.of(root)
	file = "user://tests/%s/draw-ahead.json" % ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	clear()
	write({"version": 1, "titans": [], "coins": 20, "badges": BADGES.slice(0, 2)})
	GameSave.of(root).use_file(file)
	check(not DrawAhead.wanted(), "a script run draws nothing ahead by itself")
	DrawAhead.in_scripts = true
	await story_opens_behind_the_veil()
	await covers_the_hidden()
	await a_fight_is_drawn_too()
	await dusk_is_put_back()
	await the_hole_is_made_beside()
	await the_hole_waits_for_calm()
	await a_trip_waits()
	await left_in_the_dark()
	DrawAhead.in_scripts = false
	clear()


## The Router's veil is still down, and nobody can press anything, while the town is drawn.
func story_opens_behind_the_veil() -> void:
	router.fade_time = 0.05
	var dark: Array[int] = [0]
	var noted: Array[int] = [0]
	var ready: Array[bool] = [false]
	var ear := Ear.new()
	var watch: Callable = func() -> void:
		if current_scene is StoryScreen and router.is_busy() and router._veil.color.a >= 1.0:
			dark[0] += 1
			var buddy: Buddy = (current_scene as StoryScreen).tamer().buddy
			ready[0] = buddy != null and buddy.figure != null and not buddy.visible
			if ear.get_parent() == null:
				current_scene.add_child(ear)
				# Beside a wild titan, with no calm left.
				var wild: WildLife = current_scene.get_node("BattleLife").wild
				wild._calm = 0.0
				wild.tamer.place_at(wild.wanderers[0]["node"].position)
			press(KEY_ENTER)
			noted[0] += int(router._note.visible and not router._note.text.is_empty())
	process_frame.connect(watch)
	WildLife.meet_in_scripts = true
	StoryLife.in_scripts = true
	await router.go("story")
	WildLife.meet_in_scripts = false
	StoryLife.in_scripts = false
	check(ready[0], "the titan that walks along stands ready, unseen, in the dark")
	check(ear.heard == 0, "nothing pressed in the dark reaches the game (%d)" % ear.heard)
	press(KEY_ENTER)
	check(ear.heard == 1, "what is pressed after it does")
	ear.queue_free()
	check(life().fight == null and life().wilds.all(func(wild: WildLife) -> bool: return wild.meeting.is_empty()), "no wild titan meets the tamer in the dark")
	screen().tamer().back_to_start()
	process_frame.disconnect(watch)
	router.fade_time = 0.0
	check(router.current == "story", "Story Mode opens")
	check(noted[0] == dark[0], "with words on it all the while (%d of %d frames)" % [noted[0], dark[0]])
	check(not router._note.visible, "which go with the veil")
	check(dark[0] > DrawAhead.FRAMES, "the screen waits for the town to be drawn (%d frames)" % dark[0])


func covers_the_hidden() -> void:
	var world: Node = screen().get_node("World")
	var hidden: Array[GeometryInstance3D] = []
	for thing: GeometryInstance3D in DrawAhead.things(world):
		if not thing.is_visible_in_tree():
			hidden.append(thing)
	check(hidden.any(func(thing: Node) -> bool: return thing.name == "Marks"), "the footprints, hidden until the first step, are among them")
	var unseen: int = await DrawAhead.once(world)
	check(unseen == hidden.size(), "all %d hidden things are drawn (%d)" % [hidden.size(), unseen])
	for thing: GeometryInstance3D in hidden:
		check(not thing.is_visible_in_tree(), "%s is still hidden" % thing.name)


## The trip's own veil stays down until the new place was drawn.
func a_trip_waits() -> void:
	var way: PlaceTravel = travel()
	way.life.party.badges.assign(BADGES)
	var drawn: Array[int] = [0, 0]
	var watch: Callable = func() -> void:
		if way._drawing:
			drawn[0] += 1
			drawn[1] += int(way._veil.color.a >= 1.0 and way._veil.visible and way.area == PLACE)
	process_frame.connect(watch)
	check(way.go(PLACE), "the trip starts")
	await until(func() -> bool: return not way.travelling(), "the trip to end")
	process_frame.disconnect(watch)
	check(drawn[0] >= DrawAhead.FRAMES, "the new place is drawn before it is shown (%d frames)" % drawn[0])
	check(drawn[1] == drawn[0], "behind the veil all the while (%d of %d frames)" % [drawn[1], drawn[0]])
	check(not way.tamer.held, "the tamer is free to walk")


## Drawing the other side of dusk leaves the hour's own lights as they were, by day and at night.
func dusk_is_put_back() -> void:
	var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
	day.held = true
	for at: float in [0.5, 0.92]:
		day.time = at
		day.apply()
		var glow: bool = day._environment.glow_enabled
		var lamp: bool = day._night_light.visible
		check(glow == (at > 0.5) and lamp == (at > 0.5), "glow and night light go with the hour (%s: %s %s)" % [at, glow, lamp])
		day.show_other_side_of_dusk()
		await wait_frames(2)
		check(day._environment.glow_enabled != glow and day._night_light.visible != lamp, "the other side of dusk is shown, for as long as it is drawn")
		check(day._night_light.light_energy > 0.0, "with a light that shines")
		await DrawAhead.once(screen().get_node("World"))
		check(day._environment.glow_enabled == glow and day._night_light.visible == lamp, "and the hour's own lights come back (%s)" % at)
	day.held = false


## With the low camera ClearView's hole is made for one thing of every kind, once in a run and beside the game.
func the_hole_is_made_beside() -> void:
	var clear: ClearView = screen().get_node("ClearView") as ClearView
	check(clear.camera.rig != null, "the low camera is on")
	# (A wild titan of another kind may have come meanwhile: it gets its turn too.)
	await until(func() -> bool: return clear._coming.is_empty() and clear.open_each_kind_beside() == 0, "the hole of every kind of thing to be made")
	check(not ClearView._tried.is_empty(), "the opening had the hole made for every kind of thing (%d)" % ClearView._tried.size())
	check(ClearView._hole_shaders.has(load(SeeThrough.FADED_SHADER)), "the hole's shaders outlive the screen, as what was tried does")
	var before: Array[Node] = clear.get_children()
	ClearView._tried.clear()
	var kinds: int = clear.open_each_kind_beside()
	check(kinds > 0 and clear._coming.size() == kinds, "each kind is made again (%d)" % kinds)
	# Something in the way of a kind that is not there yet stays whole; with its programs made it opens.
	var thing: ClearView.Thing = one_to_open(clear)
	check(thing != null, "there is a thing to try it on")
	var stand: Callable = put_in_the_way.bind(clear, thing)
	stand.call()
	clear._process(0.0)
	check(not thing.open, "%s in the way stays whole while its hole is being made" % thing.node.name)
	await until(func() -> bool: return clear._coming.is_empty(), "the hole of every kind to be made again")
	stand.call()
	clear._order.erase(thing.node.get_instance_id())
	clear._order.push_front(thing.node.get_instance_id())
	clear._next = clear._order.size() / 2
	clear._process(0.0)
	check(thing.open, "and opens when it is there")
	clear._measure(thing)
	await wait_frames(2)
	check(clear.get_children() == before, "no copy is left behind")


## While the player walks only the kind that is in the way is made (all of them in a row make the first walk stutter); the
## rest wait until nothing moves.
func the_hole_waits_for_calm() -> void:
	var clear: ClearView = screen().get_node("ClearView") as ClearView
	ClearView._tried.clear()
	# As if the tamer walked on and on.
	clear._moved_at = Time.get_ticks_msec() + 3600000
	var kinds: int = clear.open_each_kind_beside()
	await wait_frames(40)
	check(kinds > 1 and clear._coming.size() == kinds, "none is made while the player walks (%d of %d left)" % [clear._coming.size(), kinds])
	var thing: ClearView.Thing = one_to_open(clear)
	var kind: String = ClearView._kind_of(thing.node)
	put_in_the_way(clear, thing)
	clear._process(0.0)
	check(clear._wanted == [kind], "something in the way asks for its kind")
	clear._moved_at = Time.get_ticks_msec() + 3600000
	await until(func() -> bool: return not clear._coming.has(kind), "the kind in the way to be made")
	check(clear._coming.size() >= kinds - 3, "and only what is in the way (%d of %d left)" % [clear._coming.size(), kinds])
	clear._measure(thing)
	clear._moved_at = 0
	await until(func() -> bool: return clear._coming.is_empty(), "the rest to be made when nothing moves")
	check(not clear._making and clear._wanted.is_empty(), "then it is done")
	await until(DrawAhead.threads_are_free, "every thread to be free again")
	var busy: int = WorkerThreadPool.add_task(OS.delay_msec.bind(60), true)
	await process_frame
	check(not DrawAhead.threads_are_free(), "one busy thread is noticed")
	WorkerThreadPool.wait_for_task_completion(busy)


func one_to_open(clear: ClearView) -> ClearView.Thing:
	for id: int in clear._order:
		var one: ClearView.Thing = clear._things[id]
		if not one.open and one.node is MeshInstance3D and one.node.is_visible_in_tree() and not ClearView._kind_of(one.node).is_empty() \
				and clear._looks_of(one.node).any(func(look: Material) -> bool: return clear._twin(look) != null):
			return one
	return null


func put_in_the_way(clear: ClearView, thing: ClearView.Thing) -> void:
	var middle: Vector3 = clear.camera.global_position.lerp(clear.tamer.drawn_position() + Vector3.UP, 0.5)
	thing.boxes = [AABB(middle - Vector3.ONE, Vector3.ONE * 2.0)]
	thing.whole = thing.boxes[0]


## The opening drew a fight nobody sees as well, once in a run, and left nothing of it behind.
func a_fight_is_drawn_too() -> void:
	check(FightWarm._drawn, "the opening drew a fight")
	check(screen().find_children("FightWarm*", "SubViewport", true, false).is_empty(), "and took its stages away")
	check(not FightWarm._looks.is_empty(), "its shaders stay (%d)" % FightWarm._looks.size())
	var who: Array[GameTitans.Titan] = [GameTitans.of(root).get_titan("blazehound")]
	check(await FightWarm.draw(screen(), PLACE, who) == 0, "it is not done a second time")
	FightWarm._drawn = false
	check(await FightWarm.draw(screen(), PLACE, who) == 2, "the wild stage and the place's gym are drawn")
	for look: String in ["fx_card", "fx_flow", "fx_vine", "fx_bolt", "fx_ground"]:
		check(FightWarm._looks.has(FxKit.shader(look)), "the moves were drawn with %s" % look)
	check(FightWarm._looks.has(load(LookLight.SKY_SHADER)), "the fight's sky stays")
	check(FightWarm._looks.keys().any(func(look: Resource) -> bool: return look is BaseMaterial3D), "and its plain materials")


## A screen replaced while it gets ready never says it is done: the veil lifts all the same.
func left_in_the_dark() -> void:
	await router.go("menu")
	router.go("story")
	await until(func() -> bool: return current_scene is StoryScreen, "Story Mode to be there")
	await wait_frames(1)
	check(router.is_busy(), "it gets ready in the dark")
	change_scene_to_file(GameRouter.SCREENS["menu"])
	await until(func() -> bool: return not router.is_busy(), "the router to give up on it", 300)
	check(not router.is_busy() and router.current == "menu" and router._veil.color.a == 0.0, "the menu that took its place is seen (%s)" % router.current)


func press(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = key
		event.keycode = key
		event.pressed = down
		root.push_input(event)
