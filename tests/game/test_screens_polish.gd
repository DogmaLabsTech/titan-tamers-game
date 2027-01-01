extends GameTest
## The coin, shop, healing and first-badge screens:
## the coins as the coin model and a purse that counts and shows after a win, the shop's counter
## (same-width Buy buttons with the price and the coin, readable greyed words, roomy item pictures,
## a jump on buying, "Shop" beside "Rip a pack"), the healer showing the team's health filling and
## the balls given, the gym leader saying who they are, and the badge screen with the badge's model.
## Playing them changes the save only the way the game always did. A made-up save, never the player's.

var router: GameRouter
var file: String


func run() -> void:
	router = GameRouter.of(root)
	WildLife.meet_in_scripts = true
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/screens-polish-save.json" % checkout
	clear()
	await item_pictures_keep_their_models_inside()
	for size: Vector2i in [BASE_SIZE, Vector2i(1920, 1080)]:
		root.size = size
		await wait_frames(2)
		await shop_counter(size)
	root.size = BASE_SIZE
	write_save('{"version": 1, "titans": [], "coins": 40, "balls": 2, "fighters": [{"uid": "starter", "id": "cinderpup", "level": 6}, {"uid": "b", "id": "vinelet", "level": 5}]}\n')
	await router.go("story")
	await settle()
	check(screen() != null and life() != null, "Story Mode has its battle side")
	if life() == null:
		return
	await coins_show_after_a_win()
	await shop_button_beside_rip_a_pack()
	await looking_at_the_shop_writes_nothing()
	await healer_shows_the_team()
	await the_badge_screen()
	the_save_keeps_its_shape()
	WildLife.meet_in_scripts = false
	await router.go(GameRouter.MENU)
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func write_save(text: String) -> void:
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var f: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	f.store_string(text)
	f.close()
	GameSave.of(root).use_file(file)


func screen() -> StoryScreen:
	return current_scene as StoryScreen


func life() -> BattleLife:
	return screen().get_node_or_null("BattleLife") as BattleLife


func steps(count: int) -> void:
	for i: int in count:
		await physics_frame


func until(done: Callable, what: String, most: int = 900) -> bool:
	for i: int in most:
		if done.call():
			return true
		await process_frame
		await physics_frame
	check(false, "timed out waiting for " + what)
	return false


func enter(building: String) -> void:
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	(screen().get_node("Doors") as BuildingDoors).start_inside(building, rooms.counter_spot(building), 0.0)
	await steps(5)


## Every item's model stays inside its picture with room to spare, whichever way it has turned.
func item_pictures_keep_their_models_inside() -> void:
	var layer := CanvasLayer.new()
	root.add_child(layer)
	for item: String in ItemModel.IDS:
		var picture: ItemPicture = ItemPicture.make(item, 112)
		layer.add_child(picture)
		await wait_frames(1)
		check(picture.model != null, "%s: the picture has its model" % item)
		if picture.model == null:
			continue
		var camera: Camera3D = picture.view.get_camera_3d()
		var most_out: float = 0.0
		for turn: int in 8:
			picture.model.rotation.y = turn * TAU / 8.0
			var box: AABB = picture.model.transform * ItemModel.bounds(picture.model)
			for corner: int in 8:
				var at: Vector2 = camera.unproject_position(box.get_endpoint(corner)) / 112.0
				most_out = maxf(most_out, maxf(maxf(-at.x, at.x - 1.0), maxf(-at.y, at.y - 1.0)))
		# The box is bigger than the model; its corners may reach the edge, never past it.
		check(most_out <= 0.0, "%s: the model's box stays inside its picture (%.3f past the edge)" % [item, most_out])
	# A purse without balls has no ball parts, and a change before it is on screen is quiet.
	var coins_only: Purse = Purse.make(false)
	coins_only.show_counts(5, 1)
	coins_only.show_counts(9, 2)
	check(coins_only.balls_picture == null and coins_only.coins_label.text == "9" and not coins_only.holding(), "a coins-only purse: no ball parts, quiet off screen")
	coins_only.free()
	# A gym whose badge has no model yet: the card without the picture, sparkles from its middle.
	var card: BadgeCard = BadgeCard.make(GameGyms.of("tide"), 150)
	layer.add_child(card)
	await wait_frames(3)
	var middle: Vector2 = card.panel.get_global_rect().get_center()
	check(card.picture == null and absf(card.sparkles.global_position.x - middle.x) < 2.0, "no badge model: the sparkles start mid-card (%s, %s)" % [card.sparkles.global_position, middle])
	layer.queue_free()
	await wait_frames(2)


