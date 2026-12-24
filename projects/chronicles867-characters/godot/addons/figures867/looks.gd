extends RefCounted
## A "look" is a plain Dictionary: easy to save as JSON and to send to the main game. This file fills, checks and invents looks.
const C=preload("res://addons/figures867/catalog.gd")
const OUTFIT={"cut":"tunic","fabric":"wool","main":"7a2a20","second":"c9a35a","trim_c":"2c3550","under":"dcd2ba","pattern":"","trim":"","gold":0.0,"belt":true,"legs":"4a4038","cloak":"","cloak_c":"3a4a3a","armour":"","armour_c":"6f6d6a","head":"","head_c":"d9d0bd","jewels":[],"wear":0.2}
const BASE={"v":1,"sex":"m","age":28,"culture":0,"role":"commoner","race":[1.0,0.0,0.0],"face":{},"shape":{},"body":{"height":0.0,"fat":0.0,"muscle":0.0,"shoulders":0.0,"hips":0.0},"tone":0.15,"ruddy":0.25,"freckles":0.0,"lip":0.3,"dirt":0.0,"hair":"crop","hair_c":"3d2615","grey":-1.0,"beard":"","brow":"soft","eyes":"47280f","scar":"","paint":"","paint_c":"141012","outfit":OUTFIT}
static func _s(v,d):return v if v is String else d
static func _n(v,d,a,b):return clampf(float(v),a,b) if (v is float or v is int) and is_finite(v) else d
static func _hex(v,d):return v if v is String and Color.html_is_valid(v) else d
## Accepts any Dictionary, also one read from a file, and returns a complete safe look.
static func normalize(src):
	var o=BASE.duplicate(true)
	if not src is Dictionary:return o
	o.sex="f" if src.get("sex")=="f" else "m";o.age=int(_n(src.get("age"),28,0,95));o.culture=int(_n(src.get("culture"),0,0,10));o.role=_s(src.get("role"),"commoner")
	if src.get("race") is Array and src.race.size()==3:
		var r=[];var t=0.0
		for x in src.race:r.append(_n(x,0.0,0,1));t+=r[-1]
		if t>.01:o.race=[r[0]/t,r[1]/t,r[2]/t]
	if src.get("face") is Dictionary:
		for k in C.FACE:if src.face.has(k):o.face[k]=_n(src.face[k],0.0,-C.FACE[k][4],C.FACE[k][4])
	if src.get("shape") is Dictionary:
		for k in C.SHAPES:if src.shape.has(k):o.shape[k]=_n(src.shape[k],0.0,0,1)
	if src.get("body") is Dictionary:for k in o.body:o.body[k]=_n(src.body.get(k),0.0,-1,1)
	for k in["tone","ruddy","freckles","lip","dirt"]:o[k]=_n(src.get(k),o[k],0,1)
	o.grey=_n(src.get("grey"),-1.0,-1,1)
	var hs=C.HAIR_M if o.sex=="m" else C.HAIR_F
	o.hair=src.hair if src.get("hair") in hs else ("crop" if o.sex=="m" else "wavylong");o.beard=src.beard if o.sex=="m" and src.get("beard") in C.BEARDS and src.beard is String else "";o.brow=src.brow if src.get("brow") is String and src.brow in C.BROWS else "soft"
	for k in["hair_c","eyes","paint_c"]:o[k]=_hex(src.get(k),o[k])
	o.scar=_s(src.get("scar"),"") if _s(src.get("scar"),"") in C.SCARS else "";o.paint=_s(src.get("paint"),"") if _s(src.get("paint"),"") in C.PAINTS else ""
	var f=src.get("outfit")
	if f is Dictionary:
		var q=o.outfit
		for k in["main","second","trim_c","under","legs","cloak_c","armour_c","head_c"]:q[k]=_hex(f.get(k),q[k])
		for p in[["cut",C.CUTS],["fabric",C.FABRICS],["pattern",C.PATTERNS],["trim",C.TRIMS],["cloak",C.CLOAKS],["armour",C.ARMOURS],["head",C.HEADS]]:
			var v=f.get(p[0]);if v is String and p[1].has(v):q[p[0]]=v
		if not o.sex in C.CUTS[q.cut][1]:q.cut="longtunic" if o.sex=="f" else "tunic"
		q.belt=bool(f.get("belt",true));q.wear=_n(f.get("wear"),.2,0,1);q.gold=_n(f.get("gold"),0.0,0,1);q.jewels=[]
		if f.get("jewels") is Array:for j in f.jewels:if j is String and C.JEWELS.has(j) and not j in q.jewels and q.jewels.size()<6:q.jewels.append(j)
	return o
