class_name WildTestKit
extends GameTest
## Shared steps for the wild area's tests (tests/story/test_wild_*.gd): open Story Mode, place the
## tamer on the ground, walk it with the walking actions (as a stick or keys would) towards a point
## or in a direction. Not a test itself (check.sh runs only test_*.gd).

const STEPS_PER_SECOND: int = 60
const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]
## The tamer's capsule radius (scenes/story/build_story.gd).
const TAMER_RADIUS: float = 0.35

var router: GameRouter


## Opens Story Mode; false (and a failed check) when it did not open.
func open_story() -> bool:
	router = GameRouter.of(root)
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	return screen() != null


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func tamer() -> Tamer:
	return screen().tamer()


func world() -> Node3D:
	return screen().get_node("World") as Node3D


func gate() -> Gate:
	return world().get_node("Gate") as Gate


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## Puts the tamer's feet on the ground (or the bridge's deck) at (x, z) and lets it settle.
func place(x: float, z: float) -> void:
	tamer().place_at(Vector3(x, WildLayout.floor_height(x, z) + 0.05, z))
	screen().camera().snap()
	await steps(4)


func flat(at: Vector3) -> Vector2:
	return Vector2(at.x, at.z)


## Presses the walking actions so the tamer walks along `direction` (x east, y south), as a stick would.
func push(direction: Vector2) -> void:
	var d: Vector2 = direction.normalized()
	Input.action_press(StoryControls.RIGHT, maxf(d.x, 0.0))
	Input.action_press(StoryControls.LEFT, maxf(-d.x, 0.0))
	Input.action_press(StoryControls.DOWN, maxf(d.y, 0.0))
	Input.action_press(StoryControls.UP, maxf(-d.y, 0.0))


func let_go() -> void:
	for action: StringName in [StoryControls.LEFT, StoryControls.RIGHT, StoryControls.UP, StoryControls.DOWN]:
		Input.action_release(action)


## Walks along `direction` for `count` physics steps, then stops; calls `each` (if valid) with the
## tamer's position after every step.
func walk(direction: Vector2, count: int, each: Callable = Callable()) -> void:
	push(direction)
	for i: int in count:
		await physics_frame
		if each.is_valid():
			each.call(tamer().global_position)
	let_go()
	await steps(20)


## Steers the tamer to (x, z) on the ground, re-aiming every step; true when it got within `near`
## metres before `limit` seconds ran out. Calls `each` (if valid) with its position every step.
func walk_to(target: Vector2, limit: float, near: float = 0.6, each: Callable = Callable()) -> bool:
	var reached: bool = false
	for i: int in int(limit * STEPS_PER_SECOND):
		var at: Vector2 = flat(tamer().global_position)
		if at.distance_to(target) < near:
			reached = true
			break
		push(target - at)
		await physics_frame
		if each.is_valid():
			each.call(tamer().global_position)
	let_go()
	return reached


## True when the tamer can stand at (x, z) in the wild area without touching its edges, the pond,
## the river (but on the bridge's deck), the bridge's rails, a big tree or a blocking prop.
func wild_walkable(at: Vector2) -> bool:
	if not WildLayout.inside(at, TAMER_RADIUS):
		return false
	if at.distance_to(flat(WildLayout.POND_MIDDLE)) < WildLayout.POND_BLOCK + TAMER_RADIUS:
		return false
	var on_deck: Vector2 = WildLayout.bridge_local(at)
	if absf(on_deck.y) < WildLayout.BRIDGE_LENGTH / 2.0 + TAMER_RADIUS and absf(on_deck.x) > WildLayout.BRIDGE_WIDTH / 2.0 - TAMER_RADIUS and absf(on_deck.x) < WildLayout.BRIDGE_WIDTH / 2.0 + WildLayout.BRIDGE_RAIL + TAMER_RADIUS:
		return false
	if WildLayout.river_at(at).x < WildLayout.RIVER_BLOCK + TAMER_RADIUS and not WildLayout.on_bridge(at, TAMER_RADIUS):
		return false
	for tree: Vector2 in WildLayout.TREES:
		if at.distance_to(tree) < WildLayout.TREE_RADIUS + TAMER_RADIUS:
			return false
	for spot: Array in WildLayout.prop_spots():
		var block: Array = WildLayout.prop_block(spot)
		if block.is_empty():
			continue
		var local: Vector2 = (at - flat(block[0])).rotated(deg_to_rad(float(block[2])))
		var half: Vector2 = Vector2((block[1] as Vector3).x, (block[1] as Vector3).z) / 2.0 + Vector2.ONE * TAMER_RADIUS
		if absf(local.x) < half.x and absf(local.y) < half.y:
			return false
	return true
