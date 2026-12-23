class_name BattleRules
extends RefCounted
## The numbers and sums of fighting and catching. No state, so tests read them directly.
## Fights are turn-based with tap-to-dodge. Cards are never used (they are only for collecting).

const TEAM_SIZE: int = 6
const START_COINS: int = 50
const START_BALLS: int = 5
const WIN_COINS: int = 15
## Balls the healer hands a player with none left and too few coins to buy one.
const HEALER_GIFT: int = 3
const WIN_XP: int = 45
const GYM_XP: int = 20
const XP_PER_LEVEL: int = 100
const MAX_LEVEL: int = 50
## A wild titan can be caught at this share of its health or less.
const LOW_HEALTH: float = 0.35
const MEND_SHARE: float = 0.25

## The dodge ring closes over DODGE_TIME seconds. A press in the last DODGE_EARLY of them counts
## (an earlier one is "too early" and may be tried again): it is "Close!" and halves the hit; within
## DODGE_OK of the end it dodges, within DODGE_COUNTER it also hits back.
const DODGE_TIME: float = 1.5
const DODGE_EARLY: float = 0.7
const DODGE_OK: float = 0.5
const DODGE_COUNTER: float = 0.16

## How well a foe thinks: a wild titan plays, a trainer picks good moves, a leader or a villain plans.
enum Wits { WILD, TRAINER, LEADER }

## A foe may spend a turn gathering power (the player sees it) and hit this much harder the next one.
const BIG_HIT: float = 1.7
## A guard (ours, a foe's, a "Close!" dodge) lets this much of a hit through (ours nothing of a big hit).
const GUARDED: float = 0.5
## Ours is "fired up" after a counter, a blocked big hit or DODGES_TO_FIRE dodges in a row: its next
## attack hits this much harder.
const FIRED_UP: float = 1.5
const DODGES_TO_FIRE: int = 2
## An attack other than our titan's last one is a combo: it hits this much harder.
const COMBO: float = 1.25
## A tired wild titan (it can be caught) hits this softly.
const TIRED_HIT: float = 0.7
## A titan of ours with more than HANG_ON_ALWAYS of its health never goes down in one hit: it hangs on
## at 1. One with more than HANG_ON_FROM does so once a fight.
const HANG_ON_ALWAYS: float = 0.5
const HANG_ON_FROM: float = 0.35
## From this level on a foe also guards; younger ones only attack, mend and gather power.
const GUARD_FROM_LEVEL: int = 6
## By Wits: how often it takes its best attack, gathers power, and guards.
const BEST_ATTACK: Array[float] = [0.5, 0.7, 0.9]
const GATHERS: Array[float] = [0.2, 0.3, 0.38]
const GUARDS: Array[float] = [0.0, 0.18, 0.3]
## A hurt foe mends once at most, this often a turn, from this share of its health down.
const MENDS: float = 0.3
const MENDS_FROM: float = 0.5

## Fights stay a fair length: a titan that would go down in far fewer or far more plain hits than
## these is nudged toward them (evened). By Wits; ACE is a leader's or trainer's strongest, when it
## comes last of three or more. Levels, types and good play still decide.
const FOE_LASTS: Array[float] = [3.0, 3.0, 3.1]
const ACE_LASTS: float = 4.0
const WE_LAST: Array[float] = [6.0, 3.6, 2.4]
const ACE_WE_LAST: float = 2.2
## A leader's and a villain's hits grow with the story, as the player's team and skill do: from level
## LATER_FROM to LATER_TO ours last up to LATER times shorter; in a gym LATER_GYM at most, so its
## rematches (level 30 and up) stay fair.
const LATER_FROM: int = 18
const LATER_TO: int = 30
const LATER: float = 5.0
const LATER_GYM: float = 3.0
## How strongly (0 not at all, 1 fully) and at most how much a hit is softened or strengthened.
const EVEN_PULL: float = 0.65
const EVEN_LEAST: float = 0.5
const EVEN_MOST: float = 14.0
## The plain hit both are measured by.
const PLAIN_POWER: int = 6

## Losing to the same foe again makes it gentler: each loss (EASE_MOST at most) takes this off its
## hits and gives the dodge this many seconds more. Kept per save file while the game is open, never
## saved.
const EASE_MOST: int = 3
const EASE_HIT: float = 0.12
const EASE_DODGE: float = 0.06

## XP: a foe above the titan's own level teaches more, one below less (this much a level, inside
## XP_LEAST..XP_MOST); team titans that stayed out get BENCH_XP of it.
const XP_A_LEVEL: float = 0.08
const XP_LEAST: float = 0.5
const XP_MOST: float = 2.0
const BENCH_XP: float = 0.5

## The first fighter of a player who has none: species, level, xp.
const STARTER: Array = ["cinderpup", 4, 60]
## Titans met in the wild: none marked `from_drawing`, first and second stage.
const WILD_POOL: Array[String] = [
	"bubbo", "driplet", "vinelet", "zaplet", "magmite", "coalcub", "pebblump", "gustling", "frostnip",
	"mossling", "sparkit",
]
## The gyms' teams, badges and prizes are data: GameGyms (scripts/game/game_gyms.gd). Prices: GameItems.

