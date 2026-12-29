extends GameTest
## What a win pays: 35 coins in the wild, so three wins buy a Tamer Ball; a catch pays nothing;
## a gym leader's rematch, the trainers and the gyms pay their own prizes. An older save opens with all it had and
## gains only what a win pays.
## A made-up save of its own, never the player's.

const OLD_SAVE: String = '{"version": 1, "mystery": {"keep": [1, 2]}, "titans": [{"id": "bubbo", "nickname": "Blub"}], "coins": 77, "balls": 3, "badges": ["first"], "bag": {"potion": 2, "wake-up-berry": 1}, "flags": ["met_rowan", "first_catch"], "fighters": [{"uid": "starter", "id": "cinderpup", "nickname": "Ember", "level": 9, "xp": 20, "hurt": 3, "aura": "red"}, {"uid": "z1", "id": "zaplet", "nickname": "", "level": 12, "xp": 0, "hurt": 0}]}'

var file: String


func run() -> void:
	var checkout: String = ProjectSettings.globalize_path("res://").md5_text().substr(0, 12)
	file = "user://tests/%s/win-coins.json" % checkout
	what_each_fight_pays()
	three_wins_buy_a_ball()
	an_old_save_keeps_everything()
	clear()


func clear() -> void:
	for suffix: String in ["", ".bak", ".tmp", ".damaged"]:
		if FileAccess.file_exists(file + suffix):
			DirAccess.remove_absolute(file + suffix)


func party() -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 20))
	return p


func foe(id: String, level: int) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


## Beats the last foe standing with one move.
func beat(b: Battle) -> void:
	b.party.balls = 0  # no ball: a wild one beaten is a win at once, with no question
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)


func what_each_fight_pays() -> void:
	for level: int in [1, 3, 20]:
		var wild: Battle = Battle.start(party(), foe("vinelet", level), false, 1)
		var had: int = wild.party.coins
		beat(wild)
		check(wild.outcome == "won" and wild.coins_won == 35 and wild.party.coins == had + 35, "a wild win at level %d pays 35 (%d)" % [level, wild.coins_won])
	var caught: Battle = Battle.start(party(), foe("vinelet", 3), false, 2)
	var before: int = caught.party.coins
	caught.foe().take(caught.foe().max_hp() - 1)
	caught.throw_ball()
	caught.rng.seed = 1
	caught.land_calm(1.0)
	check(caught.outcome == "caught" and caught.party.coins == before, "a catch pays no coins")
	var trainer: Battle = Battle.start_trainer(party(), foe("vinelet", 3), "Fern", 20, 1)
	beat(trainer)
	check(trainer.outcome == "won" and trainer.coins_won == 20, "a trainer pays their own prize (%d)" % trainer.coins_won)
	var gym: Battle = Battle.start(party(), foe("boulderback", 1), true, 1)
	beat(gym)
	check(gym.outcome == "badge" and gym.coins_won == 100, "the first gym's prize is 100 (%d)" % gym.coins_won)
	var again: Battle = Battle.start(gym.party, foe("boulderback", 1), true, 1)
	beat(again)
	check(again.outcome == "badge" and again.coins_won == 15, "a gym rematch pays 15 (%d)" % again.coins_won)


func three_wins_buy_a_ball() -> void:
	var p: Party = party()
	p.coins = 0
	for i: int in 3:
		check(not p.buy(GameItems.TAMER_BALL), "%d wins do not buy a Tamer Ball yet" % i)
		beat(Battle.start(p, foe("vinelet", 3), false, 1))
	check(p.buy(GameItems.TAMER_BALL) and p.balls == 1 and p.coins == 5, "three wins buy a Tamer Ball (%d coins left)" % p.coins)


func an_old_save_keeps_everything() -> void:
	clear()
	DirAccess.make_dir_recursive_absolute(file.get_base_dir())
	var out: FileAccess = FileAccess.open(file, FileAccess.WRITE)
	out.store_string(OLD_SAVE)
	out.close()
	var save: GameSave = GameSave.of(root)
	save.use_file(file)
	var p: Party = Party.open(save, GameTitans.of(root))
	check(p.coins == 77 and p.balls == 3, "an old save opens with the coins and balls it had")
	check(FileAccess.get_file_as_string(file) == OLD_SAVE, "opening it writes nothing")
	var b: Battle = Battle.start(p, foe("vinelet", 3), false, 1)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	if b.phase == Battle.Phase.DIZZY:
		b.let_go()
	check(b.outcome == "won" and p.persist() == OK, "a wild win, saved")
	var before: Dictionary = JSON.parse_string(OLD_SAVE)
	var after: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(file))
	check(int(after["coins"]) == 77 + 35 and int(after["balls"]) == 3, "the file gains 35 coins and no more (%s)" % after["coins"])
	for key: String in ["version", "mystery", "titans", "badges", "bag", "flags"]:
		check(after.get(key) == before[key], "the old %s is kept (%s)" % [key, after.get(key)])
	var fighters: Array = after["fighters"]
	check(fighters.size() == 2, "both titans are kept")
	for i: int in mini(2, fighters.size()):
		var was: Dictionary = before["fighters"][i]
		for key: String in was:
			# A win gives the whole team XP, and the one that fought may be hurt; nothing else of them changes.
			var grew: bool = key in ["xp", "level", "hurt"]
			check(grew or fighters[i].get(key) == was[key], "%s keeps its %s (%s)" % [was["id"], key, fighters[i].get(key)])
		check(int(fighters[i]["level"]) >= int(was["level"]), "%s loses no level" % was["id"])
