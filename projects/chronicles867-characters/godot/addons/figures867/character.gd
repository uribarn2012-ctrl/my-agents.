extends RefCounted
## One person: identity + look + life story. Saved as JSON that the main game can already read (schema 1 fields are unchanged).
const C=preload("res://addons/figures867/catalog.gd");const Looks=preload("res://addons/figures867/looks.gd")
const DIR="user://characters/"
# every text is [male, female]
const FAMILY={"trade":["בית סוחרים","למשפחת סוחרים שחיה על הדרכים","למשפחת סוחרים שחיה על הדרכים"],"farm":["איכרים","למשפחת איכרים שידעה גם שנות רעב","למשפחת איכרים שידעה גם שנות רעב"],"smith":["בעלי מלאכה","לבית נפחים שאש הכבשן לא כבתה בו","לבית נפחים שאש הכבשן לא כבתה בו"],"war":["לוחמים","לבית לוחמים ששירת את אדוני האזור","לבית לוחמים ששירת את אדוני האזור"],"fallen":["אצולה שירדה","לבית אצולה שאיבד את אדמותיו","לבית אצולה שאיבד את אדמותיו"],"orphan":["בלי הורים","להורים שלא הכיר, וגדל אצל זרים","להורים שלא הכירה, וגדלה אצל זרים"]}
const CHILDHOOD={"road":["בדרכים","בילדותו ישן יותר לילות תחת כיפת השמיים מאשר בבית","בילדותה ישנה יותר לילות תחת כיפת השמיים מאשר בבית"],"books":["בין ספרים","הוא למד לקרוא אצל איש דת זקן, דבר נדיר בסביבתו","היא למדה לקרוא אצל איש דת זקן, דבר נדיר בסביבתה"],"field":["בשדות","הוא עבד בשדה מאז שהצליח להחזיק מגל","היא עבדה בשדה מאז שהצליחה להחזיק מגל"],"arms":["באימונים","הוא התאמן בחרב של עץ עד שידיו התקשו","היא התאמנה בחרב של עץ עד שידיה התקשו"],"sea":["ליד המים","הוא גדל בין סירות ורשתות וידע לקרוא את הרוח","היא גדלה בין סירות ורשתות וידעה לקרוא את הרוח"],"court":["בחצר","הוא שירת בחצר ולמד מתי לדבר ומתי לשתוק","היא שירתה בחצר ולמדה מתי לדבר ומתי לשתוק"]}
const EVENT={"raid":["פשיטה","פשיטה שרפה את ביתו, והוא נשבע שלא יהיה חסר אונים שוב","פשיטה שרפה את ביתה, והיא נשבעה שלא תהיה חסרת אונים שוב"],"debt":["חוב","חוב ישן של המשפחה אילץ אותו לעזוב את הכול ולהתחיל מחדש","חוב ישן של המשפחה אילץ אותה לעזוב את הכול ולהתחיל מחדש"],"saved":["הצלה","הוא הציל אדם חשוב מטביעה, ומאז יש מי שזוכר את שמו","היא הצילה אדם חשוב מטביעה, ומאז יש מי שזוכר את שמה"],"plague":["מגפה","מגפה לקחה את רוב הכפר, והוא היה בין המעטים שנשארו","מגפה לקחה את רוב הכפר, והיא הייתה בין המעטים שנשארו"],"duel":["דו־קרב","הוא ניצח בדו־קרב שאיש לא האמין שיצא ממנו חי","היא ניצחה בדו־קרב שאיש לא האמין שתצא ממנו חיה"],"journey":["מסע","הוא יצא למסע ארוך וחזר עם שפות, חברים ואויבים","היא יצאה למסע ארוך וחזרה עם שפות, חברים ואויבים"]}
const ENDING=[["כיום הוא מתפרנס ממסחר ומחפש את העסקה הגדולה.","כיום היא מתפרנסת ממסחר ומחפשת את העסקה הגדולה."],["כיום הוא מעבד חלקת אדמה, אבל מביט אל מעבר לגבעות.","כיום היא מעבדת חלקת אדמה, אבל מביטה אל מעבר לגבעות."],["כיום הוא משכיר את חרבו, ובוחר בקפידה למי.","כיום היא משכירה את חרבה, ובוחרת בקפידה למי."]]
const ROLE_OF=["merchant","commoner","warrior"]
static func _k(r,d):var a=d.keys();return a[r.randi()%a.size()]
static func create(culture,seed_value,opt={}):
	var r=RandomNumberGenerator.new();r.seed=hash([seed_value,"life"]);var bg=int(opt.get("background",r.randi()%3));var o=opt.duplicate();o.role=ROLE_OF[bg]
	if not o.has("age"):o.age=clampi(int(r.randfn(29,8)),18,60)
	var l=Looks.random(culture,seed_value,o)
	return {"schema":1,"id":"p_%08x"%(hash([seed_value,"id"])&0xffffffff),"name":Looks.random_name(culture,l.sex,seed_value),"age":l.age,"portrait":46,"background":bg,"culture":culture,"home":r.randi()%C.HOMES[culture].size(),"story":{"family":_k(r,FAMILY),"childhood":_k(r,CHILDHOOD),"event":_k(r,EVENT)},"look":l}
static func normalize(src):
	var d=create(0,"empty");if not src is Dictionary:return d
	d.look=Looks.normalize(src.get("look"));d.culture=clampi(int(src.get("culture",0)),0,10);d.look.culture=d.culture;d.age=clampi(int(src.get("age",d.look.age)),18,85);d.look.age=d.age
	for k in["id","name"]:if src.get(k) is String and src[k].strip_edges()!="":d[k]=src[k].strip_edges().left(40)
	d.id=d.id.validate_filename().replace(".","_");d.background=clampi(int(src.get("background",0)),0,2);d.portrait=clampi(int(src.get("portrait",46)),44,49);d.home=posmod(int(src.get("home",0)),C.HOMES[d.culture].size())
	if src.get("story") is Dictionary:for p in[["family",FAMILY],["childhood",CHILDHOOD],["event",EVENT]]:
		var v=src.story.get(p[0]);if v is String and p[1].has(v):d.story[p[0]]=v
	return d
static func story(d):
	var g=2 if d.look.sex=="f" else 1;var born="נולדה" if g==2 else "נולד"
	return "%s %s ב%s %s. %s. %s. %s"%[d.name,born,C.HOMES[d.culture][d.home%C.HOMES[d.culture].size()],FAMILY[d.story.family][g],CHILDHOOD[d.story.childhood][g],EVENT[d.story.event][g],ENDING[d.background][g-1]]
static func save(d,portrait=null):
	DirAccess.make_dir_recursive_absolute(DIR);var f=FileAccess.open(DIR+d.id+".json",FileAccess.WRITE);if f==null:return false
	f.store_string(JSON.stringify(d,"\t"));f.close()
	if portrait:portrait.save_png(DIR+d.id+".png")
	return true
static func load_all():
	var out=[]
	if DirAccess.dir_exists_absolute(DIR):
		for n in DirAccess.get_files_at(DIR):
			if n.ends_with(".json"):
				var j=JSON.parse_string(FileAccess.get_file_as_string(DIR+n))
				if j is Dictionary and j.has("look"):var d=normalize(j);d.id=n.get_basename();out.append(d)
	return out
static func remove(id):
	for e in[".json",".png"]:if FileAccess.file_exists(DIR+id+e):DirAccess.remove_absolute(DIR+id+e)
static func home_name(culture,i):var h=C.HOMES[clampi(culture,0,10)];return h[posmod(i,h.size())]
