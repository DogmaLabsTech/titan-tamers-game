extends PackTest
## How the pack screen and the binder come alive without getting in the player's way: only the card in the hand sways
## and turns in depth, it lies flat again when it is let go, the pack's foil leans to the mouse, a turned page covers
## nothing that can be pressed and goes by itself, and the pictures stay small enough for the iPad.

const SAVE: String = "pack-look"
## The most the screen's own pictures may weigh together as files.
const MOST_BYTES: int = 3_200_000


func run() -> void:
	use_save_with_coins(save_file(SAVE))
	pictures_stay_small()
	special_edges_have_their_colours()
	the_strip_curls_smoothly()
	await a_living_card_turns_and_lies_flat_again()
	await only_the_top_card_lives()
	await a_page_turns_over()
	await the_big_card_leans_to_a_finger()
	await a_quick_next_pack_is_not_dark()
	await the_foil_lets_go_with_the_finger()
	clear_save(save_file(SAVE))


func pictures_stay_small() -> void:
	var bytes: int = 0
	for file: String in DirAccess.get_files_at("res://assets/pack"):
		if file.get_extension() in ["png", "webp"]:
			bytes += FileAccess.get_file_as_bytes("res://assets/pack".path_join(file)).size()
	check(bytes > 0 and bytes < MOST_BYTES, "the pack's pictures are %d bytes together (at most %d)" % [bytes, MOST_BYTES])


func special_edges_have_their_colours() -> void:
	var sides := PileSides.new()
	sides.size = Vector2(1366.0, 1024.0)
	sides.open(PackedStringArray(["normal", "shiny", "rainbow", "gold"]))
	check(sides.get_child_count() == 4, "one edge for each card")
	for i: int in sides.versions.size():
		var look: ShaderMaterial = (sides.get_node("Edge%d" % (i + 1)) as ColorRect).material as ShaderMaterial
		var kind: Variant = look.get_shader_parameter(&"look")
		if sides.versions[i] == "normal":
			check(kind == null, "a Normal card's edge is plain board")
			continue
		var tint: Color = look.get_shader_parameter(&"tint_a")
		check(kind == (2 if sides.versions[i] == "rainbow" else 1) and tint.v > 0.8, "the %s edge is foil in its own colour (%s)" % [sides.versions[i], tint])
	sides.free()


## The free end of the torn strip only ever moves on as the tear grows: no shiver from piece to piece.
func the_strip_curls_smoothly() -> void:
	var pack := PackView.new()
	pack.size = Vector2(378.0, 630.0)
	var last := Vector2(pack.strip_line()[0].x, pack.strip_line()[0].y)
	check(last == Vector2(0.0, PackView.STRIP_HEIGHT / 2.0), "a sealed pack's strip lies flat (%s)" % last)
	var most: float = 0.0
	for i: int in range(1, 401):
		pack.tear = i / 400.0
		var end := Vector2(pack.strip_line()[0].x, pack.strip_line()[0].y)
		most = maxf(most, end.distance_to(last))
		last = end
	check(most < 2.5, "a tear in 400 small steps never moves its end by more than a little at once (%.2f)" % most)
	check(last.y < 0.0, "and lifts it over the pack (%s)" % last)
	pack.free()


func a_living_card_turns_and_lies_flat_again() -> void:
	var card := CardView.new()
	card.show_titan(GameTitans.of(root).get_titan("bubbo"), "shiny", 1, 39)
	root.add_child(card)
	await wait_frames(4)
	check(card.turned == Vector2.ZERO and not card.is_processing(), "a card lies flat and still until it is in the hand")
	var where: Rect2 = card.get_global_rect()
	card.alive = true
	card.light = Vector2(0.5, 0.0)
	await wait_seconds(0.6)
	check(card.turned.x < -0.08 and card.lean.x > 0.2, "in the hand it turns to the light (turned %s, lean %s)" % [card.turned, card.lean])
	check(card.turned.length() < 0.35, "but never so far that its words cannot be read (%s)" % card.turned)
	check(card.get_global_rect() == where, "turning moves nothing that is measured or pressed")
	card.alive = false
	check(card.turned == Vector2.ZERO and not card.is_processing(), "let go, it lies flat and still at once")
	card.queue_free()
	await wait_frames(1)


