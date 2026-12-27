extends GameTest
## Items (scripts/game/game_items.gd) in the bag (Party) and in fights (Battle.use_item): each does
## what it says, takes the turn, is used up, never goes below zero; buying needs the coins; the gyms'
## teams, badges and prizes come from their data (GameGyms). Seeded, no screen, no save written.


func run() -> void:
	the_data()
	the_bag()
	buying()
	potions()
	the_berry()
	the_charm()
	won_and_lost_with_items()
	gyms_are_data()


func party() -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 4))
	return p


func wild(id: String, level: int = 3) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func the_data() -> void:
	var prices: Dictionary = {}
	for id: String in GameItems.ORDER:
		prices[id] = GameItems.price(id)
		check(ItemModel.has_model(id), "%s has its 3D model" % id)
	check(prices == {"tamer-ball": 100, "potion": 150, "big-potion": 300, "wake-up-berry": 50, "lucky-charm": 300}, "the prices (got %s)" % [prices])
	check(GameItems.PACK_PRICE == 20, "a pack costs 20")
	check(BattleRules.START_COINS >= GameItems.PACK_PRICE, "a new player can buy one pack")
	check(not GameItems.bag_items().has(GameItems.TAMER_BALL), "the ball is thrown, not used from the bag")


func the_bag() -> void:
	var p: Party = party()
	check(p.item_count(GameItems.POTION) == 0 and not p.take_item(GameItems.POTION), "an empty bag gives nothing")
	check(p.add_item(GameItems.POTION, 2) and p.item_count(GameItems.POTION) == 2, "two potions in")
	check(not p.take_item(GameItems.POTION, 3) and p.item_count(GameItems.POTION) == 2, "never more out than in")
	check(not p.add_item(GameItems.POTION, -1) and not p.take_item(GameItems.POTION, -1) and p.item_count(GameItems.POTION) == 2, "no negative counts sneak in")
	check(p.take_item(GameItems.POTION, 2) and p.item_count(GameItems.POTION) == 0 and not p.bag.has(GameItems.POTION), "all out leaves no entry")
	var balls: int = p.balls
	check(p.add_item(GameItems.TAMER_BALL, 3) and p.balls == balls + 3 and p.item_count(GameItems.TAMER_BALL) == balls + 3, "balls are the balls count")
	check(p.bag.is_empty(), "and not in the bag")
	check(not p.has_flag("met-rowan"), "no flag at first")
	p.set_flag("met-rowan")
	p.set_flag("met-rowan")
	check(p.has_flag("met-rowan") and p.flags.size() == 1, "a flag is set once")


func buying() -> void:
	var p: Party = party()
	p.coins = 440
	check(p.buy(GameItems.LUCKY_CHARM) and p.coins == 140 and p.item_count(GameItems.LUCKY_CHARM) == 1, "a charm for 300")
	check(not p.buy(GameItems.POTION) and p.coins == 140 and p.item_count(GameItems.POTION) == 0, "no potion without 150 coins")
	check(p.buy(GameItems.TAMER_BALL) and p.coins == 40, "a ball for 100")
	check(not p.buy("nothing-like-this") and not p.buy(GameItems.TAMER_BALL, 0) and p.coins == 40, "nothing that is not an item, nor none")


func potions() -> void:
	var p: Party = party()
	var b: Battle = Battle.start(p, wild("vinelet"), false, 1)
	var me: Fighter = b.mine()
	check(not b.use_item(GameItems.POTION, 0), "no potion in the bag: nothing happens")
	p.add_item(GameItems.POTION)
	check(b.item_problem(GameItems.POTION, 0) == "Already healthy.", "not on a healthy titan")
	check(not b.use_item(GameItems.POTION, 0) and p.item_count(GameItems.POTION) == 1, "and not used up")
	me.take(me.max_hp() - 1)
	check(b.use_item(GameItems.POTION, 0), "a potion on a hurt titan")
	check(me.hp() == 1 + ceili(me.max_hp() * 0.3), "heals 30%% of max (%d of %d)" % [me.hp(), me.max_hp()])
	check(p.item_count(GameItems.POTION) == 0 and b.phase == Battle.Phase.ENEMY, "used up, and it took the turn")
	check(not b.use_item(GameItems.POTION, 0), "not again in the foe's turn")
	b.phase = Battle.Phase.CHOOSE
	p.add_item(GameItems.BIG_POTION)
	me.hurt = me.max_hp() - 1
	check(b.use_item(GameItems.BIG_POTION, 0) and me.hp() == 1 + ceili(me.max_hp() * 0.7), "a big potion heals 70%%")
	b.phase = Battle.Phase.CHOOSE
	p.add_item(GameItems.BIG_POTION)
	me.hurt = 2
	check(b.use_item(GameItems.BIG_POTION, 0) and me.hurt == 0, "never past full")


