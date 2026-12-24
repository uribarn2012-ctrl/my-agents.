extends Node3D
## One person, built from a plain Dictionary ("look"). Used by the editor, the portraits, the cards and the export.
const DIR="res://addons/figures867/"
const RACES=["ca","as","af"]
var sex="";var look={};var weights={}
var skel:Skeleton3D;var rig;var skin:Skin
var parts={}            # name -> MeshInstance3D
var skin_mat:ShaderMaterial;var eye_mat:ShaderMaterial;var lash_mat:ShaderMaterial;var cornea_mat:ShaderMaterial
var hair_mat:ShaderMaterial;var beard_mat:ShaderMaterial;var brow_mat:ShaderMaterial;var followers=[]
var compose:SubViewport;var compose_mat:ShaderMaterial
var region_tex:Texture2DArray
static var _rt={};static var _means
static var _cache={}
static func res(p):
	if not _cache.has(p):_cache[p]=load(DIR+p)
	return _cache[p]
func _init():
	skel=Skeleton3D.new();skel.name="Skeleton";add_child(skel)
	compose=SubViewport.new();compose.size=Vector2i(2048,2048);compose.disable_3d=true;compose.render_target_update_mode=SubViewport.UPDATE_ONCE;add_child(compose)
	var r=ColorRect.new();r.size=Vector2(2048,2048);compose_mat=ShaderMaterial.new();compose_mat.shader=res("shaders/skin_compose.gdshader");r.material=compose_mat;compose.add_child(r)
	skin_mat=ShaderMaterial.new();skin_mat.shader=res("shaders/skin.gdshader")
	eye_mat=ShaderMaterial.new();eye_mat.shader=res("shaders/eye.gdshader");eye_mat.set_shader_parameter("tex",res("tex/eye_brown.png"))
	lash_mat=ShaderMaterial.new();lash_mat.shader=res("shaders/card.gdshader");lash_mat.set_shader_parameter("tex",res("tex/lashes.png"))
	cornea_mat=ShaderMaterial.new();cornea_mat.shader=res("shaders/cornea.gdshader")
	for n in["hair_mat","beard_mat","brow_mat"]:
		var m=ShaderMaterial.new();m.shader=res("shaders/hair.gdshader");m.set_shader_parameter("strands",res("tex/strands.png"));set(n,m);followers.append(m)
	beard_mat.set_shader_parameter("gloss",.3);brow_mat.set_shader_parameter("gloss",.1);brow_mat.set_shader_parameter("cut",.42)
	for m in[skin_mat,compose_mat]:m.set_shader_parameter("noise",res("tex/noise.png"))
func _ready():skin_mat.set_shader_parameter("albedo_tex",compose.get_texture())
func part(n,mesh,mat=null):
	var mi=parts.get(n)
	if mi==null:mi=MeshInstance3D.new();mi.name=n;skel.add_child(mi);parts[n]=mi;mi.custom_aabb=AABB(Vector3(-1.2,-.1,-1.2),Vector3(2.4,2.6,2.4)) # children are far shorter than the source model
	mi.mesh=mesh;mi.skeleton=NodePath("..");mi.skin=skin
	if mat:mi.material_override=mat
	return mi
func set_sex(s):
	if s==sex:return
	sex=s;rig=res("mesh/rig_%s.res"%s)
	skel.clear_bones();skin=Skin.new()
	for i in rig.bones.size():skel.add_bone(rig.bones[i]);skel.set_bone_parent(i,rig.parents[i]);skin.add_bind(i,Transform3D())
	if not _rt.has(s):var t=Texture2DArray.new();t.create_from_images(rig.region_images);_rt[s]=t
	region_tex=_rt[s]
	for m in followers:m.set_shader_parameter("region",region_tex)
	part("Head",res("mesh/head_%s.res"%s),skin_mat);part("Body",res("mesh/body_%s.res"%s),skin_mat);part("Eyes",res("mesh/eyes_%s.res"%s),eye_mat);part("Cornea",res("mesh/cornea_%s.res"%s),cornea_mat);part("Lashes",res("mesh/lashes_%s.res"%s),lash_mat)
	for k in["mask1","mask2"]:
		if ResourceLoader.exists(DIR+"tex/%s_%s.png"%[k,s]):for m in[skin_mat,compose_mat]:m.set_shader_parameter(k,res("tex/%s_%s.png"%[k,s]))
