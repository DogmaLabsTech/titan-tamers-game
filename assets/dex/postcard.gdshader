shader_type canvas_item;
// A picture postcard stuck in the book: the painted home of a place, in a white border cut by hand. known 0: nobody has
// been there, so it is only an old brown print in the mist. The card lies `room` pixels inside its node, for its shadow.

uniform sampler2D painting : filter_linear_mipmap;
uniform sampler2D grain : filter_linear_mipmap, repeat_enable;
uniform vec2 size = vec2(400.0, 280.0);
uniform float room = 14.0;
uniform float known : hint_range(0.0, 1.0) = 1.0;

const float BORDER = 13.0;

varying vec2 at;

void vertex() {
	at = UV * size;
}

float box(vec2 p, float inset, float r) {
	vec2 q = abs(p - size * 0.5) - size * 0.5 + inset + r;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r;
}

void fragment() {
	vec2 p = at;
	float g = texture(grain, p / 300.0).r;
	float rough = (texture(grain, p / 150.0).r - 0.5) * 2.4;
	float edge = box(p, room, 9.0) + rough;
	float dark = 0.40 * (1.0 - smoothstep(-6.0, room - 3.0, box(p - vec2(0.0, 5.0), room, 12.0)));
	vec3 card = vec3(0.995, 0.978, 0.930) * (0.955 + 0.09 * g);
	card *= 1.0 - 0.10 * smoothstep(-3.0, 0.0, edge) * smoothstep(0.4, 1.0, UV.y);
	// The painting fills the window from its middle, whatever the shape of either.
	float inside = box(p, room + BORDER, 5.0) + rough * 0.6;
	vec2 window = size - 2.0 * (room + BORDER);
	vec2 uv = (p - size * 0.5) / window;
	vec2 whole = vec2(textureSize(painting, 0));
	float wide = (window.x / window.y) / (whole.x / whole.y);
	uv *= wide > 1.0 ? vec2(1.0, 1.0 / wide) : vec2(wide, 1.0);
	uv = uv * 0.94 + vec2(0.5, wide > 1.0 ? 0.56 : 0.5);
	vec3 c = texture(painting, uv).rgb;
	if (known < 1.0) {
		vec3 blurred = textureLod(painting, uv, 4.2).rgb;
		float grey = dot(blurred, vec3(0.35, 0.50, 0.15));
		vec3 brown = mix(vec3(0.42, 0.33, 0.25), vec3(0.96, 0.89, 0.74), smoothstep(0.15, 0.95, grey));
		float mist = texture(grain, p / vec2(1500.0, 620.0) + vec2(TIME * 0.006, 0.2)).r;
		brown = mix(brown, vec3(0.97, 0.93, 0.84), clamp(0.30 + 1.5 * (mist - 0.42), 0.0, 0.85));
		c = mix(brown, c, known);
	}
	c *= 0.96 + 0.08 * g;
	c *= 1.0 - 0.22 * smoothstep(-9.0, 0.0, inside) * (1.0 - UV.y);
	c = mix(c, card, smoothstep(-0.8, 0.8, inside));
	float cut = 1.0 - smoothstep(-0.7, 0.7, edge);
	COLOR = vec4(mix(vec3(0.05, 0.05, 0.08), c, cut), max(dark, cut) * COLOR.a);
}
