extends RefCounted
## Connects the cards to the main game. "g" is the game node (main.gd). Reads the game's own fields and never changes its files.
const People=preload("res://addons/figures867/people.gd");const Card=preload("res://addons/figures867/ui/person_card.gd")
static func _show(g,mode,data,extra,done):
	g.reset_ui(mode)
	var c=Card.new();g.ui.add_child(c);c.set_anchors_preset(Control.PRESET_TOP_LEFT);c.position=Vector2.ZERO;c.size=Vector2(1440,810)
	c.extra_for=historical_extra.bind(g);c.closed.connect(done);c.open(data,extra);return c
## call as the first line of person_card(id):  return Bridge.historical(self,id)
static func historical(g,id):return _show(g,"person",People.card(id),historical_extra(id,g),g.book)
static func historical_extra(id,g):
	id=int(id)
	var site=g.sites[int(g.people[id][3])];var st=g.state;var m=st.people.get(id,{"visits":0,"day":-1})
	var gift=func():
		st.money-=12;st.relations[site.realm]=g.rel(site.realm)+5;m.visits+=1;m.day=int(st.time);st.people[id]=m;g.log_event("תשורה בחצר • "+g.people[id][0]);g.person_card(id)
	return {"relation":g.rel(site.realm),"relation_text":"היחס של חצר "+str(site.realm),"facts":[["מקום",site.title],["מפגשים",str(m.visits)]],"actions":[
		["הענקת תשורה, 12 כסף",gift,st.at!=site.id or m.day==int(st.time) or st.money<12],
		["הצגת המקום במפה",func():g.center_on(site.pos);g.map_view(),false],["דיפלומטיה",func():g.diplomat(site.realm),false]]}
## A ruler, noble or commander from audience(). key is the text key the game already makes ("office/..", "leader/..", "court/..").
## The same key always gives the same face, name and clothes, so nothing has to be saved.
static func contact(g,key,site,title,owner):
	if key.begins_with("court/") and site.person>=0 and owner==site.realm:return historical(g,site.person)
	var bond=g.state.contacts.get(key,{"trust":0});var data=People.card(key,{"culture":site.culture,"title":title,"realm":str(owner),"place":site.title})
	if data.sex=="f":
		for w in{"ברון ":"ברונית ","וסאל ":"וסאלית ","ראש הכפר":"ראשת הכפר","מפקד ":"מפקדת ","שליט ":"שליטה "}.keys():
			if String(data.title).begins_with(w):data.title={"ברון ":"ברונית ","וסאל ":"וסאלית ","ראש הכפר":"ראשת הכפר","מפקד ":"מפקדת ","שליט ":"שליטה "}[w]+data.title.substr(w.length());break
	return _show(g,"person",data,{"relation":g.rel(owner),"facts":[["אמון אישי",str(bond.trust)]]},g.audience)
## battle.glb of one person -> {"Torso0":mesh,"Head0":..,"Thigh0":..,"Shin0":..,"Arm0":..}, already turned to face -Z like field.models
static func battle_parts(path):
	var d=GLTFDocument.new();var st=GLTFState.new();var out={}
	if d.append_from_file(path,st)!=OK:return out
	var root=d.generate_scene(st)
	for m in root.find_children("*","MeshInstance3D",true,false):
		var f=ArrayMesh.new()
		for i in m.mesh.get_surface_count():
			var a=m.mesh.surface_get_arrays(i)
			for k in[Mesh.ARRAY_VERTEX,Mesh.ARRAY_NORMAL]:
				var p=a[k]
				for j in p.size():p[j]*=Vector3(-1,1,-1)
				a[k]=p
			a[Mesh.ARRAY_TANGENT]=null;f.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES,a);f.surface_set_material(i,m.mesh.surface_get_material(i))
		out[String(m.name)]=f
	for k in["Torso0","Head0","Thigh0","Shin0","Arm0","Arm0L","Arm0R"]:if not out.has(k):out[k]=ArrayMesh.new() # never a missing key
	root.free();return out
## The player's own person, made in the editor. Files live in user://characters/<identity.id>/ and stay valid for old saves.
static var _faces={}
static func _who(g):return g.hero if g.mode=="found" else g.state.get("identity",{})
static func _file(who,name):
	var id=str(who.get("id","")).validate_filename();var p="user://characters/%s/%s"%[id,name];return p if id!="" and FileAccess.file_exists(p) else ""
## picture for portrait(id,..) when id>=44, or null when the player did not use the editor
static func player_face(g):
	var p=_file(_who(g),"portrait_512.png");if p=="":return null
	if not _faces.has(p):var im=Image.load_from_file(p);if im==null or im.is_empty():return null
	if not _faces.has(p):var im=Image.load_from_file(p);im.generate_mipmaps();_faces[p]=ImageTexture.create_from_image(im)
	return _faces[p]
## the player's card, or null when the player did not use the editor
static func player(g):
	var p=_file(_who(g),"character.json");if p=="":return null
	var ch=JSON.parse_string(FileAccess.get_file_as_string(p));if not ch is Dictionary:return null
	return _show(g,"person",People.mine(ch,{"age":g.state.age}),{"facts":[["תהילה",str(g.state.fame)],["כסף",str(int(g.state.money))]]},g.map_view)
static func player_parts(g):var p=_file(_who(g),"battle.glb");return battle_parts(p) if p!="" else {}