func the_berry() -> void:
	var p: Party = party()
	p.fighters.append(Fighter.make(p.titans, "vinelet", 4))
	var b: Battle = Battle.start(p, wild("zaplet"), false, 2)
	var friend: Fighter = p.team()[1]
	p.add_item(GameItems.WAKE_UP_BERRY)
	p.add_item(GameItems.POTION)
	check(b.item_problem(GameItems.WAKE_UP_BERRY, 1) == "Only for a worn-out titan.", "not for a titan that is up")
	friend.take(friend.max_hp())
	check(not b.use_item(GameItems.POTION, 1) and p.item_count(GameItems.POTION) == 1, "a potion does not wake a worn-out titan")
	check(b.use_item(GameItems.WAKE_UP_BERRY, 1), "a berry on the worn-out one")
	check(friend.is_up() and friend.hp() == ceili(friend.max_hp() * 0.5), "it gets up at 50%% (%d of %d)" % [friend.hp(), friend.max_hp()])
	check(p.item_count(GameItems.WAKE_UP_BERRY) == 0 and b.phase == Battle.Phase.ENEMY, "used up, turn taken")
	b.phase = Battle.Phase.CHOOSE
	check(not b.use_item(GameItems.WAKE_UP_BERRY, 7) and not b.use_item(GameItems.POTION, 9), "no titan there, nothing used")
	check(b.can_swap(), "and it can be swapped in")


func the_charm() -> void:
	var with_luck: float = BattleRules.catch_chance(0.45, "epic", 0.3, false, 0.2)
	var without: float = BattleRules.catch_chance(0.45, "epic", 0.3, false)
	check(is_equal_approx(with_luck - without, 0.2), "the charm adds 0.2 to the catch chance (%.2f vs %.2f)" % [with_luck, without])
	var p: Party = party()
	var b: Battle = Battle.start(p, wild("vinelet"), false, 3)
	check(b.item_problem(GameItems.LUCKY_CHARM) == "You have none.", "none in the bag")
	p.add_item(GameItems.LUCKY_CHARM, 2)
	check(b.use_item(GameItems.LUCKY_CHARM), "the charm needs no titan")
	check(is_equal_approx(b.luck, 0.2) and p.item_count(GameItems.LUCKY_CHARM) == 1 and b.phase == Battle.Phase.ENEMY, "it waits for the next throw, used up, turn taken")
	b.phase = Battle.Phase.CHOOSE
	check(b.item_problem(GameItems.LUCKY_CHARM) != "" and not b.use_item(GameItems.LUCKY_CHARM), "one charm at a time")
	var no_balls: Party = party()
	no_balls.balls = 0
	no_balls.add_item(GameItems.LUCKY_CHARM)
	var nb: Battle = Battle.start(no_balls, wild("vinelet"), false, 9)
	check(nb.item_problem(GameItems.LUCKY_CHARM) == "You have no Tamer Balls." and not nb.use_item(GameItems.LUCKY_CHARM) and no_balls.item_count(GameItems.LUCKY_CHARM) == 1, "no charm without a ball to throw")
	b.foe().take(b.foe().max_hp() - 1)
	check(b.throw_ball(), "a throw")
	b.land_calm(0.0)
	check(b.luck == 0.0, "the throw used the charm up")
	check(said(b, "The Lucky Charm helps!"), "and says it helped a poor throw")
	var sure_party: Party = party()
	sure_party.add_item(GameItems.LUCKY_CHARM)
	var sure: Battle = Battle.start(sure_party, wild("vinelet"), false, 3)
	check(sure.use_item(GameItems.LUCKY_CHARM), "a charm for a sure catch")
	sure.phase = Battle.Phase.CHOOSE
	sure.foe().take(sure.foe().max_hp() - 1)
	check(sure.throw_ball(), "a throw")
	sure.land_calm(1.0)
	check(sure.luck == 0.0 and not said(sure, "The Lucky Charm helps!"), "a catch as sure as it gets is not said to need the charm")
	var gym: Battle = Battle.start_gym(party(), GameGyms.FIRST, 4)
	gym.party.add_item(GameItems.LUCKY_CHARM)
	check(gym.item_problem(GameItems.LUCKY_CHARM) == "No catching in a gym." and not gym.use_item(GameItems.LUCKY_CHARM), "no charm on a gym leader's titans")
	check(gym.party.item_count(GameItems.LUCKY_CHARM) == 1, "and it is not used up")


