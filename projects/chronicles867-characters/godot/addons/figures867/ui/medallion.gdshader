shader_type canvas_item;
// round portrait with a thin twisted gold ring
uniform vec3 ground:source_color=vec3(.13,.20,.25);uniform vec3 gold:source_color=vec3(.83,.67,.38);uniform float lit=0.;
void fragment(){vec2 p=(UV-.5)*2.;float r=length(p);vec4 c=texture(TEXTURE,UV*vec2(.92)+vec2(.04,.02));float px=fwidth(r)*1.2;vec3 g=ground*(1.25-.6*r);vec3 o=mix(g,c.rgb,c.a);float a=atan(p.y,p.x);float ring=smoothstep(.90-px,.90+px,r);vec3 rc=gold*(.62+.38*sin(a*46.+r*60.))*(1.+lit*.5);o=mix(o,rc,ring);COLOR=vec4(o,smoothstep(1.,1.-px*1.5,r));}