## Attacking type -> the type it is strong against. Cosmic and typeless moves are neutral.
const BEATS: Dictionary[String, String] = {"storm": "water", "water": "fire", "fire": "nature", "nature": "storm"}
const CATCH_RARITY: Dictionary[String, float] = {"common": 1.0, "rare": 0.9, "epic": 0.75, "legendary": 0.6}


static func type_multiplier(move_type: String, defender_type: String) -> float:
	if move_type.is_empty():
		return 1.0
	if BEATS.get(move_type, "") == defender_type:
		return 1.5
	if BEATS.get(defender_type, "") == move_type:
		return 0.75
	return 1.0


## The type that is strong against `type` ("" when none is).
static func beats(type: String) -> String:
	for strong: String in BEATS:
		if BEATS[strong] == type:
			return strong
	return ""


static func stat_at(base: int, level: int) -> int:
	return roundi(base * (1.0 + 0.05 * (level - 1)))


static func damage(attack: int, defence: int, power: int, move_type: String, defender_type: String) -> int:
	var raw: float = attack * power / 10.0 * type_multiplier(move_type, defender_type) \
			* attack / float(maxi(1, attack + defence)) * 2.0
	return maxi(1, roundi(raw))


## `amount` nudged so that a titan with `health` takes nearer `lasts` hits like `plain` to go down.
static func evened(amount: int, health: int, plain: int, lasts: float) -> int:
	var hits: float = float(maxi(1, health)) / float(maxi(1, plain))
	return maxi(1, roundi(amount * clampf(pow(hits / lasts, EVEN_PULL), EVEN_LEAST, EVEN_MOST)))


## How many plain hits of a foe of `level` a titan of ours should last (`in_gym`: a gym's leader).
static func we_last(wits: Wits, ace: bool, level: int, in_gym: bool = false) -> float:
	var hits: float = ACE_WE_LAST if ace else WE_LAST[wits]
	if wits == Wits.LEADER:
		var later: float = lerpf(1.0, LATER, clampf(inverse_lerp(LATER_FROM, LATER_TO, level), 0.0, 1.0))
		hits /= minf(later, LATER_GYM) if in_gym else later
	return hits


## How titans of these types stand to each other: 1 when `ours` beats `theirs`, -1 when it is beaten
## by it, else 0.
static func matchup(ours: String, theirs: String) -> int:
	return int(type_multiplier(ours, theirs) > 1.0) - int(type_multiplier(theirs, ours) > 1.0)


## `amount` of XP for a titan of `level` from a foe of `foe_level`.
static func xp_for(amount: int, level: int, foe_level: int) -> int:
	return roundi(amount * clampf(1.0 + XP_A_LEVEL * (foe_level - level), XP_LEAST, XP_MOST))


## The catch game (CatchGame, the Heartbeat) leaves the titan `calm` (0..1). That sets the throw's
## grade (CALM_GRADE_LOW to CALM_GRADE_HIGH): fully calm is a perfect throw, a wild one still a
## fair try.
const CALM_GRADE_LOW: float = 0.35
const CALM_GRADE_HIGH: float = 0.95
## A ball's final chance always stays inside these: never impossible, never certain.
const CATCH_MIN_CHANCE: float = 0.1
const CATCH_MAX_CHANCE: float = 0.92


## The throw's grade for a calm (0..1).
static func calm_grade(calm: float) -> float:
	return lerpf(CALM_GRADE_LOW, CALM_GRADE_HIGH, clampf(calm, 0.0, 1.0))


## The word said over the titan for a calm: how the throw went.
static func calm_word(calm: float) -> String:
	if calm >= 0.9:
		return "Perfect!"
	if calm >= 0.6:
		return "Good!"
	if calm >= 0.3:
		return "OK"
	return "Wild..."


## The chance the ball holds after the catch game: the real sum (catch_chance) with the calm's grade,
## kept inside CATCH_MIN_CHANCE..CATCH_MAX_CHANCE.
static func calm_chance(calm: float, rarity: String, health_share: float, dizzy: bool, luck: float = 0.0) -> float:
	return clampf(catch_chance(calm_grade(calm), rarity, health_share, dizzy, luck), CATCH_MIN_CHANCE, CATCH_MAX_CHANCE)


## The chance a thrown ball holds: the grade's, less for rarer titans, more the more tired it is, and
## `luck` more (a Lucky Charm).
static func catch_chance(grade: float, rarity: String, health_share: float, dizzy: bool, luck: float = 0.0) -> float:
	var bonus: float = 0.2 if dizzy else (1.0 - clampf(health_share, 0.0, 1.0)) * 0.2
	return clampf(grade * float(CATCH_RARITY.get(rarity, 1.0)) + bonus + luck, 0.0, 1.0)
