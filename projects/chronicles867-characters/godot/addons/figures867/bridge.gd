extends RefCounted
## Connects the cards to the main game. "g" is the game node (main.gd). Reads and updates the game's own fields. pipeline/connect.py adds the calls.
const People=preload("res://addons/figures867/people.gd");const Card=preload("res://addons/figures867/ui/person_card.gd")
static func _show(g,mode,data,extra,done):
	g.reset_ui(mode)
	var c=Card.new();g.ui.add_child(c);c.set_anchors_preset(Control.PRESET_TOP_LEFT);c.position=Vector2.ZERO;c.size=Vector2(1440,810)
	c.extra_for=historical_extra.bind(g,done);c.closed.connect(done);c.open(data,extra);return c
## call as the first line of person_card(id):  return Bridge.historical(self,id)
static func historical(g,id,back=null):back=back if back else g.book;return _show(g,"person",People.card(id),historical_extra(id,g,back),back)
static func historical_extra(id,g,back=null):
	id=int(id)
	var site=g.sites[int(g.people[id][3])];var st=g.state;var m=st.people.get(id,{"visits":0,"day":-1})
	var gift=func():
		st.money-=12;st.relations[site.realm]=g.rel(site.realm)+5;m.visits+=1;m.day=int(st.time);st.people[id]=m;g.log_event("תשורה בחצר • "+g.people[id][0]);historical(g,id,back)
	return {"relation":g.rel(site.realm),"relation_text":"היחס של חצר "+str(site.realm),"facts":[["מקום",site.title],["מפגשים",str(m.visits)]],"actions":[
		["הענקת תשורה, 12 כסף",gift,st.at!=site.id or m.day==int(st.time) or st.money<12],
		["הצגת המקום במפה",func():g.center_on(site.pos);g.map_view(),false],["דיפלומטיה",func():g.diplomat(site.realm),false]]}
## A ruler, noble or commander from audience(). key is the text key the game already makes ("office/..", "leader/..", "court/..").
## The same key always gives the same face, name and clothes, so nothing has to be saved.
static func contact(g,key,site,title,owner,back=null):
	if key.begins_with("court/"): # one ruler, one face: also when the talk is in a town the realm has conquered
		if site.person>=0 and owner==site.realm:return historical(g,site.person,back if back else g.audience)
		for s in g.sites:if s.realm==owner and s.person>=0:return historical(g,s.person,back if back else g.audience)
	var facts=[];if g.state.contacts.has(key):facts.append(["אמון אישי",str(g.state.contacts[key].trust)])
	var extra={"facts":facts};if g.sites.any(func(s):return s.realm==owner):extra.relation=g.rel(owner)
	var data=People.card(key,{"culture":site.culture,"title":title,"realm":str(g.realm(owner)),"place":site.title})
	if data.sex=="f":
		for w in{"ברון ":"ברונית ","וסאל ":"וסאלית ","ראש הכפר":"ראשת הכפר","מפקד ":"מפקדת ","ראש השודדים":"ראשת השודדים","ראש השיירה":"ראשת השיירה","שליט ":"שליטה "}.keys():
			if String(data.title).begins_with(w):data.title={"ברון ":"ברונית ","וסאל ":"וסאלית ","ראש הכפר":"ראשת הכפר","מפקד ":"מפקדת ","ראש השודדים":"ראשת השודדים","ראש השיירה":"ראשת השיירה","שליט ":"שליטה "}[w]+data.title.substr(w.length());break
	return _show(g,"person",data,extra,back if back else g.audience)
## the noble or village head of one settlement
static func local(g,id,back):
	var s=g.sites[id];var o=g.state.towns[id].owner;return contact(g,"office/%d/%s"%[id,o],s,("ראש הכפר" if s.type==1 else "ברון")+" • "+s.title,o,back)
