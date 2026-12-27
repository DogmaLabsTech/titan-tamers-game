extends DexTest
## The detail view shows a caught titan's 3D model turning, in place of its card; a titan
## without a model keeps its card, and a titan not caught never shows its model. A finger or the
## mouse dragging across the model spins it, and so does a controller's right stick. Closing the
## view unloads the model.

const CAUGHT: PackedStringArray = ["cinderpup", "blazehound", "bubbo", "gustling", "sparkit", "zaplet", "rooktan", "skarn", "abyssa", "gnashor"]


func run() -> void:
	await model_turns_in_place_of_the_card()
	await titan_without_a_model_keeps_its_card()
	await titan_not_caught_shows_no_model()
	await finger_drag_spins()
	await mouse_drag_spins()
	await stick_spins()
	await two_sticks_turn_no_faster()
	await same_titan_is_not_reloaded()
	await unplugged_stick_stops_spinning()
	await stick_ignored_while_closed()
	await tap_says_hello()
	await closing_unloads_the_model()


func model_turns_in_place_of_the_card() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	await tap(cell_of(dex, "blazehound"))
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	check(view.visible and view.shown_id() == "blazehound", "blazehound's detail shows its 3D model (got '%s')" % view.shown_id())
	check(not card_of(dex).visible, "the card is hidden while the model shows")
	var before: float = view.angle()
	await wait_frames(20)
	check(not is_equal_approx(view.angle(), before), "the model turns on its own (%.1f to %.1f)" % [before, view.angle()])
	var rect: Rect2 = view.get_global_rect()
	check((dex.detail.get_node("Panel") as Control).get_global_rect().encloses(rect) and rect.size.x > 300.0, "the model's view sits in the panel, big (%s)" % rect)
	await tap(dex.detail.tab_button("grows"))
	await tap(dex.detail.evolution_buttons()[0])
	await wait_frames(2)
	check(dex.detail.titan_id == "cinderpup" and not card_of(dex).visible and view.visible and view.shown_id() == "cinderpup",
		"switching to cinderpup in the line swaps the model to cinderpup's (got '%s')" % view.shown_id())
	dex.detail.close()
	await wait_frames(2)


## (Every titan has a model now: one that does not exist stands for one without.)
func titan_without_a_model_keeps_its_card() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("bubbo")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	check(not view.show_titan("no-such-titan"), "a titan without a model says no, so its card shows")
	check(not view.visible and view.shown_id().is_empty(), "and nothing of the one before stays")
	dex.detail.close()
	await wait_frames(2)


func titan_not_caught_shows_no_model() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("drageen")  # has a model, but is not caught here
	await wait_frames(2)
	check(dex.detail.is_locked() and card_of(dex).visible and card_of(dex).self_modulate == DexDetail.SILHOUETTE, "drageen not caught shows its dark shape")
	check(not dex.detail.model_view().visible and dex.detail.model_view().shown_id().is_empty(), "a titan not caught never shows its model")
	dex.detail.close()
	await wait_frames(2)


func finger_drag_spins() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("bubbo")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	var at: Vector2 = centre_of(view)
	var down := InputEventScreenTouch.new()
	down.position = at
	down.pressed = true
	await send(down)
	var before: float = view.angle()
	var drag := InputEventScreenDrag.new()
	drag.position = at + Vector2(200.0, 0.0)
	drag.relative = Vector2(200.0, 0.0)
	await send(drag)
	var turned: float = view.angle() - before
	var up := InputEventScreenTouch.new()
	up.position = drag.position
	await send(up)
	check(turned > 200.0 * DexModelView.DRAG_SPEED * 0.8, "a finger dragging 200 px right turns the model about %.0f degrees (turned %.1f)" % [200.0 * DexModelView.DRAG_SPEED, turned])
	check(dex.detail.visible, "dragging on the model does not close the view")
	await wait_frames(10)
	check(absf(view.angle() - before - turned) < 1.0, "it waits a moment after a drag before turning on its own again")
	dex.detail.close()
	await wait_frames(2)


