extends GameTest
## What the rooms show and do (scripts/story/room_life.gd): an empty save leaves the card wall's
## frames and the beds empty; a made-up save's titans fill the home's card wall (its first four, in
## save order) and the beds; the healer, the gym leader and Benny stand at their Npc spots, Benny as
## his own model (idle, LookToon), or as his flat picture without one; at
## the shop's counter "Rip a pack" (button or accept) opens the pack screen and its Back returns into
## the shop at the counter; leaving Story Mode any other way comes back in the town; the save file
## stays byte for byte the same. Uses made-up saves of its own, never the player's.

const STEPS_PER_SECOND: int = 60
## Made-up save titans: four with models, then one without (the card wall has four frames).
const OWNED: Array[String] = ["bubbo", "diamondknite", "blazehound", "drageen", "cinderpup"]

## Walking up a building's step, it stays solid until the tamer is this close to its door (m).
const STEP_CLEAR: float = 0.8

var router: GameRouter


func run() -> void:
	# Checks the distances and shadows as the places are built: the low camera changes them while it is on.
	FollowCamera.opens_with = FollowCamera.HIGH
	router = GameRouter.of(root)
	var save_file: String = made_up_save([])
	await router.go("story")
	await settle()
	check(screen() != null, "Story Mode opens its own screen (got %s)" % current_scene)
	if screen() == null:
		return
	an_empty_save_leaves_frames_and_beds_empty()
	the_shop_wall_shows_titan_cards()
	the_people_stand_at_their_spots()
	await benny_is_his_model_once_it_exists()
	await router.go(GameRouter.MENU)
	await settle()
	save_file = made_up_save(OWNED)
	var before: PackedByteArray = FileAccess.get_file_as_bytes(save_file)
	await router.go("story")
	await settle()
	the_save_fills_the_card_wall_and_beds()
	shadows_come_from_cheap_copies()
	await a_building_stays_solid_while_the_tamer_is_on_its_step()
	await the_counter_opens_the_pack_screen_and_back_returns_to_the_shop()
	await a_pack_screen_that_fails_to_open_gives_the_tamer_back()
	a_hidden_part_stays_hidden_after_a_trip()
	await a_respawn_in_a_room_puts_the_tamer_in_the_town()
	await leaving_another_way_comes_back_in_the_town()
	check(FileAccess.get_file_as_bytes(save_file) == before, "the rooms and the pack round trip leave the save file byte for byte the same")
	check(not FileAccess.file_exists(save_file + ".bak"), "nothing was saved (no backup made)")
	clear(save_file)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> RoomLife:
	return screen().get_node("RoomLife") as RoomLife


func doors() -> BuildingDoors:
	return screen().get_node("Doors") as BuildingDoors


func room(room_name: String) -> Node3D:
	return screen().get_node("World/Rooms/" + room_name) as Node3D


func prompt() -> Button:
	return life().get_node("Prompt/RipAPack") as Button


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


## A save of made-up titans in a file of this checkout's own (user:// is shared by every copy).
func made_up_save(ids: Array[String]) -> String:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	var file: String = "user://tests/%s/rooms-save.json" % checkout
	clear(file)
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	save.titans.clear()
	for id: String in ids:
		save.add_titan(id, "Made-up " + id)
	save.save_game()
	clear(file + ".bak")
	save.load_game()
	return file


## The shown things under every Card and TitanSpot node of a room.
func shown_in(room_name: String, prefix: String) -> int:
	var count: int = 0
	for spot: Node in room(room_name).find_children(prefix + "*", "", true, false):
		if spot.get_node_or_null("Shown") != null:
			count += 1
	return count


func an_empty_save_leaves_frames_and_beds_empty() -> void:
	check(room("Home").find_children("Card*", "", true, false).size() == 4, "the home has its four card frames")
	check(shown_in("Home", "Card") == 0 and life().cards_shown.is_empty(), "an empty save leaves the card frames empty")
	check(shown_in("Home", "TitanSpot") == 0, "an empty save leaves the titan bed empty")
	check(shown_in("Medical", "TitanSpot") == 0, "an empty save leaves the nursery beds empty")


