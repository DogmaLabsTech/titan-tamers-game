extends SceneTree
## Plays many whole fights with no screen, as different kinds of player, and prints how they went:
## for tuning the numbers in battle_rules.gd and the foes' choices in battle.gd. Nothing is saved.
##   godot --headless --path . --audio-driver Dummy --script tests/battle/fight_lab.gd -- [--runs 200] [--only gym] [--journey]
##
## The players: "still" only taps the first move and never dodges; "masher" mostly taps the first move
## and presses over and over at every attack; "learner" picks a good move most of the time, tries to dodge
## most attacks and is off by TIMING; "skilled" picks well, uses what the foe shows, tries to counter often
## and times it closely.
## Per row: how often they win, how much of the whole team's health it cost, rounds a fight, the share of our titan's health the hardest hit took,
## how often a healthy titan (over half) went down in one hit, close fights (won under 35% health),
## how often the player's best move was not simply their first one, and an estimate of the seconds.

const PLAYERS: Array[String] = ["still", "masher", "learner", "skilled"]
## Per chapter: the titans met there and their levels (BattleRules.WILD_POOL, PlaceMaps).
const PLACES: Array = [
	[["bubbo", "vinelet", "zaplet", "pebblump", "mossling"], 2, 4],
	[["bubbo", "driplet", "frostnip", "frostfang", "vinelet", "mossling"], 6, 9],
	[["magmite", "coalcub", "cinderpup", "magmaw", "blazehound"], 10, 13],
	[["gustling", "zaplet", "sparkit", "galeforce", "voltjaw"], 14, 17],
	[["pebblump", "frostfang", "galeforce", "magmaw", "thornbeast"], 18, 22],
]
## How often they try to counter, and to dodge or counter at all; and how far off their press is, usually (s).
const COUNTERS: Dictionary[String, float] = {"still": 0.0, "masher": 0.0, "learner": 0.15, "skilled": 0.5}
const TRIES: Dictionary[String, float] = {"still": 0.0, "masher": 1.0, "learner": 0.8, "skilled": 0.95}
const TIMING: Dictionary[String, float] = {"still": 0.0, "masher": 0.0, "learner": 0.12, "skilled": 0.05}

## [name, kind, our team [[species, level], ...], their team or gym id] ("rematch": that gym after the ending)
var matches: Array = [
	["first wild", "wild", [["cinderpup", 4]], [["bubbo", 3]]],
	["wild vinelet", "wild", [["cinderpup", 4]], [["vinelet", 3]]],
	["ch1 Juno", "trainer", [["cinderpup", 4], ["vinelet", 3]], [["pebblump", 5], ["zaplet", 4]]],
	["ch1 meadow", "trainer", [["blazehound", 5], ["vinelet", 3]], [["mossling", 4], ["vinelet", 4]]],
	["gym at once", "gym", [["cinderpup", 4], ["vinelet", 4], ["sparkit", 4]], "first"],
	["gym Hazel", "gym", [["blazehound", 5], ["vinelet", 4], ["sparkit", 4]], "first"],
	["ch2 wild", "wild", [["blazehound", 7], ["vinelet", 5]], [["frostfang", 8]]],
	["ch2 trainer", "trainer", [["blazehound", 8], ["vinelet", 6], ["sparkit", 7]], [["driplet", 8], ["mossling", 8], ["frostfang", 9]]],
	["gym Marlo", "gym", [["blazehound", 9], ["thornbeast", 8], ["sparkit", 8]], "tide"],
	["ch3 Hackeen", "trainer", [["blazehound", 12], ["thornbeast", 11], ["voltjaw", 11]], [["diamondhead", 12], ["cristallord", 12], ["hackeen", 14]]],
	["gym Bram", "gym", [["blazehound", 13], ["thornbeast", 12], ["splashfin", 12]], "ember"],
	["gym Wren", "gym", [["emberclaw", 18], ["thornbeast", 17], ["voltjaw", 17], ["splashfin", 16]], "gale"],
	["gym Sol", "gym", [["emberclaw", 22], ["grovecolossus", 21], ["voltjaw", 20], ["tsunamaw", 20]], "star"],
	["Darklord", "trainer", [["emberclaw", 26], ["grovecolossus", 24], ["voltjaw", 23], ["tsunamaw", 24]], [["hackeen", 26], ["cristallord", 27], ["drageen", 27], ["darklord", 30]]],
	["again Hazel", "rematch", [["emberclaw", 28], ["grovecolossus", 26], ["voltjaw", 25], ["tsunamaw", 26]], "first"],
	["again Bram", "rematch", [["emberclaw", 29], ["grovecolossus", 27], ["voltjaw", 26], ["tsunamaw", 27]], "ember"],
	["again Sol", "rematch", [["emberclaw", 31], ["grovecolossus", 29], ["voltjaw", 28], ["tsunamaw", 29]], "star"],
]
var rng := RandomNumberGenerator.new()
var titans: GameTitans


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	titans = GameTitans.of(root)
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var runs: int = int(args[args.find("--runs") + 1]) if args.has("--runs") else 200
	print("%-14s %-8s %5s %6s %6s %6s %7s %6s %6s %6s  %s" % ["match", "player", "win%", "worn%", "rounds", "secs", "hardest", "1-hit%", "close%", "varied", "foe's turns"])
	if args.has("--journey"):
		for who: String in PLAYERS:
			_journey(who, 20)
		quit()
		return
	var only: String = args[args.find("--only") + 1] if args.has("--only") else ""
	for m: Array in matches:
		if not only.is_empty() and not (m[0] as String).contains(only):
			continue
		for who: String in PLAYERS:
			_row(m, who, runs)
	quit()


