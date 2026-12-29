extends GameTest
## The fight engine (scripts/battle/battle.gd): turns, dodging, catching, winning, losing, the gym,
## levels and evolving. Seeded, no screen, no save written.


func run() -> void:
	sums()
	a_turn_and_a_dodge()
	a_dizzy_titan_and_a_catch()
	losing_heals()
	the_gym()
	levels_and_evolving()


func party() -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 4))
	return p


func wild(id: String, level: int = 3) -> Array[Fighter]:
	return [Fighter.make(GameTitans.of(root), id, level)]


func sums() -> void:
	check(BattleRules.type_multiplier("fire", "nature") == 1.5 and BattleRules.type_multiplier("nature", "fire") == 0.75, "fire beats nature")
	check(BattleRules.type_multiplier("", "fire") == 1.0 and BattleRules.type_multiplier("fire", "cosmic") == 1.0, "typeless and cosmic are neutral")
	check(BattleRules.catch_chance(0.95, "common", 0.1, false) == 1.0, "a perfect throw at a tired common titan always holds")
	check(BattleRules.catch_chance(0.15, "legendary", 0.35, false) < 0.25, "a bad throw at a rare one mostly does not")


func a_turn_and_a_dodge() -> void:
	var b: Battle = Battle.start(party(), wild("vinelet", 5), false, 1)
	var full: int = b.foe().hp()
	b.play(0)
	check(b.foe().hp() < full and b.phase == Battle.Phase.ENEMY, "a move hurts and hands over the turn")
	b.play(0)
	check(b.phase == Battle.Phase.ENEMY, "no second move before the foe's")
	b.foe_turn()
	check(b.phase == Battle.Phase.DODGE, "the foe's attack waits to be dodged")
	var mine: int = b.mine().hp()
	b.dodge(0.3)
	check(b.mine().hp() == mine and b.phase == Battle.Phase.CHOOSE, "a dodge takes no damage")
	b.phase = Battle.Phase.ENEMY
	b._foe_turns = 0  # a foe's first turn is always an attack
	b.foe_turn()
	var theirs: int = b.foe().hp()
	b.foe_answers = 0.0
	b.dodge(0.05)
	check(b.mine().hp() == mine and b.foe().hp() < theirs, "a late press counters")
	b.phase = Battle.Phase.ENEMY
	b._foe_turns = 0
	b.foe_turn()
	b.dodge(-1.0)
	check(b.mine().hp() < mine, "no press: hit")


func a_dizzy_titan_and_a_catch() -> void:
	var p: Party = party()
	var b: Battle = Battle.start(p, wild("vinelet"), false, 2)
	check(not b.can_throw(), "no throw at a fresh titan")
	check(not b.throw_ball() and p.balls == 5, "and no ball is used")
	b.foe().take(b.foe().max_hp() - 2)
	check(b.can_throw() and b.throw_ball() and p.balls == 4, "a tired one can be thrown at, using a ball")
	b.rng.seed = 1
	check(b.chance_for(1.0) == BattleRules.CATCH_MAX_CHANCE and b.land_calm(1.0), "a calm, nearly-out common titan is caught (a low roll)")
	check(b.outcome == "caught" and p.fighters.size() == 2 and p.fighters[1].hp() > 0, "it joins, able to stand")
	check(p.team().size() == 2, "it is in the team")
	b = Battle.start(p, wild("zaplet", 1), false, 3)
	b.play(0)
	while b.phase != Battle.Phase.DIZZY:
		b.phase = Battle.Phase.CHOOSE
		b.play(0)
	var coins: int = p.coins
	b.let_go()
	check(b.outcome == "won" and p.coins == coins + BattleRules.WIN_COINS, "letting a dizzy one go wins coins")
	p.balls = 0
	b = Battle.start(p, wild("zaplet", 1), false, 3)
	b.foe().take(b.foe().max_hp() - 1)
	b.play(0)
	check(b.outcome == "won", "with no ball there is no dizzy question")
	for i: int in 6:
		p.fighters.append(Fighter.make(p.titans, "zaplet", 1))
	p.balls = 1
	b = Battle.start(p, wild("vinelet"), false, 2)
	b.foe().take(b.foe().max_hp() - 1)
	b.throw_ball()
	b.rng.seed = 1
	b.land_calm(1.0)
	check(b.outcome == "caught" and p.team().size() == 6 and not p.team().has(b.foe()), "with a full team the catch goes home")


