class_name FightWarm
extends RefCounted
## Gets the first fight ready while the screen is still dark (Story Mode opening), so that it does not freeze the game
## while it reads its files and works out its ground: the files are read and held, and Hearthfield's wild stage, where
## a game's first fight is, is built once and thrown away (LandCache keeps its ground). Other places are not
## warmed: that would make every trip longer by more than it saves. Once while the game runs: coming back
## from the Titan-dex, the shop or the main menu opens Story Mode again, and is not made to wait for it a second time.

## What a fight reads that the world around it has not read already (one that is not there is passed over).
const FILES: Array[String] = [
	"res://assets/story/tamer/tamer.glb",
	"res://assets/battle/fx/fx_shapes.glb",
	"res://assets/battle/fx/fx_sheet.png",
	"res://assets/battle/fx/fx_noise.png",
	"res://assets/audio/game/fight.ogg",
]

## Set by tests that want fights warmed; otherwise a script run (tests, stills) warms nothing by itself.
static var in_scripts: bool = false
## Held so they are not read again.
static var _held: Dictionary[String, Resource] = {}
static var _warmed: bool = false


## False under a test or tool script that did not ask for it.
static func wanted() -> bool:
	return in_scripts or Engine.get_main_loop().get_script() == null


## False if it was done already.
static func warm() -> bool:
	if _warmed:
		return false
	_warmed = true
	for path: String in FILES:
		if not _held.has(path) and ResourceLoader.exists(path):
			_held[path] = load(path)
	var stage := Node3D.new()
	FightStage.add_to(stage, [BattleScreen.MINE_AT, BattleScreen.FOE_AT], BattleScreen.PAD_TOP, [], 40.0,
			FightPlaces.where(GamePlaces.HEARTHFIELD, true))
	stage.free()
	return true