func only_the_top_card_lives() -> void:
	var router: GameRouter = GameRouter.of(root)
	await router.go("pack")
	await wait_frames(3)
	var screen: PackScreen = current_scene as PackScreen
	screen.draw_pack = func() -> PackedStringArray: return COMMON_PULL
	screen.pack_view.light = Vector2.ZERO
	screen._rip()
	screen.skip_build_up()
	await wait_seconds(0.5)
	check(screen.top_card().alive and not screen.top_card().face_up, "the card back on top is in the hand")
	check(not (screen.card_layer.get_node("Card1") as CardView).alive, "the card under it is not")
	screen.advance()
	await wait_seconds(PackScreen.SLIDE_SECONDS + PackScreen.SETTLE_SECONDS + 0.3)
	check(screen.seen_count() == 1 and screen.top_card().alive, "uncovered, the first card is in the hand")
	check(screen.back_fx.dim > 0.3, "and the shop behind it is dark (%s)" % screen.back_fx.dim)
	for i: int in PackRules.PACK_SIZE:
		screen.advance()
		await wait_seconds(PackScreen.SLIDE_SECONDS + PackScreen.SETTLE_SECONDS + 0.3)
	check(screen.stage == PackScreen.Stage.DONE, "all five are in the end row")
	for i: int in PackRules.PACK_SIZE:
		var card: CardView = screen.card_layer.get_node("Card%d" % (i + 1)) as CardView
		check(not card.alive and card.turned == Vector2.ZERO, "card %d of the row lies still" % (i + 1))


func a_page_turns_over() -> void:
	var screen: PackScreen = current_scene as PackScreen
	screen.open_binder()
	await wait_frames(3)
	var binder: CardBinder = screen.binder.binder
	var first: String = binder.slot_at(0).name
	binder.turn(1)
	var leaf: Control = binder.get_node_or_null("Leaf") as Control
	check(leaf != null and binder.slot_at(0).name != first, "the new page lies there at once, the old one is turning")
	if leaf != null:
		for found: Node in leaf.find_children("*", "Control", true, false):
			check((found as Control).mouse_filter == Control.MOUSE_FILTER_IGNORE and (found as Control).focus_mode == Control.FOCUS_NONE,
					"%s on the turning page takes no press and no highlight" % found.name)
	binder.turn(-1)
	check(binder.slot_at(0).name == first, "turning back in the middle of it works")
	await wait_seconds(CardBinder.TURN_TIME + 0.2)
	check(binder.find_children("Leaf*", "Control", false, false).is_empty(), "and the turning page is gone")


## A mouse or finger over the big card reaches it through everything that lies over it.
func the_big_card_leans_to_a_finger() -> void:
	var binder: CardBinder = (current_scene as PackScreen).binder.binder
	binder.open_big("bubbo")
	await wait_seconds(0.4)
	var card: Rect2 = binder.big_card.get_global_rect()
	var spot: Vector2 = card.position + card.size * Vector2(0.85, 0.3)
	_pointer("mouse", spot, false)
	var move := InputEventMouseMotion.new()
	move.position = spot
	move.global_position = spot
	Input.parse_input_event(move)
	await wait_frames(2)
	check(binder.big_card.light.x > 0.2 and binder.big_card.light.y < -0.1, "the big card leans to the mouse (%s)" % binder.big_card.light)
	var touch := InputEventScreenTouch.new()
	touch.position = spot
	touch.pressed = true
	Input.parse_input_event(touch)
	await wait_frames(2)
	touch = touch.duplicate() as InputEventScreenTouch
	touch.pressed = false
	Input.parse_input_event(touch)
	await wait_frames(2)
	check(binder.big_card.light == Vector2.ZERO, "and lies straight when the finger is lifted (%s)" % binder.big_card.light)
	binder.close_big()
	(current_scene as PackScreen).binder.close()
	await wait_frames(3)


func a_quick_next_pack_is_not_dark() -> void:
	var screen: PackScreen = current_scene as PackScreen
	screen._show_done()
	await wait_frames(3)
	screen._on_again_pressed()
	await wait_seconds(0.6)
	check(screen.stage == PackScreen.Stage.READY and screen.back_fx.dim == 0.0 and screen.back_fx.aura == 0.0,
			"\"Rip another!\" pressed at once finds the shop light (dim %s, aura %s)" % [screen.back_fx.dim, screen.back_fx.aura])
	check(screen.keeper.visible, "and Benny behind his counter")


func the_foil_lets_go_with_the_finger() -> void:
	var screen: PackScreen = current_scene as PackScreen
	var from: Vector2 = on_tear_line(screen, 0.2)
	var touch := InputEventScreenTouch.new()
	touch.position = from
	touch.pressed = true
	Input.parse_input_event(touch)
	var drag := InputEventScreenDrag.new()
	drag.position = from + Vector2(60.0, 0.0)
	drag.relative = Vector2(60.0, 0.0)
	Input.parse_input_event(drag)
	await wait_frames(2)
	check(screen.pack_view.light != Vector2.ZERO and screen.pack_view.tear > 0.0, "the foil leans to the finger that tears it (%s)" % screen.pack_view.light)
	touch = touch.duplicate() as InputEventScreenTouch
	touch.position = drag.position
	touch.pressed = false
	Input.parse_input_event(touch)
	await wait_frames(2)
	check(screen.pack_view.light == Vector2.ZERO, "and lets go with it (%s)" % screen.pack_view.light)