func losing_heals() -> void:
	var p: Party = party()
	p.fighters.append(Fighter.make(p.titans, "zaplet", 1))
	var b: Battle = Battle.start(p, wild("tsunamaw", 20), false, 4)
	var coins: int = p.coins
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 100:
		guard += 1
		match b.phase:
			Battle.Phase.CHOOSE:
				b.play(1)
			Battle.Phase.ENEMY:
				b.foe_turn()
			Battle.Phase.DODGE:
				b.dodge(-1.0)
			Battle.Phase.NEXT:
				b.send_next()
	check(b.outcome == "lost", "a far stronger foe wins (got %s)" % b.outcome)
	check(p.fighters.all(func(f: Fighter) -> bool: return f.hurt == 0) and p.coins == coins, "losing heals everyone and costs nothing")


## Plays the gym with the starter's first move, dodging or not. Returns the outcome.
func gym_run(seed_value: int, dodging: bool) -> Battle:
	var p: Party = party()
	p.fighters[0].xp = 60
	p.fighters.append(Fighter.make(p.titans, "vinelet", 4))
	p.fighters.append(Fighter.make(p.titans, "sparkit", 4))
	var b: Battle = Battle.start_gym(p, GameGyms.FIRST, seed_value)
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 300:
		guard += 1
		match b.phase:
			Battle.Phase.CHOOSE:
				b.play(0)
			Battle.Phase.ENEMY:
				b.foe_turn()
			Battle.Phase.DODGE:
				b.dodge(0.3 if dodging else -1.0)
			Battle.Phase.NEXT:
				b.send_next()
	return b


func the_gym() -> void:
	var p: Party = party()
	var b: Battle = Battle.start(p, wild("boulderback", 4), true, 5)
	b.foe().take(b.foe().max_hp() - 1)
	check(not b.can_throw(), "no catching the leader's titans")
	var won: int = 0
	var lost: int = 0
	for seed_value: int in 10:
		var good: Battle = gym_run(seed_value, true)
		if good.outcome == "badge":
			won += 1
			check(good.party.badges == (["first"] as Array[String]) and good.coins_won == 100, "the badge and its coins")
		if gym_run(seed_value, false).outcome == "lost":
			lost += 1
	var rematch: Battle = gym_run(0, true)
	rematch.party.coins = 0
	var again: Array[Fighter] = [Fighter.make(rematch.titans, "boulderback", 1)]
	var second: Battle = Battle.start(rematch.party, again, true, 1)
	second.foe().take(second.foe().max_hp() - 1)
	second.play(0)
	check(second.outcome == "badge" and rematch.party.coins == BattleRules.REMATCH_COINS and rematch.party.badges.size() == 1, "a rematch pays its few coins")
	check(won >= 8, "dodging beats the first gym (%d of 10)" % won)
	check(lost >= 8, "never dodging loses it (%d of 10)" % lost)


func levels_and_evolving() -> void:
	var titans: GameTitans = GameTitans.of(root)
	var f: Fighter = Fighter.make(titans, "cinderpup", 4)
	f.xp = 60
	f.take(10)
	var news: Array[String] = f.gain_xp(titans, BattleRules.WIN_XP)
	check(f.level == 5 and f.id == "blazehound" and f.xp == 5, "the starter evolves on its first win (%s %d %d)" % [f.id, f.level, f.xp])
	check(news.size() == 2 and f.hurt == 10, "the news says so and the damage stays")
