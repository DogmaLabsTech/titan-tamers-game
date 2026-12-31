class_name ClothesList
extends RefCounted
## What the clothing shop sells, by shelf. A hat comes in several colours (HAT_COLOURS): bought once, all of them are the
## player's, and the one worn is written `<hat>--<colour>`. The other wares are colours for the hero's own clothes
## (HeroClothes dyes them): the shirt and the backpack have two, the others one. A hoodie or a jacket is a thing of its own, over
## the shirt: its ware says which top it is (TopFit). His own clothes are free and always there.

## The shelves, in the order of the shop's tabs.
const SLOTS: Array[String] = ["hat", "top", "shirt", "trousers", "shoes", "pack"]
const TITLES: Dictionary[String, String] = {"hat": "Hats", "top": "Hoodies and jackets", "shirt": "Shirts", "trousers": "Trousers", "shoes": "Shoes", "pack": "Backpacks"}
## The first card on each shelf: what he wears without anything bought.
const OWN: Dictionary[String, String] = {"hat": "No hat", "top": "Just my shirt", "shirt": "My own", "trousers": "My own", "shoes": "My own", "pack": "My own"}
## Which of HeroClothes.PARTS a shelf's colours dye, in their order.
const DYES: Dictionary[String, Array] = {"shirt": ["shirt", "stripes"], "trousers": ["trousers"], "shoes": ["shoes"], "pack": ["bag", "straps"]}

## id -> [shelf, name, coins, colours (a top: which)]. Ids are written in saves: never change one, never use one again for something else.
const WARES: Dictionary[String, Array] = {
	"trail-cap": ["hat", "Trail Cap", 150, []],
	"snow-beanie": ["hat", "Snow Beanie", 150, []],
	"pond-bucket": ["hat", "Pond Hat", 180, []],
	"sun-straw": ["hat", "Sun Hat", 200, []],
	"ranger-felt": ["hat", "Ranger Hat", 220, []],
	"sky-goggles": ["hat", "Sky Goggles", 250, []],
	"starfall-hat": ["hat", "Starfall Hat", 800, []],
	"cinderpup-hood": ["hat", "Cinderpup", 1500, []],
	"hoodie-mustard": ["top", "Honey Hoodie", 250, ["trail-hoodie"]],
	"hoodie-teal": ["top", "Teal Hoodie", 250, ["trail-hoodie--teal"]],
	"hoodie-berry": ["top", "Berry Hoodie", 250, ["trail-hoodie--berry"]],
	"jacket-blue": ["top", "Blue Jacket", 300, ["star-jacket"]],
	"jacket-forest": ["top", "Forest Jacket", 300, ["star-jacket--forest"]],
	"jacket-plum": ["top", "Plum Jacket", 300, ["star-jacket--plum"]],
	"shirt-sea": ["shirt", "Sea Stripes", 100, ["2a9d96", "f1e6cb"]],
	"shirt-honey": ["shirt", "Honey Stripes", 100, ["f0ae2c", "33406e"]],
	"shirt-leaf": ["shirt", "Leaf Stripes", 100, ["4f9c4a", "e9e2b4"]],
	"shirt-berry": ["shirt", "Berry Stripes", 100, ["cf4a86", "5a2a58"]],
	"shirt-sky": ["shirt", "Sky Stripes", 100, ["4b9be0", "f3f5f2"]],
	"shirt-night": ["shirt", "Night Stripes", 120, ["6f59cc", "23264a"]],
	"trousers-sand": ["trousers", "Sand", 80, ["c4a06a"]],
	"trousers-moss": ["trousers", "Moss", 80, ["5d7f45"]],
	"trousers-rust": ["trousers", "Rust", 80, ["b2562f"]],
	"trousers-slate": ["trousers", "Slate", 80, ["6d7b8c"]],
	"trousers-plum": ["trousers", "Plum", 80, ["74467f"]],
	"shoes-red": ["shoes", "Cherry", 60, ["cc3b34"]],
	"shoes-sun": ["shoes", "Sunny", 60, ["eeb032"]],
	"shoes-sky": ["shoes", "Sky", 60, ["3f8fd6"]],
	"shoes-mint": ["shoes", "Mint", 60, ["3fae8c"]],
	"shoes-violet": ["shoes", "Violet", 60, ["7d5cc6"]],
	"pack-sky": ["pack", "Sky Pack", 120, ["3f86c9", "4a352a"]],
	"pack-moss": ["pack", "Moss Pack", 120, ["66903f", "6d4526"]],
	"pack-coral": ["pack", "Coral Pack", 120, ["e8694f", "5b3040"]],
	"pack-plum": ["pack", "Plum Pack", 120, ["8053a8", "3c2b52"]],
	"pack-snow": ["pack", "Snow Pack", 120, ["e6e2d6", "a8623a"]],
}