static func weights(l):
	var w={};var a=float(l.age)
	for k in l.face:
		var v=l.face[k];if absf(v)>.004:w[C.FACE[k][2] if v>0 else C.FACE[k][1]]=absf(v)
	for k in l.shape:w[k]=l.shape[k]
	if a>22:w["old"]=pow(clampf((a-22)/66.,0,1),1.1)
	if a<19:
		var t=clampf((19-a)/9.,0,1);var b=clampf((10-a)/9.,0,1);w["child"]=t*(1-b);w["baby"]=b
	w["asian"]=l.race[1];w["african"]=l.race[2]
	var B=l.body;w["fat" if B.fat>0 else "thin"]=absf(B.fat);w["muscle" if B.muscle>0 else "slim"]=absf(B.muscle);w["shoulders"]=B.shoulders;w["hips"]=B.hips
	return w
static func height(l):return 1.0+l.body.height*.065
static func grey(l):return l.grey if l.grey>=0 else clampf((l.age-40)/34.,0,1)
static func _pick(r,a):return a[r.randi()%a.size()]
static func dye(r,hex,j=1.0):
	var c=Color(hex);return Color.from_hsv(fposmod(c.h+r.randfn(0,.012)*j,1),clampf(c.s*(1+r.randfn(0,.13)*j),0,1),clampf(c.v*(1+r.randfn(0,.12)*j),.04,.96)).to_html(false)
## A believable face: small variation everywhere plus a few strong features, so that people stay easy to tell apart.
static func random_face(r,strength=1.0):
	var f={};var keys=C.FACE.keys()
	for k in keys:f[k]=clampf(r.randfn(0,C.FACE[k][3]*.85)*strength,-C.FACE[k][4],C.FACE[k][4])
	for i in 7:var k=keys[r.randi()%keys.size()];var s=signf(f[k]) if absf(f[k])>.02 else (1.0 if r.randf()<.5 else -1.0);f[k]=clampf(s*r.randf_range(.5,.9)*C.FACE[k][4]*minf(strength,1)*(.62 if k.begins_with("eye") or k.begins_with("mouth") else 1.0),-C.FACE[k][4],C.FACE[k][4])
	f.forehead_h=clampf(f.forehead_h*.6-.12,-1,.3);f.head_w=clampf(f.head_w,-.45,.45)
	return f
static func person_face(r,sex):
	var f=random_face(r)
	if sex=="f":for k in["jaw","chin_w","brow_ridge","nose_h","neck_w"]:f[k]=clampf(f[k]*.7-.12,-1,1)
	return f
## n ready faces for the picker, chosen to differ from one another as much as possible
static func faces(r,sex,n):
	var pool=[];for i in n*7:pool.append({"face":person_face(r,sex),"shape":random_shape(r)})
	var out=[pool.pop_front()]
	while out.size()<n:
		var best=0;var far=-1.0
		for i in pool.size():
			var near=INF;for o in out:near=minf(near,distance(pool[i],o))
			if near>far:far=near;best=i
		out.append(pool.pop_at(best))
	return out