func joint(i):
	var p=rig.joints[i];var nb=rig.bones.size()
	for k in weights:var m=_mi(k);if m>=0:p+=rig.joint_delta[m*nb+i]*weights[k]
	return p
var _mindex={}
func _mi(k):
	if _mindex.get("_s")!=sex:
		_mindex={"_s":sex}
		for i in rig.morphs.size():_mindex[rig.morphs[i]]=i
	return _mindex.get(k,-1)
func set_weights(w):
	weights={}
	for k in w:if absf(w[k])>.001:weights[k]=w[k]
	for n in parts:_apply_shapes(parts[n])
	var J=[]
	for i in rig.bones.size():J.append(joint(i))
	for i in J.size():
		var p=rig.parents[i];var t=Transform3D(Basis(),J[i]-(J[p] if p>=0 else Vector3.ZERO));skel.set_bone_rest(i,t);skel.set_bone_pose_position(i,t.origin)
		skin.set_bind_pose(i,Transform3D(Basis(),-J[i]))
	var ai=PackedInt32Array();var aw=PackedFloat32Array()
	for k in weights:
		var m=_mi(k)
		if m>=0 and ai.size()<96:ai.append(m);aw.append(weights[k])
	relax()
	active=[ai,aw]
	for m in followers:_push_active(m)
## Natural standing pose: arms closer to the body, soft elbows and fingers. amount 0 = the modelling pose.
func relax(amount=1.0):
	for q in[["upperarm",Vector3(.03,0,-.11)],["lowerarm",Vector3(.10,0,-.02)],["hand",Vector3(.02,0,-.06)]]:
		for sd in[["_l",1.0],["_r",-1.0]]:
			var i=rig.bones.find(q[0]+sd[0])
			if i>=0:skel.set_bone_pose_rotation(i,Quaternion.from_euler(Vector3(q[1].x,q[1].y*sd[1],q[1].z*sd[1])*amount))
	curl(.20*amount)
## closes the hands: 0 open, .2 at rest, .85 a fist
func curl(a):
	for sd in[["_l",-1.0],["_r",1.0]]:
		for f in["index","middle","ring","pinky"]:
			for k in 3:
				var i=rig.bones.find("%s_0%d%s"%[f,k+1,sd[0]])
				if i>=0:skel.set_bone_pose_rotation(i,Quaternion.from_euler(Vector3(0,0,sd[1]*a*(1.0 if k else .75)*({"index":.85,"middle":1.0,"ring":1.1,"pinky":1.2}[f]))))
var active=[PackedInt32Array(),PackedFloat32Array()]
func _push_active(m):
	var ai=active[0].duplicate();var aw=active[1].duplicate();var n=ai.size();ai.resize(96);aw.resize(96)
	m.set_shader_parameter("active_n",n);m.set_shader_parameter("active_i",ai);m.set_shader_parameter("active_w",aw)
## Free-standing part (hair, beard, hat): follows the face in the shader, moves with the head bone.
func attach(n,mesh,mat):
	var mi=parts.get(n)
	if mesh==null:
		if mi:mi.visible=false
		return null
	if mi==null:mi=MeshInstance3D.new();mi.name=n;skel.add_child(mi);parts[n]=mi
	mi.visible=true;mi.mesh=mesh;mi.material_override=mat;mi.custom_aabb=AABB(Vector3(-1,0,-1),Vector3(2,2.4,2));return mi
const TAME={"straightlong":.6,"wavylong":.6,"shoulder":.55,"backlong":.35}
func set_hair(style,beard,brow):
	hair_on=style!="";hair_mat.set_shader_parameter("tame",TAME.get(style,0.0))
	attach("Hair",res("mesh/hair_%s_%s.res"%[style,sex]) if style!="" else null,hair_mat)
	attach("Beard",res("mesh/beard_%s_m.res"%beard) if beard!="" and sex=="m" else null,beard_mat)
	attach("Brows",res("mesh/brow_%s_%s.res"%[brow,sex]) if brow!="" else null,brow_mat);brow_mat.set_shader_parameter("tail",.0495 if brow in["thin","soft"] else 9.0)