## Every colour a hat comes in, its first one first, with the dot that stands for it in the shop (sun hats: their ribbon's).
const HAT_COLOURS: Dictionary[String, Dictionary] = {
	"trail-cap": {"trail-cap": "f2b53c", "trail-cap--berry": "ea8fc6", "trail-cap--dusk": "6f83dd", "trail-cap--forest": "2f8f5b"},
	"snow-beanie": {"snow-beanie": "2f7fd0", "snow-beanie--cranberry": "cf3350", "snow-beanie--honey": "f0a02c", "snow-beanie--pine": "15805f"},
	"pond-bucket": {"pond-bucket": "67a24a", "pond-bucket--lake": "4a9be0", "pond-bucket--rose": "ee8fbd", "pond-bucket--sunny": "f3bd3e"},
	"sun-straw": {"sun-straw": "3fb0dc", "sun-straw--meadow": "3fa869", "sun-straw--lavender": "a58be0", "sun-straw--toasted": "c98a4a"},
	"ranger-felt": {"ranger-felt": "9b9452", "ranger-felt--chestnut": "c4753f", "ranger-felt--plum": "9a5a92", "ranger-felt--slate": "7ea3cf"},
	"sky-goggles": {"sky-goggles": "5a3328", "sky-goggles--tan": "c98a4c", "sky-goggles--forest": "2f6b4e", "sky-goggles--navy": "1f5fa8"},
	"starfall-hat": {"starfall-hat": "7b45c9", "starfall-hat--ember": "e2552a", "starfall-hat--moss": "56a552", "starfall-hat--rose": "ee86c4"},
	"cinderpup-hood": {"cinderpup-hood": "f28a24", "cinderpup-hood--ash": "85839a", "cinderpup-hood--berry": "df6fc0", "cinderpup-hood--blue-flame": "3fa0ec"},
}


static func has(id: String) -> bool:
	return WARES.has(base(id))


## The ware an id with a colour belongs to.
static func base(id: String) -> String:
	return id.get_slice(HatFit.COLOUR, 0)


static func slot(id: String) -> String:
	return WARES[base(id)][0]


static func title(id: String) -> String:
	return WARES[base(id)][1]


static func price(id: String) -> int:
	return WARES[base(id)][2]


## Which top (TopFit's id) the ware `id` is, "" when it is none.
static func top(id: String) -> String:
	return str(WARES[id][3][0]) if WARES.has(id) and WARES[id][0] == "top" else ""


static func on_shelf(of_slot: String) -> Array[String]:
	var out: Array[String] = []
	for id: String in WARES:
		if WARES[id][0] == of_slot:
			out.append(id)
	return out


## A hat's ids in all its colours, the first one first; any other ware is only itself.
static func colours(id: String) -> Array[String]:
	var out: Array[String] = []
	out.assign(HAT_COLOURS.get(id, {id: ""}).keys())
	return out


## The colour of a hat's dot.
static func dot(id: String) -> Color:
	return Color(str(HAT_COLOURS[base(id)][id]))


## Can `id` be worn at all (a ware of this game, in a colour it has)?
static func is_real(id: String) -> bool:
	return has(id) and (id == base(id) or colours(base(id)).has(id))
