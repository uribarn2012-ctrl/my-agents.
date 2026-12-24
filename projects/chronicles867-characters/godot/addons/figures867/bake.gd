extends RefCounted
## Turns the live person (morphs and shaders on the graphics card) into ordinary meshes:
## full()   -> one rigged model with a skeleton, skin picture and vertex colours
## battle() -> light rigid parts with the names and pivots of the battle in the main game
##             Arm0 fits both sides like the game's own arm. Arm0L and Arm0R are the true left and right arms and look better.
var fig;var delta=[];var skin_pic
func _init(f):fig=f
static func _w(a,i):return Vector3(a[i*3],a[i*3+1],a[i*3+2])
## movement of every face point for the present face (what follow() does on the card)
func _regions():
	var n=fig.rig.region.size();delta=[];delta.resize(n);delta.fill(Vector3.ZERO)
	for k in fig.weights:
		var m=fig._mi(k);if m<0:continue
		var b=fig.rig.region_images[m].duplicate();b.convert(Image.FORMAT_RGBAF);var d=b.get_data().to_float32_array();var w=fig.weights[k]
		for i in n:delta[i]+=Vector3(d[i*4],d[i*4+1],d[i*4+2])*w
## every visible part as plain arrays in the modelling pose
func parts():
	_regions();var out=[];skin_pic=fig.compose.get_texture().get_image()
	for n in fig.parts:
		var mi=fig.parts[n]
		if not mi.visible or mi.mesh==null or n in["Cornea","Lashes"]:continue
		var A=mi.mesh.surface_get_arrays(0);var v=A[Mesh.ARRAY_VERTEX].duplicate();var nn=A[Mesh.ARRAY_NORMAL].duplicate();var N=v.size();var c0=A[Mesh.ARRAY_CUSTOM0];var c1=A[Mesh.ARRAY_CUSTOM1];var mt=mi.material_override
		var loose=mi.mesh.get_blend_shape_count()==0
		if not loose:
			var B=mi.mesh.surface_get_blend_shape_arrays(0);var base_v=A[Mesh.ARRAY_VERTEX];var base_n=A[Mesh.ARRAY_NORMAL]
			for i in B.size():
				var w=mi.get_blend_shape_value(i);if absf(w)<.001:continue
				var bv=B[i][Mesh.ARRAY_VERTEX];var bn=B[i][Mesh.ARRAY_NORMAL]
				for k in N:v[k]+=(bv[k]-base_v[k])*w;nn[k]+=(bn[k]-base_n[k])*w
		else:
			var hair=n=="Hair";var sq=hair and float(mt.get_shader_parameter("squash"))>.5;var sc=mt.get_shader_parameter("squash_c") if hair else null;var low=mt.get_shader_parameter("squash_low") if hair else 0.0
			var tm=float(_f(mt,"tame",0.0)) if hair else 0.0;var R=Vector3(.082,.110,.104);var Rq=R*(float(_f(mt,"squash_in",1.0)) if hair else 1.0)
			for k in N:
				if tm>0: # the same two moves as tamed() and pressed() in hair.gdshader
					var e=v[k]-sc;var j=(Vector3(e.x,maxf(e.y,0),e.z)/R).length()
					if j>1.1:var z=lerpf(1.,(1.1+(j-1.1)*(1.-tm))/j,smoothstep(sc.y-.26,sc.y-.12,v[k].y));v[k]=sc+Vector3(e.x*z,e.y*z if e.y>0 else e.y,e.z*z)
				if sq:
					var d=v[k]-sc;var q=(d/Rq).length();var t=smoothstep(low-.05,low,v[k].y);if q>1:v[k]=sc+d*lerpf(1.,(1.+minf(q-1.,.4)*.05)/q,t)
				v[k]+=delta[int(c0[k*4]+.5)]*c0[k*4+3]+delta[int(c0[k*4+1]+.5)]*c1[k*4]+delta[int(c0[k*4+2]+.5)]*c1[k*4+1]
		var puff=mt.get_shader_parameter("puff") if n.begins_with("W_") else 0.0
		if puff:for k in N:v[k]+=nn[k]*puff
		var p={"name":n,"v":v,"n":nn,"uv":A[Mesh.ARRAY_TEX_UV],"rest":A[Mesh.ARRAY_VERTEX],"bones":A[Mesh.ARRAY_BONES],"weights":A[Mesh.ARRAY_WEIGHTS],"loose":loose,"mat":mt}
		_colour(p,A,c0,c1);p.tris=_visible(p,A[Mesh.ARRAY_INDEX],c0,c1);if p.tris.size():out.append(p)
	return out