func mouse_drag_spins() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("bubbo")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	var at: Vector2 = centre_of(view)
	var move := InputEventMouseMotion.new()
	move.position = at
	await send(move)
	var down := InputEventMouseButton.new()
	down.button_index = MOUSE_BUTTON_LEFT
	down.position = at
	down.pressed = true
	await send(down)
	var before: float = view.angle()
	var drag := InputEventMouseMotion.new()
	drag.position = at - Vector2(100.0, 0.0)
	drag.relative = Vector2(-100.0, 0.0)
	drag.button_mask = MOUSE_BUTTON_MASK_LEFT
	await send(drag)
	var turned: float = view.angle() - before
	var up := InputEventMouseButton.new()
	up.button_index = MOUSE_BUTTON_LEFT
	up.position = drag.position
	await send(up)
	var expected: float = -100.0 * DexModelView.DRAG_SPEED
	check(absf(turned - expected) < 8.0, "the mouse dragging 100 px left turns the model about %.0f degrees, once (turned %.1f)" % [expected, turned])
	check(dex.detail.visible, "a mouse drag on the model does not close the view")
	dex.detail.close()
	await wait_frames(2)


func stick_spins() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = JOY_AXIS_RIGHT_X
	tilt.axis_value = -1.0
	await send(tilt)
	var before: float = view.angle()
	await wait_frames(15)
	var turned: float = view.angle() - before
	var rest := InputEventJoypadMotion.new()
	rest.axis = JOY_AXIS_RIGHT_X
	await send(rest)
	check(turned < -10.0, "the right stick pushed left turns the model the other way, fast (turned %.1f)" % turned)
	check(dex.detail.visible and dex.detail.titan_id == "blazehound", "the right stick does not move the highlight or close the view")
	var hint: Label = view.get_node("Hint") as Label
	check(hint.text == DexModelView.HINT_STICK, "with a controller the hint names the right stick (%s)" % hint.text)
	dex.detail.close()
	await wait_frames(2)


func two_sticks_turn_no_faster() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	for device: int in [0, 1]:
		var tilt := InputEventJoypadMotion.new()
		tilt.device = device
		tilt.axis = JOY_AXIS_RIGHT_X
		tilt.axis_value = -1.0
		await send(tilt)
	var before: float = view.angle()
	var started: int = Time.get_ticks_usec()
	await wait_frames(15)
	var seconds: float = (Time.get_ticks_usec() - started) / 1000000.0
	var turned: float = view.angle() - before
	for device: int in [0, 1]:
		var rest := InputEventJoypadMotion.new()
		rest.device = device
		rest.axis = JOY_AXIS_RIGHT_X
		await send(rest)
	check(turned < -10.0 and absf(turned) <= DexModelView.STICK_SPEED * seconds * 1.5,
		"two pads pushed together turn it no faster than one (turned %.1f in %.2f s)" % [turned, seconds])
	dex.detail.close()
	await wait_frames(2)


func same_titan_is_not_reloaded() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(10)
	var view: DexModelView = dex.detail.model_view()
	var mesh: Node = view.find_children("*", "MeshInstance3D", true, false)[0]
	var before: float = view.angle()
	check(card_of(dex).texture == null, "the card picture is not loaded while the model shows")
	check(view.show_titan("blazehound"), "showing the titan already on show says yes")
	check(is_instance_valid(mesh) and not mesh.is_queued_for_deletion() and is_equal_approx(view.angle(), before),
		"the titan already on show is not reloaded and keeps its turn (%.1f, %.1f)" % [before, view.angle()])
	dex.detail.close()
	await wait_frames(2)


func unplugged_stick_stops_spinning() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = JOY_AXIS_RIGHT_X
	tilt.axis_value = -1.0
	await send(tilt)
	Input.joy_connection_changed.emit(tilt.device, false)  # unplugged with the stick pushed: no release comes
	var before: float = view.angle()
	await wait_frames(15)
	check(view.angle() - before > -1.0, "a controller unplugged with its stick pushed stops spinning the model (turned %.1f)" % (view.angle() - before))
	dex.detail.close()
	await wait_frames(2)