## how different two faces are: 0 the same person, about 1 two strangers
static func distance(a,b):
	var d=0.0;for k in C.FACE:d+=pow((a.face.get(k,0.0)-b.face.get(k,0.0))/C.FACE[k][4],2)
	for k in C.SHAPES:d+=1.5*pow(a.shape.get(k,0.0)-b.shape.get(k,0.0),2)
	return sqrt(d/C.FACE.size())*1.6
static func random_shape(r):
	var n=C.SHAPES.keys();var a=_pick(r,n);var o={a:r.randf_range(.35,.9)};var b=_pick(r,n);if b!=a:o[b]=r.randf_range(0,.4)
	return o
## opt: sex, age, role, or "look" keys that must stay
static func random(culture,seed_value,opt={}):
	var r=RandomNumberGenerator.new();r.seed=hash(seed_value);var F=C.FIT[clampi(culture,0,10)];var l=BASE.duplicate(true);l.culture=clampi(culture,0,10)
	l.sex=opt.get("sex","f" if r.randf()<.35 else "m");l.age=int(opt.get("age",clampi(int(r.randfn(36,11)),18,74)));l.role=opt.get("role",_pick(r,["commoner","commoner","merchant","warrior","noble"]))
	var m=l.sex=="m";var black=l.culture==3 and r.randf()<.3 or l.culture==6 and r.randf()<.12;if black:F=F.duplicate();F.race=[.12,0,.88];F.tone=[.66,.98];F.hm=["coils","crop","halo"];F.hf=["coils","rows","halo"];F.hair=["שחור"];F.eyes=["חום כהה","חום"]
	var mix=[];for x in F.race:mix.append(maxf(0,x+(r.randfn(0,.07) if x>0 and x<1 else 0.0)))
	var tt=mix[0]+mix[1]+mix[2];l.race=[mix[0]/tt,mix[1]/tt,mix[2]/tt]
	l.face=person_face(r,l.sex);l.shape=random_shape(r)
	l.tone=r.randf_range(F.tone[0],F.tone[1]);l.ruddy=r.randf_range(.1,.65)*(1.-l.tone*.6);l.freckles=r.randf_range(.3,.8) if l.tone<.10 and r.randf()<.22 else 0.0;l.lip=r.randf_range(.2,.45)+(0.0 if m else .12)
	var B=l.body;B.height=clampf(r.randfn(0,.4),-1,1);B.fat=clampf(r.randfn(.0,.38)+(.12 if l.role in["merchant","noble"] else -.1),-.8,1);B.muscle=clampf(r.randfn(.0,.3)+(.45 if l.role=="warrior" else 0.0),-.6,1);B.shoulders=clampf(r.randfn(0,.35),-.8,.9);B.hips=clampf(r.randfn(0,.3),-.7,.8)
	l.hair=_pick(r,F.hm if m else F.hf);l.hair_c=dye(r,C.HAIR_COLORS[_pick(r,F.hair)],.7);l.eyes=dye(r,C.EYE_COLORS[_pick(r,F.eyes)],.7);l.brow=_pick(r,["soft","thick","thick","heavy"] if m else ["thin","soft","soft","thick"])
	if m:
		if l.age>42 and r.randf()<.24:l.hair="balding"
		l.beard=_pick(r,F.bm) if l.age>19 else ""
		if l.age>50 and l.beard in["","stubble"] and r.randf()<.6:l.beard=_pick(r,["short","full"])
	if r.randf()<(.34 if l.role=="warrior" else .06):l.scar=_pick(r,["cheek","brow","lip","nose","claw"])
	if l.culture==8 and r.randf()<.6:l.paint="tilak" if m else "bindi";l.paint_c="b5381e"
	elif l.culture in[3,6] and r.randf()<(.15 if m else .5):l.paint="kohl";l.paint_c="0c0a0a"
	elif l.culture==9 and not m and r.randf()<.5:l.paint="huadian";l.paint_c="b8261c"
	elif l.culture==3 and not m and r.randf()<.3:l.paint="chin";l.paint_c="26384a"
	l.dirt=r.randf_range(0,.35) if l.role in["commoner","warrior"] else 0.0
	dress(l,r);return l
