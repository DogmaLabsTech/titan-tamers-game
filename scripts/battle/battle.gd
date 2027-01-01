class_name Battle
extends RefCounted
## One fight, turn by turn, with no screen and no clock: the view calls what the player did and reads
## `phase` and `news` to show it. Another kind of fight would be another engine and view beside this
## one; the party, the fighters and the rules stay.
##
## CHOOSE (the player picks) -> play() / swap() / use_item() / throw_ball() -> ENEMY (foe_turn()) ->
## DODGE (the foe's attack is coming: dodge(), again while a chain of counters goes on) -> CHOOSE. A wild titan at 0 health with a ball left
## is DIZZY (throw_ball() or let_go()). NEXT is between two of the leader's titans, or after ours
## fell (send_next()). OVER: `outcome` says how.
##
## What makes a turn a choice (the numbers are BattleRules'): the foe may gather power (`foe_plan` is
## GATHER: its next attack is a big hit) or guard (GUARD: our next attack is halved), and shows it a
## turn ahead. A SUPER hit or a fired-up one breaks either; our guard, or a titan swapped in (it comes
## in on guard), stops a big hit cold. A block, a counter or two dodges in a row leave ours `fired_up`:
## its next attack hits harder. A counter can be countered: the foe may answer ours, and then the phase
## stays DODGE for its strike back, faster each round (`chain`), until one side misses. Pressing over and
## over makes ours stumble, then trip (stumble()). An attack other than the last one is a combo (combo_with). It is meant
## for a child: every way to answer works, a titan of ours hangs on, a tired wild titan hits
## softly, and a foe lost to before is gentler (`ease_by`).

enum Phase { CHOOSE, ENEMY, DODGE, NEXT, DIZZY, THROWN, OVER }
## What the foe shows it is up to while the player chooses.
enum Plan { NONE, GATHER, GUARD }

## Each line as it is added to `news` (FightSound plays the hits, heals and dodges by it).
signal said(text: String, who: String)

var party: Party
var titans: GameTitans
var rng := RandomNumberGenerator.new()
var foes: Array[Fighter] = []
var foe_index: int = 0
var mine_index: int = 0
var gym: bool = false
## The gym's data (GameGyms: badge, prize, ...) in a gym fight, else {}.
var gym_data: Dictionary = {}
## A trainer's fight (start_trainer): their name, else "". Like a gym fight their titans come one
## after another and cannot be caught; beating the last pays `trainer_prize` coins.
var trainer_name: String = ""
var trainer_prize: int = 0
var trainer_again: bool = false
## What was falling when the wild titan appeared.
var shower: String = ""
## A Lucky Charm was used: the next throw gets this much more catch chance.
var luck: float = 0.0
var phase: Phase = Phase.CHOOSE
## "won", "caught", "badge", "lost" or "fled" once OVER.
var outcome: String = ""
## Lines to show since the view last took them: [text, "me" | "foe" | ""]; a "<titan> uses <move>!"
## line has a third entry, the side that used it ("me" or "foe"), as two titans can share a name.
var news: Array = []
## Level-ups and evolutions, for the end card.
var growth: Array[String] = []
## The same as they happened, for the screen's 3D scenes (GrowthScene), one per titan that grew:
## {"fighter", "from", "to" (species ids, the same when it only levelled), "from_level", "level"}.
## The view takes them (it empties the list); nothing here is saved.
var growth_events: Array[Dictionary] = []
var coins_won: int = 0
## A gym was beaten again: its badge was ours before this fight.
var had_badge: bool = false
var guarding: bool = false
## The attack the player is dodging, and whether it is the big hit the foe gathered power for.
var incoming: GameTitans.Move
var incoming_big: bool = false
## Counters in a row in this exchange, both sides' (0: the foe's own attack is coming; even: the foe's
## strike back is), and how many the last exchange had, for the view.
var chain: int = 0
var last_chain: int = 0
## Presses far too early at the attack that is coming (stumble()).
var stumbles: int = 0
## How readily the foe answers a counter, times its usual chance (0: never; for tests and tours).
var foe_answers: float = 1.0
## What the foe is up to: its next attack is a big one, or our next attack is halved.
var foe_plan: Plan = Plan.NONE
## Ours hits harder with its next attack.
var fired_up: bool = false
## The attack our titan used last (its move's id; "" none since it stepped in).
var last_attack: String = ""
## The player's timing setting, also used by the catch game.
var timing_scale: float = 1.0
## Times the player lost to this foe before (0..BattleRules.EASE_MOST): it is that much gentler.
var ease_by: int = 0:
	set(value):
		ease_by = clampi(value, 0, BattleRules.EASE_MOST)
