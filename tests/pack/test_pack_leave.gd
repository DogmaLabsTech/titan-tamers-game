extends PackTest
## Back pressed while a pack is nearly torn: the screen fades to the menu, and in that fade the pack
## tears no further and nothing is paid, whether A is still held or a finger still drags. The next
## visit finds the pack shut and the coins there.

const COINS: int = 100

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	file = save_file("pack-leave")
	await leave_while("holding A", func(screen: PackScreen) -> void:
		hold_button(JOY_BUTTON_A, true)
		await wait_frames(2)
		screen.pack_view.tear = 0.95)
	hold_button(JOY_BUTTON_A, false)
	await leave_while("dragging", func(screen: PackScreen) -> void:
		await swipe("finger", on_tear_line(screen, 0.0), on_tear_line(screen, PackScreen.SWIPE_SHARE * 0.9), false),
		func(screen: PackScreen) -> void:
			var drag := InputEventScreenDrag.new()
			drag.position = on_tear_line(screen, PackScreen.SWIPE_SHARE + 0.2)
			Input.parse_input_event(drag)
			Input.flush_buffered_events())
	_pointer("finger", Vector2.ZERO, false)
	await still_opens()
	clear_save(file)


## Opens a pack `start`ed but not torn through, presses B, and does `more` during the fade.
func leave_while(what: String, start: Callable, more: Callable = Callable()) -> void:
	use_save_with_coins(file, COINS)
	var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
	check(screen != null and screen.stage == PackScreen.Stage.READY, "%s: a shut pack waits" % what)
	if screen == null:
		return
	await start.call(screen)
	check(screen.stage == PackScreen.Stage.READY and screen.pack_view.tear > 0.8, "%s: the pack is nearly torn (%.2f)" % [what, screen.pack_view.tear])
	router.fade_time = 0.4
	hold_button(JOY_BUTTON_B, true)
	hold_button(JOY_BUTTON_B, false)
	check(router.is_busy(), "%s: Back leaves the screen" % what)
	if more.is_valid():
		more.call(screen)
	check(await wait_until(func() -> bool: return router.current == GameRouter.MENU and not router.is_busy(), 20.0), "%s: the menu comes" % what)
	router.fade_time = 0.0
	check(coins_on_disk(file) == COINS, "%s: leaving pays nothing (%d of %d coins)" % [what, coins_on_disk(file), COINS])
	check(GameSave.of(root).titans.is_empty(), "%s: no card comes unseen (%d)" % [what, GameSave.of(root).titans.size()])


## The pack can be ripped as ever on the next visit.
func still_opens() -> void:
	var screen: PackScreen = await open_pack_screen(LEGENDARY_PULL)
	await rip_by_swipe(screen)
	check(screen.stage == PackScreen.Stage.CHARGE and coins_on_disk(file) == COINS - GameItems.PACK_PRICE, "the next visit's pack opens and is paid for")
	await router.go(GameRouter.MENU)
	await settle()
