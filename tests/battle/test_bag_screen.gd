extends GameTest
## The bag in a fight (BattleScreen's Bag button) and the shop's counter (ShopPanel), driven by touch,
## mouse, keyboard and controller at 1366x1024 and 1920x1080: the bag opens and closes without using
## anything, an item is used on a titan (the charm on the next throw) and takes the turn, a fight is
## won and lost with the bag opened; the counter buys each item, greys what the coins do not cover,
## and writes each buy. A made-up save of its own, never the player's.

const SIZES: Array[Vector2i] = [Vector2i(1366, 1024), Vector2i(1920, 1080)]

var file: String
var fight: BattleScreen
var changes: int = 0


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/bag-screen.json" % checkout
	for size: Vector2i in SIZES:
		root.size = size
		await bag_by_mouse_and_touch(size)
		await bag_by_keyboard_and_controller(size)
		await bag_in_a_gym(size)
		await shop_by_every_device(size)
	root.size = BASE_SIZE
	await won_with_the_bag()
	await lost_with_the_bag()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func fresh_party(coins: int = 50) -> Party:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string('{"version": 1, "titans": [], "coins": %d}\n' % coins)
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	for id: String in ["vinelet", "sparkit", "bubbo", "zaplet", "pebblump"]:
		p.fighters.append(Fighter.make(p.titans, id, 4))
	return p


## A person looks before pressing on: not in the same breath as a card of the fight came or went
## (BattleScreen.DEAF; test_fight_taps presses that fast).
func send(event: InputEvent) -> void:
	while fight != null and fight._deaf > 0.0:
		await process_frame
	await super.send(event)


## A fight on screen against `their`, as Story Mode opens it.
func open_fight(p: Party, their: Array[Fighter], gym: bool = false) -> BattleScreen:
	if fight != null:
		fight.queue_free()
		await wait_frames(2)
	fight = BattleScreen.new()
	root.add_child(fight)
	changes = 0
	fight.changed.connect(func() -> void: changes += 1)
	fight.begin(Battle.start(p, their, gym, 11, GameGyms.FIRST), "Test fight")
	fight.time_scale = 8.0
	await wait_frames(3)
	return fight


func wild(id: String, level: int) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func choice(node_name: String) -> Button:
	return fight.popup_buttons.get_node_or_null(node_name) as Button


func on_screen(c: Control) -> bool:
	return Rect2(Vector2.ZERO, fight.root.size).encloses(c.get_global_rect())


func bag_by_mouse_and_touch(size: Vector2i) -> void:
	var p: Party = fresh_party()
	p.add_item(GameItems.POTION, 2)
	p.add_item(GameItems.WAKE_UP_BERRY)
	p.add_item(GameItems.LUCKY_CHARM)
	await open_fight(p, wild("vinelet", 3))
	var me: Fighter = fight.battle.mine()
	me.take(10)
	fight.refresh()
	check(fight.bag_button.visible and not fight.bag_button.disabled and on_screen(fight.bag_button), "%s: the Bag button shows" % size)
	check(fight.bag_button.size.y >= GameTheme.BUTTON_MIN_HEIGHT, "%s: big enough to tap" % size)
	for b: Button in fight.move_buttons + [fight.ball_button, fight.swap_button, fight.run_button]:
		if b.visible:
			check(not b.get_global_rect().intersects(fight.bag_button.get_global_rect()), "%s: Bag is clear of %s" % [size, b.name])
	await click(fight.bag_button)
	check(fight.popup.visible and choice("Potion") != null and choice("WakeUpBerry") != null and choice("LuckyCharm") != null, "%s: a click opens the bag with the items" % size)
	check(choice("Potion").text.contains("x2"), "%s: with how many (%s)" % [size, choice("Potion").text])
	check(choice("WakeUpBerry").disabled, "%s: the berry is grey with nobody worn out" % size)
	check(choice("BigPotion") == null, "%s: what the player has none of is not listed" % size)
	check(on_screen(fight.popup), "%s: the bag fits on the screen" % size)
	await click(choice("Back"))
	check(not fight.popup.visible and p.item_count(GameItems.POTION) == 2 and fight.battle.phase == Battle.Phase.CHOOSE, "%s: Back closes it, nothing used, still my turn" % size)
	await tap(fight.bag_button)
	check(fight.popup.visible, "%s: a tap opens it" % size)
	await tap(choice("Potion"))
	check(choice("Titan0") != null and choice("Titan5") != null, "%s: then who it is for: the whole team" % size)
	check(not choice("Titan0").disabled and choice("Titan1").disabled, "%s: only a hurt titan can take a potion" % size)
	check(on_screen(fight.popup), "%s: the team list fits on the screen" % size)
	var hp: int = me.hp()
	await tap(choice("Titan0"))
	check(me.hp() > hp and p.item_count(GameItems.POTION) == 1, "%s: a tap uses the potion on it" % size)
	check(not fight.popup.visible and fight.battle.phase != Battle.Phase.CHOOSE, "%s: the bag closes and the turn is used" % size)
	check(changes >= 1, "%s: and it asks to be saved" % size)