## The shop's twenty frames each show a titan's card art (never the pack picture the model has there
## until the game fills them), whatever the save holds; the two rows differ.
func the_shop_wall_shows_titan_cards() -> void:
	var frames: Array[Node] = room("Shop").find_children("Card*", "", true, false).filter(func(n: Node) -> bool: return str(n.name).trim_prefix("Card").is_valid_int())
	check(frames.size() == 20, "the shop has its twenty card frames (%d)" % frames.size())
	check(shown_in("Shop", "Card") == 20 and life().shop_cards_shown.size() == 20, "every shop frame holds a card (%d)" % shown_in("Shop", "Card"))
	if life().shop_cards_shown.size() != 20:
		return
	for i: int in range(1, 21):
		var card: MeshInstance3D = room("Shop").find_child("Card%d" % i, true, false).get_node_or_null("Shown/Card") as MeshInstance3D
		check(card != null, "shop frame %d holds a card" % i)
		if card == null:
			continue
		var art: Texture2D = (card.material_override as StandardMaterial3D).albedo_texture
		var id: String = life().shop_cards_shown[i - 1]
		check(art != null and art.resource_path == RoomLife.SHOP_ART % id and RoomLife.SHOP_CARDS.has(id), "shop card %d is %s's card art (%s)" % [i, id, art.resource_path if art != null else "none"])
		check(card.global_transform.basis.z.dot(Vector3.BACK) > 0.99, "shop card %d faces out of the wall" % i)
	check(life().shop_cards_shown.slice(0, 10) != life().shop_cards_shown.slice(10, 20), "the shop wall's two rows differ")


func the_people_stand_at_their_spots() -> void:
	for room_name: String in ["Medical", "Gym"]:
		var keeper: Node3D = room(room_name).find_child(RoomLife.KEEPER_NODE, true, false) as Node3D
		check(keeper != null and keeper.get_parent().name == "Npc", "%s's person stands at its Npc spot" % room_name)
	var benny: Node3D = room("Shop").find_child(RoomLife.KEEPER_NODE, true, false) as Node3D
	check(benny != null and benny.scene_file_path == RoomLife.KEEPERS["Shop"], "Benny stands in his shop as his own 3D figure (%s)" % benny)
	for room_name: String in RoomLife.KEEPERS:
		var keeper: Node3D = life().keeper_of(room_name)
		var bones: Skeleton3D = keeper.find_children("*", "Skeleton3D", true, false)[0] as Skeleton3D
		var out: Vector3 = (keeper.get_parent() as Node3D).global_transform.basis.z
		check(PersonLife.give(keeper)._front(bones).dot(out) > 0.7, "%s's person looks out of the room" % room_name)
	var behind: float = benny.global_position.z - life().counter_spot("shop").z
	check(behind < -1.0, "Benny stands behind the counter (%.2f m north of where the tamer stands)" % behind)


## A model file that exists loads as a model (idle playing, LookToon), the same one again stays as it is, and without
## one Benny's flat picture stands there.
func benny_is_his_model_once_it_exists() -> void:
	var model: Node3D = life().place_keeper("Shop", RoomLife.KEEPERS["Shop"], RoomLife.KEEPER_PICTURE)
	check(model == life().keeper_of("Shop") and life().place_keeper("Shop", RoomLife.KEEPERS["Shop"]) == model, "the same model is not loaded anew")
	await steps(2)
	check(model != null and not (model is Sprite3D), "with a model file Benny is the model, not the picture")
	if model == null:
		return
	check(room("Shop").find_children(RoomLife.KEEPER_NODE, "", true, false).size() == 1, "the model replaces the picture (one Benny)")
	var toon: bool = false
	for found: Node in model.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = found as MeshInstance3D
		for s: int in mesh_node.get_surface_override_material_count():
			var look: ShaderMaterial = mesh_node.get_surface_override_material(s) as ShaderMaterial
			toon = toon or (look != null and look.shader.resource_path == LookToon.PERSON_SHADER)
	check(toon, "the model is in LookToon's shading")
	for found: Node in model.find_children("*", "AnimationPlayer", true, false):
		var player: AnimationPlayer = found as AnimationPlayer
		if player.has_animation(RoomLife.IDLE):
			check(player.is_playing() and player.current_animation == RoomLife.IDLE, "the model plays idle")
	check(life().place_keeper("Shop", "res://no/such/benny.glb") == null, "no model and no picture: no one stands there")
	var back: Node3D = life().place_keeper("Shop", "res://no/such/benny.glb", RoomLife.KEEPER_PICTURE)
	check(back is Sprite3D, "a missing model falls back to the picture")
	if back is Sprite3D:
		var picture: Sprite3D = back as Sprite3D
		check(picture.texture.resource_path == RoomLife.KEEPER_PICTURE, "the picture is his shopkeeper picture (%s)" % picture.texture.resource_path)
		var tall: float = picture.texture.get_height() * picture.pixel_size
		check(is_equal_approx(tall, RoomLife.PICTURE_HEIGHT) and is_equal_approx(picture.position.y, tall / 2.0), "the picture stands %.2f m tall, its feet on the floor" % tall)