func _team(entries: Array) -> Array[Fighter]:
	var out: Array[Fighter] = []
	for e: Array in entries:
		out.append(Fighter.make(titans, e[0], e[1]))
	return out


func _row(m: Array, who: String, runs: int) -> void:
	var sums: Dictionary = {"won": 0, "rounds": 0, "secs": 0.0, "hardest": 0.0, "one_hit": 0, "close": 0, "worn": 0.0, "varied": 0, "choices": 0}
	var turns: Dictionary = {}
	for i: int in runs:
		rng.seed = i + 1
		var p := Party.new()
		p.save = GameSave.new()
		p.titans = titans
		p.fighters = _team(m[2])
		var b: Battle
		match m[1]:
			"gym":
				b = Battle.start_gym(p, m[3], i + 1)
			"rematch":
				b = Battle.start(p, GameGyms.team_of(m[3], titans, true), true, i + 1, m[3])
			"trainer":
				b = Battle.start_trainer(p, _team(m[3]), (m[0] as String).get_slice(" ", (m[0] as String).get_slice_count(" ") - 1), 10, i + 1)
			_:
				b = Battle.start(p, _team(m[3]), false, i + 1)
		_play(b, who, sums, turns)
	var n: float = float(runs)
	var words: PackedStringArray = []
	var all: int = 0
	for k: String in turns:
		all += turns[k]
	for k: String in turns:
		words.append("%s %d%%" % [k, roundi(100.0 * turns[k] / maxf(1.0, all))])
	print("%-14s %-8s %5d %6d %6.1f %6.0f %6d%% %6d %6d %6d  %s" % [m[0], who, roundi(100.0 * sums["won"] / n), roundi(100.0 * sums["worn"] / n), sums["rounds"] / n, sums["secs"] / n,
			roundi(100.0 * sums["hardest"] / n), roundi(100.0 * sums["one_hit"] / n), roundi(100.0 * sums["close"] / n),
			roundi(100.0 * sums["varied"] / maxf(1.0, sums["choices"])), ", ".join(words)])


