shader_type canvas_item;
// One slanted panel of the fight's HUD (HudSlab), drawn whole in one rectangle: a soft shadow, a glow, a
// face shaded top to bottom, a wash of paint from one side with a dry-brush edge, a picture, a rim and
// a light sweeping over it. Every edge is worked out per pixel, so it is smooth at any screen size.

// The panel in the control's own px; it leans inside this box and never leaves it (its glow does).
uniform vec2 box = vec2(400.0, 120.0);
uniform float lean = 0.2;
uniform float radius = 14.0;
uniform vec4 face_top : source_color = vec4(0.13, 0.13, 0.29, 0.95);
uniform vec4 face_low : source_color = vec4(0.06, 0.06, 0.17, 0.95);
uniform vec4 wash : source_color = vec4(0.0);
// How far across the wash reaches (a share of the width), and the side it comes from (0 left, 1 right).
uniform float wash_reach = 0.4;
uniform float wash_side = 0.0;
uniform vec4 rim : source_color = vec4(1.0, 1.0, 1.0, 0.3);
uniform float rim_width = 2.5;
uniform vec4 glow : source_color = vec4(0.0);
uniform float glow_size = 20.0;
uniform float shadow = 0.4;
// Where the sweeping light is (a share of the width; outside 0..1: nowhere).
uniform float sheen = -1.0;
uniform float lift = 0.0;
uniform float grey = 0.0;
// How large the brush is (a card's strokes are broader than a button's).
uniform float brush_size = 1.3;
// How ragged the brush leaves the wash's edge (a card's is softer than a button's).
uniform float rough = 1.0;
// How much the brush shows on the face (quieter on a large card).
uniform float grain = 0.16;
// The wash's edge: 0 a dry brush, 1 flame licks, 2 waves, 3 leaves, 4 a zigzag, 5 a soft arc and stars.
uniform int stroke = 0;
uniform sampler2D brush : repeat_enable, filter_linear_mipmap;
uniform sampler2D picture : repeat_disable, filter_linear_mipmap, hint_default_transparent;
// The picture's place in px (x, y, width, height); a width of 0: none.
uniform vec4 picture_at = vec4(0.0);

varying vec2 at;

void vertex() {
	at = VERTEX;
}

float slab(vec2 p) {
	vec2 half_box = vec2(box.x - lean * box.y, box.y) * 0.5;
	p -= box * 0.5;
	p.x += lean * p.y;
	vec2 q = abs(p) - half_box + radius;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - radius;
}

vec4 over(vec4 top, vec4 under) {
	float a = top.a + under.a * (1.0 - top.a);
	return vec4((top.rgb * top.a + under.rgb * under.a * (1.0 - top.a)) / max(a, 0.0001), a);
}

// How much further the wash reaches at height v (0..1): its type's shape, a share of the width.
float edge(float v) {
	if (stroke == 1) {
		float lick = 1.0 - abs(fract(v * 2.6 + 0.12 * sin(v * 9.0) + 0.25) * 2.0 - 1.0);
		return 0.24 * pow(lick, 1.7) * (0.75 + 0.25 * sin(v * 17.0)) - 0.05;
	}
	if (stroke == 2) {
		return 0.05 * sin(v * 12.5 + 0.6) + 0.02;
	}
	if (stroke == 3) {
		float lobe = fract(v * 2.5 + 0.1) * 2.0 - 1.0;
		return 0.13 * sqrt(max(1.0 - lobe * lobe, 0.0)) - 0.05;
	}
	if (stroke == 4) {
		return 0.2 * abs(fract(v * 1.75 + 0.2) * 2.0 - 1.0) - 0.07;
	}
	if (stroke == 5) {
		return 0.12 * sin(v * 3.14159) - 0.04;
	}
	return 0.0;
}

