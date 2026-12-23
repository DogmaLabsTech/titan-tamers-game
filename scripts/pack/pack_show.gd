class_name PackShow
extends RefCounted
## How big each moment of the pack opening is, by rarity, in one place so the screen and the tests
## agree. Rarer is always bigger: the tests pin legendary > epic >
## rare > common for the build-up and each tier over the one below for the reveal.

## The build-up after the rip, set by the RAREST card inside. The glow colour is the only tell:
## no words give the card away before it turns.
class BuildUp:
	extends RefCounted
	## Seconds the pack charges before it bursts open.
	var seconds: float
	## How far the pack shakes, in pixels at the base size.
	var shake: float
	## Charge sound blips, spread from the start to the peak.
	var blips: int
	## Sparks thrown off when the pack bursts.
	var sparks: int
	## Light rays turn behind the pack.
	var rays: bool
	## The screen darkens around the pack.
	var dim: bool
	## A drum roll under the charge.
	var drumroll: bool

	func _init(s: float, sh: float, b: int, sp: int, r: bool, d: bool, dr: bool) -> void:
		seconds = s
		shake = sh
		blips = b
		sparks = sp
		rays = r
		dim = d
		drumroll = dr


## The moment one card is uncovered, set by how big the moment is (its tier).
class Reveal:
	extends RefCounted
	## Sparks flying out of the card.
	var sparks: int
	## Light rays turn behind the card.
	var rays: bool
	## The screen flashes white and the card shakes.
	var flash: bool
	## The sparks are many-coloured.
	var confetti: bool
	## Sounds, beyond the card sliding (files in assets/audio).
	var sounds: PackedStringArray
	## A banner over the card ("GOLD!"); empty for none.
	var banner: String

	func _init(sp: int, r: bool, f: bool, c: bool, snd: PackedStringArray, bn: String) -> void:
		sparks = sp
		rays = r
		flash = f
		confetti = c
		sounds = snd
		banner = bn


## One colour for each tier, 0 (a plain card) to 5 (the biggest moment): the glow that shows round a
## card while the one above it slides away, and its banner and sparks.
const TIER_COLORS: Array[Color] = [Color("cfe0ff"), Color("6fd3ff"), Color("7dffb8"), Color("c59bff"), Color("ff8fd8"), Color("ffce45")]
## The least tier an epic or legendary titan's card has, by rarity rank.
const RARITY_TIERS: Array[int] = [0, 1, 3, 5]

## The glow and frame colour of each rarity.
const COLORS: Dictionary[String, Color] = {
	"common": Color(0.92, 0.95, 1.0),
	"rare": Color(0.3, 0.68, 1.0),
	"epic": Color(0.72, 0.4, 1.0),
	"legendary": Color(1.0, 0.78, 0.15),
}
## The rarities' names.
const NAMES: Dictionary[String, String] = {
	"common": "Common",
	"rare": "Rare",
	"epic": "Epic",
	"legendary": "Legendary",
}
## The burst after the build-up (seconds): a flash and the pack blowing apart.
const BURST_SECONDS: float = 0.45

static func build_up(rarity: String) -> BuildUp:
	match rarity:
		"legendary":
			return BuildUp.new(2.0, 16.0, 3, 48, true, true, true)
		"epic":
			return BuildUp.new(1.5, 9.0, 2, 24, true, false, false)
		"rare":
			return BuildUp.new(1.0, 4.0, 1, 8, false, false, false)
	return BuildUp.new(0.6, 0.0, 1, 0, false, false, false)


## How big uncovering a card is, 0 to 5: the rarer of the card's version and its titan.
static func tier(version: String, rarity: String) -> int:
	return maxi(maxi(PackPrints.rank(version), 0), RARITY_TIERS[clampi(PackRules.rank(rarity), 0, 3)])


static func reveal(version: String, rarity: String) -> Reveal:
	var t: int = tier(version, rarity)
	var banner: String = ""
	if version != "normal":
		banner = "%s!" % PackPrints.NAMES.get(version, version)
	elif PackRules.rank(rarity) >= 2:
		banner = "%s titan!" % NAMES[rarity]
	var sounds: PackedStringArray = []
	if t >= 3:
		sounds.append("sting")
	elif t >= 1:
		sounds.append("super")
	if t >= 5:
		sounds.append("fanfare")
	return Reveal.new(t * 16, t >= 3, t >= 4, t == 4, sounds, banner)


## One number for how much show a build-up gives (the tests pin that rarer is bigger).
static func build_up_strength(b: BuildUp) -> float:
	return b.seconds * 10.0 + b.shake + b.blips * 3.0 + b.sparks * 0.5 + (20.0 if b.rays else 0.0) \
			+ (10.0 if b.dim else 0.0) + (10.0 if b.drumroll else 0.0)


## One number for how much show a reveal gives.
static func reveal_strength(r: Reveal) -> float:
	return r.sparks * 0.5 + (20.0 if r.rays else 0.0) + (10.0 if r.flash else 0.0) + r.sounds.size() * 3.0 \
			+ (5.0 if not r.banner.is_empty() else 0.0)
