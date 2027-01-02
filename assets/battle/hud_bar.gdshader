shader_type canvas_item;
// A slanted bar of the fight's HUD (health, XP): a dark groove, the light chunk a hit leaves behind, the
// fill with a rounded shine, thin ticks, and a slow glow when little is left.

uniform vec2 box = vec2(400.0, 26.0);
uniform float lean = 0.2;
uniform float radius = 8.0;
uniform float part = 1.0;
uniform float trail = 1.0;
uniform float ticks = 10.0;
uniform vec4 colour : source_color = vec4(0.3, 0.9, 0.4, 1.0);
uniform vec4 chunk : source_color = vec4(1.0, 0.97, 0.9, 1.0);
uniform float pulse = 0.0;

varying vec2 at;

void vertex() {
	at = VERTEX;
}

float slab(vec2 p, vec2 size, float round_by) {
	vec2 half_box = vec2(size.x - lean * size.y, size.y) * 0.5;
	p -= size * 0.5;
	p.x += lean * p.y;
	vec2 q = abs(p) - half_box + round_by;
	return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - round_by;
}

void fragment() {
	float d = slab(at, box, radius);
	float px = max(fwidth(d), 0.0001);
	float inside = clamp(0.5 - d / px, 0.0, 1.0);
	float inner = clamp(0.5 - (d + 3.0) / px, 0.0, 1.0);
	float down = clamp((at.y - 3.0) / (box.y - 6.0), 0.0, 1.0);
	float wide = box.x - lean * box.y - 6.0;
	float along = (at.x + lean * (at.y - box.y) - 3.0) / max(wide, 1.0);
	float edge = px / max(wide, 1.0);

	vec3 groove = mix(vec3(0.03, 0.02, 0.1), vec3(0.14, 0.12, 0.27), down);
	float chunked = clamp((trail - along) / edge + 0.5, 0.0, 1.0) * step(0.0005, trail);
	float filled = clamp((part - along) / edge + 0.5, 0.0, 1.0) * step(0.0005, part);
	vec3 c = mix(groove, chunk.rgb, chunked * chunk.a);
	vec3 body = colour.rgb * mix(vec3(1.2, 1.2, 1.1), vec3(0.46, 0.64, 0.86), smoothstep(0.18, 0.92, down));
	body = mix(body, vec3(1.0, 1.0, 0.94), 0.62 * (1.0 - smoothstep(0.04, 0.19, abs(down - 0.18))));
	body *= 1.0 + pulse * 0.45;
	// The fill's front edge catches the light.
	body += vec3(0.4) * (1.0 - smoothstep(0.0, 5.0 / max(wide, 1.0), part - along)) * step(part, 0.995);
	c = mix(c, body, filled);
	if (ticks > 1.0) {
		float t = along * ticks;
		float near = abs(fract(t + 0.5) - 0.5) / ticks * wide;
		float tick = clamp(1.2 - near / max(px, 0.5), 0.0, 1.0) * step(0.5, t) * step(t, ticks - 0.5);
		c = mix(c, vec3(0.03, 0.02, 0.1), tick * 0.48);
	}
	vec3 frame = mix(vec3(0.03, 0.02, 0.1), vec3(0.25, 0.21, 0.4), smoothstep(0.85, 1.0, down));
	COLOR = vec4(mix(frame, c, inner), inside * 0.96) * COLOR;
}