func bag_by_keyboard_and_controller(size: Vector2i) -> void:
	var p: Party = fresh_party()
	p.add_item(GameItems.POTION)
	p.add_item(GameItems.LUCKY_CHARM)
	await open_fight(p, wild("vinelet", 3))
	fight.battle.mine().take(10)
	fight.refresh()
	await press_key(KEY_DOWN)
	fight.bag_button.grab_focus()
	await press_key(KEY_ENTER)
	check(fight.popup.visible, "%s: Enter on Bag opens it" % size)
	await wait_frames(2)
	check(fight.root.get_viewport().gui_get_focus_owner() == choice("Potion"), "%s: the first item has the highlight" % size)
	await press_key(KEY_ENTER)
	check(choice("Titan0") != null, "%s: Enter picks it" % size)
	await press_key(KEY_ESCAPE)
	check(fight.popup.visible and choice("Potion") != null, "%s: Escape goes back to the bag" % size)
	await press_key(KEY_ESCAPE)
	check(not fight.popup.visible and p.item_count(GameItems.POTION) == 1, "%s: Escape again closes it, nothing used" % size)
	fight.bag_button.grab_focus()
	await press_button(JOY_BUTTON_A)
	check(fight.popup.visible, "%s: the controller's A opens it" % size)
	await press_button(JOY_BUTTON_B)
	check(not fight.popup.visible, "%s: B closes it" % size)
	fight.bag_button.grab_focus()
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(fight.root.get_viewport().gui_get_focus_owner() == choice("LuckyCharm"), "%s: the d-pad moves to the charm" % size)
	await press_button(JOY_BUTTON_A)
	check(is_equal_approx(fight.battle.luck, 0.2) and p.item_count(GameItems.LUCKY_CHARM) == 0, "%s: A uses the charm on the next throw" % size)
	check(not fight.popup.visible and fight.battle.phase != Battle.Phase.CHOOSE, "%s: and it took the turn" % size)


func bag_in_a_gym(size: Vector2i) -> void:
	var p: Party = fresh_party()
	p.add_item(GameItems.LUCKY_CHARM)
	await open_fight(p, GameGyms.team_of(GameGyms.FIRST, GameTitans.of(root)), true)
	check(not fight.ball_button.visible and fight.bag_button.visible and on_screen(fight.bag_button), "%s: in a gym, no ball but the bag" % size)
	await click(fight.bag_button)
	check(choice("LuckyCharm") != null and choice("LuckyCharm").disabled and choice("LuckyCharm").text.contains("No catching"), "%s: the charm is grey and says why" % size)
	await click(choice("LuckyCharm"))
	check(p.item_count(GameItems.LUCKY_CHARM) == 1, "%s: pressing it anyway uses nothing" % size)
	await click(choice("Back"))
	var empty: Party = fresh_party()
	await open_fight(empty, wild("vinelet", 3))
	await click(fight.bag_button)
	check(fight.popup.visible and fight.popup_text.text.contains("empty") and choice("Back") != null, "%s: an empty bag says so" % size)
	await click(choice("Back"))


## Plays on (first move, every dodge in time or none) until the fight is over.
func play_out(dodging: bool) -> void:
	for i: int in 4000:
		var b: Battle = fight.battle
		if b.phase == Battle.Phase.OVER:
			break
		if fight.popup.visible and b.phase == Battle.Phase.DIZZY and fight._settle <= 0.0:
			fight._let_go()
		elif b.phase == Battle.Phase.CHOOSE and not fight.popup.visible and not fight._ball_busy():
			fight._on_move(0)
		elif b.phase == Battle.Phase.DODGE and dodging and fight.dodge_time >= BattleRules.DODGE_TIME - 0.3:
			fight.press_dodge()
		await process_frame
	# A level-up or evolution scene plays before the end card.
	for i: int in 2000:
		if fight.popup.visible or fight.battle.phase != Battle.Phase.OVER:
			break
		await process_frame


func won_with_the_bag() -> void:
	var p: Party = fresh_party()
	p.add_item(GameItems.POTION, 2)
	await open_fight(p, wild("vinelet", 3))
	await click(fight.bag_button)
	await click(choice("Back"))
	fight.battle.mine().take(8)
	fight.refresh()
	await click(fight.bag_button)
	await click(choice("Potion"))
	await click(choice("Titan0"))
	await play_out(true)
	check(fight.battle.outcome == "won", "a fight with the bag opened, closed and used is won (got %s)" % fight.battle.outcome)
	check(fight.popup.visible and choice("GoOn") != null, "the end card shows")
	fight.queue_free()
	fight = null
	await wait_frames(2)