func fresh_party(coins: int) -> Party:
	write_save('{"version": 1, "titans": [], "coins": %d, "fighters": [{"uid": "starter", "id": "cinderpup", "level": 6}]}\n' % coins)
	GameSave.of(root).load_game()
	return Party.open(GameSave.of(root), GameTitans.of(root))


func shop_counter(size: Vector2i) -> void:
	var p: Party = fresh_party(290)
	var layer := CanvasLayer.new()
	root.add_child(layer)
	var shop: ShopPanel = ShopPanel.make(p)
	layer.add_child(shop)
	shop.open()
	await wait_frames(3)
	var area := Rect2(Vector2.ZERO, Vector2(root.get_visible_rect().size))
	check(area.encloses(shop.get_global_rect()), "%s: the counter fits on the screen (%s)" % [size, shop.get_global_rect()])
	var widths: Dictionary[float, bool] = {}
	var picture_tops: Array[float] = []
	for item: String in GameItems.ORDER:
		var b: Button = shop.buy_button(item)
		widths[b.size.x] = true
		check(b.icon != null and b.icon == shop.coin_view.get_texture(), "%s: %s's Buy shows the coin" % [size, item])
		if not b.disabled:
			check(b.text.contains(str(GameItems.price(item))), "%s: %s's Buy says its price (%s)" % [size, item, b.text])
		check(b.get_theme_font("font").get_string_size(b.text, HORIZONTAL_ALIGNMENT_LEFT, -1, b.get_theme_font_size("font_size")).x + 2 * ShopPanel.COIN_ICON <= b.size.x, "%s: %s's words fit their button" % [size, item])
		check(area.encloses(b.get_global_rect()), "%s: %s's Buy is on the screen" % [size, item])
		var row: Control = b.get_parent() as Control
		picture_tops.append(row.get_node("Picture").get_global_rect().position.y)
	check(shop.coin_view.render_target_update_mode != SubViewport.UPDATE_ALWAYS, "%s: the Buy buttons' coin is not drawn again every frame" % size)
	check(widths.size() == 1, "%s: every Buy is the same width (%s)" % [size, widths.keys()])
	var greyed: Button = shop.buy_button(GameItems.LUCKY_CHARM)
	check(greyed.disabled and greyed.text == "Need 10 more", "%s: the charm is greyed and says how many more" % size)
	var ink: Color = greyed.get_theme_color("font_disabled_color")
	var paper: Color = HudArt.GREY_FACE.lightened(0.08)  # TextLook.button's, when off
	check(absf(ink.get_luminance() - paper.get_luminance()) >= 0.35, "%s: greyed words can be read (ink %.2f on %.2f)" % [size, ink.get_luminance(), paper.get_luminance()])
	check(shop.purse.coins_picture.model != null and shop.purse.coins == 290, "%s: the coins show as the coin model and the count" % size)
	var width_before: float = shop.size.x
	await click(shop.buy_button(GameItems.POTION))
	check(p.coins == 140 and p.item_count(GameItems.POTION) == 1, "%s: a click buys a potion" % size)
	var row_picture: ItemPicture = shop.rows.get_node("Potion/Picture") as ItemPicture
	check(row_picture.model.scale.x > 1.01, "%s: the bought potion jumps (%.2f)" % [size, row_picture.model.scale.x])
	var have: Label = shop.rows.get_node("Potion/Words/Line/Have") as Label
	check(have.text == "You have 1" and have.get_theme_color("font_color") == GameTheme.SUN, "%s: its count says 1 and flashes gold" % size)
	check(shop.purse.coins == 140 and shop.purse.coins_label.text != "140", "%s: the purse counts down, not jumps (%s)" % [size, shop.purse.coins_label.text])
	await until(func() -> bool: return shop.purse.coins_label.text == "140", "the purse to reach 140", 120)
	await until(func() -> bool: return not have.has_theme_color_override("font_color"), "the count to stop flashing", 120)
	check(is_equal_approx(shop.size.x, width_before), "%s: the counter keeps its width after a buy (%.0f, was %.0f)" % [size, shop.size.x, width_before])
	shop.close()
	# Coins won while it was closed: opening it again shows them without a count.
	p.coins += 15
	shop.open()
	await wait_frames(2)
	check(shop.purse.coins == p.coins and shop.purse.coins_label.text == str(p.coins), "%s: reopened, the purse shows the coins won without counting" % size)
	shop.close()
	# With no coins at all every button asks for the most it ever will: those words fit too.
	p.coins = 0
	shop.open()
	await wait_frames(2)
	for item: String in GameItems.ORDER:
		var b: Button = shop.buy_button(item)
		check(b.disabled and b.text == "Need %d more" % GameItems.price(item), "%s: with no coins %s asks for its whole price (%s)" % [size, item, b.text])
		check(b.get_theme_font("font").get_string_size(b.text, HORIZONTAL_ALIGNMENT_LEFT, -1, b.get_theme_font_size("font_size")).x + 2 * ShopPanel.COIN_ICON <= b.size.x, "%s: and it fits %s's button" % [size, item])
	check(is_equal_approx(shop.size.x, width_before), "%s: the counter is as wide with no coins (%.0f, was %.0f)" % [size, shop.size.x, width_before])
	shop.close()
	layer.queue_free()
	await wait_frames(2)