var _used: Array[Fighter] = []
var _foe_mended: bool = false
var _dizzy_throw: bool = false
## The turns this foe has had, and how many more it waits before it plans again.
var _foe_turns: int = 0
var _plan_rest: int = 0
## Dodges in a row, and those of ours that have hung on this fight.
var _dodges: int = 0
var _hung_on: Array[Fighter] = []


## A fight against `their` titans. A gym fight (is_gym) gives the badge and prize of `gym_id`'s data
## (GameGyms); start_gym() also takes the leader's team from there.
static func start(of_party: Party, their: Array[Fighter], is_gym: bool, seed_value: int = -1, gym_id: String = GameGyms.FIRST) -> Battle:
	var b := Battle.new()
	b.party = of_party
	b.titans = of_party.titans
	b.foes = their
	b.gym = is_gym
	if is_gym:
		b.gym_data = GameGyms.of(gym_id)
	if seed_value < 0:
		b.rng.randomize()
	else:
		b.rng.seed = seed_value
	if not of_party.has_healthy():
		of_party.heal_all()
	var team: Array[Fighter] = of_party.team()
	for i: int in team.size():
		if team[i].is_up():
			b.mine_index = i
			break
	return b


## A trainer's fight: their `team`, one after another, no catching; the last one beaten pays `prize`.
static func start_trainer(of_party: Party, team: Array[Fighter], who: String, prize: int, seed_value: int = -1) -> Battle:
	var b: Battle = start(of_party, team, false, seed_value)
	b.gym = true
	b.trainer_name = who if not who.is_empty() else "Trainer"
	b.trainer_prize = maxi(0, prize)
	return b


## True in a trainer's fight (not a gym's).
func is_trainer() -> bool:
	return not trainer_name.is_empty()


## The gym fight of `gym_id` (GameGyms): its leader's team, badge and prize.
## Null, with an error, for a gym with no team (an unknown id).
static func start_gym(of_party: Party, gym_id: String, seed_value: int = -1) -> Battle:
	var team: Array[Fighter] = GameGyms.team_of(gym_id, of_party.titans)
	if team.is_empty():
		push_error("Battle: gym '%s' has no team" % gym_id)
		return null
	return start(of_party, team, true, seed_value, gym_id)


func mine() -> Fighter:
	return party.team()[mine_index]


func foe() -> Fighter:
	return foes[foe_index]


func moves() -> Array[GameTitans.Move]:
	return _moves_of(mine())


## The moves `f` knows (the view reads a move's kind and type by its name).
func moves_of(f: Fighter) -> Array[GameTitans.Move]:
	return _moves_of(f)


func _moves_of(f: Fighter) -> Array[GameTitans.Move]:
	var out: Array[GameTitans.Move] = []
	for move_id: String in f.species.moves:
		var move: GameTitans.Move = titans.get_move(move_id)
		if move != null:
			out.append(move)
	return out


## How well this foe thinks.
func wits() -> BattleRules.Wits:
	if not gym:
		return BattleRules.Wits.WILD
	if is_trainer() and not FightPlaces.is_villain(trainer_name):
		return BattleRules.Wits.TRAINER
	return BattleRules.Wits.LEADER


## The leader's or trainer's strongest, now in.
func foe_is_ace() -> bool:
	return _is_ace(foe_index)