## Clothes: a list of layers, inside to outside. {"g":"tunic", ...shader values}. Textures are given by short name.
const KINDS={"wool":0,"linen":1,"silk":2,"leather":3,"mail":4,"lamellar":5,"scale":6,"quilt":7,"fur":8,"belt":9}
const RELIEF={"leather":"a_leather","mail":"a_mail","lamellar":"a_lamellar","scale":"a_scale","quilt":"a_quilt","fur":"a_fur","belt":"a_leather"}
const ARMOUR=["mail","lamellar","jerkin","vest"]
const NOTCH={"m":[1.425,-.02],"f":[1.31,-.02]}
static var _shader
func cloth_material(L):
	var m=ShaderMaterial.new();m.shader=res("shaders/cloth.gdshader");m.set_shader_parameter("noise",res("tex/noise.png"));var kd=L.get("cloth","wool")
	m.set_shader_parameter("kind",KINDS[kd]);if RELIEF.has(kd):m.set_shader_parameter("relief",res("tex/cloth/%s.png"%RELIEF[kd]))
	m.set_shader_parameter("notch",Vector3(0,NOTCH[sex][0],0));m.set_shader_parameter("ridge",NOTCH[sex][1])
	m.set_shader_parameter("trim",res("tex/cloth/t_plain.png"))
	for k in L:
		var v=L[k]
		match k:
			"g","cloth","outer":pass
			"pattern":m.set_shader_parameter("pattern",res("tex/cloth/m_%s.png"%v));if not L.has("pattern_on"):m.set_shader_parameter("pattern_on",1.0)
			"trim":m.set_shader_parameter("trim",res("tex/cloth/t_%s.png"%v))
			_:m.set_shader_parameter(k,Color(v) if v is String else v)
	return m
func has_garment(g):return ResourceLoader.exists(DIR+"mesh/%s_%s.res"%[g,sex])
func wear(layers):
	for n in parts:if String(n).begins_with("W_"):parts[n].visible=false
	var hide={"hide_trunk":-1.0,"hide_y":9.0,"hide_x":9.0,"hide_waist":-9.0,"hide_arm":-9.0,"hide_leg":9.0,"hide_foot":0.0};var arm=null;var mats=[]
	for L in layers:
		if not has_garment(L.g):push_warning("no garment "+L.g);continue
		var ms=res("mesh/%s_%s.res"%[L.g,sex]);var mt=cloth_material(L);var mi=part("W_"+L.g,ms,mt);mi.visible=true;_apply_shapes(mi);var c=float(L.get("collar",.02));mats.append([L.g,mt,ms])
		if L.g in["cloak","mantle","cape"] and arm:mt.set_shader_parameter("puff",.016)
		if L.g=="chestwrap":mt.set_shader_parameter("puff",.012)
		if ms.has_meta("belt"):mt.set_shader_parameter("belly",ms.get_meta("belt"))
		if L.has("skirt_on") and ms.has_meta("cut"):mt.set_shader_parameter("skirt_y",ms.get_meta("cut"))
		if L.g in["belt","sash","highsash","warbelt"]:mt.set_shader_parameter("belt_h",ms.get_meta("h"));mt.set_shader_parameter("puff",(.011 if sex=="f" else .004) if L.g in["sash","highsash"] else (.006 if sex=="f" else .002))
		elif ms.has_meta("cut"):
			var nt=int(L.get("neck_type",0));hide.hide_trunk=.06
			var y=9.0 if nt in[0,4] else NOTCH[sex][0]-(.125 if nt==1 else .19 if nt==2 else .14);hide.hide_y=y if hide.hide_y>8.9 else maxf(hide.hide_y,y);hide.hide_x=minf(hide.hide_x,.02 if nt==1 else .085)
			hide.hide_arm=maxf(hide.hide_arm,float(ms.get_meta("sleeve"))-.03)
			if L.g in ARMOUR or L.get("outer",false):arm=[ms,c,L.g]
		match L.g:
			"trousers":hide.hide_leg=.13;hide.hide_waist=float(res("mesh/belt_%s.res"%sex).get_meta("y")) if has_garment("belt") else .9
			"shoes":hide.hide_foot=.06
			"boots":hide.hide_foot=.26
			"gown","robe","highgown","longwrap":hide.hide_leg=minf(hide.hide_leg,.35)
			"wrap":hide.hide_leg=minf(hide.hide_leg,.72)
			"chestwrap","apron":hide.hide_waist=float(ms.get_meta("span1"))-.03
	if arm:
		for q in mats:
			if q[0] in["wrap","longwrap"]:q[1].set_shader_parameter("span",Vector2(arm[0].get_meta("hem")-.022,9.0)) # skirt folds stay under the armour
			if q[0]==arm[2] or not q[2].has_meta("cut"):continue
			q[1].set_shader_parameter("over",Vector4(arm[0].get_meta("hem")-.024,arm[0].get_meta("sleeve"),arm[1]+(.045 if arm[2]=="mail" else 0.0),1))
	for i in mats.size():
		if mats[i][2].has_meta("span1") and mats[i][0] in["chestwrap","apron"]:for q in mats:if q[0]!=mats[i][0] and not q[0].contains("belt") and not q[0].contains("sash") and not q[0] in["shoes","boots","stole","cloak","mantle","cape"]:q[1].set_shader_parameter("span",Vector2(mats[i][2].get_meta("span0"),mats[i][2].get_meta("span1")))
	for k in hide:skin_mat.set_shader_parameter(k,hide[k])