static func _f(m,k,d):var v=m.get_shader_parameter(k);return d if v==null else v
func _colour(p,A,c0,c1):
	var N=p.v.size();var c=PackedColorArray();c.resize(N);var t=PackedInt32Array();t.resize(N);var m=p.mat;var n=p.name;p.kind="cloth";p.metal=0.0;p.rough=.85
	if n in["Head","Body"]:
		p.kind="skin";p.rough=.6;var W=skin_pic.get_width();var uv=p.uv
		for i in N:c[i]=skin_pic.get_pixel(clampi(int(fposmod(uv[i].x,1)*W),0,W-1),clampi(int(fposmod(uv[i].y,1)*W),0,W-1))
	elif n=="Eyes":
		p.kind="eye";p.rough=.2;var iris=fig.eye_mat.get_shader_parameter("iris");iris=iris if iris else Color("47280f");var ctr={};var cnt={}
		for i in N:var s=signf(p.v[i].x);ctr[s]=ctr.get(s,Vector3.ZERO)+p.v[i];cnt[s]=cnt.get(s,0)+1
		for i in N:var s=signf(p.v[i].x);var d=p.v[i]-ctr[s]/cnt[s];var r=Vector2(d.x,d.y).length();c[i]=Color(.86,.82,.78) if d.z<=0 or r>.0066 else (Color(.02,.015,.012) if r<.0026 else iris)
	elif n in["Hair","Beard","Brows"]:
		p.kind="hair";var a=_f(m,"color",Color.BLACK);var b=_f(m,"tip",a);var g=_f(m,"grey",0.0);var tc=A[Mesh.ARRAY_COLOR]
		for i in N:var q=a.lerp(b,tc[i].r*.7)*(.8+.35*tc[i].g);c[i]=q.lerp(Color(.6,.58,.55),g if fposmod(tc[i].g*7.3,1.)>1.-g else g*.3);c[i].a=1
	elif n.begins_with("G_"):
		var tint=m.get_shader_parameter("tint");var ks=m.get_shader_parameter("mat");var tc=A[Mesh.ARRAY_COLOR];p.kind="gear";p.metal=.9 if ks[0]==10 or ks[0]==4 else 0.0;p.rough=.35 if p.metal>0 else .8
		for i in N:var s=clampi(int(tc[i].r*8+.5),0,3);c[i]=tint[s];t[i]=s
	else:
		var kd=int(_f(m,"kind",0));var a=_f(m,"color_a",Color.GRAY);var ta=_f(m,"trim_a",a).lerp(_f(m,"trim_b",a),.45);var hw=_f(m,"hem_w",0.0);var cw=_f(m,"cuff_w",0.0);var nw=_f(m,"neck_w",0.0);var cl=_f(m,"collar",.02);p.metal=.75 if kd==4 or(kd in[5,6] and _f(m,"metal_tone",1.0)>.5) else 0.0;p.rough=.45 if p.metal>0 or kd==2 else .9
		var sk=_f(m,"skirt_on",0.0)>.5;var sy=_f(m,"skirt_y",0.0);var sc=_f(m,"skirt",a);var pat=_f(m,"pattern_on",0.0)*.18;var b=_f(m,"color_b",a);a=a.lerp(b,pat)
		for i in N:
			var on=kd<4 and((hw>0 and c0[i*4+3]<hw and c0[i*4+3]>-.02) or(cw>0 and c1[i*4+1]<cw) or(nw>0 and c1[i*4]-cl<nw));var low=sk and c0[i*4+1]<sy and c1[i*4+3]<.5;c[i]=ta if on else(sc if low else a);t[i]=1 if on else(2 if low else 0)
	p.c=c;p.slot=t
