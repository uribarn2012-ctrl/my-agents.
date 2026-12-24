shader_type spatial;
render_mode cull_disabled,depth_prepass_alpha;
uniform sampler2D tex:filter_linear_mipmap;uniform vec3 color:source_color=vec3(.03,.02,.015);
void fragment(){ALBEDO=color;ALPHA=smoothstep(.1,.8,texture(tex,UV).a);ROUGHNESS=.8;SPECULAR=.2;}