func said(b: Battle, text: String) -> bool:
	for line: Array in b.news:
		if line[0] == text:
			return true
	return false


## Plays a fight to its end, using a potion whenever ours is low and one is left.
func play_out(b: Battle, dodging: bool) -> void:
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 400:
		guard += 1
		match b.phase:
			Battle.Phase.CHOOSE:
				if b.mine().health_share() < 0.5 and b.use_item(GameItems.POTION, b.mine_index):
					continue
				b.play(0)
			Battle.Phase.ENEMY:
				b.foe_turn()
			Battle.Phase.DODGE:
				b.dodge(0.3 if dodging else -1.0)
			Battle.Phase.NEXT:
				b.send_next()
			Battle.Phase.DIZZY:
				b.let_go()


func won_and_lost_with_items() -> void:
	var p: Party = party()
	p.add_item(GameItems.POTION, 3)
	var b: Battle = Battle.start(p, wild("vinelet", 3), false, 6)
	b.mine().take(b.mine().max_hp() - 2)
	play_out(b, true)
	check(b.outcome == "won", "a fight with potions used is won (got %s)" % b.outcome)
	check(p.item_count(GameItems.POTION) < 3 and p.item_count(GameItems.POTION) >= 0, "potions were used, never below zero (%d left)" % p.item_count(GameItems.POTION))
	var q: Party = party()
	q.add_item(GameItems.POTION, 2)
	var lose: Battle = Battle.start(q, wild("tsunamaw", 20), false, 7)
	lose.mine().take(5)
	check(lose.use_item(GameItems.POTION, 0) and q.item_count(GameItems.POTION) == 1, "a potion before the fight goes wrong")
	lose.foe_turn()
	lose.dodge(-1.0)
	play_out(lose, false)
	check(lose.outcome == "lost" and q.item_count(GameItems.POTION) >= 0, "and one lost (got %s, %d left)" % [lose.outcome, q.item_count(GameItems.POTION)])


func gyms_are_data() -> void:
	check(GameGyms.ORDER == (["first", "tide", "ember", "gale", "star"] as Array[String]), "five gyms in story order")
	for id: String in GameGyms.ORDER:
		var gym: Dictionary = GameGyms.of(id)
		check(gym["badge"] == id, "%s gives the %s badge" % [id, id])
		check(GameGyms.team_of(id, GameTitans.of(root)).size() == (gym["team"] as Array).size(), "%s's whole team is made" % id)
	check(GameGyms.of("first")["badge_name"] == "Sprout Badge", "the first badge is the Sprout Badge")
	var b: Battle = Battle.start_gym(party(), "tide", 8)
	check(b.gym and b.foes.size() == 3 and b.foe().id == "frostfang", "a later gym's own team")
	for f: Fighter in b.foes:
		f.hurt = f.max_hp() - 1
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 50:
		guard += 1
		if b.phase == Battle.Phase.NEXT:
			b.send_next()
		elif b.phase == Battle.Phase.CHOOSE:
			b.play(0)
		else:
			b.phase = Battle.Phase.CHOOSE
	check(b.outcome == "badge" and b.party.badges == (["tide"] as Array[String]) and b.coins_won == 150, "it gives its own badge and prize (%s %s %d)" % [b.outcome, b.party.badges, b.coins_won])
