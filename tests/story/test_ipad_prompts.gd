extends ChapterKit
## Story Mode's prompts for two hands on a sideways iPad (ThumbPlace): Talk, Heal, Shop, Rip a pack and Travel stand at
## the right thumb, over the bike button and clear of the walking stick's half, at every iPad shape. On the PC and the
## ROG they stay bottom middle, "Shop" beside "Rip a pack".

## How far from the screen's right edge a thumb reaches while the hand holds the iPad (units of the 1024 high base).
const REACH: float = 480.0


func run() -> void:
	var controls: GameInput = GameInput.of(root)
	for device: String in [GameInput.IPAD, GameInput.PC]:
		controls.device = device
		if not await open_story("ipad-prompts", 3, team(2, 12)):
			return
		await calm()
		if device == GameInput.IPAD:
			await _at_the_thumb()
		else:
			await _bottom_middle()
		await router.go(GameRouter.MENU)
		await settle()
	finish()
	clear()


func _at_the_thumb() -> void:
	for size: Vector2i in IPAD_SIZES:
		root.size = size
		await wait_frames(2)
		for one: Button in await _every_prompt("%s" % size):
			var at: Rect2 = one.get_global_rect()
			var what: String = "%s: %s (%s)" % [size, one.name, at]
			check(Rect2(Vector2.ZERO, size).grow(-24.0).encloses(at), "on the screen, off its edges, " + what)
			check(at.position.x >= size.x - REACH, "in the right thumb's reach, " + what)
			check(at.size.y >= 90.0, "big enough for a thumb, " + what)
			var ride: RideButton = screen().get_node("RideButton") as RideButton
			check(at.end.y <= ride.middle().y - RideButton.RADIUS, "over the bike button, " + what)
			check(not (screen().get_node("TouchStick") as TouchStick).area().intersects(at), "not on the stick's side, " + what)


func _bottom_middle() -> void:
	for size: Vector2i in [BASE_SIZE, Vector2i(1820, 1024)]:
		root.size = size
		await wait_frames(2)
		for one: Button in await _every_prompt("%s" % size):
			var at: Rect2 = one.get_global_rect()
			check(at.end.y >= size.y - 60.0 and at.end.y < size.y, "%s: %s stands at the bottom (%s)" % [size, one.name, at])
			check(at.position.x < size.x / 2.0, "%s: %s stands in the middle, not at the thumb (%s)" % [size, one.name, at])


## Walks to each prompt in turn; returns the buttons, each checked to be shown and to keep clear of the others there.
func _every_prompt(size: String) -> Array[Button]:
	var out: Array[Button] = []
	var figure: StoryFigure = story().figures["tinker"]
	await stand(figure.global_position + Vector3(1.2, 0.0, 0.0))
	check(story().talk_button.visible, size + ": Talk shows")
	out.append(story().talk_button)
	await stand(travel().sign_spot() + Vector3(1.2, 0.0, 0.4))
	check(travel().prompt.visible, size + ": Travel shows")
	out.append(travel().prompt)
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	var doors: BuildingDoors = screen().get_node("Doors") as BuildingDoors
	doors.start_inside("medical", rooms.counter_spot("medical"), 0.0)
	await steps(5)
	check(life().prompt.visible, size + ": Heal shows")
	out.append(life().prompt)
	doors.start_inside("shop", rooms.counter_spot("shop"), 0.0)
	await steps(5)
	var pack: Button = rooms.get_node("Prompt/RipAPack") as Button
	check(pack.visible and life().buy_prompt.visible, size + ": Rip a pack and Shop show")
	check(not pack.get_global_rect().intersects(life().buy_prompt.get_global_rect()), size + ": and do not overlap")
	out.append_array([pack, life().buy_prompt])
	await out_of_room()
	return out
