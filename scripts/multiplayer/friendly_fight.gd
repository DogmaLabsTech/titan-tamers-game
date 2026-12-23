class_name FriendlyFight
extends RefCounted
## A friendly fight between two players' leads, with the Battle rules' numbers (BattleRules.damage,
## types, guard halves a hit, heal mends MEND_SHARE). No screen, no save, no coins, no xp: the host
## runs it (FightReferee) and sends each round's events; both players show them.
##
## Each round both players pick a move at once. Guards go first, then the stronger attacker (a tie:
## the coin), and a titan that is worn out before its turn does nothing. There is no dodge ring: over
## the network one player would always see the attack later than the other.

const SIDES: int = 2

var titans: GameTitans
var fighters: Array[Fighter] = []
var rng := RandomNumberGenerator.new()
## The winning side (0 or 1) once over, else -1.
var winner: int = -1


## A fight between two checked wire fighters (TradeBook.clean_fighter). Null when either is not usable.
static func make(game_titans: GameTitans, a: Dictionary, b: Dictionary, seed_value: int = -1) -> FriendlyFight:
	var fight := FriendlyFight.new()
	fight.titans = game_titans
	for wire: Dictionary in [a, b]:
		var f: Fighter = Fighter.from_dict(game_titans, wire)
		if f == null or moves_of(game_titans, f).is_empty():
			return null
		f.hurt = 0
		fight.fighters.append(f)
	if seed_value < 0:
		fight.rng.randomize()
	else:
		fight.rng.seed = seed_value
	return fight


## The moves side `side` can pick from, in order (the index sent over the network).
static func moves_of(game_titans: GameTitans, f: Fighter) -> Array[GameTitans.Move]:
	var out: Array[GameTitans.Move] = []
	for move_id: String in f.species.moves:
		var move: GameTitans.Move = game_titans.get_move(move_id)
		if move != null:
			out.append(move)
	return out


func move_count(side: int) -> int:
	return moves_of(titans, fighters[side]).size()


func is_over() -> bool:
	return winner >= 0


## Plays one round: side 0 picked move `pick_a`, side 1 `pick_b`. Returns the events, in order:
## {"who": side, "kind": "attack"|"guard"|"heal", "move": index, "amount": int, "word": "super"|"weak"|""}
## and a last {"who": side, "kind": "down"} for a titan worn out.
func play_round(pick_a: int, pick_b: int) -> Array[Dictionary]:
	var events: Array[Dictionary] = []
	if is_over():
		return events
	var picks: Array[int] = [pick_a, pick_b]
	var chosen: Array = [moves_of(titans, fighters[0])[pick_a], moves_of(titans, fighters[1])[pick_b]]
	var guarding: Array[bool] = [false, false]
	var first_by_attack: int = 0 if fighters[0].attack() > fighters[1].attack() else 1
	if fighters[0].attack() == fighters[1].attack():
		first_by_attack = rng.randi() % SIDES
	var order: Array[int] = [first_by_attack, 1 - first_by_attack]
	# Guards first, so a guard always counts this round.
	order.sort_custom(func(x: int, y: int) -> bool:
		return (chosen[x] as GameTitans.Move).kind == "guard" and (chosen[y] as GameTitans.Move).kind != "guard")
	for side: int in order:
		var me: Fighter = fighters[side]
		var them: Fighter = fighters[1 - side]
		if not me.is_up():
			continue
		var move: GameTitans.Move = chosen[side]
		var event: Dictionary = {"who": side, "kind": "attack", "move": picks[side], "amount": 0, "word": ""}
		match move.kind:
			"guard":
				event["kind"] = "guard"
				guarding[side] = true
			"heal":
				event["kind"] = "heal"
				event["amount"] = me.heal(roundi(me.max_hp() * BattleRules.MEND_SHARE))
			_:
				var amount: int = BattleRules.damage(me.attack(), them.defence(), move.power, move.type, them.species.type)
				if guarding[1 - side]:
					amount = ceili(amount / 2.0)
				them.take(amount)
				event["amount"] = amount
				var multiplier: float = BattleRules.type_multiplier(move.type, them.species.type)
				event["word"] = "super" if multiplier > 1.0 else ("weak" if multiplier < 1.0 else "")
		events.append(event)
		if not them.is_up():
			events.append({"who": 1 - side, "kind": "down"})
			winner = side
			break
	return events


## Side `side` gave up (or left): the other wins.
func give_up(side: int) -> void:
	if not is_over():
		winner = 1 - side