## Hats and jewels: {"n":"hat_turban" or "jewel_cross", "tint":[...], ...}. Missing values come from GEAR.
const MATS={"wool":0,"linen":1,"silk":2,"leather":3,"mail":4,"fur":8,"metal":10,"gem":11,"pearl":12,"glass":11,"gauze":14}
const GOLD="d6a548";const SILVER="c2c0ba";const IRON="6f6d6a";const BRONZE="a8743c"
const GEAR={"hat_circlet":["metal"],"hat_fillet":["wool"],"hat_diadem":["metal","pearl","gem"],"hat_crown":["metal","pearl","gem"],"hat_stemma":["metal","pearl","gem","gem"],"hat_cap":["wool","wool"],"hat_skullcap":["wool"],"hat_captall":["wool","wool"],"hat_pointed":["wool","wool"],"hat_furhat":["wool","fur"],
"hat_turban":["linen","wool"],"hat_turbanbig":["linen","wool"],"hat_headwrap":["linen","linen"],"hat_helm":["metal","metal"],"hat_helmmail":["metal","metal","mail"],"hat_helmsteppe":["metal","metal","mail","wool"],"hat_helmspec":["metal","metal"],"hat_veil":["linen"],"hat_veilband":["linen","metal"],"hat_hood":["wool"],"hat_headscarf":["linen","linen"],
"hat_futou":["gauze","gauze"],"hat_kanmuri":["gauze","gauze","wool"],"hat_mukuta":["metal","gem","pearl"],"hat_khmer":["metal","gem","pearl"],"hat_pins":["metal","gem","pearl"],"hat_temple":["metal","wool"]}
const TINTS={"metal":GOLD,"pearl":"efe6da","gem":"8c1c22","wool":"5a2a22","linen":"d9d0bd","mail":IRON,"fur":"5c4330","gauze":"15131a","leather":"4a2e1c","silk":"7a2030"}
## how hair behaves under each head piece: 0 free, 1 pressed flat, 2 pressed and hidden above the rim, 3 hidden
const UNDER={"hat_circlet":1,"hat_fillet":1,"hat_diadem":1,"hat_crown":1,"hat_temple":0,"hat_pins":0,"hat_stemma":1,"hat_veil":1,"hat_veilband":1,"hat_hood":1,"hat_headscarf":3}
static func has_gear(n,sx):return ResourceLoader.exists(DIR+"mesh/%s_%s.res"%[n,sx])
func gear(items):
	for n in parts:if String(n).begins_with("G_"):parts[n].visible=false
	followers=followers.filter(func(m):return not m.has_meta("gear"));var press=0;var plane=null;var lift=0.0;var tight=1.0
	for g in items:
		if not has_gear(g.n,sex) and g.n.begins_with("hat_helm"):g=g.duplicate();g.n="hat_helm" # some helmets were only made for men
		if not has_gear(g.n,sex):push_warning("no gear "+g.n);continue
		var ms=res("mesh/%s_%s.res"%[g.n,sex]);var m=ShaderMaterial.new();m.shader=res("shaders/gear.gdshader");m.set_meta("gear",true);var head=g.n.begins_with("hat_")
		m.set_shader_parameter("noise",res("tex/noise.png"));m.set_shader_parameter("mail",res("tex/cloth/a_mail.png"));m.set_shader_parameter("fur",res("tex/cloth/a_fur.png"));m.set_shader_parameter("on_head",head);m.set_shader_parameter("trim",res("tex/cloth/t_plain.png"))
		var mt=g.get("mat",GEAR.get(g.n,["metal","gem","pearl","gem"]));var ti=g.get("tint",[]);var ki=PackedInt32Array();var cs=PackedColorArray();var c2=PackedColorArray()
		for i in 4:var k=mt[mini(i,mt.size()-1)];ki.append(MATS[k]);cs.append(Color(ti[i]) if i<ti.size() and ti[i] else Color(TINTS.get(k,"888888")));c2.append(Color(g.get("tint2","c9a25a")))
		m.set_shader_parameter("mat",ki);m.set_shader_parameter("tint",cs);m.set_shader_parameter("tint2",c2)
		for k in g:
			match k:
				"n","mat","tint","tint2":pass
				"pattern":m.set_shader_parameter("pattern",res("tex/cloth/m_%s.png"%g[k]));m.set_shader_parameter("pattern_on",1.0)
				"trim":m.set_shader_parameter("trim",res("tex/cloth/t_%s.png"%g[k]))
				_:m.set_shader_parameter(k,Color(g[k]) if g[k] is String else g[k])
		if head:
			m.set_shader_parameter("region",region_tex);followers.append(m);_push_active(m);attach("G_"+g.n,ms,m)
			if not g.n.begins_with("hat_ear") and g.n!="hat_nosering":
				press=maxi(press,UNDER.get(g.n,2))
				lift=maxf(lift,{"hat_kanmuri":.024,"hat_futou":.012}.get(g.n,0.0))
				tight=minf(tight,{"hat_fillet":.93,"hat_circlet":.95,"hat_veil":.82,"hat_veilband":.82,"hat_hood":.84}.get(g.n,1.0))
				if UNDER.get(g.n,2)==2:plane=ms.get_meta("plane")
		else:var mi=part("G_"+g.n,ms,m);mi.visible=true;_apply_shapes(mi)
	if parts.has("Hair"):parts.Hair.visible=parts.Hair.mesh!=null and press<3 and hair_on
	hair_mat.set_shader_parameter("squash",1.0 if press>0 else 0.0);hair_mat.set_shader_parameter("squash_in",tight);hair_mat.set_shader_parameter("clip_on",1.0 if press==2 and plane else 0.0)
	var hc=rig.joints[rig.bones.find("head")];hair_mat.set_shader_parameter("squash_c",Vector3(0,hc.y+.075,hc.z+.012));hair_mat.set_shader_parameter("squash_low",hc.y+(.02 if tight>.9 else -.10))
	if plane:var t=plane[3];var up=Vector3(0,cos(t),-sin(t));hair_mat.set_shader_parameter("clip_plane",Vector4(up.x,up.y,up.z,up.dot(Vector3(0,plane[1],plane[2]))+.004+lift))