## Foe `index` is the last of a team of three or more, and none of the others has a higher level or stage.
func _is_ace(index: int) -> bool:
	if not gym or foes.size() < 3 or index != foes.size() - 1:
		return false
	var last: Fighter = foes[index]
	return foes.all(func(f: Fighter) -> bool: return f.level <= last.level and f.species.stage <= last.species.stage)


## How team titan `f` stands to the foe by type: 1 it beats it, -1 it is beaten by it, else 0.
func matchup(f: Fighter) -> int:
	return BattleRules.matchup(f.species.type, foe().species.type)


## Whether one of our moves now is a SUPER hit on this foe.
func has_super() -> bool:
	return moves().any(func(m: GameTitans.Move) -> bool: return BattleRules.type_multiplier(m.type, foe().species.type) > 1.0)


## Whether `move` now would be a combo: an attack other than our titan's last one.
func combo_with(move: GameTitans.Move) -> bool:
	return move.kind != "guard" and move.kind != "heal" and not last_attack.is_empty() and last_attack != move.id


## Which of our moves would hurt this foe most now, by power, type and combo (-1: ours has no attack).
func best_attack() -> int:
	var list: Array[GameTitans.Move] = moves()
	var best: int = -1
	var most: float = 0.0
	for i: int in list.size():
		if list[i].kind == "guard" or list[i].kind == "heal":
			continue
		var worth: float = list[i].power * BattleRules.type_multiplier(list[i].type, foe().species.type)
		if combo_with(list[i]):
			worth *= BattleRules.COMBO
		if worth > most:
			most = worth
			best = i
	return best


## Whether ours knows a guard.
func has_guard() -> bool:
	return moves().any(func(m: GameTitans.Move) -> bool: return m.kind == "guard")


## Which round of a chain the ring now is (0: the foe's own attack).
func chain_round() -> int:
	return chain / 2


func ring_time() -> float:
	return BattleRules.ring_time(chain_round())


## The seconds before the ring closes in which a press counters (none once ours has stumbled), dodges, and
## counts at all.
func counter_window() -> float:
	return timing_scale * BattleRules.counter_window(chain_round()) if stumbles == 0 else 0.0


func dodge_window() -> float:
	return timing_scale * minf(BattleRules.DODGE_EARLY, BattleRules.dodge_window(chain_round()) + ease_by * BattleRules.EASE_DODGE)


func early_window() -> float:
	return maxf(dodge_window(), timing_scale * BattleRules.DODGE_EARLY * BattleRules.dodge_window(chain_round()) / BattleRules.DODGE_OK)


## Ours has pressed too often at this attack: it lies there, whatever is pressed now.
func tripped() -> bool:
	return stumbles >= BattleRules.STUMBLES_TO_TRIP


## A press far too early. True when that trips ours.
func stumble() -> bool:
	if phase != Phase.DODGE or tripped():
		return false
	stumbles += 1
	if tripped():
		_dodges = 0
		if fired_up:
			fired_up = false
			_say("%s's fire goes out!" % mine().title())
	return tripped()


func foe_is_low() -> bool:
	return foe().health_share() <= BattleRules.LOW_HEALTH


func can_throw() -> bool:
	if gym or party.balls <= 0:
		return false
	return phase == Phase.DIZZY or (phase == Phase.CHOOSE and foe_is_low())


func can_swap() -> bool:
	return phase == Phase.CHOOSE and _healthy_count() > 1


## Why `item` cannot be used on team titan `index` now ("" when it can). The charm needs no titan.
func item_problem(item: String, index: int = -1) -> String:
	if phase != Phase.CHOOSE:
		return "Not now."
	if party.item_count(item) <= 0:
		return "You have none."
	var team: Array[Fighter] = party.team()
	var target: Fighter = team[index] if index >= 0 and index < team.size() else null
	match GameItems.effect(item):
		"heal":
			if target == null:
				return "Pick a titan."
			if not target.is_up():
				return "Worn out: it needs a Wake-Up Berry."
			if target.hurt <= 0:
				return "Already healthy."
		"wake":
			if target == null:
				return "Pick a titan."
			if target.is_up():
				return "Only for a worn-out titan."
		"luck":
			if gym:
				return "No catching here." if is_trainer() else "No catching in a gym."
			if luck > 0.0:
				return "A charm is already helping."
			if party.balls <= 0:
				return "You have no Tamer Balls."
		_:
			return "Not for the bag."
	return ""


