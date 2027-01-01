// Upright boxes round things that stand between the camera and the player's vehicle (glass.gd): the normal picture leaves them out, glass.gdshader draws them see-through.
#define MANY 16
uniform int many = 0; uniform vec4 box_a[MANY]; uniform vec4 box_b[MANY]; uniform vec4 box_c[MANY];   // middle and how solid it still is; direction and half height; half length and half width
float box_at(vec3 w) {
	for (int i = 0; i < many; i++) { vec3 d = w - box_a[i].xyz; vec2 u = box_b[i].xy; if (abs(d.y) < box_b[i].w && abs(dot(d.xz, u)) < box_c[i].x && abs(dot(d.xz, vec2(-u.y, u.x))) < box_c[i].y) return box_a[i].w; }
	return -1.;
}