## Coins won where the purse is not shown come into view, count up, and go after a while.
func coins_show_after_a_win() -> void:
	var purse: Purse = life().purse
	await steps(3)
	check(not purse.visible, "in the town the purse is put away")
	check(purse.coins_picture.model != null and purse.balls_picture.model != null, "the purse shows the coin and the ball models")
	var foe: Array[Fighter] = [Fighter.make(GameTitans.of(root), "vinelet", 3)]
	life().start_fight(foe, false, "A wild Vinelet!")
	await steps(3)
	life().fight.battle._win()
	life().fight._after_action()
	await steps(3)
	check(not purse.visible, "the purse waits while the fight is on")
	life().fight._finish()
	await steps(3)
	check(purse.visible and purse.coins == 75, "back from the win, the purse shows the new coins (%s, %d)" % [purse.visible, purse.coins])
	var area := Rect2(Vector2.ZERO, screen().size)
	check(area.encloses(purse.get_global_rect()), "and it is on the screen")
	var pause: Control = (screen().get_node("PauseMenu") as PauseMenu).button
	# The title is a wide label with its words in the middle: the purse keeps clear of the words.
	var title: Label = screen().get_node("Title") as Label
	var words: float = title.get_theme_font("font").get_string_size(title.text, HORIZONTAL_ALIGNMENT_LEFT, -1, title.get_theme_font_size("font_size")).x
	var title_words := Rect2(title.get_global_rect().get_center() - Vector2(words / 2.0, title.size.y / 2.0), Vector2(words, title.size.y))
	check(not purse.get_global_rect().intersects(pause.get_global_rect()) and not purse.get_global_rect().intersects(title_words), "clear of Pause and the title (%s, %s)" % [purse.get_global_rect(), title_words])
	check(purse.coins_label.text != "75", "it counts up to them (%s)" % purse.coins_label.text)
	await until(func() -> bool: return not purse.visible, "the purse to go", int(Purse.HOLD * 60.0 * 2.0))
	check(purse.coins_label.text == "75", "it reached 75 before going")


## In the shop, "Shop" stands on the row of "Rip a pack", the same size.
func shop_button_beside_rip_a_pack() -> void:
	await enter("shop")
	await steps(3)
	var shop_button: Button = life().buy_prompt
	var pack: Button = screen().get_node("RoomLife/Prompt/RipAPack") as Button
	var area := Rect2(Vector2.ZERO, screen().size)
	check(shop_button.visible and pack.visible, "both counter buttons show")
	var a: Rect2 = shop_button.get_global_rect()
	var b: Rect2 = pack.get_global_rect()
	check(is_equal_approx(a.position.y, b.position.y) and is_equal_approx(a.size.y, b.size.y), "Shop is on Rip a pack's row (%s, %s)" % [a, b])
	check(a.size.x >= b.size.x - 0.5, "and as wide (%s, %s)" % [a, b])
	check(area.encloses(a) and area.encloses(b) and not a.intersects(b), "both on the screen and apart")
	check(life().purse.visible, "the purse shows in the shop")
	var rooms: RoomLife = screen().get_node("RoomLife") as RoomLife
	rooms.set_physics_process(false)
	pack.visible = false
	await steps(2)
	var home: Rect2 = shop_button.get_global_rect()
	check(area.encloses(home) and absf(home.get_center().x - area.get_center().x) < 1.0, "without Rip a pack, Shop goes back to the bottom middle (%s)" % home)
	rooms.set_physics_process(true)
	await steps(2)


