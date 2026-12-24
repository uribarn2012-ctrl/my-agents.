extends Node
# godot --path godot tools/handover.tscn -- game_user_dir culture seed sex      hands a person to a copy of the game
func _ready():
	var a=OS.get_cmdline_user_args();var ch=load("res://addons/figures867/character.gd").create(int(a[1]),a[2],{"sex":a[3],"background":1});print("HANDED ",await load("res://addons/figures867/export.gd").to_game(ch,self,a[0])," ",ch.name," ",ch.id);get_tree().quit()
