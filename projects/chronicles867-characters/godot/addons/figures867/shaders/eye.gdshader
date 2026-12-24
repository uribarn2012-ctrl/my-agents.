shader_type spatial;
uniform sampler2D tex:source_color,filter_linear_mipmap_anisotropic;
uniform vec3 iris:source_color=vec3(.35,.22,.12);uniform float vein=.2;
void fragment(){
	vec2 c1=vec2(.703,.297),c2=vec2(.289,.711);vec2 c=distance(UV,c1)<distance(UV,c2)?c1:c2;vec2 d=UV-c;float r=length(d)/.1155;
	vec3 t=texture(tex,UV).rgb;float l=dot(t,vec3(.33));
	float inside=1.-smoothstep(.93,1.04,r);
	vec3 ic=iris*(.35+2.6*l);ic=mix(ic*1.5,ic,smoothstep(.28,.62,r));ic*=1.-.72*smoothstep(.74,1.,r);ic*=smoothstep(.27,.36,r);
	ic*=mix(.62,1.25,smoothstep(-.7,.8,d.y/.1155));
	vec3 white=mix(vec3(.66,.61,.57),t*vec3(.86,.80,.77),.7)*(1.-.35*smoothstep(1.,2.1,r));
	ALBEDO=mix(white,ic,inside);ROUGHNESS=.07;SPECULAR=.6;CLEARCOAT=.6;CLEARCOAT_ROUGHNESS=.03;
}
