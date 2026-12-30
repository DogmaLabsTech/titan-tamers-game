class_name TitanBounce
extends RefCounted
## How a titan gives when it crouches, lands and grows: every body is a toy, and each toy has its own weight. A small soft
## one bounces like a ball; one of stone, metal or in armour hardly changes its shape and bends its knees instead.
## One amount (of) that everything asks for which squashes a titan (FightFx, TitanFigure, TitanMoves, GrowthScene, WildLife), and the
## curves it moves on. All of it only changes how a body looks: when a blow lands is FightFx's and TitanClips' alone.

## How much a body of each stage gives (1: as drawn), and a hard one.
const SOFT: Dictionary[int, float] = {1: 1.2, 2: 0.85, 3: 0.6}
const HARD: Dictionary[int, float] = {1: 0.5, 2: 0.3, 3: 0.2}
## Of stone, crystal, shell or metal, or in armour.
const HARD_ONES: Array[String] = ["pebblump", "boulderback", "rockcor", "rockceen", "rooktan", "grovecolossus", "emberclaw", "obsidraan",
	"voidgryph", "krakashell", "diamondhead", "diamondknite", "fossiblaze", "chugbug", "boilhorn", "frostfang", "hailjaw", "voltjaw"]
## Drops, blobs, puffs and clouds: nothing in them to hold them up.
const JELLY: float = 1.25
const JELLIES: Array[String] = ["driplet", "bubbo", "magmite", "sizzlet", "lilybob", "gustling", "zaplet"]
## Every body in between where nobody knows its kind.
const PLAIN: float = 0.85
## A crouch all the way down: how much flatter a body that gives 1 gets (a share of its height), and how far its knees fold (0 to 1).
const PRESS: float = 0.16
const KNEES: float = 0.75
## A belly or a tail may go this deep into the grass in a crouch (m).
const IN_GRASS: float = 0.02
## A landing: how long it takes (s) until it stands still, and how soon it is down (a share of that).
const LAND_TIME: float = 0.44
const DOWN_AT: float = 0.16
## How high a titan that gives 1 springs as it comes out of its ball or the grass (m, for one 1.75 m tall).
const SPRING: float = 0.24


## How much the titan `id` of `stage` gives.
static func of(id: String, stage: int = 0) -> float:
	if JELLIES.has(id):
		return JELLY
	return (HARD if HARD_ONES.has(id) else SOFT).get(stage, PLAIN)


## The size of a body pressed flat by `k` (a share of its height; below 0: stretched tall): what it loses in height it gains
## round its middle, so it never looks smaller.
static func size(k: float) -> Vector3:
	var tall: float = 1.0 - clampf(k, -0.5, 0.5)
	var wide: float = 1.0 / sqrt(tall)
	return Vector3(wide, tall, wide)


## A landing, `u` from 0 (it touches the ground) to 1 (it stands still): how far it is pressed down, 1 at its lowest, then a little
## too tall, and at rest. Down as fast as it came, then slowly up: from its lowest on there is no corner in it.
static func landing(u: float) -> float:
	if u <= 0.0 or u >= 1.0:
		return 0.0
	if u < DOWN_AT:
		return sin(u / DOWN_AT * PI * 0.5)
	var v: float = (u - DOWN_AT) / (1.0 - DOWN_AT)
	return cos(v * TAU * 0.95) * pow(1.0 - v * v, 3.0)


## Something that shoots up past its size and settles, `u` from 0 to 1: 0 at first, 1 at its tallest, below 0 as it sinks back, 0.
static func overshoot(u: float) -> float:
	if u <= 0.0 or u >= 1.0:
		return 0.0
	return sin(u * TAU * 1.5) * pow(1.0 - u, 1.6) * 1.35

