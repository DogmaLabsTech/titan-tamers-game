extends ChapterKit
## While a fight covers the story's world, its people, titans and trees stand still and cost nothing; the day goes on,
## the walls and people stay where the tamer would bump into them, and when the fight is over it all moves again. Nor is
## its sky drawn behind the fight.
## Made-up save of its own, never the player's.


func run() -> void:
	if not await open_story("world-rests", 4, team(3, 20)):
		return
	await calm()
	await steps(20)
	var world: Node3D = screen().get_node("World") as Node3D
	var tamer: Tamer = screen().tamer()
	var day: DayCycle = world.get_node("DayCycle") as DayCycle
	var person: StoryFigure = story().figures["tinker"]
	var stood: Vector3 = tamer.global_position
	check(tamer.is_on_floor(), "the tamer stands on the ground")
	check(bumps_into(person), "the person can be bumped into")
	for time_round: int in 2:
		life().start_fight([Fighter.make(GameTitans.of(root), "bubbo", 3)] as Array[Fighter], false, "A wild one!")
		await wait_frames(5)
		check(fight() != null, "a fight is on")
		check(root.disable_3d and not fight().get_node("Root/StageView/Viewport").disable_3d, "only the fight's own world is drawn")
		for part: String in ["WildLife", "Tamer", "Camera", "Places", "HearthLife"]:
			check(not world.get_node(part).can_process(), "%s rests under the fight" % part)
		check(not person.can_process(), "the people rest")
		check(not person.player.can_process(), "and so do their moves")
		check(world.get_node("Sound").can_process(), "the town's sound goes on, to fade out")
		var hour: float = day.time
		await wait_frames(20)
		check(day.time != hour, "the day goes on")
		await steps(2)
		check(bumps_into(person), "the person still stands there for the world")
		fight().battle.outcome = "fled"
		fight()._finish()
		await wait_frames(2)
		check(life().fight == null, "the fight is over")
		check(not root.disable_3d, "the story's world is drawn again")
		for part: String in ["WildLife", "Tamer", "Camera", "Places", "HearthLife", "DayCycle", "Sound"]:
			check(world.get_node(part).can_process(), "%s moves again" % part)
		check(person.can_process() and world.is_visible_in_tree(), "and so do the people")
		await steps(3)
		check(tamer.is_on_floor() and tamer.global_position.distance_to(stood) < 0.05, "the tamer stands where it stood")
		check(bumps_into(person), "the person can be bumped into again")
	# A tree paused while the world was at rest stays the menu's business: a pause stops the day too.
	life().start_fight([Fighter.make(GameTitans.of(root), "bubbo", 3)] as Array[Fighter], false, "A wild one!")
	await wait_frames(3)
	paused = true
	check(not day.can_process(), "a paused game stops the day, fight or not")
	paused = false
	await GameRouter.of(root).go("menu")
	check(not root.disable_3d, "left in the middle of a fight, the next screen's world is drawn")
	clear()
	finish()


func bumps_into(person: StoryFigure) -> bool:
	var space: PhysicsDirectSpaceState3D = person.get_world_3d().direct_space_state
	var from: Vector3 = person.global_position + Vector3(1.0, 0.8, 0.0)
	var ray := PhysicsRayQueryParameters3D.create(from, person.global_position + Vector3(0.0, 0.8, 0.0))
	var hit: Dictionary = space.intersect_ray(ray)
	return not hit.is_empty() and hit["collider"] == person