## Uses an item from the bag on team titan `index` (the charm: on the next throw). Takes the turn.
## False (and nothing changes, nothing is used up) when item_problem() says why not.
func use_item(item: String, index: int = -1) -> bool:
	if not item_problem(item, index).is_empty():
		return false
	party.take_item(item)
	guarding = false
	_say("You use a %s!" % GameItems.title(item))
	match GameItems.effect(item):
		"heal":
			var target: Fighter = party.team()[index]
			var got: int = target.heal(ceili(target.max_hp() * GameItems.amount(item)))
			_say("%s +%d" % [target.title(), got])
		"wake":
			var target: Fighter = party.team()[index]
			target.hurt = target.max_hp() - ceili(target.max_hp() * GameItems.amount(item))
			_say("%s is up again!" % target.title())
		"luck":
			luck = GameItems.amount(item)
			_say("Your next throw will catch better.")
	phase = Phase.ENEMY
	return true


func _healthy_count() -> int:
	return party.team().filter(func(f: Fighter) -> bool: return f.is_up()).size()


func _say(text: String, who: String = "") -> void:
	news.append([text, who])
	said.emit(text, who)


func _say_move(by: String, move: GameTitans.Move) -> void:
	var text: String = "%s uses %s!" % [(mine() if by == "me" else foe()).title(), move.name]
	news.append([text, "", by])
	said.emit(text, "")


## The player's move number `index` (into moves()).
func play(index: int) -> void:
	var list: Array[GameTitans.Move] = moves()
	if phase != Phase.CHOOSE or index < 0 or index >= list.size():
		return
	var move: GameTitans.Move = list[index]
	if move.kind == "heal" and mine().hurt <= 0:
		# Nothing to mend: the turn is not lost on it.
		_say("Healthy!", "me")
		return
	_mark_used(mine())
	guarding = false
	_say_move("me", move)
	phase = Phase.ENEMY
	match move.kind:
		"guard":
			guarding = true
		"heal":
			var got: int = mine().heal(roundi(mine().max_hp() * BattleRules.MEND_SHARE))
			_say("+%d" % got, "me")
		_:
			_attack_foe(move)


## Our attack lands on the foe: harder when ours is fired up, halved by a foe's guard, which a SUPER
## or fired-up hit breaks (as it does the power a foe is gathering).
func _attack_foe(move: GameTitans.Move) -> void:
	var target: Fighter = foe()
	var breaks: bool = fired_up or BattleRules.type_multiplier(move.type, target.species.type) > 1.0
	var plan: Plan = foe_plan
	var by: float = BattleRules.FIRED_UP if fired_up else 1.0
	if plan == Plan.GUARD and not breaks:
		by *= BattleRules.GUARDED
	fired_up = false
	var combo: bool = combo_with(move)
	if combo:
		by *= BattleRules.COMBO
		_say("Combo! %s hits harder!" % mine().title())
	last_attack = move.id
	_hit_foe(mine().attack(), move.power, move.type, by)
	if phase != Phase.ENEMY or plan == Plan.NONE:
		return
	if breaks:
		foe_plan = Plan.NONE
		_plan_rest = 2
		_say(("%s breaks its guard!" if plan == Plan.GUARD else "%s stops its big move!") % mine().title())