func _play(b: Battle, who: String, sums: Dictionary, turns: Dictionary) -> void:
	var secs: float = 6.4  # the entrance
	var hardest: float = 0.0
	var one_hit: bool = false
	var guard: int = 0
	while b.phase != Battle.Phase.OVER and guard < 400:
		guard += 1
		match b.phase:
			Battle.Phase.CHOOSE:
				sums["rounds"] += 1
				sums["choices"] += 1
				var mate: int = _swap(b, who)
				if mate >= 0:
					sums["varied"] += 1
					secs += 3.0
					b.swap(mate)
					continue
				var pick: int = _pick(b, who)
				if pick != 0:
					sums["varied"] += 1
				secs += 1.6 + (1.25 if b.moves()[pick].type != "" else 0.6)
				b.play(pick)
			Battle.Phase.ENEMY:
				secs += 1.0
				b.foe_turn()
				var did: String = "mends"
				if b.foe_plan != Battle.Plan.NONE:
					did = "gathers" if b.foe_plan == Battle.Plan.GATHER else "guards"
				elif b.phase == Battle.Phase.DODGE and b.incoming_big:
					secs += 2.2
				if b.phase == Battle.Phase.DODGE and not b.incoming_big:
					did = "typed" if b.incoming.type != "" else "plain"
					secs += 2.2
				turns[did] = int(turns.get(did, 0)) + 1
			Battle.Phase.DODGE:
				var before: float = b.mine().health_share()
				var us: Fighter = b.mine()
				_answer(b, who)
				secs += 1.1
				hardest = maxf(hardest, before - us.health_share())
				if before > 0.5 and not us.is_up():
					one_hit = true
			Battle.Phase.NEXT:
				secs += 1.2 + 1.4
				b.send_next()
			Battle.Phase.DIZZY:
				b.let_go()
	sums["secs"] += secs + 1.5
	sums["hardest"] += hardest
	var left: float = 0.0
	for f: Fighter in b.party.team():
		left += f.health_share() / b.party.team().size()
	sums["worn"] += 1.0 if b.outcome == "lost" else 1.0 - left
	if one_hit:
		sums["one_hit"] += 1
	if b.outcome == "won" or b.outcome == "badge":
		sums["won"] += 1
		if b.mine().health_share() < 0.35:
			sums["close"] += 1


## Plays the whole story's fights in order (the trainers of data/story, the five gyms) as `who`, with
## wild fights in between only when a fight was lost; prints, over `runs` tries, the lead's level at
## each gym, the losses and the wild fights that took.
func _journey(who: String, runs: int) -> void:
	var levels: Dictionary[String, float] = {}
	var losses: Dictionary[String, float] = {}
	var wilds: float = 0.0
	for run: int in runs:
		rng.seed = run + 1
		var p := Party.new()
		p.save = GameSave.new()
		p.titans = titans
		p.fighters = _team([["cinderpup", 4]])
		p.fighters[0].xp = 60
		for chapter: int in 5:
			var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/chapter%d.json" % (chapter + 1)))
			var gym: String = GameGyms.ORDER[chapter]
			var place: Array = PLACES[chapter]
			# Two caught here, as the story asks for a catch and players like to.
			for k: int in 2:
				p.fighters.append(Fighter.make(titans, place[0][rng.randi() % (place[0] as Array).size()], rng.randi_range(place[1], place[2])))
			p.fighters.sort_custom(func(a: Fighter, b: Fighter) -> bool: return a.level > b.level)
			var fights: Array = []
			var trainers: Variant = data.get("trainers", {})
			for id: Variant in (trainers.keys() if trainers is Dictionary else range((trainers as Array).size())):
				fights.append([str(id), trainers[id].get("team", []), trainers[id].get("name", "Lab")])
			fights.insert(maxi(0, fights.size() - 1), ["gym " + gym, gym])
			for f: Array in fights:
				var lost: int = 0
				while lost < 8:
					p.heal_all()
					var seed_value: int = rng.randi() % 100000
					var b: Battle = Battle.start_gym(p, f[1], seed_value) if f[1] is String else Battle.start_trainer(p, _team(f[1]), str(f[2]), 10, seed_value)
					if "ease_by" in b:
						b.set("ease_by", lost)
					if f[1] is String and lost == 0:
						levels[f[0]] = levels.get(f[0], 0.0) + p.fighters[0].level / float(runs)
					_play(b, who, {"won": 0, "rounds": 0, "secs": 0.0, "hardest": 0.0, "one_hit": 0, "close": 0, "worn": 0.0, "varied": 0, "choices": 0}, {})
					if b.outcome != "lost":
						break
					lost += 1
					losses[f[0]] = losses.get(f[0], 0.0) + 1.0 / runs
					for k: int in 2:
						p.heal_all()
						var w: Battle = Battle.start(p, [Fighter.make(titans, place[0][rng.randi() % (place[0] as Array).size()], rng.randi_range(place[1], place[2]))], false, rng.randi() % 100000)
						_play(w, who, {"won": 0, "rounds": 0, "secs": 0.0, "hardest": 0.0, "one_hit": 0, "close": 0, "worn": 0.0, "varied": 0, "choices": 0}, {})
						wilds += 1.0 / runs
	print("%-8s lead's level at each gym %s; losses %s; wild fights to catch up %.1f" % [who, levels, losses, wilds])