func lost_with_the_bag() -> void:
	var p: Party = fresh_party()
	p.add_item(GameItems.POTION, 1)
	await open_fight(p, wild("tsunamaw", 25))
	for f: Fighter in p.team():
		f.hurt = f.max_hp() - 3
	fight.refresh()
	await click(fight.bag_button)
	await click(choice("Back"))
	await click(fight.bag_button)
	await click(choice("Potion"))
	await click(choice("Titan0"))
	await play_out(false)
	check(fight.battle.outcome == "lost", "and one is lost (got %s)" % fight.battle.outcome)
	check(p.item_count(GameItems.POTION) == 0, "the potion stays used")
	fight.queue_free()
	fight = null
	await wait_frames(2)


func shop_by_every_device(size: Vector2i) -> void:
	if fight != null:
		fight.queue_free()
		fight = null
		await wait_frames(2)
	var p: Party = fresh_party(120)
	var layer := CanvasLayer.new()
	root.add_child(layer)
	var shop: ShopPanel = ShopPanel.make(p)
	layer.add_child(shop)
	var closed: Array[bool] = [false]
	shop.closed.connect(func() -> void: closed[0] = true)
	shop.open()
	await wait_frames(3)
	var area := Rect2(Vector2.ZERO, Vector2(root.get_visible_rect().size))
	check(area.encloses(shop.get_global_rect()), "%s: the counter fits on the screen (%s)" % [size, shop.get_global_rect()])
	for item: String in GameItems.ORDER:
		var b: Button = shop.buy_button(item)
		check(b.size.y >= 90.0 and area.encloses(b.get_global_rect()), "%s: %s's Buy button is on screen and big enough" % [size, item])
		check(shop.rows.get_node("%s/Picture" % b.get_parent().name).get_child(0).get_child_count() >= 3, "%s: %s has its turning model" % [size, item])
	check(shop.purse.coins == 120, "%s: the coins show (%d)" % [size, shop.purse.coins])
	await click(shop.buy_button(GameItems.POTION))
	check(p.coins == 105 and p.item_count(GameItems.POTION) == 1, "%s: a click buys a potion" % size)
	check(shop.purse.coins == 105 and (shop.rows.get_node("Potion/Words/Line/Have") as Label).text == "You have 1", "%s: the coins and the count update" % size)
	var on_disk: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(int(on_disk["coins"]) == 105 and int(on_disk["bag"]["potion"]) == 1, "%s: written at once" % size)
	await tap(shop.buy_button(GameItems.BIG_POTION))
	check(p.coins == 70 and p.item_count(GameItems.BIG_POTION) == 1, "%s: a tap buys a big potion" % size)
	await press_key(KEY_DOWN)
	shop.highlight()
	await wait_frames(2)
	check(shop.get_viewport().gui_get_focus_owner() == shop.buy_button(GameItems.TAMER_BALL), "%s: the keyboard starts on the first Buy" % size)
	await press_key(KEY_ENTER)
	check(p.coins == 60 and p.item_count(GameItems.TAMER_BALL) == BattleRules.START_BALLS + 1, "%s: Enter buys a ball" % size)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	await press_button(JOY_BUTTON_DPAD_DOWN)
	check(shop.get_viewport().gui_get_focus_owner() == shop.buy_button(GameItems.LUCKY_CHARM), "%s: the d-pad moves down to the charm" % size)
	await press_button(JOY_BUTTON_A)
	check(p.coins == 10 and p.item_count(GameItems.LUCKY_CHARM) == 1, "%s: the controller's A buys a charm" % size)
	check(shop.buy_button(GameItems.POTION).disabled and shop.buy_button(GameItems.POTION).text == "Need 5 more", "%s: what the coins do not cover is grey and says how many more" % size)
	check(not shop.buy_button(GameItems.TAMER_BALL).disabled, "%s: a ball is still affordable" % size)
	check(shop.get_viewport().gui_get_focus_owner() == shop.done_button, "%s: the highlight goes to Done when its Buy turns grey" % size)
	await click(shop.buy_button(GameItems.WAKE_UP_BERRY))
	check(p.coins == 10 and p.item_count(GameItems.WAKE_UP_BERRY) == 0, "%s: no buying without the coins" % size)
	# After the click the highlight is gone: the first press brings it back and buys nothing.
	await press_button(JOY_BUTTON_A)
	await wait_frames(2)
	check(p.coins == 10 and shop.get_viewport().gui_get_focus_owner() == shop.buy_button(GameItems.TAMER_BALL), "%s: after a click, the controller's first A only shows the highlight" % size)
	for i: int in 5:
		await press_button(JOY_BUTTON_DPAD_DOWN)
	check(shop.get_viewport().gui_get_focus_owner() == shop.done_button, "%s: the d-pad reaches Done" % size)
	await press_button(JOY_BUTTON_A)
	check(closed[0] and not shop.visible, "%s: A on Done closes the counter" % size)
	layer.queue_free()
	await wait_frames(2)