void fragment() {
	float d = slab(at);
	float px = max(fwidth(d), 0.0001);
	float inside = clamp(0.5 - d / px, 0.0, 1.0);
	float down = clamp(at.y / box.y, 0.0, 1.0);
	float along = clamp((at.x + lean * (at.y - box.y)) / max(box.x - lean * box.y, 1.0), 0.0, 1.0);

	vec4 under = vec4(0.02, 0.01, 0.08, shadow * (1.0 - smoothstep(-6.0, 16.0, slab(at - vec2(3.0, 7.0)))));
	float halo = clamp(1.0 - max(d, 0.0) / max(glow_size, 1.0), 0.0, 1.0);
	under = over(vec4(glow.rgb, glow.a * halo * halo), under);

	vec4 face = mix(face_top, face_low, smoothstep(0.0, 0.94, down));
	// The brush's streaks run across the panel, a little down the lean.
	float streak = texture(brush, vec2(at.x * 0.0009, at.y * 0.0072 + at.x * 0.0009) / brush_size).r;
	float fine = texture(brush, vec2(at.x * 0.0026, at.y * 0.026 + at.x * 0.0026) / brush_size + vec2(0.37, 0.0)).r;
	float paint = (streak - 0.5) * 0.72 + (fine - 0.5) * 0.28;
	face.rgb *= 1.0 + paint * grain;
	float from_side = mix(along, 1.0 - along, wash_side);
	float reach = wash_reach + edge(down) + paint * (stroke == 0 ? 0.34 : 0.1) * rough;
	float washed = (1.0 - smoothstep(reach - 0.03, reach + (stroke == 0 ? 0.12 : 0.035) + 0.05 * (1.0 - rough), from_side)) * step(0.001, wash.a);
	// A second, thin coat beyond the first: the paint's watery rim.
	if (stroke > 0) {
		washed = max(washed, 0.38 * (1.0 - smoothstep(reach + 0.05, reach + 0.1, from_side)) * step(0.001, wash.a));
	}
	// Paint is thickest where the brush set down, thin and dry where it lifted.
	vec3 pigment = wash.rgb * (1.18 - 0.42 * down + paint * 0.24);
	float body = wash.a * washed * mix(1.0, 0.78, smoothstep(0.0, max(wash_reach, 0.01), from_side));
	face.rgb = mix(face.rgb, pigment, body);
	// A brush of reflected colour on the bare side. Keep it behind the portrait.
	face.rgb += wash.rgb * wash.a * (1.0 - washed) * (1.0 - from_side) * 0.16;
	face.a = max(face.a, body);

	if (picture_at.z > 0.0) {
		vec2 uv = (at - picture_at.xy) / picture_at.zw;
		vec4 pic = texture(picture, uv);
		pic.a *= step(0.0, uv.x) * step(uv.x, 1.0) * step(0.0, uv.y) * step(uv.y, 1.0);
		face = over(pic, face);
	}

	// A soft light along the top edge, and the sweep.
	float lip = 1.0 - smoothstep(2.0, 8.0, -d);
	face.rgb *= 1.0 - 0.32 * lip * down;
	face.rgb += vec3(0.15, 0.14, 0.12) * (1.0 - smoothstep(0.0, 0.32, down)) * (1.0 + lip);
	float sweep = 1.0 - smoothstep(0.0, 0.09, abs(along - sheen));
	face.rgb += vec3(1.0, 0.95, 0.8) * sweep * 0.38;
	face.rgb *= 1.0 + lift;

	// The rim is drawn by hand: a touch thicker and thinner along its way.
	float wide = rim_width * (1.0 + 0.16 * sin(at.x * 0.013 + at.y * 0.021));
	float line = clamp(0.5 - (abs(d + wide * 0.5) - wide * 0.5) / px, 0.0, 1.0) * step(0.01, rim_width);
	face = over(vec4(rim.rgb, rim.a * line * mix(1.0, 0.45, down)), face);
	face.rgb = mix(face.rgb, vec3(dot(face.rgb, vec3(0.3, 0.55, 0.15))), grey);

	COLOR = over(vec4(face.rgb, face.a * inside), under) * COLOR;
}
