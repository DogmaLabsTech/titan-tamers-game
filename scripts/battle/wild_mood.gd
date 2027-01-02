class_name WildMood
extends RefCounted
## A wanderer notices the tamer once on the way up to it. Its short walk uses WildLife's own
## ground, turn and steps. Only those born wandering have one of these, never a guardian.

enum Kind { BOLD, SHY, CURIOUS, SLEEPY }

## How near (m) it notices, how far it goes and where a curious one stops short of a fight.
const NOTICE: float = 4.4
const STARTLE: float = 5.0
const STEPS: float = 1.3
const STOP_SHORT: float = 1.8
const TROT: float = 1.8
const NIGHT_KINDS: Array[String] = ["nibula", "cristallord", "darklord"]

var kind: Kind
var species: GameTitans.Titan
var asleep: bool = false
var noticed: bool = false
var reacting: bool = false


## From their Titan-dex stories: Bubbo puffs up in fright, Pebblump hides as a rock,
## Fizzfawn is always curious and Sparkit naps on warm gadgets.
static func of(t: GameTitans.Titan) -> Kind:
	if t.id in ["bubbo", "pebblump", "gustling"]:
		return Kind.SHY
	if t.id in ["coalcub", "cinderpup", "sparkit", "magmaw", "gillagrin"] or NIGHT_KINDS.has(t.id):
		return Kind.SLEEPY
	if t.id in ["mossling", "magmite", "fizzfawn", "zaplet", "rockceen", "thornbeast", "chugbug"]:
		return Kind.CURIOUS
	if t.stage == 1 and t.type == "water":
		return Kind.CURIOUS
	return Kind.BOLD


func _init(t: GameTitans.Titan) -> void:
	species = t
	kind = of(t)


## The light here decides when it sleeps. Night dust changes its look alone.
func naps(day: DayCycle) -> bool:
	if day == null:
		return false
	var dark: bool = day.night() >= NightDust.FROM
	return not dark if NIGHT_KINDS.has(species.id) else dark


## Before it takes a step. A greeting ends when it reaches its spot.
func step(wild: WildLife, w: Dictionary, here: Vector2, day: DayCycle) -> void:
	if kind == Kind.SLEEPY:
		var nap: bool = naps(day)
		if nap != asleep:
			asleep = nap
			w["goal"] = here
			WildSleep.rest(w["node"], asleep)
		return
	var tamer: Tamer = wild.tamer
	if kind == Kind.BOLD or tamer == null:
		return
	var way: Vector2 = wild._feet() - here
	var gap: float = way.length()
	var shy: bool = kind == Kind.SHY
	if reacting:
		if here.distance_to(w["goal"]) < 0.05 or (not shy and gap <= STOP_SHORT):
			reacting = false
			w["goal"] = here
		return
	if tamer.indoors or tamer.held:
		return
	var reach: float = STARTLE if shy else NOTICE
	if not shy and species.type == "water" and day != null and day.weather != null and day.weather.kind == Weather.RAIN:
		reach += day.weather.falls
	if gap > reach + 2.0:
		noticed = false
	if noticed or gap > reach or gap <= STOP_SHORT:
		return
	if shy and not tamer.is_riding() and tamer.ground_speed() <= Tamer.RUN_FROM:
		return
	noticed = true
	var distance: float = STEPS if shy else minf(STEPS, gap - STOP_SHORT)
	var ahead: Vector2 = way.normalized() * (-distance if shy else distance)
	var home: Vector2 = w["home"]
	for share: float in [1.0, 0.5]:
		var to: Vector2 = here + ahead * share
		if to.distance_to(home) > WildLife.ROAM + STEPS or not wild.clear_way(here, to, w):
			continue
		(w["node"] as TitanFigure).walk(false)
		w["goal"] = to
		w["wait"] = 1.0
		reacting = true
		return
