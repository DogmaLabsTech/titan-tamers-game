class_name DrawAhead
extends RefCounted
## Draws everything under a node once while the screen is still dark: what is behind the camera, far off or hidden
## (a footprint, a door, a reward) too. The graphics card makes its programs the first time a thing is drawn, 0.2 to
## 0.5 s for some, and that used to stop the game in the middle of the first walk through every place. Now it is part
## of the wait behind the veil (the Router's when Story Mode opens, PlaceTravel's on a trip).
## Only the rendering server is told: the nodes keep their own `visible`, so no script sees any of it.
##   await DrawAhead.once(world)

## Frames everything is drawn for: the first makes the programs, the second is drawn with them. (Counted by process_frame:
## a minimised window draws nothing, and waiting for a drawn frame would keep the screen dark for good.)
const FRAMES: int = 2
## A queue of programs this short (ms) held only ones kept from an earlier day; else how long the last may still take: made().
const AT_ONCE: int = 60
const LAST_ONES: int = 500
## finished() has every thread sleep this long (microseconds; Windows wakes them up to a millisecond late, so longer there),
## asks again after so many frames, and gives up after so long (ms).
const NAP: int = 1000
const NAP_WINDOWS: int = 3000
const NAP_EVERY: int = 4
const LONGEST: int = 3000

## Set by tests that want it; otherwise a script run (tests, stills) draws nothing ahead by itself.
static var in_scripts: bool = false


## False under a test or tool script that did not ask for it.
static func wanted() -> bool:
	return in_scripts or Engine.get_main_loop().get_script() == null


## ClearView's hole is got ready for every kind of thing too, beside the game (ClearView.open_each_kind_beside).
## Draws all of `under` for FRAMES frames as the hour is, and as long again with the lights of the other side of dusk
## (DayCycle: its glow and its night light need programs of their own for everything in sight), then puts everything back as its nodes say. Returns how many things that were not
## being shown were drawn (0 when `under` is not in the tree).
static func once(under: Node) -> int:
	if not under.is_inside_tree():
		return 0
	var tree: SceneTree = under.get_tree()
	var drawn: Array[GeometryInstance3D] = things(under)
	var unseen: int = drawn.filter(func(thing: GeometryInstance3D) -> bool: return not thing.is_visible_in_tree()).size()
	var day: DayCycle = under.get_node_or_null("DayCycle") as DayCycle
	var clear: ClearView = under.get_node_or_null("../ClearView") as ClearView
	# What has just come is known to ClearView a frame later.
	await _draw(tree, drawn, 1)
	if is_instance_valid(clear):
		# (Not in the dark: the wait would be much longer.)
		clear.open_each_kind_beside()
	await _draw(tree, drawn, FRAMES)
	# (Where every picture is finished the same way, the glow needs no programs of its own, and the light's come beside the
	# game: that second drawing is left out.)
	if is_instance_valid(day) and not OneWay.wanted():
		day.show_other_side_of_dusk()
		await _draw(tree, drawn, FRAMES)
	if is_instance_valid(day):
		day.back_to_now()
	for thing: Variant in drawn:
		if is_instance_valid(thing):
			_put_back(thing as GeometryInstance3D)
	return unseen


## Waits until the programs of what stands hidden in the tree are made: Godot makes them beside the game as soon as a
## thing is in a 3D world, shown or not. They wait in one queue for the computer's threads: when a job put in behind them
## is done, the last of them have at least begun. If that took a while they are being made for the first time, and the
## last ones get `last_ones` more ms (not when `hurry` says true: nobody minds the game standing still).
static func made(tree: SceneTree, hurry: Callable = Callable(), last_ones: int = LAST_ONES) -> void:
	for i: int in 2:
		await tree.process_frame
	var began: int = Time.get_ticks_msec()
	# (Anything that does nothing, but not a function of a script: one still waiting when the game is closed crashed it.)
	var behind: int = WorkerThreadPool.add_task(Engine.get_frames_drawn, true)
	while not WorkerThreadPool.is_task_completed(behind):
		await tree.process_frame
	WorkerThreadPool.wait_for_task_completion(behind)
	if Time.get_ticks_msec() - began < AT_ONCE:
		return
	var end: int = Time.get_ticks_msec() + last_ones
	while Time.get_ticks_msec() < end and not (hurry.is_valid() and hurry.call()):
		await tree.process_frame


## Waits until every program asked for is really there, not only begun: a thing drawn sooner stops the game until its own
## are done. For work beside a game that is being played: nothing else is asked for meanwhile.
static func finished(tree: SceneTree) -> void:
	await made(tree, Callable(), 0)
	var end: int = Time.get_ticks_msec() + LONGEST
	while not threads_are_free() and Time.get_ticks_msec() < end:
		for i: int in NAP_EVERY:
			await tree.process_frame


## Is none of the computer's threads making a program (Godot doesn't say)? Each gets a short nap at the same time: with
## one of them busy another has to sleep twice, and it takes twice as long.
static func threads_are_free() -> bool:
	var most: int = ProjectSettings.get_setting_with_override("threading/worker_pool/max_threads")
	var nap: int = NAP_WINDOWS if OS.has_feature("windows") else NAP
	var naps: PackedInt64Array = []
	var began: int = Time.get_ticks_usec()
	for i: int in most if most > 0 else OS.get_processor_count():
		naps.append(WorkerThreadPool.add_task(OS.delay_usec.bind(nap), true))
	for task: int in naps:
		WorkerThreadPool.wait_for_task_completion(task)
	return Time.get_ticks_usec() - began < nap * 1.8


## Lets `frames` frames be drawn with all of `drawn` in them: shown, out of the camera's sight and past the distance it is
## drawn from (LowViewCost: the rooms stand far out of town) as well. Said again for every frame: a node that changes
## tells the rendering server its own again.
static func _draw(tree: SceneTree, drawn: Array[GeometryInstance3D], frames: int) -> void:
	for i: int in frames:
		for thing: Variant in drawn:
			if is_instance_valid(thing):
				var instance: RID = (thing as GeometryInstance3D).get_instance()
				RenderingServer.instance_set_visible(instance, true)
				RenderingServer.instance_set_ignore_culling(instance, true)
				RenderingServer.instance_geometry_set_visibility_range(instance, 0.0, 0.0, 0.0, 0.0, RenderingServer.VISIBILITY_RANGE_FADE_DISABLED)
		await tree.process_frame


## What `once` draws: every mesh, row of meshes, particle and word in 3D under `under`, shown or not.
static func things(under: Node) -> Array[GeometryInstance3D]:
	var out: Array[GeometryInstance3D] = []
	out.assign(under.find_children("*", "GeometryInstance3D", true, false))
	return out


## As the node says now: it may have been shown or hidden meanwhile.
static func _put_back(thing: GeometryInstance3D) -> void:
	RenderingServer.instance_set_ignore_culling(thing.get_instance(), false)
	RenderingServer.instance_set_visible(thing.get_instance(), thing.is_visible_in_tree())
	RenderingServer.instance_geometry_set_visibility_range(thing.get_instance(), thing.visibility_range_begin, thing.visibility_range_end,
			thing.visibility_range_begin_margin, thing.visibility_range_end_margin, thing.visibility_range_fade_mode as RenderingServer.VisibilityRangeFadeMode)
