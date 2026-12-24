extends Node
# godot --path godot tools/export_test.tscn -- outdir culture seed sex
func _ready():
	var a=OS.get_cmdline_user_args();var ch=load("res://addons/figures867/character.gd").create(int(a[1]),a[2],{"sex":a[3],"background":2});var t=Time.get_ticks_msec();print("RESULT ",await load("res://addons/figures867/export.gd").run(ch,self,a[0]+"/")," ms ",Time.get_ticks_msec()-t);get_tree().quit()