## leaves out what the shaders hide: skin under cloth, cloth above the collar, hair under a hat
func _visible(p,idx,c0,c1):
	var N=p.v.size();var off=PackedByteArray();off.resize(N);var m=p.mat;var n=p.name
	if n in["Head","Body"] and c0!=null and c0.size():
		var H={};for k in["hide_trunk","hide_y","hide_x","hide_waist","hide_arm","hide_leg","hide_foot"]:H[k]=fig.skin_mat.get_shader_parameter(k)
		for i in N:
			var y=c0[i*4+1]
			if c1[i*4+1]>.5:off[i]=int(c1[i*4]<H.hide_arm)
			elif c1[i*4+2]>.5:off[i]=int(y>H.hide_leg or y<H.hide_foot)
			else:off[i]=int((c0[i*4+3]<H.hide_trunk and(y<H.hide_y or absf(c0[i*4])>H.hide_x)) or y<H.hide_waist)
	elif n.begins_with("W_"):
		var cl=_f(m,"collar",.02);var sp=_f(m,"span",Vector2(9,9));var ov=_f(m,"over",Vector4.ZERO)
		for i in N:
			var trunk=c1[i*4+3]<.5;var y=c0[i*4+1];off[i]=int(c1[i*4]<cl-.004 or(trunk and y>sp.x+.02 and y<sp.y-.012) or(ov.w>.5 and trunk and y>ov.x+.03 and c1[i*4]>ov.z))
	elif n=="Hair" and _f(m,"clip_on",0.0)>.5:
		var cp=m.get_shader_parameter("clip_plane");for i in N:off[i]=int(p.rest[i].dot(Vector3(cp.x,cp.y,cp.z))>cp.w)
	var o=PackedInt32Array()
	for i in range(0,idx.size(),3):
		if not(off[idx[i]] and off[idx[i+1]] and off[idx[i+2]]):o.append(idx[i]);o.append(idx[i+1]);o.append(idx[i+2])
	return o
func _mat(name_,pic=null,metal=0.0,rough=.85):
	var s=StandardMaterial3D.new();s.resource_name=name_;s.vertex_color_use_as_albedo=pic==null;s.metallic=metal;s.roughness=rough;s.cull_mode=BaseMaterial3D.CULL_DISABLED
	if pic:s.albedo_texture=ImageTexture.create_from_image(pic)
	return s
## Full model: skeleton with the same bone names, for cut scenes and close views.
func full():
	var root=Node3D.new();root.name="Figure";var sk=Skeleton3D.new();sk.name="Skeleton";root.add_child(sk);var rg=fig.rig;var hb=rg.bones.find("head")
	for i in rg.bones.size():sk.add_bone(rg.bones[i]);sk.set_bone_parent(i,rg.parents[i])
	for i in rg.bones.size():sk.set_bone_rest(i,fig.skel.get_bone_rest(i));sk.set_bone_pose_position(i,fig.skel.get_bone_rest(i).origin)
	var pic;var strands=load("res://addons/figures867/tex/strands.png").get_image();if strands.is_compressed():strands.decompress()
	strands.convert(Image.FORMAT_RGBA8);var d=strands.get_data();for i in range(0,d.size(),4):var a=d[i];d[i]=255;d[i+1]=255;d[i+2]=255;d[i+3]=a
	var hair=ImageTexture.create_from_image(Image.create_from_data(strands.get_width(),strands.get_height(),false,Image.FORMAT_RGBA8,d))
	for p in parts():
		if pic==null:pic=skin_pic.duplicate();pic.resize(1024,1024,Image.INTERPOLATE_LANCZOS)
		var A=[];A.resize(Mesh.ARRAY_MAX);var N=p.v.size();A[Mesh.ARRAY_VERTEX]=p.v;A[Mesh.ARRAY_NORMAL]=_unit(p.n);A[Mesh.ARRAY_TEX_UV]=p.uv;A[Mesh.ARRAY_INDEX]=p.tris
		if p.kind!="skin":A[Mesh.ARRAY_COLOR]=_linear(p.c)
		if p.loose:
			var b=PackedInt32Array();b.resize(N*4);var w=PackedFloat32Array();w.resize(N*4)
			for i in N:b[i*4]=hb;w[i*4]=1.0
			A[Mesh.ARRAY_BONES]=b;A[Mesh.ARRAY_WEIGHTS]=w
		else:A[Mesh.ARRAY_BONES]=p.bones;A[Mesh.ARRAY_WEIGHTS]=p.weights
		var m=ArrayMesh.new();m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A);var mt=_mat(p.name,pic if p.kind=="skin" else null,p.metal,p.rough)
		if p.kind=="hair":mt.albedo_texture=hair;mt.vertex_color_use_as_albedo=true;mt.transparency=BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR;mt.alpha_scissor_threshold=.35
		m.surface_set_material(0,mt);var mi=MeshInstance3D.new();mi.name=p.name;mi.mesh=m;sk.add_child(mi);mi.skeleton=NodePath("..");mi.skin=sk.create_skin_from_rest_transforms()
	for q in sk.get_children():q.owner=root
	sk.owner=root;return root