## Opening and closing the counter without buying writes nothing.
func looking_at_the_shop_writes_nothing() -> void:
	var before: String = FileAccess.get_file_as_string(file)
	life().open_shop()
	await steps(5)
	check(life().shop.visible and not life().purse.visible, "the counter opens with its own purse")
	await press_key(KEY_ESCAPE)
	await steps(3)
	check(FileAccess.get_file_as_string(file) == before, "looking at the counter changes nothing in the save")
	# A buy shows on the counter's own purse; the corner one takes the new count quietly.
	life().party.coins += GameItems.price(GameItems.TAMER_BALL)
	life().open_shop()
	await steps(3)
	life().shop.buy(GameItems.TAMER_BALL)
	await steps(3)
	life().shop.close()
	await steps(3)
	check(life().purse.balls == life().party.balls and not life().purse.holding(), "after buying, the corner purse does not count again (holding %s)" % life().purse.holding())


## The healer shows each team titan's health filling to full, and the balls given.
func healer_shows_the_team() -> void:
	var p: Party = life().party
	p.fighters[0].take(p.fighters[0].max_hp() / 2)
	p.fighters[1].take(p.fighters[1].max_hp())
	await enter("medical")
	var heard: Array[String] = []
	var hear: Callable = func(sound: String) -> void: heard.append(sound)
	GameAudio.of(root).sound_played.connect(hear)
	life().accept()
	await steps(2)
	check(heard.has("heal"), "healing hurt titans sounds")
	var healing: HealView = life().asking.find_child("Healing", true, false) as HealView
	check(life().panel.visible and healing != null, "the healer's panel shows the team")
	if healing == null:
		return
	check(healing.bars.size() == p.team().size(), "one bar a titan (%d)" % healing.bars.size())
	check(healing.bars[0].value < 1.0 and healing.bars[1].value < 0.5, "the bars start where the titans were")
	check((healing.get_node("Titan2/State") as Label).text == "Worn out", "the worn-out one says so")
	check(life().panel_text.text == "All your titans are healthy again.", "the healer says so (%s)" % life().panel_text.text)
	var area := Rect2(Vector2.ZERO, screen().size)
	await until(func() -> bool: return healing.bars.all(func(bar: ProgressBar) -> bool: return bar.value >= 1.0), "the bars to fill", 200)
	check((healing.get_node("Titan2/State") as Label).text == "Up again!", "the worn-out one is up again")
	check(area.encloses(life().asking.box.get_global_rect()) and area.encloses(life().panel_buttons.get_global_rect()), "the question and its answers fit on the screen")
	check(not life().panel_buttons.get_global_rect().intersects(healing.get_global_rect()), "the bars stand clear of the button")
	await click(life().panel_buttons.get_node("Done") as Button)
	await steps(3)
	heard.clear()
	life().accept()
	await steps(2)
	check(not heard.has("heal") and life().panel_text.text == "Your titans were already healthy.", "nobody hurt: no healing sound (%s)" % [heard])
	await click(life().panel_buttons.get_node("Done") as Button)
	await steps(3)
	# A titan at home hurt, the team fine: still healed, and said so.
	var home: Array[Fighter] = []
	for i: int in BattleRules.TEAM_SIZE:
		home.append(Fighter.make(GameTitans.of(root), "vinelet", 3))
	var kept: Array[Fighter] = p.fighters.duplicate()
	p.fighters.append_array(home)
	home[home.size() - 1].take(5)
	heard.clear()
	life().accept()
	await steps(2)
	check(home[home.size() - 1].hurt == 0 and life().panel_text.text == "All your titans are healthy again." and heard.has("heal"), "a titan at home is healed and the healer says so (%s)" % life().panel_text.text)
	await click(life().panel_buttons.get_node("Done") as Button)
	await steps(3)
	p.fighters = kept
	GameAudio.of(root).sound_played.disconnect(hear)
	# Healthy already: it says so. Broke and out of balls: the balls given show as the ball's model.
	p.coins = 0
	p.balls = 0
	life().accept()
	await steps(2)
	healing = life().asking.find_child("Healing", true, false) as HealView
	check(life().panel_text.text.begins_with("Your titans were already healthy."), "nobody hurt: the healer says they were fine (%s)" % life().panel_text.text)
	check(healing != null and healing.gift != null and healing.gift.model != null and (healing.get_node("Gift/Words") as Label).text == "+3 Tamer Balls", "the gift shows the ball's model and +3")
	check(life().asking.find_children("Healing", "", true, false).size() == 1, "one healing picture, the old one gone")
	await click(life().panel_buttons.get_node("Done") as Button)
	await steps(3)
	p.coins = 40