## the ruler of a realm: the historical one when there is one
static func ruler(g,realm,back):
	var at=null
	for s in g.sites:
		if s.realm!=realm:continue
		if s.person>=0:return historical(g,s.person,back)
		if at==null:at=s
	return contact(g,"court/"+realm,at if at else g.sites[g.current],"שליט • "+realm,realm,back)
## whoever leads the force in front of the player
static func enemy(g,back):
	if g.encounter_site>=0:
		var h=g.sites[g.encounter_site].person;return historical(g,h,back) if h>=0 else local(g,g.encounter_site,back) # the same person the town screen shows
	var p=g.state.parties[g.battle_id];var s=g.sites[p.home];var t={"שודדי דרכים":"ראש השודדים","שיירה":"ראש השיירה"}.get(p.owner,"מפקד הצבא")
	return contact(g,"leader/"+str(p.id),s,t+" • "+s.title,p.owner,back)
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
	return _show(g,"person",People.mine(ch,{"age":g.state.age}),{"facts":[["תהילה",str(g.state.fame)],["כסף",str(int(g.state.money))]],"actions":[["שינוי הדמות",func():create(g,g.map_view,g.map_view,true),false]]},g.map_view)
static func player_parts(g):var p=_file(_who(g),"battle.glb");return battle_parts(p) if p!="" else {}
## the player's arms in the first person battle
static func arms(user,right,left):
	var p=_file(user.get("identity",{}),"battle.glb");if p=="":return
	var own=battle_parts(p);if own.has("Arm0R"):right.mesh=own.Arm0R;left.mesh=own.Arm0L
## an unseen button over the player's portrait: opens the card, or the editor when the player has no person yet
static func face_button(g,x,y,w):
	var b=Button.new();b.flat=true;b.focus_mode=Control.FOCUS_NONE;b.tooltip_text="הדמות שלי";b.mouse_default_cursor_shape=Control.CURSOR_POINTING_HAND;b.pressed.connect(func():if player(g)==null:create(g,g.map_view,g.map_view,true))
	g.put(b,x,y,w,w)
## The id a finished person is written under. When a saved journey already uses this id and the person was changed, the changed one
## gets a new id, so that the old journey keeps its own face. now: the running journey is the one being changed, its autosave does not count.
static func own_id(g,d,now):
	var p=_file(d,"character.json");if p=="" or JSON.parse_string(FileAccess.get_file_as_string(p))==JSON.parse_string(JSON.stringify(d)):return d.id
	for n in DirAccess.get_files_at("user://"):
		if n.get_extension()!="sav" or(now and n==g.autoslot+".sav"):continue
		var f=FileAccess.open("user://"+n,FileAccess.READ);var s=f.get_var(false) if f else null
		if s is Dictionary and s.get("identity") is Dictionary and s.identity.get("id")==d.id:return "p_%08x"%hash(d.id+str(Time.get_unix_time_from_system())+str(Time.get_ticks_usec()))
	return d.id
## The editor inside the game. back: where "back" leads, then: where to go once the person is ready.
## now=true also gives the person to the journey that is already running.
static func create(g,back,then,now=false):
	var who=g.state.get("identity",{}) if now else load("res://identity.gd").incoming();var p=_file(who,"character.json");var ch=JSON.parse_string(FileAccess.get_file_as_string(p)) if p!="" else null
	g.reset_ui("creator");var e=load("res://addons/figures867/editor/main.tscn").instantiate();e.home=back;e.first=ch;e.own_id=func(d):return own_id(g,d,now)
	e.use=func(c):
		_faces.clear()
		if now:
			var i=load("res://identity.gd").normalize(c);var st=g.state;if st.get("house")=="בית "+str(st.hero):st.house="בית "+i.name
			st.identity=i;st.hero=i.name;st.age=i.age;st.face=i.portrait;g.save_game(g.autoslot)
		then.call()
	g.ui.add_child(e);e.set_anchors_preset(Control.PRESET_TOP_LEFT);e.position=Vector2.ZERO;e.size=Vector2(1440,810);return e