func _hit_foe(attack: int, power: int, move_type: String, by: float = 1.0) -> void:
	var target: Fighter = foe()
	var plain: int = BattleRules.damage(attack, target.defence(), BattleRules.PLAIN_POWER, "", target.species.type)
	var amount: int = BattleRules.damage(attack, target.defence(), power, move_type, target.species.type)
	var lasts: float = BattleRules.ACE_LASTS if foe_is_ace() else BattleRules.FOE_LASTS[wits()]
	amount = maxi(1, roundi(BattleRules.evened(amount, target.max_hp(), plain, lasts) * by))
	target.take(amount)
	_say("-%d%s" % [amount, _word(move_type, target.species.type)], "foe")
	if not target.is_up():
		_foe_down()


## The foe's hit with `move` on ours, before a guard or a dodge.
func _foe_hit(move: GameTitans.Move, big: bool) -> int:
	var us: Fighter = mine()
	var them: Fighter = foe()
	var plain: int = BattleRules.damage(them.attack(), us.defence(), BattleRules.PLAIN_POWER, "", us.species.type)
	var amount: int = BattleRules.damage(them.attack(), us.defence(), move.power, move.type, us.species.type)
	var lasts: float = BattleRules.we_last(wits(), foe_is_ace(), them.level, gym and not is_trainer())
	var by: float = 1.0 - ease_by * BattleRules.EASE_HIT
	if big:
		by *= BattleRules.BIG_HIT
	if not gym and foe_is_low():
		by *= BattleRules.TIRED_HIT
	return maxi(1, roundi(BattleRules.evened(amount, us.max_hp(), plain, lasts) * by))


func _word(move_type: String, defender_type: String) -> String:
	var multiplier: float = BattleRules.type_multiplier(move_type, defender_type)
	if multiplier > 1.0:
		return " Super!"
	return " Weak..." if multiplier < 1.0 else ""


func _mark_used(f: Fighter) -> void:
	if not _used.has(f):
		_used.append(f)


func _foe_down() -> void:
	foe_plan = Plan.NONE
	if gym:
		_award(BattleRules.GYM_XP)
		if foe_index < foes.size() - 1:
			phase = Phase.NEXT
			_say("%s sends %s!" % [trainer_name if is_trainer() else "The leader", "their strongest" if _is_ace(foe_index + 1) else "the next one"])
			return
		if is_trainer():
			_win()
			return
		_finish("badge")
		return
	if party.balls > 0:
		phase = Phase.DIZZY
		_say("%s is dizzy! One last throw?" % foe().title())
		return
	_win()


## The foe's turn, after ours. An attack leaves the fight in DODGE until dodge() is called; mending,
## gathering power and guarding hand the turn straight back (and our guard is over).
func foe_turn() -> void:
	if phase != Phase.ENEMY:
		return
	_foe_acts()
	if phase == Phase.CHOOSE:
		guarding = false


func _foe_acts() -> void:
	_foe_turns += 1
	_plan_rest -= 1
	var gathered: bool = foe_plan == Plan.GATHER
	foe_plan = Plan.NONE
	incoming_big = false
	var attacks: Array[GameTitans.Move] = []
	var mend: GameTitans.Move = null
	var guard: GameTitans.Move = null
	for move: GameTitans.Move in _moves_of(foe()):
		match move.kind:
			"heal":
				mend = move
			"guard":
				guard = move
			_:
				attacks.append(move)
	phase = Phase.CHOOSE
	if gathered and not attacks.is_empty():
		incoming_big = true
		_attack_us(_best_of(attacks))
		return
	if mend != null and _will_mend():
		_foe_mended = true
		_say_move("foe", mend)
		_say("+%d" % foe().heal(roundi(foe().max_hp() * BattleRules.MEND_SHARE)), "foe")
		return
	if attacks.is_empty():
		return
	match _next_plan(guard != null):
		Plan.GUARD:
			foe_plan = Plan.GUARD
			_plan_rest = 3
			_say_move("foe", guard)
			return
		Plan.GATHER:
			foe_plan = Plan.GATHER
			_plan_rest = 3
			_say("%s powers up!" % foe().title())
			return
	_attack_us(_pick_attack(attacks))


