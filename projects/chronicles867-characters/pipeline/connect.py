"""Connects the characters to a copy of the game:  python pipeline/connect.py <game folder>
Adds only the lines below, skips what is already there, and stops before writing anything if Astra changed one of the anchors."""
import sys,shutil,pathlib
sys.stdout.reconfigure(encoding="utf-8");sys.stderr.reconfigure(encoding="utf-8")
root=pathlib.Path(sys.argv[1]);G=root/"game";me=pathlib.Path(__file__).resolve().parent.parent
B='preload("res://addons/figures867/bridge.gd")'
E=[ # file, anchor (kept), text put after it, or (old,new)
("interface.gd"," var external=likeness.get_image(id)\n",' if id>=44:\n  var own=%s.player_face(self)\n  if own:external=own\n'%B),
("interface.gd",' if data:btn("מסע חדש",1006,446,360,choose)\n',' btn("יצירת דמות",1006,500 if data else 446,360,func():%s.create(self,menu,choose))\n'%B),
("interface.gd",(' btn("טעינת שמירה",1006,500 if data else 446,',' btn("טעינת שמירה",1006,554 if data else 500,')),
("interface.gd",(' btn("הגדרות",1006,554 if data else 500,',' btn("הגדרות",1006,608 if data else 554,')),
("interface.gd",('btn("מדריך מקשים",1006,554,','btn("מדריך מקשים",1006,608,')),
("interface.gd",(' btn("יציאה",1006,608,',' btn("יציאה",1006,662,')),
("interface.gd",' txt("דמות משחק בדיונית",990,480,270,33,17,MUTED)\n',' btn("עיצוב הדמות",996,540,260,func():%s.create(self,founding,founding))\n'%B),
("interface.gd"," portrait(state.face,1355,21,51)\n",' %s.face_button(self,1355,21,51)\n'%B),
("settlements.gd","func person_card(id):\n",' return %s.historical(self,id)\n'%B),
("settlements.gd",' if s.person>=0 and owner!=PLAYER:btn("כרטיס דמות",992,568,254,func():person_card(s.person))\n',' elif owner!=PLAYER:btn("כרטיס דמות",992,568,254,func():%s.local(self,current,town_view))\n'%B),
("settlements.gd",' header(r,"יחסים %d    •    %s    •    כסף %d"%[rel(r),"מלחמה" if war else ("ברית" if pact else "שלום"),state.money])\n',' btn("כרטיס השליט",1130,206,164,func():%s.ruler(self,r,func():diplomat(r)))\n'%B),
("society.gd",'מעמד בחצר %d   •   שיחות ותפקידים במשחק בדיוניים"%[state.fame,bond.trust,prestige],return_to)\n',' btn("כרטיס הדמות",310,78,170,func():%s.contact(self,key,site,title,owner))\n'%B),
("main.gd",' txt(str(foe_size),285,256,324,99,76,IVORY,1,true)\n',' btn("מי מפקד שם?",355,330,184,func():%s.enemy(self,encounter),false,34,16)\n'%B),
("battle.gd"," equip(user.weapon)\n",' %s.arms(user,arm,fore)\n'%B),
]
text={};nl={}
for f in {e[0] for e in E}:
	raw=(G/f).read_bytes().decode("utf-8");text[f]=raw
done=0
for e in E:
	f=e[0];t=text[f]
	a,b=e[1] if isinstance(e[1],tuple) else (e[1],e[1]+e[2])
	# a file may mix line endings: match either, keep what is there
	for x,y in((a,b),(a.replace("\n","\r\n"),b.replace("\n","\r\n"))):
		if y in t:break
		if t.count(x)==1:text[f]=t.replace(x,y);done+=1;break
	else:sys.exit("STOP, nothing written. Not found once in %s: %s"%(f,a[:90]))
p=G/"export_presets.cfg";c=p.read_text("utf-8")
if "addons/figures867/*.json" not in c:c=c.replace('data/*.json"','data/*.json,addons/figures867/*.json"');assert "figures867" in c
shutil.copytree(me/"godot/addons/figures867",G/"addons/figures867",dirs_exist_ok=True)
for f,t in text.items():(G/f).write_bytes(t.encode("utf-8"))
p.write_text(c,"utf-8",newline="")
for d in(root/"Windows/portraits",root/"portraits"):
	d.mkdir(exist_ok=True)
	for q in sorted((me/"portraits").glob("*.png")):shutil.copy2(q,d)
	shutil.copy2(me/"portraits/set.json",d)
print("connected,",done,"changes")