## clothes for a role, from what fits the culture
static func dress(l,r):
	var F=C.FIT[l.culture];var m=l.sex=="m";var o=OUTFIT.duplicate(true);var rich=l.role in["noble","ruler","merchant"];var top=l.role in["noble","ruler"]
	o.cut=_pick(r,F.cm if m else F.cf);var ds=F.dyes.duplicate();for i in range(ds.size()-1,0,-1):var j=r.randi()%(i+1);var t=ds[i];ds[i]=ds[j];ds[j]=t
	o.main=dye(r,ds[0]) if rich or r.randf()<.6 else dye(r,_pick(r,F.light+["8a7a5e","6a5a44"]));o.second=dye(r,_pick(r,F.light) if r.randf()<.55 else ds[1]);o.trim_c=dye(r,ds[2]);o.under=dye(r,_pick(r,F.light),.5);o.cloak_c=dye(r,ds[3]);o.legs=dye(r,_pick(r,["4a4038","3a3028","5a4c3a","6a5a44","34363a"]));o.head_c=dye(r,_pick(r,F.light) if r.randf()<.6 else ds[4])
	o.fabric="silk" if top and r.randf()<.75 else _pick(r,["wool","wool","linen"] if l.culture in[0,1,2,5] else ["linen","linen","wool"])
	if o.cut in["bare","shawl","chestwrap"]:o.fabric="silk" if top else "linen"
	o.trim=_pick(r,F.trims) if rich or r.randf()<.4 else "";o.pattern=_pick(r,F.patterns) if rich or r.randf()<.3 else "";o.gold=1.0 if top and r.randf()<.7 else 0.0;o.wear={"commoner":.55,"warrior":.4,"merchant":.12}.get(l.role,.03)
	if r.randf()<(.6 if top else .3):o.cloak=_pick(r,F.cloaks)
	if l.role=="warrior":
		if o.cut in["robe","siderobe","longtunic","arabrobe","shawl","habit"] and r.randf()<.8:o.cut="caftan" if l.culture in[5,6,9] else "tunic"
		if o.cut!="bare" and r.randf()<.8:o.armour=_pick(r,F.arm)
		if r.randf()<.42:o.head=_pick(r,F.helm)
		o.armour_c=dye(r,_pick(r,["6f6d6a","7c7468","5c5a58"] if o.armour in["mail","lamellar","scale"] and r.randf()<.75 else ["5a3420","7a4a28","3a2418"]),.6)
		o.cloak="cloak" if r.randf()<.3 and "cloak" in F.cloaks else ""
	elif top:o.head=_pick(r,F.noble_m if m else F.noble_f) if r.randf()<(.95 if l.role=="ruler" else .6) else ""
	elif r.randf()<.65:o.head=_pick(r,F.headm if m else F.headf)
	if o.head=="turban" or o.head=="turbanbig":if r.randf()<.55:o.head_c=dye(r,_pick(r,["ece4d2","e2d6ba"]),.4)
	var jl=F.jm if m else F.jf;var n=(2 if top else 1 if rich else 0)+(1 if r.randf()<.35 else 0)
	for i in n:if jl.size():var j=_pick(r,jl);if not j in o.jewels:o.jewels.append(j)
	if o.cut=="apron" and not "broochoval" in o.jewels:o.jewels.append("broochoval")
	if o.cloak!="cloak":o.jewels.erase("broochdisc");o.jewels.erase("broochring")
	l.outfit=o
static func random_name(culture,sex,seed_value):var r=RandomNumberGenerator.new();r.seed=hash([seed_value,"name"]);return _pick(r,(C.NAMES_M if sex=="m" else C.NAMES_F)[clampi(culture,0,10)])
