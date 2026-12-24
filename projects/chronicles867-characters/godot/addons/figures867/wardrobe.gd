extends RefCounted
## Turns the choices of an outfit into cloth layers and gear for figure.gd
static func layers(l):
	var o=l.outfit;var W=[];var G=[];var m=l.sex=="m";var tr=o.trim if o.trim!="" else "plain";var tw=1.0 if o.trim!="" else 0.0;var gem="8c1c22"
	var ta=Color(o.trim_c).darkened(.12).to_html(false);var B={"cloth":o.fabric,"color_a":o.main,"color_b":o.second,"color_c":o.trim_c,"trim":tr,"trim_a":ta,"trim_b":o.second,"trim_c":o.main if o.trim!="gems" else "1f6a4a","trim_gold":o.gold,"pattern_gold":o.gold*.8,"wear":o.wear,"under":o.under,"under2":o.trim_c}
	if o.pattern!="":B.pattern=o.pattern;B.pattern_size={"roundel":.26,"check":.26,"stripes":.20,"scroll":.24,"star":.20,"flower":.26,"cross":.22,"lozenge":.11,"dots":.15,"chevron":.13}[o.pattern]
	var mk=func(g,x):var q=B.duplicate();q.g=g;q.merge(x,true);return q
	var legs={"g":"trousers","cloth":"wool","color_a":o.legs,"wear":o.wear};var shoe={"g":"shoes","cloth":"leather","color_a":"3d2817","wear":o.wear};var boot={"g":"boots","cloth":"leather","color_a":"33210f","wear":o.wear}
	if l.culture==0 and m:legs.wraps=1.0;legs.wrap_c=Color(o.under).darkened(.15).to_html(false)
	var leather=Color("3a2214").lerp(Color(o.legs),.2).to_html(false);var metal="d6a548" if o.gold>.5 else ("c2c0ba" if o.wear<.2 else "a8743c")
	var belt={"g":"belt","cloth":"belt","color_a":leather,"color_b":metal,"pattern_on":1.0 if o.wear<.45 else .3,"trim":"plait"};var sash={"g":"sash","cloth":o.fabric,"color_a":o.trim_c,"color_b":o.second,"wear":o.wear}
	match o.cut:
		"tunic":W=[legs,shoe,mk.call("tunic",{"neck_type":1,"collar":.028,"neck_w":.028*tw,"cuff_w":.036*tw,"hem_w":.042*tw})];if o.belt:W.append(belt)
		"longtunic":W=[shoe,mk.call("gown",{"neck_type":1 if m else 0,"collar":.022,"neck_w":.034*tw,"cuff_w":.042*tw,"hem_w":.065*tw,"clavi":.030*tw if l.culture==4 else 0.0})];if o.belt:W.append(belt)
		"caftan":W=[legs,boot,mk.call("caftan",{"neck_type":3,"collar":.012,"neck_w":.034*tw,"cuff_w":.044*tw,"hem_w":.034*tw,"arm_w":.034*tw,"arm_at":.17})];if o.belt:W.append(belt)
		"sidecaftan":W=[legs,boot,mk.call("caftan",{"neck_type":4,"collar":.0,"neck_w":.016,"cuff_w":.036*tw,"hem_w":.034*tw})];if o.belt:W.append(belt)
		"robe":W=[shoe,mk.call("robe",{"neck_type":2,"layers":2.0,"neck_w":.036,"cuff_w":.055*tw,"hem_w":.05*tw}),sash]
		"siderobe":W=[boot,mk.call("robe",{"neck_type":4,"collar":.0,"neck_w":.014,"cuff_w":0.0,"hem_w":0.0}),belt]
		"arabrobe":W=[shoe,mk.call("robe",{"neck_type":1,"collar":.014,"neck_w":.024*tw,"cuff_w":.034*tw,"hem_w":.034*tw,"arm_w":.042,"arm_at":.18,"trim_gold":maxf(o.gold,.6 if l.role in["noble","ruler"] else 0.0)})];if o.belt:W.append(sash)
		"highgown":W=[shoe,mk.call("highgown",{"neck_type":5,"collar":.012,"neck_w":.026,"cuff_w":.05*tw,"skirt_on":1.0,"skirt":o.trim_c,"skirt_y":9.0,"layers":1.0}),{"g":"highsash","cloth":"silk","color_a":o.second,"wear":0.0}]
		"apron":W=[shoe,mk.call("gown",{"neck_type":0,"collar":.03,"cuff_w":.034*tw,"hem_w":0.0,"cloth":"linen","color_a":o.under,"pattern_on":0.0,"straps":1.0,"strap_c":o.main,"trim_b":o.second}),mk.call("apron",{"hem_w":.045*tw,"neck_w":.0})]
		"layered":W=[shoe,mk.call("gown",{"neck_type":0,"collar":.018,"color_a":o.trim_c,"pattern_on":0.0,"hem_w":.05*tw,"cuff_w":.03*tw,"trim_a":o.main}),mk.call("tunic",{"neck_type":0,"collar":.034,"neck_w":.03*tw,"cuff_w":.05*tw,"hem_w":.06*tw,"outer":true}),belt]
		"bare","shawl":W=[mk.call("longwrap" if l.culture!=10 else "wrap",{"hem_w":.05*tw}),sash];if l.culture==10 and l.role=="commoner":W[0].g="wrap"
		"chestwrap":W=[mk.call("longwrap",{"hem_w":.06*tw}),mk.call("chestwrap",{"color_a":o.second,"color_b":o.main,"hem_w":.03*tw})]
		"habit":W=[shoe,mk.call("robe",{"neck_type":0,"collar":.0,"neck_w":0.0,"cuff_w":0.0,"hem_w":0.0,"cloth":"wool","pattern_on":0.0}),{"g":"belt","cloth":"belt","color_a":"8a7450","pattern_on":0.0},{"g":"cape","cloth":"wool","color_a":Color(o.main).darkened(.12).to_html(false),"wear":o.wear}]
		"clergy":W=[shoe,mk.call("gown",{"color_a":o.under,"neck_type":0,"collar":.0,"clavi":.026,"cuff_w":.03,"pattern_on":0.0}),{"g":"mantle","cloth":"silk","color_a":o.main,"color_b":o.second,"pattern":o.pattern if o.pattern!="" else "plain","pattern_gold":o.gold,"hem_w":.04,"trim":tr,"trim_a":ta,"trim_b":o.second,"trim_gold":o.gold},{"g":"stole","cloth":"wool","color_a":"efe9da","color_b":"3a1616","pattern":"cross","pattern_size":.16}]
	if o.cut=="shawl" and o.cloak=="":W.append(mk.call("stole",{"color_a":o.second,"color_b":o.main,"hem_w":.03*tw}))
	if o.armour!="":
		var a={"g":{"mail":"mail","lamellar":"lamellar","scale":"lamellar","leather":"jerkin","quilt":"vest"}[o.armour],"cloth":o.armour,"color_a":o.armour_c,"wear":o.wear*.8,"collar":.03,"lace":o.trim_c,"metal_tone":clampf(1.3-Color(o.armour_c).s*2.4,0,1)}
		if o.armour in["leather","lamellar","scale"]:a.merge({"neck_w":.014,"cuff_w":.014,"hem_w":.018,"trim":"plain","trim_a":leather,"trim_b":leather},true)
		if o.armour=="quilt":a.merge({"neck_type":1,"neck_w":.02,"hem_w":.03,"trim_a":ta,"trim_b":ta},true)
		W=W.filter(func(q):return not q.g in["belt","sash","chestwrap"] and not q.get("outer",false));W.append(a);var b=belt.duplicate();b.g="warbelt";W.append(b)
	if o.cloak!="" and not(o.cut=="clergy" or o.cut=="habit"):
		W.append({"g":o.cloak,"cloth":"wool" if o.fabric=="wool" else o.fabric,"color_a":o.cloak_c,"color_b":o.second,"pattern":"check" if o.pattern=="check" else ("plain" if o.gold<.5 or o.pattern=="" else o.pattern),"pattern_size":.26,"pattern_gold":o.gold*.8,"trim":tr,"trim_a":ta,"trim_b":o.second,"trim_gold":o.gold,"hem_w":.032*tw,"wear":o.wear})
		if o.cloak=="cloak" and not("broochring" in o.jewels or "broochdisc" in o.jewels):G.append({"n":"jewel_broochdisc","tint":[metal,gem]})
	var steel=o.armour_c if o.armour in["mail","lamellar","scale"] else "6f6d6a";var hc=o.head_c
	if o.head!="":
		var g={"n":"hat_"+o.head}
		match o.head:
			"helm","helmspec":g.tint=[steel,metal if o.gold>.5 else "86827a"]
			"helmmail","helmsteppe":g.tint=[steel,metal,"6f6d6a","7a1c18"]
			"circlet","diadem","crown","stemma","mukuta","khmer","pins":pass
			"temple":g.tint=["c2c0ba" if o.gold<.5 else "d6a548",hc]
			"veilband":g.tint=[hc,"d6a548"]
			"furhat":g.tint=[hc,"4a3422"]
			"futou","kanmuri":g.tint=["17151b","17151b","e8e0cc"]
			_:g.tint=[hc,o.trim_c]
		if o.head in["veil","headscarf","hood","turban","turbanbig"]:g.mat=[("silk" if o.fabric=="silk" else "linen") if o.head!="hood" else "wool","linen"]
		if o.head in["veil","headscarf","veilband"] and tw>0:g.edge_w=.014;g.edge_a=ta;g.edge_b=o.second;g.edge_gold=o.gold;g.trim=tr
		G.append(g)
	var sleeves=not o.cut in["bare","shawl","chestwrap"] or o.armour in["mail","quilt"]
	for j in o.jewels:
		if j=="armlet" and sleeves:continue # it would sink into the sleeve
		var g={"n":("hat_" if j in["earhoop","eardrop","earmoon","nosering"] else "jewel_")+j}
		if j=="hammer" or j=="armring" or j=="broochring" or (j in["earhoop","earmoon","amulet","cross"] and o.gold<.5):g.tint=["c2c0ba",gem if j!="broochring" else "c2c0ba"]
		elif j in["beads","beads3"]:g.mat=["glass","glass","glass","glass"];g.tint=[o.trim_c,"c98a2a",o.second,"2f5a7a"]
		elif j=="broochoval":g.mat=["metal","glass","glass","glass"];g.tint=["b98a44","c98a2a","2f5a7a","e8dcc0"]
		G.append(g)
	return [W,G]
