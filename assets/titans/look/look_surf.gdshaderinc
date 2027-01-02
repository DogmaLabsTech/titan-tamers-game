// The water a titan stands in (scripts/titans/titan_surf.gd: Tsunamaw's wave), as moving water: the points of its
// mesh say only which column round the ring and which line up the wave they are, and where that is now is worked out here.
// Crests run round the ring, the outer water hangs behind the titan and catches up (surf_was: where it stood a moment
// ago), its lip sloshes, a whirl drags it round, and as the titan leaps the wave rises under it with its foot on the ground.
// Space: metres of the titan's own size, the ground under it 0, turned as the world is.
// The mesh: UV.x once round the ring, UV.y the line (0 the outer edge's underside, 1 the last one inside), UV2.x a
// number of its own, CUSTOM0.w 0 the sheet, 1 a lump of foam on the lip, 2 a drop, and xyz the way out of those two.

const float SURF_LINES = 24.0;
// How long ago (s) surf_was_1, 2 and 3 are (titan_surf.gd: AGO).
const float SURF_AGO = 0.32;

// Where it stood 0.10, 0.20 and 0.32 s ago, from where it stands now. w: how far the whirl has turned the lip (1) and the outer water (2);
// in the third how long ago the last splash was (s).
instance uniform vec4 surf_was_1 = vec4(0.0);
instance uniform vec4 surf_was_2 = vec4(0.0);
instance uniform vec4 surf_was_3 = vec4(0.0, 0.0, 0.0, 9.0);
// How high the lip stands to each side as it sloshes: once round (x, z) and twice round (m).
instance uniform vec4 surf_slosh = vec4(0.0);
// x, y: how the body leans (its rise over a metre towards x and z). z: how high it is over the ground (m). w: how stirred the water is (0 to 1).
instance uniform vec4 surf_body = vec4(0.0);
// How strong the last splash was (0 to 1).
instance uniform float surf_splash = 0.0;

varying vec3 surf_at;  // round the ring (radians, as the pattern runs), the line, and what it is (CUSTOM0.w)

float surf_hash(float n) {
	return fract(sin(n * 91.3458) * 47453.5453);
}

// Where the titan stood `ago` (0 now, 1 SURF_AGO), from where it stands now.
vec3 surf_was(float ago) {
	float t = ago * 3.2;
	vec3 at = mix(vec3(0.0), surf_was_1.xyz, clamp(t, 0.0, 1.0));
	at += (surf_was_2.xyz - surf_was_1.xyz) * clamp(t - 1.0, 0.0, 1.0);
	return at + (surf_was_3.xyz - surf_was_2.xyz) * clamp((t - 2.0) / 1.2, 0.0, 1.5);
}