func _attack_us(move: GameTitans.Move) -> void:
	incoming = move
	chain = 0
	stumbles = 0
	_say_move("foe", move)
	phase = Phase.DODGE


## A foe mends once, never on its first turn. A wild one only before it is tired: a titan the player
## wore down to catch stays catchable.
func _will_mend() -> bool:
	if _foe_turns <= 1 or _foe_mended or foe().health_share() > BattleRules.MENDS_FROM or (not gym and foe_is_low()):
		return false
	return rng.randf() < BattleRules.MENDS


## What the foe sets up instead of attacking (NONE: it attacks). Never on its first turn, never twice
## running, and nothing big at a titan of ours that is nearly worn out.
func _next_plan(can_guard: bool) -> Plan:
	if _foe_turns <= 1 or _plan_rest > 0:
		return Plan.NONE
	var clever: int = wits()
	if can_guard and foe().level >= BattleRules.GUARD_FROM_LEVEL:
		var often: float = BattleRules.GUARDS[clever]
		if clever == BattleRules.Wits.LEADER:
			# A leader does not hide behind a guard our next hit would break.
			often = 0.05 if has_super() or fired_up else often
		if rng.randf() < often:
			return Plan.GUARD
	var go_easy: bool = mine().health_share() < BattleRules.LOW_HEALTH or (not gym and foe_is_low())
	if not go_easy and rng.randf() < BattleRules.GATHERS[clever]:
		return Plan.GATHER
	return Plan.NONE


## The foe's attack: its best one as often as its wits say, else any. Only a leader keeps pressing a
## titan of ours that is nearly worn out; the others go easy on it.
func _pick_attack(attacks: Array[GameTitans.Move]) -> GameTitans.Move:
	var best: GameTitans.Move = _best_of(attacks)
	if mine().health_share() < BattleRules.LOW_HEALTH and wits() != BattleRules.Wits.LEADER:
		var softest: GameTitans.Move = best
		for move: GameTitans.Move in attacks:
			if _foe_hit(move, false) < _foe_hit(softest, false):
				softest = move
		return softest
	return best if rng.randf() < BattleRules.BEST_ATTACK[wits()] else attacks[rng.randi() % attacks.size()]


func _best_of(attacks: Array[GameTitans.Move]) -> GameTitans.Move:
	var best: GameTitans.Move = attacks[0]
	for move: GameTitans.Move in attacks:
		if _foe_hit(move, false) > _foe_hit(best, false):
			best = move
	return best


## The foe's attack lands. `before_end` is how many seconds before the ring closed the player
## pressed; a negative number when they did not (in time). A big hit on our guard needs no press: it
## stops there. A counter the foe answers leaves the phase at DODGE: its strike back is on its way.
func dodge(before_end: float) -> void:
	if phase != Phase.DODGE:
		return
	var blocked: bool = will_block()
	var pressed: bool = before_end >= 0.0 and not tripped()
	var counters: bool = not blocked and pressed and before_end <= counter_window()
	if counters:
		party.album.earn("counter")
	if counters and _foe_answers():
		return
	phase = Phase.CHOOSE
	if blocked:
		_dodges = 0
	elif counters:
		_dodges += 1
		_counter_lands()
	elif pressed and before_end <= dodge_window():
		_dodges += 1
		_say("Dodged!", "me")
	else:
		_dodges = 0
		_take_hit(guarding, pressed and before_end <= early_window())
	last_chain = chain
	chain = 0
	stumbles = 0
	guarding = false
	incoming_big = false
	if phase != Phase.CHOOSE:
		return
	if blocked:
		_fire_up("Blocked!")
	elif fired_up:
		return
	elif counters:
		_fire_up("Perfect!")
	elif _dodges >= BattleRules.DODGES_TO_FIRE:
		_fire_up()


## The big hit on its way now meets our guard.
func will_block() -> bool:
	return phase == Phase.DODGE and guarding and incoming_big