var hair_on=true
func hair_color(c,grey=0.0):
	for m in[hair_mat,beard_mat,brow_mat]:m.set_shader_parameter("color",c);m.set_shader_parameter("tip",c.lightened(.10));m.set_shader_parameter("grey",grey)
	compose_mat.set_shader_parameter("hair",c.lerp(Color(.6,.58,.55),grey*.8).darkened(.2));compose.render_target_update_mode=SubViewport.UPDATE_ONCE
	beard_mat.set_shader_parameter("color",c.lerp(Color(.45,.2,.09),.10));brow_mat.set_shader_parameter("color",c.lightened(.05));brow_mat.set_shader_parameter("tip",c.lightened(.12));brow_mat.set_shader_parameter("grey",grey*.6)
func _apply_shapes(mi):
	var m=mi.mesh
	if m==null or not m is ArrayMesh:return
	for i in m.get_blend_shape_count():mi.set_blend_shape_value(i,weights.get(String(m.get_blend_shape_name(i)),0.0))
# ---- colour
const TONES=[Color("e2b99e"),Color("cda283"),Color("b28867"),Color("90644a"),Color("6a4836"),Color("483226"),Color("2f2019")]
static func tone(t):
	var x=clampf(t,0,1)*(TONES.size()-1);var i=mini(int(x),TONES.size()-2);var c=TONES[i].lerp(TONES[i+1],x-i);return c