// The point of the sheet at `a` round the ring on line `line`.
vec3 surf_point(float a, float line, float time) {
	float stir = surf_body.w;
	float lift = surf_body.z;
	// The wave as it stands (build_tsunamaw.py: wave()), its crests on their way round.
	float crest = 0.5 + 0.29 * cos(4.0 * a - 0.46 - 1.5 * time) + 0.21 * sin(7.0 * a + 0.78 + 1.9 * time);
	float foam = 0.5 + 0.3 * sin(13.0 * a - 2.6 * time) + 0.2 * sin(19.0 * a + 1.5 + 2.1 * time);
	float turned = a + mix(surf_was_1.w, surf_was_2.w, smoothstep(16.0, 3.0, line));
	vec2 out_way = vec2(sin(turned), cos(turned));
	float slosh = dot(surf_slosh.xy, out_way) + dot(surf_slosh.zw, vec2(sin(2.0 * turned), cos(2.0 * turned)));
	float h = 0.505 + (0.309 + 0.16 * stir) * crest + 0.045 * cos(a) + 0.03 * sin(2.1 * time) + max(slosh, -0.34);
	float lip = 0.954 + 0.191 * crest + 0.40 * slosh + 0.10 * stir;
	float curl = 0.066 + 0.128 * foam + 0.09 * stir + 0.22 * max(slosh, 0.0);
	float side = abs(sin(a));
	side = side * side * side * side * side;
	float back = max(0.0, -cos(a));
	float r = 1.34 + 0.58 * side + 0.871 * back * back * back * back + 0.118 * cos(5.0 * a + 0.8 - 0.9 * time) + 0.071 * sin(9.0 * a + 1.6 * time);
	r -= 0.65 * max(0.0, r - 1.25) * smoothstep(0.22, 0.80, -cos(a + 0.226));
	float rise = 0.27 * side * (0.62 - 0.38 * cos(6.0 * a - 0.4 - 1.2 * time)) + 0.12 * pow(back, 6.0) + 0.05 * (0.5 + 0.5 * sin(5.0 * a - 2.2 * time));
	// Which way it came from and how far, and how much of that way lies on this side. A trail thins out on the ground.
	vec3 was = surf_was_3.xyz;
	float path = length(was.xz);
	vec2 from = path > 0.001 ? was.xz / path : vec2(0.0, 1.0);
	float behind = smoothstep(-0.7, 0.75, dot(out_way, from));
	rise *= 1.0 - 0.85 * behind * min(path, 1.0);
	float edge = mix(1.0, 0.35, behind * min(path, 1.0));
	// A splash runs out over the water as a ring.
	float since = surf_was_3.w;
	float burst = surf_splash * exp(-3.2 * since);
	r += 0.55 * surf_splash * sin(PI * min(since / 0.6, 1.0)) * (0.6 + 0.4 * foam) + 0.16 * stir;

	// far: its distance from the middle. y: its height. late: how long ago the titan was where this water still is. up: how much of the leap it goes along with.
	float far;
	float y;
	float late;
	float up = 0.0;
	if (line < 3.5) {
		late = 1.0;
		if (line < 0.5) { far = r - 0.13; y = 0.0; }
		else if (line < 1.5) { far = r; y = 0.05 * edge + rise; }
		else if (line < 2.5) { far = r - 0.06; y = 0.10 * edge + 0.91 * rise; }
		else { far = r - 0.15; y = 0.09 * edge + 0.60 * rise; }
	} else if (line < 12.5) {
		float in_way = (line - 3.0) / 9.0;
		far = mix(r - 0.15, 1.049, in_way);
		y = mix(0.09 * edge + 0.60 * rise, 0.158, in_way);
		late = mix(1.0, 0.36, in_way);
		up = 0.5 * in_way * in_way;
	} else if (line < 15.5) {
		float in_way = (line - 12.0) / 3.0;
		far = line < 13.5 ? 0.961 : line < 14.5 ? 0.937 : lip - 0.046;
		y = line < 13.5 ? h * 0.405 : line < 14.5 ? h * 0.61 : h - 0.117;
		late = 0.26;
		up = mix(0.5, 1.0, in_way);
	} else if (line < 22.5) {
		up = 1.0;
		late = 0.30;
		if (line < 16.5) { far = lip + 0.033; y = h - 0.114; }
		else if (line < 17.5) { far = lip + curl * 0.78; y = h - 0.12 - 0.048 * foam; late = 0.36; }
		else if (line < 18.5) { far = lip + curl; y = h - 0.063; late = 0.42; }
		else if (line < 19.5) { far = lip + curl * 0.77; y = h + 0.028 * foam; late = 0.38; }
		else if (line < 20.5) { far = lip + 0.02; y = h + 0.052 * foam; }
		else if (line < 21.5) { far = lip - 0.056; y = h - 0.034; late = 0.2; }
		else { far = lip - 0.111; y = h - 0.109; late = 0.1; }
	} else {
		up = 1.0;
		late = 0.0;
		far = line < 23.5 ? 0.72 : 0.42;
		y = line < 23.5 ? h * 0.44 : 0.15;
	}
	// The flat water swells and falls in rings that run outward, and stands up where the splash passes.
	float open = smoothstep(13.0, 8.0, line) * smoothstep(1.0, 7.0, line);
	y += open * (0.030 + 0.09 * stir) * sin(9.0 * far - 6.0 * time + 1.3 * sin(3.0 * a + time));
	float ring = (far - 0.95 - 2.4 * since) / 0.24;
	y += open * 0.42 * burst * exp(-ring * ring);

	// A leap: the wave stands up under the titan as a column, wide enough for the belly that turns and leans in it.
	far += (0.20 * min(lift, 1.0) + 0.24 * min(length(surf_body.xy), 0.8)) * step(line, 22.5);
	y += lift * up;

	// What it leaves behind: the side it comes from hangs back, in tongues; the side it goes to hardly gives way.
	float tongue = 0.80 + 0.22 * sin(4.0 * a + 2.0) + 0.16 * sin(9.0 * a - 2.0 * time);
	vec3 hangs = surf_was(late * mix(1.0, tongue, smoothstep(10.0, 1.0, line)));
	float gives = mix(0.15, 1.0, behind);
	vec2 flat_at = out_way * far;
	// drawn together towards the end of the trail
	float drawn = behind * late * min(path, 1.6) * smoothstep(13.0, 2.0, line);
	vec2 across = vec2(from.y, -from.x);
	flat_at -= across * dot(flat_at, across) * 0.34 * drawn;
	flat_at += hangs.xz * gives;
	y += hangs.y * up * 0.2;
	// The water it pushes ahead stands up, and the trail stands higher than still water.
	y += min(path, 1.5) * ((1.0 - behind) * 0.10 * smoothstep(16.0, 13.0, line) * open + 0.11 * behind * open * (0.6 + 0.4 * sin(4.0 * a + 3.0 * time)));
	// A leaning body leans the lip a little and takes it along.
	y += dot(surf_body.xy, flat_at) * up * 0.5;
	flat_at -= surf_body.xy * 0.42 * up * smoothstep(12.0, 15.0, line);
	// Its ring stands a little behind the body's middle.
	vec2 middle = vec2(-0.12 * sin(surf_was_1.w), -0.12 * cos(surf_was_1.w));
	return vec3(flat_at.x + middle.x, line < 0.5 ? 0.0 : max(y, 0.012), flat_at.y + middle.y);
}

