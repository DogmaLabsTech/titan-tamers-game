// A page of the binder turning over its rings: the whole page (cloth, pockets and cards) is drawn into a picture first
// (a canvas group), and this bends that picture round. The outer edge lifts first and the rest follows. CardBinder
// moves `turning` from 0 (flat on the book) to 1 (over the rings and gone).
shader_type canvas_item;
render_mode unshaded, blend_premul_alpha;

uniform sampler2D screen_texture : hint_screen_texture, repeat_disable, filter_linear;
uniform vec2 page = vec2(992.0, 611.0);
uniform float turning = 0.0;
uniform vec4 back_colour : source_color = vec4(0.16, 0.21, 0.45, 1.0);

const int STEPS = 22;
// How far away the eye is, in page pixels.
const float FAR = 4600.0;

varying vec2 spot;

void vertex() {
	spot = VERTEX;
}

// How steeply the page stands at `u`, from the rings (0) to its outer edge (1), in radians.
float steep(float u) {
	float edge = 3.3 * turning;
	float rings = 2.1 * smoothstep(0.25, 1.0, turning);
	return mix(rings, edge, u * u * (3.0 - 2.0 * u));
}

void fragment() {
	float middle = page.x * 0.5;
	vec2 at = vec2(0.0);
	float last = 0.0;
	float outer = 0.0;
	float best = -1.0;
	vec3 hit = vec3(0.0);
	for (int i = 1; i <= STEPS; i++) {
		float u = float(i) / float(STEPS);
		float a = steep(u - 0.5 / float(STEPS));
		vec2 to = at + vec2(cos(a), sin(a)) * page.x / float(STEPS);
		float x = middle + (to.x - middle) / (1.0 - to.y / FAR);
		float share = (spot.x - last) / (abs(x - last) < 0.001 ? 0.001 : x - last);
		float high = mix(at.y, to.y, share);
		if (share >= 0.0 && share <= 1.0 && high >= best) {
			best = high;
			hit = vec3(u - (1.0 - share) / float(STEPS), high, x > last ? 1.0 : -1.0);
		}
		outer = max(outer, x);
		last = x;
		at = to;
	}
	vec4 result = vec4(0.0);
	float near = 1.0 - max(best, 0.0) / FAR;
	float y = page.y * 0.5 + (spot.y - page.y * 0.5) * near;
	if (best >= 0.0 && y > -12.0 && y < page.y + 12.0) {
		float a = steep(hit.x);
		if (hit.z > 0.0) {
			vec2 off = vec2(hit.x * page.x, y) - spot;
			vec2 along = dFdx(spot);
			vec2 up = dFdy(spot);
			float area = along.x * up.y - along.y * up.x;
			vec2 pixels = vec2(off.x * up.y - off.y * up.x, off.y * along.x - off.x * along.y) / area;
			result = textureLod(screen_texture, SCREEN_UV + pixels * SCREEN_PIXEL_SIZE, 0.0);
			// Darker as it stands up, with a light where the bend mirrors the lamp.
			result.rgb *= mix(vec3(1.0), vec3(0.43, 0.51, 0.72), smoothstep(0.24, 1.5, a));
			float shine = (a - 0.62) / 0.16;
			result.rgb += vec3(1.0, 0.96, 0.82) * exp(-shine * shine) * 0.26 * result.a;
		} else {
			// The back: plain cloth with the pockets' welded lines.
			vec2 cell = vec2(fract(hit.x * 5.0), fract(y / page.y * 2.0));
			vec2 line = min(cell, 1.0 - cell) * vec2(page.x / 5.0, page.y / 2.0);
			float seam = 1.0 - smoothstep(1.0, 2.6, abs(min(line.x, line.y) - 6.0));
			float light = mix(0.48, 1.24, smoothstep(1.5, 3.0, a));
			light += 0.42 * (1.0 - smoothstep(0.0, 0.36, abs(a - 2.05)));
			result = vec4((back_colour.rgb + vec3(0.10, 0.12, 0.18) * seam) * light, 1.0);
		}
		// Rounded over the page's own edge.
		float rim = min(min(y + 12.0, page.y + 12.0 - y), (1.0 - hit.x) * page.x + 12.0);
		// Its cut edge catches the light.
		result.rgb += vec3(0.62, 0.70, 0.95) * (1.0 - smoothstep(2.0, 4.0, rim)) * result.a * smoothstep(0.0, 0.15, turning);
		result *= clamp(rim, 0.0, 1.0);
	}
	// Its shadow on the page beneath.
	if (spot.x > 0.0 && spot.x < page.x && spot.y > 0.0 && spot.y < page.y) {
		float beside = max(spot.x - outer, 0.0);
		float dark = exp(-beside / 120.0) * 0.62 * smoothstep(0.0, 0.2, turning);
		// Blue light in the shadow on the next page, behind the turning one.
		float shadow = dark * (1.0 - result.a);
		result.rgb += vec3(0.045, 0.065, 0.16) * shadow;
		result.a += shadow;
	}
	COLOR = result * COLOR.a * (1.0 - smoothstep(0.56, 0.76, turning));
}