## glb files keep vertex colours in linear light. Without this every face and cloth comes out pale.
static func _linear(c):
	var o=c.duplicate();for i in o.size():o[i]=o[i].srgb_to_linear()
	return o
static func _unit(n):
	var o=n.duplicate();for i in o.size():o[i]=o[i].normalized() if o[i].length_squared()>1e-9 else Vector3.UP
	return o
func _drop(bag,p,q,v,nn,pivot,cell,i0,i1,i2):
	var key=["Head",0] if q=="Head" else [p.name,p.slot[i0]]
	if not bag.has(q):bag[q]={}
	if not bag[q].has(key):bag[q][key]={"map":{},"v":[],"n":[],"c":[],"k":[],"i":PackedInt32Array(),"seen":{},"p":p}
	var z=bag[q][key];var id=[]
	for i in[i0,i1,i2]:
		var w=v[i]-pivot;if q=="Thigh":w.x*=.80
		if q=="Arm":w.x=clampf(w.x,-.068,.068) # the game shows this same mesh on both sides
		var kk=[p.name if q=="Head" else "",Vector3i((w/cell).round())];var x=z.map.get(kk,-1)
		if x<0:x=z.v.size();z.map[kk]=x;z.v.append(Vector3.ZERO);z.n.append(Vector3.ZERO);z.c.append(Vector3.ZERO);z.k.append(0)
		z.v[x]+=w;z.n[x]+=nn[i];z.c[x]+=Vector3(p.c[i].r,p.c[i].g,p.c[i].b);z.k[x]+=1;id.append(x)
	if id[0]==id[1] or id[1]==id[2] or id[0]==id[2]:return
	var o=id.duplicate();o.sort();if z.seen.has(o):return
	z.seen[o]=true;z.i.append_array(PackedInt32Array(id))
## Bends both arms so that the closed hand is exactly where the battle hangs the weapon: 0.46 below and 0.30 in front of the shoulder.
func _reach(B):
	var S=fig.skel;var at=func(n):return S.get_bone_global_pose(B.call(n)).origin
	var s=1.77/(at.call("head").y+.20)
	for sd in["_l","_r"]:
		var a=at.call("upperarm"+sd);var e=at.call("lowerarm"+sd);var h=at.call("hand"+sd);var palm=(h-e).normalized()*.085;var l1=a.distance_to(e);var l2=e.distance_to(h+palm)
		var goal=a+Vector3(.012*signf(a.x),(1.35-a.y*s)-.46,.30)/s;var d=minf(a.distance_to(goal),(l1+l2)*.995);var dir=(goal-a).normalized()
		var c=(l1*l1+d*d-l2*l2)/(2*d);var back=Vector3(signf(a.x)*.25,0,-1);back=(back-dir*back.dot(dir)).normalized();var elbow=a+dir*c+back*sqrt(maxf(0,l1*l1-c*c))
		_aim("upperarm"+sd,e-a,elbow-a,B);e=at.call("lowerarm"+sd);h=at.call("hand"+sd);_aim("lowerarm"+sd,h-e,a+dir*d-e,B)
func _aim(n,from,to,B):
	var S=fig.skel;var i=B.call(n);var g=S.get_bone_global_pose(i).basis;var par=S.get_bone_global_pose(S.get_bone_parent(i)).basis
	S.set_bone_pose_rotation(i,(par.inverse()*Basis(Quaternion(from.normalized(),to.normalized()))*g).get_rotation_quaternion());S.force_update_all_bone_transforms()