void surf_move(inout vec3 vertex, inout vec3 normal, vec2 uv, float own, vec4 kind, float time, out vec3 seen) {
	float a = uv.x * TAU;
	float line = floor(uv.y * SURF_LINES + 0.5);
	// The paint counts the flat water's nine lines as five.
	seen = vec3(a, line < 12.0 ? min(line, 3.0 + (line - 3.0) * 5.0 / 9.0) : line - 4.0, kind.w);
	if (kind.w < 0.5) {
		vertex = surf_point(a, line, time);
		vec3 round_way = surf_point(a + 0.03, line, time) - surf_point(a - 0.03, line, time);
		vec3 up_way = surf_point(a, min(line + 1.0, SURF_LINES), time) - surf_point(a, max(line - 1.0, 0.0), time);
		normal = normalize(cross(round_way, up_way) + vec3(0.0, 0.0001, 0.0));
		return;
	}
	float stir = surf_body.w;
	if (kind.w < 1.5) {
		// A lump of foam rides the lip on its way round, now bigger, now smaller.
		float rides = a + 0.38 * time;
		float big = (0.052 + 0.045 * own) * (0.8 + 0.35 * sin(2.6 * time + own * 40.0)) * (1.0 + 0.45 * stir);
		vertex = mix(surf_point(rides, 18.0, time), surf_point(rides, 19.0, time), 0.4) + kind.xyz * big;
		normal = kind.xyz;
		return;
	}
	// A drop: thrown off the lip, it stays behind where it broke off and falls. More of them fly the more the water is stirred.
	float lasts = 0.62 + 0.3 * surf_hash(own + 3.0);
	float turns = time / lasts + surf_hash(own + 7.0);
	float age = fract(turns) * lasts;
	float one = own + 0.137 * floor(turns);
	float round_at = TAU * surf_hash(one);
	float flies = smoothstep(own - 0.10, own + 0.06, 0.10 + 1.1 * stir);
	vec2 out_way = vec2(sin(round_at), cos(round_at));
	vec3 fast = vec3(out_way.x, 0.0, out_way.y) * (0.5 + 0.9 * surf_hash(one + 1.0) + 1.5 * stir) + vec3(0.0, 1.5 + 1.1 * surf_hash(one + 2.0) + 1.5 * stir, 0.0);
	vec3 start = vec3(out_way.x * 1.12, 0.62 + surf_body.z, out_way.y * 1.12 - 0.12);
	vec3 at = start + surf_was(age / SURF_AGO) + fast * age - vec3(0.0, 4.2 * age * age, 0.0);
	vec3 way = normalize(fast - vec3(0.0, 8.4 * age, 0.0));
	float big = (0.020 + 0.034 * surf_hash(one + 4.0)) * flies * smoothstep(0.0, 0.05, age) * smoothstep(0.0, 0.06, at.y);
	// drawn out along its way, thin at its tail
	float along = dot(kind.xyz, way);
	vertex = at + (kind.xyz * mix(1.0, 0.72, step(along, 0.0)) + way * along * (along < 0.0 ? 1.0 : 0.1)) * big;
	normal = kind.xyz;
}