func the_save_fills_the_card_wall_and_beds() -> void:
	var first_four: Array[String] = []
	first_four.assign(OWNED.slice(0, 4))
	check(life().cards_shown == first_four, "the card wall shows the first four owned cards in save order (%s)" % [life().cards_shown])
	check(shown_in("Home", "Card") == 4, "each of the four frames holds a card")
	var card: MeshInstance3D = room("Home").find_child("Card1", true, false).get_node("Shown/Card") as MeshInstance3D
	var picture: Texture2D = (card.material_override as StandardMaterial3D).albedo_texture
	check(picture is ViewportTexture and picture.get_size() == Vector2(RoomLife.CARD_PIXELS), "a card is its CardView drawn into a picture (%s)" % [picture.get_size() if picture != null else null])
	check(life().titans_shown["Home"] == ["bubbo"], "the titan bed holds the first titan (%s)" % [life().titans_shown["Home"]])
	check(life().titans_shown["Medical"] == first_four, "the nursery beds hold the player's titans (%s)" % [life().titans_shown["Medical"]])
	var titan: Node3D = room("Home").find_child("TitanSpot1", true, false).get_node("Shown/Titan") as Node3D
	var bed: Transform3D = (titan.get_parent() as Node3D).global_transform.affine_inverse()
	var tall: float = 0.0
	var low: float = INF
	for found: Node in titan.find_children("*", "MeshInstance3D", true, false):
		var mesh_node: MeshInstance3D = found as MeshInstance3D
		var part: AABB = bed * mesh_node.global_transform * mesh_node.get_aabb()
		tall = maxf(tall, part.end.y)
		low = minf(low, part.position.y)
	check(tall > 0.3 and tall <= RoomLife.TITAN_HEIGHT + 0.05, "a titan on its bed is bed-sized (%.2f m)" % tall)
	check(low < 0.01, "it lies on its bed, also one that floats when it is awake (%.2f m over it)" % low)


## The buildings and the room models cast their shadows from a lowest-detail copy (BuildingList.
## cheap_shadows), never from the detailed mesh; the titans asleep on the beds cast none. The town's houses'
## copies are merged into HearthScenery's shadow squares (TownShadows*): each house's roof is in one.
func shadows_come_from_cheap_copies() -> void:
	var roots: Array[Node] = [screen().get_node("World/Houses")]
	for room_name: String in ["Home", "Shop", "Medical", "Gym"]:
		roots.append(room(room_name).get_node("Model"))
	for root_node: Node in roots:
		var detailed: int = 0
		var copies: int = 0
		for found: Node in root_node.find_children("*", "MeshInstance3D", true, false):
			var mesh_node: MeshInstance3D = found as MeshInstance3D
			if mesh_node.name == BuildingList.SHADOW_NODE:
				check(mesh_node.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY and mesh_node.lod_bias <= BuildingList.SHADOW_LOD_BIAS + 1e-6, "%s: a shadow copy only casts the shadow, at its lowest detail" % mesh_node.get_path())
				check((mesh_node.get_parent() as MeshInstance3D).mesh == mesh_node.mesh, "%s: the copy is its mesh's own" % mesh_node.get_path())
				copies += 1
			elif mesh_node.skin == null and mesh_node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
				detailed += 1
		if root_node.name == &"Houses":
			var points: PackedVector3Array = []
			for square: Node in screen().get_node("World/HearthScenery").get_children():
				if square is MeshInstance3D and String(square.name).begins_with("TownShadows"):
					points.append_array((square as MeshInstance3D).global_transform * (square as MeshInstance3D).mesh.get_faces())
			var roofed: int = 0
			for index: int in root_node.get_child_count():
				# Its roof: nothing else in the squares reaches so high inside a house.
				var box: AABB = TownLayout.house_box(index)
				for p: Vector3 in points:
					if p.y > 2.8 and p.x > box.position.x and p.x < box.end.x and p.z > box.position.z and p.z < box.end.z:
						roofed += 1
						break
			check(roofed == root_node.get_child_count(), "each house has its shadow in the town's merged squares (%d of %d)" % [roofed, root_node.get_child_count()])
			copies += roofed
		check(detailed == 0 and copies > 0, "%s casts its shadows from %d cheap copies (%d detailed meshes still cast)" % [root_node.name, copies, detailed])
	for found: Node in room("Medical").find_children("Titan", "", true, false):
		for part: Node in found.find_children("*", "GeometryInstance3D", true, false):
			check((part as GeometryInstance3D).cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "a titan asleep on its bed casts no shadow (%s)" % part.name)