static func _mirror(src):
	var o={}
	for k in src:
		var z=src[k].duplicate(true);var f=Vector3(-1,1,1)
		for i in z.v.size():z.v[i]*=f;z.n[i]*=f
		for i in range(0,z.i.size(),3):var t=z.i[i+1];z.i[i+1]=z.i[i+2];z.i[i+2]=t
		o[k]=z
	return o
## Light parts. Same names, pivots and +Z facing as art/forge.glb, so the battle code can use them as they are.
func battle(side=0):
	var rg=fig.rig;var S=fig.skel
	var B=func(n):return rg.bones.find(n)
	for q in[["upperarm",Vector3(.0,0,-.62)],["lowerarm",Vector3(-1.05,0,.10)],["hand",Vector3(0,0,0)],["thigh",Vector3.ZERO]]:
		for sd in[["_l",1.],["_r",-1.]]:var i=B.call(q[0]+sd[0]);if i>=0:S.set_bone_pose_rotation(i,Quaternion.from_euler(Vector3(q[1].x,q[1].y*sd[1],q[1].z*sd[1])))
	fig.curl(.85);S.force_update_all_bone_transforms();_reach(B);var G=[];var J=[]
	for i in rg.bones.size():var g=S.get_bone_global_pose(i);J.append(g.origin);G.append(g*fig.skin.get_bind_pose(i))
	var top=J[B.call("head")].y+.20;var s=1.77/top
	var group=[];for n in rg.bones:group.append("Head" if n in["head","neck_01"] else("Arm" if n in["upperarm_l","lowerarm_l","hand_l"] or(n.ends_with("_l") and "_0" in n) else("Thigh" if n=="thigh_l" else("Shin" if n in["calf_l","foot_l","ball_l"] else("" if n.ends_with("_r") and not n.begins_with("clavicle") else "Torso")))))
	# where the battle hangs each part on the body, seen from the front (+Z). One mesh serves both sides, so limbs are centred on their joint.
	var pivot={"Torso":Vector3.ZERO,"Head":Vector3(0,1.48,0),"Arm":Vector3(J[B.call("upperarm_l")].x*s+.012,1.35,J[B.call("upperarm_l")].z*s),"Thigh":Vector3(J[B.call("thigh_l")].x*s+.008,.88,0),"Shin":Vector3(J[B.call("calf_l")].x*s,.48,.06)}
	var bag={}   # part -> material key -> clustered geometry
	var hl=fig.skin_mat.get_shader_parameter("hide_leg");var bare=not(fig.parts.has("W_trousers") and fig.parts.W_trousers.visible)
	if bare:fig.skin_mat.set_shader_parameter("hide_leg",9.0) # the battle cuts a long skirt at the knee, so it needs whole legs
	var all=parts();fig.skin_mat.set_shader_parameter("hide_leg",hl)
	for p in all:
		var N=p.v.size();var v=PackedVector3Array();v.resize(N);var nn=PackedVector3Array();nn.resize(N);var g=PackedStringArray();g.resize(N);var top_cloth=p.name.begins_with("W_") and not p.name in["W_trousers","W_shoes","W_boots"]
		var hm=G[B.call("head")]
		for i in N:
			if p.loose:v[i]=hm*p.v[i]*s;nn[i]=hm.basis*p.n[i];g[i]="Head"
			else:
				var a=Vector3.ZERO;var b=Vector3.ZERO;var best=0.0;var bi=0
				for k in 4:
					var w=p.weights[i*4+k];if w<=0:continue
					var x=p.bones[i*4+k];a+=G[x]*p.v[i]*w;b+=G[x].basis*p.n[i]*w;if w>best:best=w;bi=x
				v[i]=a*s;nn[i]=b;var q=group[bi]
				if top_cloth and(q in["Thigh","Shin"] or(q=="" and(rg.bones[bi].begins_with("thigh") or rg.bones[bi].begins_with("calf") or rg.bones[bi].begins_with("foot")))):q="Torso"
				if p.name in["W_cloak","W_mantle","W_cape","W_stole"]:q="Torso"
				g[i]=q
				if q=="Torso" and top_cloth and v[i].y<.58:v[i].y=.58 # long skirts stop at the knee so that the legs can swing
		var over=.013 if p.name in["W_jerkin","W_lamellar","W_mail","W_vest"] else(.022 if p.name in["W_cloak","W_mantle","W_cape","W_stole"] else 0.0)
		if over>0:for i in N:v[i]+=nn[i].normalized()*over # outer layers stay above the simplified inner ones
		var cell=.015 if p.kind in["cloth"] else(.0085 if p.name=="Head" else(.006 if p.name in["Eyes","Brows"] else(.021 if p.kind=="hair" else(.013 if p.kind=="gear" else .024))))
		for t in range(0,p.tris.size(),3):
			var i0=p.tris[t];var i1=p.tris[t+1];var i2=p.tris[t+2]
			# a triangle on a joint goes to both parts, so that no gap opens when the limb swings
			for q in([g[i0]] if g[i0]==g[i1] and g[i1]==g[i2] else([g[i0],g[i1]] if g[i2] in[g[i0],g[i1]] else [g[i0],g[i2]])):
				if q in["Arm",""] and p.name in["W_jerkin","W_vest","W_lamellar"]:q="Torso" # short shoulder caps belong to the body
				if q=="Arm" and top_cloth and minf(v[i0].y,minf(v[i1].y,v[i2].y))>1.31:_drop(bag,p,"Torso",v,nn,pivot.Torso,cell,i0,i1,i2) # shoulders stay closed under a raised arm
				if q=="Arm" and "Torso" in[g[i0],g[i1],g[i2]]:_drop(bag,p,"ArmL",v,nn,pivot.Arm,cell,i0,i1,i2);continue
				if q=="" and top_cloth and minf(v[i0].y,minf(v[i1].y,v[i2].y))>1.31:q="Torso"
				if q=="" or(q=="Torso" and top_cloth and v[i0].y<=.58 and v[i1].y<=.58 and v[i2].y<=.58):continue
				_drop(bag,p,q,v,nn,pivot[q],cell,i0,i1,i2)
				if q=="Arm":_drop(bag,p,"ArmL",v,nn,pivot.Arm,cell,i0,i1,i2)
	var root=Node3D.new();root.name="BattleFigure";var faces=0
	if bag.has("ArmL"):bag.ArmR=_mirror(bag.ArmL)
	for q in["Torso","Head","Thigh","Shin","Arm","ArmL","ArmR"]:
		if not bag.has(q):continue
		var m=ArrayMesh.new()
		for key in bag[q]:
			var z=bag[q][key];if z.i.size()<3:continue
			var A=[];A.resize(Mesh.ARRAY_MAX);var v=PackedVector3Array();var n=PackedVector3Array();var c=PackedColorArray();var uv=PackedVector2Array();var mean=Vector3.ZERO
			for i in z.v.size():var k=float(z.k[i]);v.append(z.v[i]/k);n.append(z.n[i].normalized() if z.n[i].length()>1e-6 else Vector3.UP);var x=z.c[i]/k;c.append(Color(x.x,x.y,x.z));uv.append(Vector2(v[-1].x+v[-1].z,v[-1].y)*2.);mean+=x
			mean/=z.v.size();A[Mesh.ARRAY_VERTEX]=v;A[Mesh.ARRAY_NORMAL]=n;A[Mesh.ARRAY_TEX_UV]=uv;A[Mesh.ARRAY_INDEX]=z.i;if q=="Head":A[Mesh.ARRAY_COLOR]=_linear(c)
			m.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,A);faces+=z.i.size()/3;var mt=_mat(str(key[0])+str(key[1]),null,0.0 if q=="Head" else z.p.metal,.75 if q=="Head" else z.p.rough)
			if q!="Head":mt.vertex_color_use_as_albedo=false;mt.albedo_color=Color(mean.x,mean.y,mean.z)
			m.surface_set_material(m.get_surface_count()-1,mt)
		var mi=MeshInstance3D.new();mi.name=q.left(3)+str(side)+q.substr(3) if q.begins_with("Arm") else q+str(side);mi.mesh=m;root.add_child(mi);mi.owner=root
	fig.relax();root.set_meta("faces",faces);return root
static func write(root,path):
	var g=GLTFDocument.new();var st=GLTFState.new();if g.append_from_scene(root,st)!=OK:return false
	return g.write_to_filesystem(st,ProjectSettings.globalize_path(path))==OK