// Its paint: deep water with pale lanes that run down the wall and out, broken rings of foam on their way outward,
// and white froth at the lip and the outer edge.
vec3 surf_paint(vec3 at, float time) {
	const vec3 dark = vec3(0.010, 0.082, 0.190);
	const vec3 sea = vec3(0.003, 0.178, 0.252);
	const vec3 ice = vec3(0.20, 0.70, 0.66);
	const vec3 white = vec3(0.76, 0.98, 0.97);
	if (at.z > 1.5) {
		return vec3(0.30, 0.74, 0.88);
	}
	if (at.z > 0.5) {
		return white;
	}
	float a = at.x;
	float line = at.y;
	float stir = surf_body.w;
	float runs = 2.6 * time;
	float lane = cos(17.0 * a + 1.2 * sin(7.0 * a + 0.7 * time) + 0.9 * sin(line * 0.55 + runs));
	float packet = 0.5 + 0.5 * sin(line * 0.95 + 2.0 * runs + 2.6 * sin(5.0 * a) + 1.7 * sin(3.0 * a + time));
	float streak = smoothstep(0.42, 0.72, lane) * smoothstep(0.12, 0.42, packet);
	vec3 paint = mix(sea, dark, smoothstep(0.1, 0.9, 0.5 + 0.5 * sin(line * 0.8 + runs + 2.0 * sin(4.0 * a - time))) * 0.7);
	paint = mix(paint, ice, streak * 0.95);
	// finer ones between them once it is stirred
	float fine = smoothstep(0.62, 0.82, cos(41.0 * a + 1.6 * sin(5.0 * a - time) + 0.7 * sin(line * 0.7 + runs)));
	paint = mix(paint, ice, fine * 0.55 * smoothstep(0.25, 0.7, stir) * smoothstep(0.25, 0.65, 1.0 - packet));
	float froth = 0.45 * sin(13.0 * a - 2.6 * time) + 0.35 * sin(19.0 * a + 1.5 + 2.1 * time) + 0.3 * sin(31.0 * a + 3.1 * time);
	// the rings of foam
	float ring = sin(line * 1.25 + 1.6 * runs + 1.1 * sin(4.0 * a - time) + 0.5 * sin(9.0 * a + 1.3 * time));
	float torn = smoothstep(-0.35, 0.05, sin(13.0 * a + 2.0 * sin(line * 0.9 + time)) + 0.4 * froth + stir);
	paint = mix(paint, white, smoothstep(0.80 - 0.10 * stir, 0.92 - 0.10 * stir, ring) * torn * smoothstep(9.5, 8.0, line));
	// the froth of the lip and of the outer edge
	paint = mix(paint, white, smoothstep(12.7, 13.1, line + 0.7 * froth + 0.9 * stir) * smoothstep(17.6, 17.1, line + 0.5 * froth));
	paint = mix(paint, white, smoothstep(2.9, 2.5, line + 0.75 * froth - 0.25 * stir) * step(0.6, line));
	return paint;
}