## The leader says who they are; a first win shows the badge screen; a rematch does not.
func the_badge_screen() -> void:
	await until(func() -> bool: return not life().purse.holding(), "the purse to settle", int(Purse.HOLD * 60.0 * 2.0))
	await enter("gym")
	life().accept()
	await steps(2)
	check(life().asking.box.who_label.text == "Hazel", "the box says who the leader is (%s)" % life().asking.box.who_label.text)
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	check(life().fight != null, "the gym fight starts")
	if life().fight == null:
		return
	var coins: int = life().party.coins
	var heard: Array = []
	life().fight_done.connect(func(outcome: String, _against: String) -> void: heard.append(outcome))
	life().fight.battle._finish("badge")
	life().fight._after_action()
	await steps(2)
	life().fight._finish()
	await steps(3)
	var card: BadgeCard = life().badge_card
	check(card != null and card.visible, "a first badge shows the badge screen")
	if card == null:
		return
	check(card.picture != null and card.picture.model != null and card.picture.id == "badge-1", "with the badge's model")
	check(card.title.text == "Sprout Badge" and card.words.text.contains("Hazel"), "its name and who gave it")
	check(card.prize_label.text == "+100 coins" and life().party.coins == coins + 100, "and the prize")
	check(screen().tamer().held and not life().prompt.visible, "the tamer waits behind it")
	check(not life().purse.holding(), "the corner purse does not count unseen behind the card")
	check(heard.is_empty(), "the story hears of the win only after the card, so the leader talks after it (%s)" % [heard])
	life().show_badge(GameGyms.of(GameGyms.FIRST), 100)
	await steps(1)
	check(life().badge_card == card and life().get_node("BattleHud").find_children("BadgeCard", "", false, false).size() == 1, "asked twice, one badge screen")
	var area := Rect2(Vector2.ZERO, screen().size)
	check(area.encloses(card.panel.get_global_rect()), "the card fits on the screen (%s)" % card.panel.get_global_rect())
	check(card.go_on.disabled, "Go on waits a moment, so a mashed button does not skip it")
	await press_button(JOY_BUTTON_A)
	check(is_instance_valid(card) and life().badge_card == card and card.visible, "a press at once does not close it")
	if not is_instance_valid(card):
		return
	await until(func() -> bool: return card.ready_for_press(), "the card to take presses", 120)
	await press_button(JOY_BUTTON_A)
	await steps(2)
	check(life().badge_card == null and not screen().tamer().held, "A closes it and the tamer walks again")
	check(heard == ["badge"], "then the story hears of the badge once (%s)" % [heard])
	check(life().purse.visible and life().purse.holding() and life().purse.coins == life().party.coins, "then the purse shows the new total")
	check(life().party.badges.has("first"), "the badge is the player's")
	# A rematch: no badge screen.
	await steps(3)
	life().accept()
	await steps(2)
	check(life().panel_text.text.contains("already have"), "the leader knows")
	await click(life().panel_buttons.get_node("Fight") as Button)
	await steps(2)
	life().fight.battle._finish("badge")
	life().fight._after_action()
	await steps(2)
	life().fight._finish()
	await steps(3)
	check(life().badge_card == null, "a rematch shows no badge screen")
	check(heard == ["badge", "badge"], "and the story hears of the rematch at once (%s)" % [heard])


## After all that, the save has the game's fields only, each fighter its own, titans untouched.
func the_save_keeps_its_shape() -> void:
	var data: Variant = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(data is Dictionary, "the save reads")
	if not data is Dictionary:
		return
	var known: Array[String] = ["version", "titans", "fighters", "coins", "balls", "badges", "bag", "flags", "kinds_had", "album"]
	for key: String in (data as Dictionary).keys():
		check(known.has(key), "the save holds only the game's fields (found %s)" % key)
	check((data["titans"] as Array).is_empty(), "the card collection is untouched")
	for entry: Variant in data["fighters"]:
		var keys: Array = (entry as Dictionary).keys()
		keys.sort()
		check(keys == ["friendship", "hurt", "id", "level", "nickname", "uid", "xp"] or keys == ["friendship", "hurt", "id", "level", "uid", "xp"], "a fighter keeps its fields (%s)" % [keys])
	check(data["badges"] == ["first"], "one badge, once")
