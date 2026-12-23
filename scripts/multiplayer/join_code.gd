class_name JoinCode
extends RefCounted
## The number a host shows and friends type in to join. It is the host's address on the home
## network, written as digits so it can be typed on a number pad (touch, mouse or controller).
## Only home and private addresses have a code, so a code can never point a game outside the home:
##   1 + 5 digits  192.168.x.x   (home Wi-Fi, the usual one: 6 digits)
##   2 + 7 digits  100.64.0.0/10 (Tailscale)
##   3 + 8 digits  10.x.x.x      (other home Wi-Fi)
##   4 + 7 digits  172.16.0.0/12 (other home Wi-Fi)
##   9 + 8 digits  127.x.x.x     (this same computer: tests, or two copies on one PC)

## Each kind: first digit -> [first address of the range as a number, number of address bits, digits after the first].
const RANGES: Dictionary[String, Array] = {
	"1": [0xC0A80000, 16, 5],
	"2": [0x64400000, 22, 7],
	"3": [0x0A000000, 24, 8],
	"4": [0xAC100000, 20, 7],
	"9": [0x7F000000, 24, 8],
}
## The order a host lists its codes in: the home Wi-Fi first, then Tailscale, then this computer.
const PREFERENCE: PackedStringArray = ["1", "3", "4", "2", "9"]
const MAX_LENGTH: int = 9


## The code for an IPv4 address, or "" when the address has none (not a home or private address).
static func encode(address: String) -> String:
	var value: int = _ipv4_to_int(address)
	if value < 0:
		return ""
	for kind: String in PREFERENCE:
		var spec: Array = RANGES[kind]
		var size: int = 1 << int(spec[1])
		var offset: int = value - int(spec[0])
		if offset >= 0 and offset < size:
			return kind + str(offset).pad_zeros(int(spec[2]))
	return ""


## The address a code stands for, or "" when the code is not a real code. Spaces and dashes are
## ignored, so "100 275" and "100-275" both work.
static func decode(code: String) -> String:
	var digits: String = code.replace(" ", "").replace("-", "")
	if digits.is_empty() or not digits.is_valid_int() or digits.begins_with("+"):
		return ""
	var kind: String = digits.substr(0, 1)
	if not RANGES.has(kind):
		return ""
	var spec: Array = RANGES[kind]
	var rest: String = digits.substr(1)
	if rest.length() != int(spec[2]):
		return ""
	var offset: int = rest.to_int()
	if offset >= (1 << int(spec[1])):
		return ""
	return _int_to_ipv4(int(spec[0]) + offset)


## A code split into groups of three digits for reading aloud: "100275" -> "100 275".
static func pretty(code: String) -> String:
	var groups: PackedStringArray = []
	for i: int in range(0, code.length(), 3):
		groups.append(code.substr(i, 3))
	return " ".join(groups)


## Which network a code is for, in the player's words.
static func network_name(code: String) -> String:
	match code.substr(0, 1):
		"2":
			return "Tailscale"
		"9":
			return "this computer"
		"1":
			return "Wi-Fi"
		_:
			return "another network"


static func _ipv4_to_int(address: String) -> int:
	var parts: PackedStringArray = address.split(".")
	if parts.size() != 4:
		return -1
	var value: int = 0
	for part: String in parts:
		if part.is_empty() or part.length() > 3 or not part.is_valid_int() or part.begins_with("+") or part.begins_with("-"):
			return -1
		var n: int = part.to_int()
		if n > 255:
			return -1
		value = (value << 8) | n
	return value


static func _int_to_ipv4(value: int) -> String:
	return "%d.%d.%d.%d" % [(value >> 24) & 255, (value >> 16) & 255, (value >> 8) & 255, value & 255]
