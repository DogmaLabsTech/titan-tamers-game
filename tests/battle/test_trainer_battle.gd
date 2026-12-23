extends GameTest
## A trainer's fight (Battle.start_trainer): their titans come one after another, cannot be caught
## (no ball, no Lucky Charm), and beating the last one pays the trainer's prize, never a badge.
## Seeded, no screen, no save written.


func party() -> Party:
	var p := Party.new()
	p.save = GameSave.new()
	p.titans = GameTitans.of(root)
	p.fighters.append(Fighter.make(p.titans, "cinderpup", 8))
	return p


func team(entries: Array) -> Array[Fighter]:
	var out: Array[Fighter] = []
	for e: Array in entries:
		out.append(Fighter.make(GameTitans.of(root), e[0], e[1]))
	return out


func run() -> void:
	var p: Party = party()
	p.add_item(GameItems.LUCKY_CHARM, 1)
	var coins: int = p.coins
	var b: Battle = Battle.start_trainer(p, team([["mossling", 3], ["vinelet", 3]]), "Clover", 40, 3)
	check(b.is_trainer() and b.trainer_name == "Clover" and b.gym, "a trainer's fight is like the gym's, with a name")
	check(b.gym_data.is_empty(), "it has no gym's data")
	b.foe().take(b.foe().max_hp() - 1)
	check(not b.can_throw(), "no catching a trainer's titans")
	check(b.item_problem(GameItems.LUCKY_CHARM) == "No catching here.", "the Lucky Charm says why not")
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 300:
		guard += 1
		match b.phase:
			Battle.Phase.CHOOSE:
				b.play(0)
			Battle.Phase.ENEMY:
				b.foe_turn()
			Battle.Phase.DODGE:
				b.dodge(0.3)
			Battle.Phase.NEXT:
				b.send_next()
	check(b.outcome == "won", "beating both is a win (%s)" % b.outcome)
	check(b.foe_index == 1, "the second titan came out")
	check(b.coins_won == 40 and p.coins == coins + 40, "the prize is paid (%d)" % b.coins_won)
	check(p.badges.is_empty(), "no badge from a trainer")
	var news: String = str(b.news)
	check(news.contains("Clover sends the next one!"), "the trainer sends the next one by name")
	var free: Battle = Battle.start_trainer(party(), team([["bubbo", 2]]), "Puddle", -5, 1)
	free.foe().take(free.foe().max_hp())
	free.play(0)
	check(free.trainer_prize == 0, "a prize is never below nothing")