## `why` comes before it ("Blocked!"). Two dodges need no word more: each has had its big DODGE!
func _fire_up(why: String = "") -> void:
	fired_up = true
	_dodges = 0
	_say(("%s %s is fired up!" % [why, mine().title()]).strip_edges())


## Ours counters. Whether the foe answers with a counter of its own, which is then on its way.
func _foe_answers() -> bool:
	_say("COUNTER!", "me")
	var tired: bool = not gym and foe_is_low()
	var chance: float = BattleRules.answer_chance(wits(), chain_round(), tired) * foe_answers
	chain += 1
	if rng.randf() >= chance:
		return false
	chain += 1
	_say("COUNTER!", "foe")
	# Its strike back is quick: a guard and the power it had gathered went into the first one.
	stumbles = 0
	guarding = false
	incoming_big = false
	return true


## Our counter hits, harder the longer the chain.
func _counter_lands() -> void:
	var target: Fighter = foe()
	var plain: int = BattleRules.damage(mine().attack(), target.defence(), BattleRules.PLAIN_POWER, "", target.species.type)
	var share: float = BattleRules.counter_share(chain)
	var amount: int = maxi(1, roundi(BattleRules.evened(plain, target.max_hp(), plain, BattleRules.FOE_LASTS[wits()]) * share))
	target.take(amount)
	_say("-%d" % amount, "foe")
	if not target.is_up():
		_foe_down()


## The hit goes through: halved behind a guard, halved when the dodge was nearly in time (`close`).
func _take_hit(behind_guard: bool, close: bool) -> void:
	var us: Fighter = mine()
	var amount: int = _foe_hit(incoming, incoming_big)
	if chain > 0:
		amount = ceili(amount * BattleRules.chain_hit_share(chain))
	if tripped():
		amount = ceili(amount * BattleRules.TRIP_HIT)
	if behind_guard:
		amount = ceili(amount * BattleRules.GUARDED)
	if close:
		amount = ceili(amount * BattleRules.GUARDED)
	var share: float = us.health_share()
	var hangs_on: bool = amount >= us.hp() and (share > BattleRules.HANG_ON_ALWAYS or (share > BattleRules.HANG_ON_FROM and not _hung_on.has(us)))
	if hangs_on:
		_hung_on.append(us)
		amount = maxi(1, us.hp() - 1)
	us.take(amount)
	_say("-%d%s%s" % [amount, " Close!" if close else "", _word(incoming.type, us.species.type)], "me")
	if hangs_on:
		_say("%s hangs on!" % us.title())
	if not us.is_up():
		_mine_down()


func _mine_down() -> void:
	_say("%s is worn out!" % mine().title())
	if party.has_healthy():
		phase = Phase.NEXT
		return
	_finish("lost")


## After NEXT: the next of ours (when ours fell) or of the leader's steps in.
func send_next() -> void:
	if phase != Phase.NEXT:
		return
	if not foe().is_up():
		foe_index += 1
		_foe_mended = false
		foe_plan = Plan.NONE
		_foe_turns = 0
		_plan_rest = 0
		_say("Go, %s!" % foe().title())
	if not mine().is_up():
		var team: Array[Fighter] = party.team()
		for i: int in team.size():
			if team[i].is_up():
				mine_index = i
				break
		_step_in()
		_say("Go, %s!" % mine().title())
	phase = Phase.CHOOSE


## Another of ours is in: what the last one built up went with it.
func _step_in() -> void:
	fired_up = false
	last_attack = ""
	_dodges = 0


## Another of ours goes in, on guard: the foe's next hit on it is halved, so a swap is never a gift.
func swap(index: int) -> void:
	var team: Array[Fighter] = party.team()
	if not can_swap() or index < 0 or index >= team.size() or index == mine_index or not team[index].is_up():
		return
	mine_index = index
	guarding = true
	_step_in()
	_say("Go, %s!" % mine().title())
	_say("%s jumps in on guard!" % mine().title())
	phase = Phase.ENEMY