## The player's press at the attack that is coming (again for each round of a chain).
func _answer(b: Battle, who: String) -> void:
	if who == "masher":
		b.stumble()
		b.stumble()
	if who == "masher" or rng.randf() >= TRIES[who]:
		b.dodge(-1.0)
		return
	var gold: float = b.counter_window()
	var blue: float = b.dodge_window()
	# In a chain a dodge only gets out of it: they go on.
	var aim: float = gold * 0.5 if rng.randf() < COUNTERS[who] or b.chain > 0 else (gold + blue) * 0.5
	var at: float = rng.randfn(aim, TIMING[who])
	# After the ring has closed is too late; far too early is a stumble.
	if at > b.early_window():
		b.stumble()
	b.dodge(at if at >= 0.0 and at <= b.early_window() else -1.0)


## The titan a skilled player swaps in when a big move comes and the one in front has no answer (-1: none).
func _swap(b: Battle, who: String) -> int:
	if who != "skilled" or b.foe_plan != Battle.Plan.GATHER or b.has_super() or b.has_guard() or not b.can_swap():
		return -1
	var team: Array[Fighter] = b.party.team()
	for i: int in team.size():
		if i != b.mine_index and team[i].health_share() > 0.5 and b.matchup(team[i]) >= 0:
			return i
	return -1


## The move this player picks.
func _pick(b: Battle, who: String) -> int:
	if who == "still":
		return 0
	if who == "masher":
		var tapped: int = 0 if rng.randf() < 0.7 else rng.randi() % b.moves().size()
		# Mending at full health is no turn ("Healthy!"): the masher taps again.
		return 0 if b.moves()[tapped].kind == "heal" and b.mine().hurt <= 0 else tapped
	var list: Array[GameTitans.Move] = b.moves()
	if who == "learner" and rng.randf() < 0.3:
		return rng.randi() % list.size()
	# What the foe shows: a guard against a big move, a mend while it guards.
	if who == "skilled" or rng.randf() < 0.5:
		for i: int in list.size():
			if list[i].kind == "guard" and b.foe_plan == Battle.Plan.GATHER and not b.has_super() and not b.fired_up:
				return i
			if list[i].kind == "heal" and b.foe_plan == Battle.Plan.GUARD and not b.has_super() and not b.fired_up and b.mine().health_share() < 0.8:
				return i
	var best: int = 0
	var most: int = -1
	for i: int in list.size():
		var move: GameTitans.Move = list[i]
		if move.kind == "heal" and b.mine().health_share() < 0.4 and b.foe().health_share() > 0.3:
			return i
		if move.kind == "guard" or move.kind == "heal":
			continue
		var d: int = roundi(BattleRules.damage(b.mine().attack(), b.foe().defence(), move.power, move.type, b.foe().species.type) * (BattleRules.COMBO if b.combo_with(move) else 1.0))
		if d > most:
			most = d
			best = i
	return best