func stick_ignored_while_closed() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	var tilt := InputEventJoypadMotion.new()
	tilt.axis = JOY_AXIS_RIGHT_X
	tilt.axis_value = -1.0
	await send(tilt)  # pushed while no model shows
	dex.open_titan("blazehound")
	await wait_frames(15)
	var view: DexModelView = dex.detail.model_view()
	check(view.angle() > DexModelView.START, "a stick pushed before the view opened does not spin the model (angle %.1f)" % view.angle())
	var rest := InputEventJoypadMotion.new()
	rest.axis = JOY_AXIS_RIGHT_X
	await send(rest)
	dex.detail.close()
	await wait_frames(2)


## A tap on the titan and the Say hi! button make it show its attack; a drag does not.
func tap_says_hello() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	var player: AnimationPlayer = (view.find_child("Titan", true, false) as TitanModel).animation_player()
	check(player.current_animation == TitanModel.IDLE, "it stands there first (got %s)" % player.current_animation)
	await tap(view)
	check(player.current_animation == DexModelView.SHOW_OFF, "a tap on it makes it show its attack (got %s)" % player.current_animation)
	check(dex.detail.visible and dex.detail.titan_id == "blazehound", "the tap closes nothing")
	player.play(TitanModel.IDLE)
	await tap(dex.detail.find_child("Hello", true, false) as Control)
	check(player.current_animation == DexModelView.SHOW_OFF, "so does Say hi! (got %s)" % player.current_animation)
	# Said again in the middle of a jump: no jerk back to the ground.
	var jumping: Node3D = view.find_child("Pivot", true, false) as Node3D
	for i: int in 60:
		await process_frame
		if jumping.position.y > 0.02:
			break
	var high: float = jumping.position.y
	check(high > 0.02, "it is in the air (%.3f)" % high)
	var lean: float = jumping.rotation.z
	check(absf(lean) > 0.001, "and leaning (%.3f)" % lean)
	view.hello()
	check(is_equal_approx(jumping.rotation.z, lean), "said again, its lean does not snap upright (%.3f, was %.3f)" % [jumping.rotation.z, lean])
	check(is_equal_approx(jumping.position.y, high), "said again, it goes on from there (%.3f, was %.3f)" % [jumping.position.y, high])
	# The next page's titan does not go on with the jump, nor with the hearts.
	await wait_frames(12)
	var pivot: Node3D = view.find_child("Pivot", true, false) as Node3D
	check((view.get_node("Cheer") as Control).visible, "hearts and stars fly while it says hi")
	dex.detail.turn_page(-1)
	check(not (view.get_node("Cheer") as Control).visible and pivot.position.is_zero_approx() and pivot.scale.is_equal_approx(Vector3.ONE),
		"cinderpup, a page before, stands still when it comes (at %s, %s)" % [pivot.position, pivot.scale])
	check(is_equal_approx(view.angle(), DexModelView.START), "and starts at its own angle (%.1f)" % view.angle())
	dex.detail.close()
	await wait_frames(2)


func closing_unloads_the_model() -> void:
	var dex: TitanDex = await open_dex(CAUGHT)
	dex.open_titan("blazehound")
	await wait_frames(2)
	await press_key(KEY_ESCAPE)
	await wait_frames(2)
	var view: DexModelView = dex.detail.model_view()
	check(not dex.detail.visible and not view.visible, "Escape closes the view")
	check(view.shown_id().is_empty() and view.find_child("Titan", true, false).find_children("*", "MeshInstance3D", true, false).is_empty(), "closing unloads the model")
	check(not view.is_processing(), "nothing turns while the view is closed")


func cell_of(dex: TitanDex, id: String) -> Button:
	for cell: Button in dex.cells:
		if str(cell.get_meta("titan")) == id:
			return cell
	return null


func card_of(dex: TitanDex) -> TextureRect:
	return dex.detail.find_child("Card", true, false) as TextureRect
