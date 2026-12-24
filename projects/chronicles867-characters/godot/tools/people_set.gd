extends Node
# godot --path godot tools/people_set.tscn -- gamedir from to : pictures of the 44 people + 6 player faces. Clear ones for the card, 512 on the night-blue ground for the game.
const PLAYER=[[0,"m",26],[7,"m",31],[6,"m",29],[1,"f",25],[9,"f",27],[8,"f",30]]
func _ready():
	var a=OS.get_cmdline_user_args();var P=load("res://addons/figures867/people.gd");var X=load("res://addons/figures867/export.gd");var L=load("res://addons/figures867/looks.gd");var clear=ProjectSettings.globalize_path("res://addons/figures867/people/");DirAccess.make_dir_recursive_absolute(clear);DirAccess.make_dir_recursive_absolute(a[0])
	var st=load("res://addons/figures867/studio.gd").new();add_child(st);var f=load("res://addons/figures867/figure.gd").new();st.stage(f)
	for i in range(int(a[1]),int(a[2])):
		var l=P.look(i) if i<44 else L.random(PLAYER[i-44][0],"player/%d"%i,{"sex":PLAYER[i-44][1],"age":PLAYER[i-44][2],"role":"merchant"})
		f.apply(l);var im=await X.shoot(self,st,Vector2i(1024,1024),"portrait",-14.0);im.resize(512,512,Image.INTERPOLATE_LANCZOS);im.save_webp(clear+"%03d.webp"%i,true,.92);X.on_ground(im).save_png(a[0]+"/%03d.png"%i)
	print("SET ",a[1],"-",a[2]);get_tree().quit()