## Takes a ball from the bag and throws it: the view then runs the catch game and calls land_calm().
func throw_ball() -> bool:
	if not can_throw():
		return false
	_dizzy_throw = phase == Phase.DIZZY
	party.balls -= 1
	phase = Phase.THROWN
	return true


## The chance the thrown ball holds if the catch game left the titan `calm` (0..1).
func chance_for(calm: float) -> float:
	var target: Fighter = foe()
	return BattleRules.calm_chance(calm, target.species.rarity, target.health_share(), _dizzy_throw, luck)


## The catch game (CatchGame) ended with the titan `calm` (0..1). True when the titan is caught.
func land_calm(calm: float) -> bool:
	if phase != Phase.THROWN:
		return false
	_say(BattleRules.calm_word(calm), "foe")
	var target: Fighter = foe()
	var chance: float = chance_for(calm)
	if luck > 0.0:
		# Only said when the charm made a difference: a catch already as sure as it gets needs no help.
		if BattleRules.calm_chance(calm, target.species.rarity, target.health_share(), _dizzy_throw) < BattleRules.CATCH_MAX_CHANCE:
			_say("The Lucky Charm helps!", "")
		luck = 0.0
	if rng.randf() < chance:
		# It joins rested enough to be of use, not on its last breath.
		target.hurt = mini(target.hurt, target.max_hp() - ceili(target.max_hp() * BattleRules.LOW_HEALTH))
		_award(BattleRules.WIN_XP)
		party.fighters.append(target)
		_finish("caught")
		return true
	_say("Oh! %s broke free!" % target.title())
	if _dizzy_throw:
		_win()
	else:
		phase = Phase.CHOOSE
	return false


func let_go() -> void:
	if phase == Phase.DIZZY:
		_win()


func run_away() -> void:
	if phase != Phase.OVER:
		_finish("fled")


func _win() -> void:
	if not is_trainer():
		_award(BattleRules.WIN_XP)
	coins_won = trainer_prize if is_trainer() else BattleRules.WIN_COINS
	party.coins += coins_won
	_finish("won")


## XP for beating (or catching) the foe: all of it for those that fought, BENCH_XP of it for the team's
## others. One that stayed out gets a 3D scene only when it evolves; its levels are one line.
func _award(amount: int) -> void:
	var grew: PackedStringArray = []
	for f: Fighter in party.team():
		if not f.is_up():
			continue
		var fought: bool = _used.has(f) or f == mine()
		var from: String = f.id
		var from_level: int = f.level
		var xp: int = BattleRules.xp_for(amount, f.level, foe().level)
		var said: Array[String] = f.gain_xp(titans, xp if fought else roundi(xp * BattleRules.BENCH_XP))
		if f.level == from_level:
			continue
		if fought or f.id != from:
			growth.append_array(said)
			growth_events.append({"fighter": f, "from": from, "to": f.id, "from_level": from_level, "level": f.level})
		else:
			grew.append(f.title())
	if not grew.is_empty():
		growth.append("%s grew too!" % " and ".join(grew))


func _finish(how: String) -> void:
	outcome = how
	phase = Phase.OVER
	if how in ["won", "badge"]:
		party.album.counts["wins"] += 1
		if trainer_again:
			party.album.counts["rematches"] += 1
	elif how == "caught":
		party.album.counts["catches"] += 1
		if shower in [Weather.RAIN, Weather.SNOW]:
			party.album.earn(shower)
	if not gym and foe().species.dark:
		party.album.earn("night")
		if how == "caught":
			party.album.earn("night_catch")
	if how == "badge":
		# The big prize comes with the badge; a rematch pays a little.
		var badge: String = str(gym_data.get("badge", ""))
		had_badge = party.badges.has(badge)
		if had_badge:
			party.album.counts["rematches"] += 1
		var first: bool = not badge.is_empty() and not had_badge
		coins_won = int(gym_data.get("prize", BattleRules.REMATCH_COINS)) if first else BattleRules.REMATCH_COINS
		party.coins += coins_won
		if first:
			party.badges.append(badge)
	elif how == "lost":
		party.heal_all()
