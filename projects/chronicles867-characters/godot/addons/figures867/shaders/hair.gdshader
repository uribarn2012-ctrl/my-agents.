shader_type spatial;
render_mode cull_disabled,diffuse_lambert,specular_disabled,alpha_to_coverage;
#include "follow.gdshaderinc"
uniform sampler2D strands:filter_linear_mipmap_anisotropic,repeat_disable;
uniform vec3 color:source_color=vec3(.2,.12,.07);uniform vec3 tip:source_color=vec3(.28,.17,.09);uniform float grey=0.0;uniform float gloss=.5;
uniform vec4 clip_plane=vec4(0,0,0,0); // hair above this rest-space plane is hidden under a hat
uniform float clip_on=0.0;uniform float cut=.38;
varying vec3 rest;varying vec3 tg;varying float rnd;
uniform float squash=0.;uniform vec3 squash_c=vec3(0,1.65,0);uniform vec3 squash_r=vec3(.082,.110,.104);uniform float squash_low=1.6;uniform float squash_in=1.;
// flattens hair so that a hat or a head cloth fits over it
vec3 pressed(vec3 v){vec3 d=v-squash_c;float q=length(d/(squash_r*squash_in));float k=squash*smoothstep(squash_low-.05,squash_low,v.y);return q>1.?squash_c+d*mix(1.,(1.+min(q-1.,.4)*.05)/q,k):v;}
// long loose hair lies closer to the head instead of standing away from it
uniform float tame=0.;
vec3 tamed(vec3 v){vec3 d=v-squash_c;float q=length(vec3(d.x,max(d.y,0.),d.z)/squash_r);if(tame<=0.||q<=1.1)return v;float k=mix(1.,(1.1+(q-1.1)*(1.-tame))/q,smoothstep(squash_c.y-.26,squash_c.y-.12,v.y));return squash_c+vec3(d.x*k,d.y>0.?d.y*k:d.y,d.z*k);}
uniform float tail=9.; // brows end here (distance from the middle): the last few hairs are sparse and look like dots
void vertex(){rest=VERTEX;VERTEX=head_rot*(follow(pressed(tamed(VERTEX)),CUSTOM0,CUSTOM1)-head_pivot)+head_pivot+head_move;NORMAL=head_rot*NORMAL;tg=(MODELVIEW_MATRIX*vec4(head_rot*TANGENT.xyz,0.)).xyz;rnd=COLOR.g;}
void fragment(){
	if(clip_on>.5&&dot(rest,clip_plane.xyz)>clip_plane.w)discard;
	vec4 s=texture(strands,UV);float a=s.r*(1.-smoothstep(.93,1.,UV.y))*(1.-smoothstep(tail-.004,tail,abs(rest.x)));
	float lod=max(length(dFdx(UV)*1024.),length(dFdy(UV)*1024.));a*=1.+clamp(log2(max(lod,1.))*.28,0.,1.1);
	ALPHA=clamp((a-cut)/max(fwidth(a),.0001)+.5,0.,1.);if(ALPHA<.02)discard;
	float t=COLOR.r;vec3 c=mix(color*.62,color,smoothstep(0.,.22,t));c=mix(c,tip,smoothstep(.35,1.,t)*.75);
	c*=.72+.62*s.g;c*=.82+.36*rnd;
	float gr=smoothstep(1.-grey*1.15-.12,1.-grey*1.15+.12,fract(rnd*7.3)*.8+s.g*.2);c=mix(c,mix(c,vec3(.60,.58,.55)*(.7+.5*s.g),.35+.65*grey),gr*step(.001,grey));
	ALBEDO=c;AO=mix(.34,1.,smoothstep(0.,.75,COLOR.b*.8+t*.3));AO_LIGHT_AFFECT=.75;
	NORMAL=normalize(FRONT_FACING?NORMAL:-NORMAL);if(dot(NORMAL,VIEW)<0.)NORMAL=normalize(NORMAL+VIEW*(-dot(NORMAL,VIEW)*1.05));ROUGHNESS=.6;TANGENT=normalize(tg);
}
void light(){
	vec3 T=normalize(tg);float nl=dot(NORMAL,LIGHT);float w=clamp((nl+.35)/1.35,0.,1.);
	float tl=dot(T,LIGHT);float df=mix(w,w*sqrt(max(0.,1.-tl*tl)),.6);
	DIFFUSE_LIGHT+=df*ATTENUATION*LIGHT_COLOR/PI;
	vec3 Hv=normalize(LIGHT+VIEW);vec3 T1=normalize(T+NORMAL*.10),T2=normalize(T-NORMAL*.14);
	float s1=pow(sqrt(max(0.,1.-pow(dot(T1,Hv),2.))),130.),s2=pow(sqrt(max(0.,1.-pow(dot(T2,Hv),2.))),34.);
	SPECULAR_LIGHT+=(vec3(.10)*s1+ALBEDO*.55*s2)*gloss*smoothstep(-.1,.4,nl)*ATTENUATION*LIGHT_COLOR;
	float rim=pow(1.-clamp(dot(NORMAL,VIEW),0.,1.),3.)*clamp(dot(-VIEW,LIGHT)+.45,0.,1.);DIFFUSE_LIGHT+=rim*.8*ATTENUATION*LIGHT_COLOR/PI;
}
