shader_type spatial;
render_mode specular_schlick_ggx;
uniform sampler2D albedo_tex:source_color,filter_linear_mipmap_anisotropic;
uniform sampler2D mask1:filter_linear_mipmap;uniform sampler2D mask2:filter_linear_mipmap;uniform sampler2D marks:hint_default_black,filter_linear_mipmap;
uniform sampler2D noise:repeat_enable,filter_linear_mipmap_anisotropic;
uniform float age=0.0;uniform float scar=0.0;uniform float wet=.0;
float ht(vec2 uv){
	vec4 b=texture(noise,uv*46.);float pores=b.r*.55+texture(noise,uv*95.).g*.45;
	float l=dot(texture(albedo_tex,uv).rgb,vec3(.4,.4,.2));
	return pores*.00016+l*mix(.0016,.0034,age)-texture(marks,uv).r*scar*.0012;}
uniform float hide_trunk=-1.;uniform float hide_y=9.;uniform float hide_x=0.;uniform float hide_waist=-9.;uniform float hide_arm=-9.;uniform float hide_leg=9.;uniform float hide_foot=0.;
varying vec4 ca;varying vec4 cb;
void vertex(){ca=CUSTOM0;cb=CUSTOM1;}
// cloth covers these parts, so the skin below is not drawn
void fragment(){
	if(cb.y>.5){if(cb.x<hide_arm)discard;}else if(cb.z>.5){if(ca.y>hide_leg||ca.y<hide_foot)discard;}else if((ca.w<hide_trunk&&(ca.y<hide_y||abs(ca.x)>hide_x))||ca.y<hide_waist)discard;
	vec3 alb=texture(albedo_tex,UV).rgb;ALBEDO=alb;
	vec4 m=texture(mask1,UV);
	// bump from height without tangents (Mikkelsen)
	vec3 dpx=dFdx(VERTEX),dpy=dFdy(VERTEX);float h=ht(UV);float hx=ht(UV+dFdx(UV))-h,hy=ht(UV+dFdy(UV))-h;
	vec3 r1=cross(dpy,NORMAL),r2=cross(NORMAL,dpx);float det=dot(dpx,r1);
	vec3 g=sign(det)*(hx*r1+hy*r2);NORMAL=normalize(abs(det)*NORMAL-g);
	ROUGHNESS=clamp(.56-m.b*.20-m.a*.05+(texture(noise,UV*46.).b-.5)*.16-wet*.2,.2,1.);
	SPECULAR=.42;
}
// soft skin: red light travels further past the shadow edge (works in every renderer and with a transparent background)
void light(){
	float nl=dot(NORMAL,LIGHT);vec3 wr=vec3(.42,.20,.12);vec3 d=clamp((vec3(nl)+wr)/((1.+wr)*(1.+wr)),0.,1.);
	float th=pow(clamp(dot(VIEW,-LIGHT),0.,1.),3.)*.12;vec3 att=mix(vec3(ATTENUATION),pow(vec3(max(ATTENUATION,.0001)),vec3(.62,.92,1.)),.7)*step(.0001,ATTENUATION);
	DIFFUSE_LIGHT+=(d+th*vec3(1.,.3,.15))*att*LIGHT_COLOR/PI*1.0;
	vec3 H=normalize(VIEW+LIGHT);float nh=max(dot(NORMAL,H),0.),nv=max(dot(NORMAL,VIEW),.001),n=max(nl,0.);float a=ROUGHNESS*ROUGHNESS,a2=a*a;float q=nh*nh*(a2-1.)+1.;float D=a2/(PI*q*q);
	float k=(ROUGHNESS+1.)*(ROUGHNESS+1.)/8.;float G=1./((n*(1.-k)+k)*(nv*(1.-k)+k)*4.);float F=.03+.97*pow(1.-max(dot(H,VIEW),0.),5.);SPECULAR_LIGHT+=D*G*F*n*ATTENUATION*LIGHT_COLOR;
}
