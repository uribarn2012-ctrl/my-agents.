// Moves a vertex with the face it sits on: sums the active morph deltas at the bound triangle.
uniform sampler2DArray region:filter_nearest,repeat_disable;
uniform int active_n=0;uniform int active_i[96];uniform float active_w[96];
uniform vec3 head_pivot=vec3(0);uniform mat3 head_rot=mat3(1.);uniform vec3 head_move=vec3(0);
vec3 follow(vec3 v,vec4 a,vec4 b){
	vec3 d=vec3(0);ivec3 id=ivec3(a.xyz+.5);vec3 w=vec3(a.w,b.xy);
	for(int i=0;i<active_n;i++){int l=active_i[i];
		d+=active_w[i]*(texelFetch(region,ivec3(id.x%80,id.x/80,l),0).xyz*w.x+texelFetch(region,ivec3(id.y%80,id.y/80,l),0).xyz*w.y+texelFetch(region,ivec3(id.z%80,id.z/80,l),0).xyz*w.z);}
	return v+d;}