## Walking up a building's front step from the path, nothing of the building is over the tamer until
## it is at the door: it does not fade (SeeThrough.house_front_trimmed; without that the home's deep step fades it).
func a_building_stays_solid_while_the_tamer_is_on_its_step() -> void:
	var houses: Node = screen().get_node("World/Houses")
	for i: int in TownLayout.HOUSES.size():
		var door: Array[Vector3] = TownLayout.door_of(i)
		screen().tamer().place_at(door[0] + door[1] * 3.0, 0.0)
		screen().camera().snap()
		await steps(10)
		var worst: float = 0.0
		var gap: float = 3.0
		await send(key(KEY_W, true))
		for f: int in STEPS_PER_SECOND * 3:
			await physics_frame
			gap = (screen().tamer().global_position - door[0]).dot(door[1])
			if gap >= STEP_CLEAR:
				worst = maxf(worst, screen().see_through().fade_of(houses.get_child(i)))
			elif gap < 1.0:
				break
		await send(key(KEY_W, false))
		check(gap < 1.0, "the tamer walked up to %s's door (%.2f m off)" % [TownLayout.HOUSES[i][3], gap])
		check(worst == 0.0, "%s stays solid while the tamer walks up its step, until %.1f m from the door (faded %.2f)" % [TownLayout.HOUSES[i][3], STEP_CLEAR, worst])
		# Standing still on the step at night (the camera settles over a few seconds): still solid.
		var day: DayCycle = screen().get_node("World/DayCycle") as DayCycle
		var held: bool = day.held
		var hour: float = day.time
		day.held = true
		day.time = 0.0
		day.apply()
		screen().tamer().place_at(door[0] + door[1] * 1.2, 0.0)
		screen().camera().snap()
		var standing: float = 0.0
		for f: int in STEPS_PER_SECOND * 3:
			await physics_frame
			standing = maxf(standing, screen().see_through().fade_of(houses.get_child(i)))
		check(standing == 0.0, "%s stays solid at night with the tamer standing on its step (faded %.2f)" % [TownLayout.HOUSES[i][3], standing])
		day.time = hour
		day.held = held
		day.apply()
	screen().tamer().place_at(TownLayout.START)
	await steps(STEPS_PER_SECOND)