func paint_skin(p):
	if _means==null:_means=JSON.parse_string(FileAccess.get_file_as_string(DIR+"tex/skin/means.json"))
	var age=float(p.get("age",30));var st=["y","m"] if age<45 else ["m","o"]
	for pr in[["a",st[0]],["b",st[1]]]:
		for i in 3:
			var n="%s_%s_%s"%[sex,pr[1],RACES[i]];compose_mat.set_shader_parameter(pr[0]+str(i),res("tex/skin/%s.webp"%n));var v=_means[n];compose_mat.set_shader_parameter("m"+pr[0]+str(i),Vector3(v[0],v[1],v[2]))
	compose_mat.set_shader_parameter("age",clampf((age-24)/21. if age<45 else (age-45)/27.,0,1))
	skin_mat.set_shader_parameter("age",clampf((age-25)/50.,0,1))
	for k in p:if k!="age":compose_mat.set_shader_parameter(k,p[k])
	compose.render_target_update_mode=SubViewport.UPDATE_ONCE

# ---- whole look
const Looks=preload("res://addons/figures867/looks.gd");const Wardrobe=preload("res://addons/figures867/wardrobe.gd")
const THIN_SCALP={"":.22,"tonsure":.12,"balding":.12,"lock":.16}
## Shows a look. Only what changed since the last call is rebuilt, so sliders stay smooth.
func apply(src):
	var l=Looks.normalize(src);var old=look;look=l;var fresh=old.is_empty() or old.sex!=l.sex;set_sex(l.sex);var ch=func(keys):return fresh or keys.any(func(k):return old[k]!=l[k])
	if ch.call(["face","shape","age","race","body"]):set_weights(Looks.weights(l));scale=Vector3.ONE*Looks.height(l)
	var o=l.outfit;var hs=l.hair
	if o.head in["veil","veilband","hood"]:hs="lowbun" if l.sex=="f" else ("crop" if l.hair!="" else "")
	elif l.sex=="f" and o.head in["turban","turbanbig","headwrap","futou","furhat","pointed"] and hs in["highbun","sidebun","crownbraid"]:hs="lowbun"
	elif o.head in["turban","turbanbig","helmmail","helmsteppe","furhat","captall","kanmuri","futou"] and hs in["topknot","halo","tousled"]:hs="crop" if l.sex=="m" else "lowbun"
	if ch.call(["hair","beard","brow"]) or old.outfit.head!=o.head:set_hair(hs,"" if l.beard=="stubble" else l.beard,l.brow);fresh=fresh or not old.is_empty()
	if ch.call(["hair_c","grey","age","hair"]):hair_color(Color(l.hair_c),Looks.grey(l))
	if ch.call(["age","race","tone","ruddy","freckles","lip","dirt","hair","beard","scar","paint","paint_c","hair_c"]):
		var st={"":0.0,"stubble":.85,"moustache":.12,"droop":.12,"wisp":.12,"goatee":.12}.get(l.beard,.55) if l.sex=="m" else 0.0
		for m in[compose_mat,skin_mat]:m.set_shader_parameter("marks",res("tex/marks/scar_%s_%s.png"%[l.scar,l.sex]) if l.scar!="" else null);m.set_shader_parameter("scar",1.0 if l.scar!="" else 0.0)
		compose_mat.set_shader_parameter("paint_map",res("tex/marks/paint_%s_%s.png"%[l.paint,l.sex]) if l.paint!="" else null);var pc=Color(l.paint_c);pc.a=.9 if l.paint!="" else 0.0
		paint_skin({"age":l.age,"race":Vector3(l.race[0],l.race[1],l.race[2]),"tone":tone(l.tone),"ruddy":l.ruddy,"freckles":l.freckles,"lip":l.lip,"dirt":l.dirt,"stubble":st,"scalp_hair":THIN_SCALP.get(l.hair,1.0),"paint":pc,"tired":clampf(.12+(l.age-20)*.007,.1,.5)})
	if ch.call(["eyes"]):eye_mat.set_shader_parameter("iris",Color(l.eyes))
	if fresh or old.outfit!=o or old.culture!=l.culture or old.role!=l.role:var q=Wardrobe.layers(l);wear(q[0]);gear(q[1])
	elif ch.call(["hair","beard","brow"]):gear(Wardrobe.layers(l)[1])
