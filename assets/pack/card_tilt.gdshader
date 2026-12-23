// Turns a whole card in depth: the card's face is drawn into a picture first (a canvas group), and this looks at that
// picture as at a card held at an angle. `turn` is the lean to the side and up or down, in radians.
shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

uniform sampler2D screen_texture : hint_screen_texture, repeat_disable, filter_linear;
uniform vec2 card_size = vec2(430.0, 600.0);
uniform vec2 turn = vec2(0.0);
// How far away the eye is, in card pixels.
uniform float far = 1500.0;

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

void fragment() {
	// A line of sight through this pixel meets the turned card at `at` (from the card's middle).
	vec2 p = spot - card_size * 0.5;
	vec3 side = vec3(cos(turn.x), 0.0, sin(turn.x));
	vec3 down = vec3(sin(turn.x) * sin(turn.y), cos(turn.y), -cos(turn.x) * sin(turn.y));
	vec3 out_ = cross(side, down);
	vec3 eye = vec3(0.0, 0.0, -far);
	vec3 way = vec3(p, far);
	vec3 hit = eye + way * (-dot(eye, out_) / dot(way, out_));
	vec2 at = vec2(dot(hit, side), dot(hit, down));
	// From card pixels to screen pixels, by how `spot` runs over the screen here.
	vec2 along = dFdx(spot);
	vec2 up = dFdy(spot);
	float area = along.x * up.y - along.y * up.x;
	vec2 off = at - p;
	vec2 pixels = vec2(off.x * up.y - off.y * up.x, off.y * along.x - off.x * along.y) / area;
	vec4 c = textureLod(screen_texture, SCREEN_UV + pixels * SCREEN_PIXEL_SIZE, 0.0);
	COLOR = c * COLOR.a;
}