func the_counter_opens_the_pack_screen_and_back_returns_to_the_shop() -> void:
	var at: Vector3 = life().counter_spot("shop")
	# Inside the shop, east along the lane between the counter and the display table: no button,
	# and accept does nothing.
	doors().start_inside("shop", at + Vector3(2.2, 0.0, 0.0), 0.0)
	await steps(3)
	check(not prompt().visible, "away from the counter there is no Rip a pack button")
	await press_key(KEY_ENTER)
	await steps(3)
	check(router.current == "story", "accept away from the counter does nothing (%s)" % router.current)
	# Walk west along the lane up to the counter.
	await send(key(KEY_A, true))
	for i: int in STEPS_PER_SECOND * 2:
		await physics_frame
		if life().at_counter():
			break
	await send(key(KEY_A, false))
	await steps(3)
	check(life().at_counter(), "walking west the tamer reaches the counter (%s, counter %s)" % [screen().tamer().global_position, at])
	check(prompt().visible, "at the counter the Rip a pack button shows")
	await press_key(KEY_ENTER)
	await settle()
	check(router.current == "pack", "accept at the counter opens the pack screen (%s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()
	check(router.current == "story" and screen() != null, "Back from the pack screen returns to Story Mode (%s)" % router.current)
	if screen() == null:
		return
	await steps(3)
	check(doors().trip == BuildingDoors.Trip.INSIDE and doors().building == "shop", "it comes back inside the shop (%s, %s)" % [doors().trip, doors().building])
	check(screen().tamer().indoors and screen().camera().room != null, "the tamer is indoors with the room camera")
	check(not doors().outdoors_shown(), "the town stays hidden in the room")
	check(life().at_counter(), "the tamer stands at the counter again (%s)" % screen().tamer().global_position)
	check(prompt().visible, "the Rip a pack button shows again")
	# The button by finger or mouse: a tap on it opens the pack screen too.
	var middle: Vector2 = prompt().get_global_rect().get_center()
	await send(mouse_button(middle, true))
	await send(mouse_button(middle, false))
	await settle()
	check(router.current == "pack", "a tap on Rip a pack opens the pack screen (%s)" % router.current)
	await press_key(KEY_ESCAPE)
	await settle()
	check(screen() != null and doors().building == "shop", "and Back comes into the shop again")


## The router fails to open the pack screen (its scene change refused): Story Mode stays, and the
## tamer can walk again, with the button back and no stale mark to come back into the shop.
func a_pack_screen_that_fails_to_open_gives_the_tamer_back() -> void:
	check(life().at_counter(), "the tamer is at the counter for the failing round")
	# A scene change that never finishes: the router gives up after scene_timeout and shows what is
	# there (a warning; a refused change would log an error, which the check counts as a failure).
	var keep: Callable = router.change_scene
	var keep_timeout: float = router.scene_timeout
	router.change_scene = func(_path: String) -> Error:
		return OK
	router.scene_timeout = 0.3
	await press_key(KEY_ENTER)
	for i: int in STEPS_PER_SECOND * 2:
		await physics_frame
		if not router.is_busy():
			break
	await steps(3)
	router.change_scene = keep
	router.scene_timeout = keep_timeout
	check(router.current == "story" and screen() != null, "a pack screen that fails to open leaves Story Mode showing (%s)" % router.current)
	if screen() == null:
		return
	check(not screen().tamer().held, "the tamer can walk again")
	check(RoomLife.come_back_to.is_empty(), "no mark is left to come back into the shop")
	check(prompt().visible, "the Rip a pack button shows again")


## A World part hidden for its own reasons stays hidden after a trip into a room and out.
func a_hidden_part_stays_hidden_after_a_trip() -> void:
	var world: Node3D = screen().get_node("World") as Node3D
	var marker := Node3D.new()
	marker.name = "HiddenOnPurpose"
	marker.visible = false
	world.add_child(marker)
	doors()._show_outdoors(false)
	doors()._show_outdoors(true)
	check(not marker.visible, "a World part hidden on purpose stays hidden after going in and out")
	check(doors().outdoors_shown(), "the outdoors shows again")
	marker.queue_free()


## The tamer's fall respawn (Tamer.back_to_start) from inside a room lands it in the town with the
## town shown; a building no house holds never starts a room.
func a_respawn_in_a_room_puts_the_tamer_in_the_town() -> void:
	doors().start_inside("gym", life().counter_spot("gym") + Vector3(0.0, 0.0, 1.0), 0.0)
	await steps(3)
	check(doors().is_inside(), "the tamer is in the gym before the respawn")
	screen().tamer().back_to_start()
	await steps(3)
	check(doors().trip == BuildingDoors.Trip.OUTSIDE and doors().building.is_empty(), "after the respawn the trip is outside (%s)" % doors().trip)
	check(not screen().tamer().indoors and screen().camera().room == null and doors().outdoors_shown(), "in the town, with the follow camera and the town shown")
	doors().start_inside("no-such-building", TownLayout.START, 0.0)
	await steps(3)
	check(doors().trip == BuildingDoors.Trip.OUTSIDE and doors().outdoors_shown(), "a building no house holds does not start a room")
	# Back in the shop at its counter, where the next check leaves from.
	doors().start_inside("shop", life().counter_spot("shop"), 0.0)
	await steps(3)


## Back from Story Mode itself (in the shop) and in again: the town, not the room.
func leaving_another_way_comes_back_in_the_town() -> void:
	router.back()
	await settle()
	check(router.current == GameRouter.MENU, "Back from a room leaves Story Mode (%s)" % router.current)
	await router.go("story")
	await settle()
	await steps(3)
	check(screen() != null and doors().trip == BuildingDoors.Trip.OUTSIDE, "coming back starts outside")
	check(screen().tamer().global_position.distance_to(TownLayout.START) < 0.5, "at the town's start (%s)" % screen().tamer().global_position)
	check(doors().outdoors_shown() and not screen().tamer().indoors, "with the town shown")


func mouse_button(at: Vector2, pressed: bool) -> InputEventMouseButton:
	var e := InputEventMouseButton.new()
	e.button_index = MOUSE_BUTTON_LEFT
	e.position = at
	e.global_position = at
	e.pressed = pressed
	return e


func clear(file: String) -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)



func key(code: Key, pressed: bool) -> InputEventKey:
	var k := InputEventKey.new()
	k.physical_keycode = code
	k.keycode = code
	k.pressed = pressed
	return k


